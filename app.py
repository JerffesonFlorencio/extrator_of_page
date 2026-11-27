"""
Extrator de elementos de página (botões, inputs, links) com painel web.

Uso:
    python app.py
    Abra http://127.0.0.1:5000 no navegador, cole o link e clique em "Extrair".
"""
import base64
import json
import os
import subprocess
import threading
import time
import urllib.request
from pathlib import Path

from flask import Flask, jsonify, request, send_file
from playwright.sync_api import Error as PlaywrightError
from playwright.sync_api import sync_playwright

BASE_DIR = Path(__file__).parent
EXTRACTOR_JS = (BASE_DIR / "extractor.js").read_text(encoding="utf-8")
# Cookies/localStorage salvos após o login manual (contém dados de sessão: não compartilhe).
SESSION_FILE = BASE_DIR / "sessao.json"
LOGIN_TIMEOUT_S = 15 * 60
# Modo "aba aberta": navegador com porta de depuração (CDP) e perfil próprio (guarda os logins).
CDP_PORT = 9222
CDP_URL = f"http://127.0.0.1:{CDP_PORT}"
PROFILE_DIR = BASE_DIR / "perfil_navegador"

app = Flask(__name__)
login_lock = threading.Lock()

CONTEXT_OPTS = dict(
    viewport={"width": 1366, "height": 800},
    locale="pt-BR",
    ignore_https_errors=True,
)


def normalize_url(url: str) -> str:
    return url if url.startswith(("http://", "https://")) else "https://" + url


def login(url: str) -> dict:
    """Abre um navegador visível para o usuário logar. Salva a sessão até a janela ser fechada."""
    url = normalize_url(url)
    with sync_playwright() as p:
        browser = p.chromium.launch(headless=False)
        opts = dict(CONTEXT_OPTS)
        if SESSION_FILE.exists():
            opts["storage_state"] = str(SESSION_FILE)
        context = browser.new_context(**opts)
        page = context.new_page()
        try:
            page.goto(url, wait_until="domcontentloaded", timeout=45000)
        except PlaywrightError:
            pass  # deixa o usuário navegar manualmente
        saved = False
        deadline = time.time() + LOGIN_TIMEOUT_S
        while time.time() < deadline:
            try:
                state = context.storage_state()  # também processa eventos (fechamento de abas)
            except PlaywrightError:
                break  # navegador fechado pelo usuário
            SESSION_FILE.write_text(json.dumps(state), encoding="utf-8")
            saved = True
            if not context.pages:
                break
            time.sleep(1)
        try:
            browser.close()
        except PlaywrightError:
            pass
    return {"saved": saved}


def session_info() -> dict:
    if not SESSION_FILE.exists():
        return {"saved": False}
    return {"saved": True, "saved_at": time.strftime("%d/%m/%Y %H:%M", time.localtime(SESSION_FILE.stat().st_mtime))}


def collect(page) -> dict:
    """Coleta elementos de todos os frames, tira o print e devolve o resultado."""
    page.evaluate("window.scrollTo(0, 0)")
    elements = []
    for frame in page.frames:
        try:
            items = frame.evaluate(EXTRACTOR_JS)
        except PlaywrightError:
            continue  # frame de outra origem/descartado
        offset_x = offset_y = 0
        frame_label = "principal"
        if frame != page.main_frame:
            frame_label = frame.url or frame.name or "iframe"
            try:
                fb = frame.frame_element().bounding_box()
                if fb:
                    offset_x, offset_y = fb["x"], fb["y"]
            except PlaywrightError:
                pass
        for it in items:
            it["frame"] = frame_label
            it["box"]["x"] += round(offset_x)
            it["box"]["y"] += round(offset_y)
            elements.append(it)

    shot = page.screenshot(full_page=True, type="jpeg", quality=70)
    size = page.evaluate(
        "({w: document.documentElement.scrollWidth, h: document.documentElement.scrollHeight})"
    )
    return {
        "url": page.url,
        "title": page.title(),
        "elements": elements,
        "screenshot": "data:image/jpeg;base64," + base64.b64encode(shot).decode(),
        "page_size": size,
    }


def extract(url: str, wait_ms: int = 2000, headless: bool = True, use_session: bool = True) -> dict:
    url = normalize_url(url)

    with sync_playwright() as p:
        browser = p.chromium.launch(headless=headless)
        opts = dict(CONTEXT_OPTS)
        if use_session and SESSION_FILE.exists():
            opts["storage_state"] = str(SESSION_FILE)
        context = browser.new_context(**opts)
        page = context.new_page()
        try:
            page.goto(url, wait_until="domcontentloaded", timeout=45000)
            try:
                page.wait_for_load_state("networkidle", timeout=10000)
            except PlaywrightError:
                pass  # páginas com polling constante nunca ficam "idle"
            page.wait_for_timeout(wait_ms)
            return collect(page)
        finally:
            browser.close()


# ---------- Modo "aba aberta" (conecta no navegador que o usuário está usando) ----------

