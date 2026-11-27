# 🔎 Extrator de Elementos

Painel web que abre uma página com um navegador real (Playwright/Chromium) e lista todos os **botões**, **inputs** e **links** com os localizadores prontos para automação: CSS, XPath, Playwright e Selenium.

Serve para montar testes ou robôs (RPA) sem precisar ficar inspecionando o HTML na mão.

---

## ✅ Requisitos

- **Python 3.10+** (testado com 3.12). No Windows, marque *"Add Python to PATH"* ao instalar.
- Conexão com a internet na primeira instalação (para baixar o Chromium).

## ⚙️ Instalação (só na primeira vez)

Abra o terminal na pasta do projeto e rode:

```bash
pip install -r requirements.txt
python -m playwright install chromium
```

## ▶️ Como iniciar

**Windows (mais fácil):** dê dois cliques em `iniciar.bat`. Ele inicia o servidor e abre o painel no navegador.

**Pelo terminal (qualquer sistema):**

```bash
python app.py
```

Depois abra **http://127.0.0.1:5000** no navegador.

> Para parar o servidor, feche a janela do terminal ou aperte `Ctrl + C`.
> Se o navegador abrir antes do servidor subir, é só atualizar a página (F5).

---

## 🧭 Como usar

1. **Cole o link** da página no campo do topo (ex: `exemplo.com/login`; o `https://` é adicionado sozinho).
2. Ajuste as opções, se precisar:
   - **Espera (ms)**: tempo extra de espera após o carregamento. Aumente (ex: 5000) em sites lentos ou que carregam conteúdo depois.
   - **Abrir navegador**: mostra a janela do Chromium durante a extração (útil para ver o que está acontecendo).
3. Clique em **Extrair** ou aperte **Enter**.

### 🔑 Páginas que exigem login

Por padrão o extrator usa um navegador limpo. Por isso, páginas internas redirecionam para a tela de login. Para resolver:

1. Cole o link do site (pode ser a própria página de login) e clique em **🔑 Fazer login**.
2. Uma janela do navegador vai abrir. **Faça login normalmente** (inclusive captcha ou código 2FA, se houver).
3. Depois de logado, **feche a janela**. A sessão é salva em `sessao.json` e a barra mostra **● logado**.
4. Cole o link da **página interna** e clique em **Extrair**. A partir daí, todas as extrações usam a sessão.

- **Usar sessão salva**: desmarque para extrair como visitante, sem login.
- **Limpar sessão**: apaga o `sessao.json` (use para trocar de usuário).
- Se a sessão expirar e voltar a cair no login, basta clicar em **Fazer login** de novo.

> ⚠️ O `sessao.json` contém os cookies da sua conta. **Não compartilhe nem envie para o git** (ele já está no `.gitignore`).

### 🖥️ Páginas sem link direto (ler a aba aberta)

Alguns sistemas (ex.: Projuris, ERPs antigos) não abrem a tela pelo link: ela depende do caminho que você fez dentro do sistema (menus, processo selecionado, frames). Colando o link, o sistema volta para o início ou dá erro. Nesses casos, leia a aba que já está aberta:

1. Clique em **Abrir navegador conectado** (se houver um link no campo do topo, ele já abre nele).
2. Nessa janela, **faça login e navegue até a tela desejada**, como faria normalmente.
3. No painel, clique em **⟳**, escolha a aba na lista e clique em **Extrair desta aba**.

A página é lida exatamente como está (com modais abertos, formulários preenchidos etc.), sem recarregar. O navegador continua aberto e pode ser usado para extrair outras telas.

- O navegador usa um perfil próprio, salvo na pasta `perfil_navegador/`. Os logins feitos nele ficam guardados para as próximas vezes. **Não compartilhe essa pasta** (ela já está no `.gitignore`).
- Ele abre separado do seu Chrome normal. Usa o Chrome; se não houver, usa o Edge ou o Chromium do Playwright.

### Resultado

- **Lista à esquerda**: todos os elementos encontrados.
  - Abas **Todos / Botões / Inputs / Links** para filtrar por tipo.
  - Campo **Filtrar** busca por texto, id, name, seletor, href...
  - **Só visíveis**: esconde elementos ocultos (desmarque para ver todos).
  - O seletor no canto escolhe qual localizador aparece na tabela: **CSS**, **XPath** ou **Playwright**.
  - Botão 📋 copia o localizador da linha.
