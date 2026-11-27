"""
Extrator de elementos de página (botões, inputs, links) com painel web.

Uso:
    python app.py
    Abra http://127.0.0.1:5000 no navegador, cole o link e clique em "Extrair".
"""
import base64
from pathlib import Path

from flask import Flask, jsonify, request, send_file
from playwright.sync_api import Error as PlaywrightError
from playwright.sync_api import sync_playwright

BASE_DIR = Path(__file__).parent
EXTRACTOR_JS = (BASE_DIR / "extractor.js").read_text(encoding="utf-8")

app = Flask(__name__)


def extract(url: str, wait_ms: int = 2000, headless: bool = True) -> dict:
    if not url.startswith(("http://", "https://")):
        url = "https://" + url

    with sync_playwright() as p:
        browser = p.chromium.launch(headless=headless)
        context = browser.new_context(
            viewport={"width": 1366, "height": 800},
            locale="pt-BR",
            ignore_https_errors=True,
        )
        page = context.new_page()
        try:
            page.goto(url, wait_until="domcontentloaded", timeout=45000)
            try:
                page.wait_for_load_state("networkidle", timeout=10000)
            except PlaywrightError:
                pass  # páginas com polling constante nunca ficam "idle"
            page.wait_for_timeout(wait_ms)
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
        finally:
            browser.close()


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
        )
        return jsonify(result)
    except Exception as exc:  # noqa: BLE001 - devolve o erro ao painel
        return jsonify(error=str(exc).splitlines()[0]), 500


if __name__ == "__main__":
    print("Painel em http://127.0.0.1:5000")
    app.run(host="127.0.0.1", port=5000, debug=False, threaded=True)