def find_browser_exe() -> str:
    """Chrome > Edge > Chromium do Playwright."""
    roots = [os.environ.get(k) for k in ("PROGRAMFILES", "PROGRAMFILES(X86)", "LOCALAPPDATA")]
    rels = [r"Google\Chrome\Application\chrome.exe", r"Microsoft\Edge\Application\msedge.exe"]
    for rel in rels:
        for root in roots:
            if root and (Path(root) / rel).exists():
                return str(Path(root) / rel)
    with sync_playwright() as p:
        return p.chromium.executable_path


def cdp_tabs():
    """Abas abertas no navegador de depuração, ou None se ele não estiver rodando."""
    try:
        with urllib.request.urlopen(CDP_URL + "/json/list", timeout=2) as r:
            items = json.load(r)
    except OSError:
        return None
    return [
        {"id": t["id"], "title": t.get("title", ""), "url": t.get("url", "")}
        for t in items
        if t.get("type") == "page" and not t.get("url", "").startswith(("devtools://", "chrome-extension://"))
    ]


def open_debug_browser(url: str = "") -> bool:
    """Abre o navegador com porta de depuração. Retorna False se ele já estava aberto."""
    if cdp_tabs() is not None:
        return False
    args = [
        find_browser_exe(),
        f"--remote-debugging-port={CDP_PORT}",
        f"--user-data-dir={PROFILE_DIR}",
        "--no-first-run",
        "--no-default-browser-check",
    ]
    if url:
        args.append(normalize_url(url))
    subprocess.Popen(args)
    for _ in range(40):
        if cdp_tabs() is not None:
            break
        time.sleep(0.25)
    return True


def extract_tab(tab_id: str) -> dict:
    """Extrai da aba já aberta, no estado em que está (sem recarregar)."""
    with sync_playwright() as p:
        # Não chamamos browser.close(): ao sair do bloco a conexão cai, mas o navegador do usuário continua aberto.
        browser = p.chromium.connect_over_cdp(CDP_URL)
        for context in browser.contexts:
            for page in context.pages:
                cdp = context.new_cdp_session(page)
                try:
                    target_id = cdp.send("Target.getTargetInfo")["targetInfo"]["targetId"]
                finally:
                    cdp.detach()
                if target_id == tab_id:
                    page.bring_to_front()  # print de aba em segundo plano pode travar
                    page.wait_for_timeout(300)
                    return collect(page)
        raise RuntimeError("Aba não encontrada. Ela pode ter sido fechada; atualize a lista.")


@app.get("/")
def index():
    return send_file(BASE_DIR / "templates" / "index.html")


@app.post("/api/extract")
def api_extract():
    data = request.get_json(force=True) or {}
    url = (data.get("url") or "").strip()
    if not url:
        return jsonify(error="Informe um link."), 400
    try:
        result = extract(
            url,
            wait_ms=int(data.get("wait_ms", 2000)),
            headless=not data.get("show_browser", False),
            use_session=data.get("use_session", True),
        )
        return jsonify(result)
    except Exception as exc:  # noqa: BLE001 - devolve o erro ao painel
        return jsonify(error=str(exc).splitlines()[0]), 500


@app.get("/api/browser/tabs")
def api_browser_tabs():
    tabs = cdp_tabs()
    return jsonify(running=tabs is not None, tabs=tabs or [])


@app.post("/api/browser/open")
def api_browser_open():
    data = request.get_json(force=True) or {}
    try:
        started = open_debug_browser((data.get("url") or "").strip())
    except Exception as exc:  # noqa: BLE001
        return jsonify(error=str(exc).splitlines()[0]), 500
    tabs = cdp_tabs()
    return jsonify(started=started, running=tabs is not None, tabs=tabs or [])


@app.post("/api/extract_tab")
def api_extract_tab():
    data = request.get_json(force=True) or {}
    tab_id = (data.get("tab_id") or "").strip()
    if not tab_id:
        return jsonify(error="Escolha uma aba."), 400
    try:
        return jsonify(extract_tab(tab_id))
    except Exception as exc:  # noqa: BLE001
        return jsonify(error=str(exc).splitlines()[0]), 500


@app.post("/api/login")
def api_login():
    data = request.get_json(force=True) or {}
    url = (data.get("url") or "").strip()
    if not url:
        return jsonify(error="Informe o link da página de login."), 400
    if not login_lock.acquire(blocking=False):
        return jsonify(error="Já existe uma janela de login aberta."), 409
    try:
        result = login(url)
        return jsonify({**result, **session_info()})
    except Exception as exc:  # noqa: BLE001
        return jsonify(error=str(exc).splitlines()[0]), 500
    finally:
        login_lock.release()


@app.get("/api/session")
def api_session():
    return jsonify(session_info())


@app.delete("/api/session")
def api_session_clear():
    SESSION_FILE.unlink(missing_ok=True)
    return jsonify(session_info())


if __name__ == "__main__":
    print("Painel em http://127.0.0.1:5000")
    app.run(host="127.0.0.1", port=5000, debug=False, threaded=True)