- **Detalhes (direita, em cima)**: clique em um elemento para ver todos os localizadores (CSS, XPath, XPath absoluto, Playwright, Selenium), posição, frame e atributos, cada um com botão **copiar**.
- **Print da página (direita, embaixo)**: os elementos aparecem destacados por cor. Clicar no print seleciona o elemento clicado.

| Cor     | Tipo   |
|---------|--------|
| 🟧 Laranja | Botão |
| 🟦 Azul    | Input |
| 🟪 Roxo    | Link  |

### Exportar

Os exports respeitam os filtros ativos (aba, busca, "só visíveis"):

- **Exportar JSON**: todos os dados dos elementos.
- **Exportar CSV**: separado por `;`, abre direto no Excel.
- **Gerar Page Object (Python)**: cria uma classe Playwright pronta para usar:

```python
from playwright.sync_api import sync_playwright
from exemplo_com_page import PaginaElementos

with sync_playwright() as p:
    page = p.chromium.launch(headless=False).new_page()
    tela = PaginaElementos(page)
    tela.abrir()
    tela.inp_e_mail.fill("teste@exemplo.com")
    tela.btn_entrar.click()
```

> No Page Object, os links só entram quando a aba **Links** está selecionada (para não poluir a classe).

---

## 🔌 API

Também dá para usar sem o painel, chamando a API direto:

```bash
curl -X POST http://127.0.0.1:5000/api/extract \
  -H "Content-Type: application/json" \
  -d "{\"url\": \"https://exemplo.com\", \"wait_ms\": 2000, \"show_browser\": false}"
```

| Campo          | Obrigatório | Padrão | Descrição                              |
|----------------|-------------|--------|----------------------------------------|
| `url`          | sim         | —      | Página a analisar                      |
| `wait_ms`      | não         | 2000   | Espera extra após carregar (ms)        |
| `show_browser` | não         | false  | Abre a janela do navegador             |
| `use_session`  | não         | true   | Usa a sessão salva em `sessao.json`    |

Outros endpoints: `POST /api/browser/open` (abre o navegador conectado), `GET /api/browser/tabs` (lista as abas), `POST /api/extract_tab` (`{"tab_id": ...}`, extrai da aba aberta), `POST /api/login` (`{"url": ...}`, abre a janela de login), `GET /api/session` (status) e `DELETE /api/session` (apaga a sessão).

Retorna `url`, `title`, `elements` (lista com localizadores, posição e atributos), `screenshot` (imagem base64) e `page_size`.

---

## 📁 Estrutura

```
extrator_of_page/
├── app.py               # Servidor Flask + extração com Playwright
├── extractor.js         # Script executado dentro da página para coletar os elementos
├── templates/index.html # Painel web
├── sessao.json          # Sessão de login salva (gerado; não versionar)
├── perfil_navegador/    # Perfil do navegador conectado (gerado; não versionar)
├── iniciar.bat          # Atalho para iniciar no Windows
└── requirements.txt     # Dependências Python
```

---

## 🛠️ Problemas comuns

| Problema | Solução |
|----------|---------|
| `'python' não é reconhecido...` | Reinstale o Python marcando *"Add Python to PATH"*, ou use `py app.py`. |
| `ModuleNotFoundError: flask` / `playwright` | Rode `pip install -r requirements.txt`. |
| `Executable doesn't exist` | Falta o navegador: `python -m playwright install chromium`. |
| Poucos elementos ou página em branco | Aumente a **Espera (ms)** e/ou marque **Abrir navegador** para ver o que carregou. |
| Cai na página de login | Use **🔑 Fazer login** (veja a seção acima). Se já tinha feito, a sessão expirou: faça login de novo. |
| Mesmo logado, ainda cai no login | Alguns sites guardam o login só durante a aba (`sessionStorage`) e isso não é salvo. Marque **Abrir navegador** para conferir o que acontece. |
| Link abre a tela inicial ou dá erro, mesmo logado | A tela depende da navegação dentro do sistema. Use **Abrir navegador conectado** e **Extrair desta aba**. |
| Timeout | O site demorou mais de 45 s para responder ou bloqueia navegadores automatizados. |
| Porta 5000 ocupada | Feche o outro programa que usa a porta ou mude `port=5000` no final do `app.py`. |

> ⚠️ Elementos dentro de **iframes de outro domínio** podem não ser extraídos, por restrição do navegador.
