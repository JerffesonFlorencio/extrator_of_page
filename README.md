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

Retorna `url`, `title`, `elements` (lista com localizadores, posição e atributos), `screenshot` (imagem base64) e `page_size`.

---

## 📁 Estrutura

```
extrator_of_page/
├── app.py               # Servidor Flask + extração com Playwright
├── extractor.js         # Script executado dentro da página para coletar os elementos
├── templates/index.html # Painel web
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
| Página exige login | A extração usa um navegador limpo (sem seus cookies). Elementos atrás de login não aparecem. |
| Timeout | O site demorou mais de 45 s para responder ou bloqueia navegadores automatizados. |
| Porta 5000 ocupada | Feche o outro programa que usa a porta ou mude `port=5000` no final do `app.py`. |

> ⚠️ Elementos dentro de **iframes de outro domínio** podem não ser extraídos, por restrição do navegador.
