// Executado dentro da página (via Playwright). Retorna botões, inputs e links
// com vários tipos de localizadores para cada elemento.
() => {
  const BUTTON_INPUT_TYPES = ["button", "submit", "reset", "image"];

  const cssEscape = (s) => (window.CSS && CSS.escape ? CSS.escape(s) : s.replace(/([^\w-])/g, "\\$1"));
  const clean = (s, max = 120) => (s || "").replace(/\s+/g, " ").trim().slice(0, max);

  const isUnique = (selector) => {
    try { return document.querySelectorAll(selector).length === 1; } catch { return false; }
  };

  const cssPath = (el) => {
    if (el.id && isUnique("#" + cssEscape(el.id))) return "#" + cssEscape(el.id);
    const tag = el.tagName.toLowerCase();
    for (const attr of ["data-testid", "data-test", "data-qa", "name", "aria-label", "placeholder"]) {
      const v = el.getAttribute(attr);
      if (v) {
        const sel = `${tag}[${attr}="${v.replace(/"/g, '\\"')}"]`;
        if (isUnique(sel)) return sel;
      }
    }
    const parts = [];
    let node = el;
    while (node && node.nodeType === 1 && node !== document.documentElement) {
      let part = node.tagName.toLowerCase();
      if (node.id && isUnique("#" + cssEscape(node.id))) {
        parts.unshift("#" + cssEscape(node.id));
        break;
      }
      const parent = node.parentElement;
      if (parent) {
        const same = Array.from(parent.children).filter((c) => c.tagName === node.tagName);
        if (same.length > 1) part += `:nth-of-type(${same.indexOf(node) + 1})`;
      }
      parts.unshift(part);
      const sel = parts.join(" > ");
      if (isUnique(sel)) return sel;
      node = parent;
    }
    return parts.join(" > ");
  };

  const xpathAbs = (el) => {
    const parts = [];
    let node = el;
    while (node && node.nodeType === 1) {
      let i = 1;
      let sib = node.previousElementSibling;
      while (sib) { if (sib.tagName === node.tagName) i++; sib = sib.previousElementSibling; }
      parts.unshift(`${node.tagName.toLowerCase()}[${i}]`);
      node = node.parentElement;
    }
    return "/" + parts.join("/");
  };

  const xq = (s) => (s.includes("'") ? `concat('${s.split("'").join("',\"'\",'")}')` : `'${s}'`);

  const xpathRel = (el, text) => {
    const tag = el.tagName.toLowerCase();
    if (el.id) return `//*[@id=${xq(el.id)}]`;
    for (const attr of ["name", "data-testid", "aria-label", "placeholder"]) {
      const v = el.getAttribute(attr);
      if (v) return `//${tag}[@${attr}=${xq(v)}]`;
    }
    if (text && text.length < 60) return `//${tag}[normalize-space()=${xq(text)}]`;
    return xpathAbs(el);
  };

  const labelFor = (el) => {
    if (el.labels && el.labels.length) return clean(el.labels[0].innerText);
    const lb = el.getAttribute("aria-labelledby");
    if (lb) {
      const t = lb.split(/\s+/).map((id) => document.getElementById(id)?.innerText || "").join(" ");
      if (clean(t)) return clean(t);
    }
    return "";
  };

  const pyStr = (s) => JSON.stringify(s);

  const playwrightLocator = (el, kind, text, label) => {
    const testId = el.getAttribute("data-testid");
    if (testId) return `page.get_by_test_id(${pyStr(testId)})`;
    const aria = el.getAttribute("aria-label");
    if (kind === "button") {
      const name = aria || text || el.value;
      if (name) return `page.get_by_role("button", name=${pyStr(clean(name, 60))})`;
    }
    if (kind === "link") {
      const name = aria || text;
      if (name) return `page.get_by_role("link", name=${pyStr(clean(name, 60))})`;
    }
    if (kind === "input") {
      if (label) return `page.get_by_label(${pyStr(label)})`;
      if (aria) return `page.get_by_label(${pyStr(aria)})`;
      const ph = el.getAttribute("placeholder");
      if (ph) return `page.get_by_placeholder(${pyStr(ph)})`;
    }
    return null;
  };

  const isVisible = (el) => {
    const r = el.getBoundingClientRect();
    const st = getComputedStyle(el);
    return r.width > 0 && r.height > 0 && st.visibility !== "hidden" && st.display !== "none" && st.opacity !== "0";
  };

  const describe = (el, kind) => {
    const tag = el.tagName.toLowerCase();
    const text = clean(el.innerText || el.textContent || "");
    const label = kind === "input" ? labelFor(el) : "";
    const r = el.getBoundingClientRect();
    const attrs = {};
    for (const a of el.attributes) {
      if (a.name !== "style" && a.value.length < 200) attrs[a.name] = a.value;
    }
    const css = cssPath(el);
    return {
      kind,
      tag,
      type: el.getAttribute("type") || (tag === "button" ? "submit" : tag === "a" ? "link" : tag),
      text: text || clean(el.value || el.getAttribute("alt") || ""),
      label,
      id: el.id || "",
      name: el.getAttribute("name") || "",
      placeholder: el.getAttribute("placeholder") || "",
      href: kind === "link" ? el.href : "",
      visible: isVisible(el),
      disabled: !!el.disabled,
      required: !!el.required,
      css,
      css_unique: isUnique(css),
      xpath: xpathRel(el, text),
      xpath_abs: xpathAbs(el),
      playwright: playwrightLocator(el, kind, text, label),
      box: {
        x: Math.round(r.left + window.scrollX),
        y: Math.round(r.top + window.scrollY),
        w: Math.round(r.width),
        h: Math.round(r.height),
      },
      attrs,
    };
  };

  const seen = new Set();
  const out = [];
  const add = (el, kind) => { if (!seen.has(el)) { seen.add(el); out.push(describe(el, kind)); } };

  document.querySelectorAll(
    "button, [role=button], " + BUTTON_INPUT_TYPES.map((t) => `input[type=${t}]`).join(", ")
  ).forEach((el) => add(el, "button"));

  document.querySelectorAll("input, textarea, select, [contenteditable=true], [role=textbox], [role=combobox]")
    .forEach((el) => {
      if (el.tagName === "INPUT" && BUTTON_INPUT_TYPES.includes((el.type || "").toLowerCase())) return;
      add(el, "input");
    });

  document.querySelectorAll("a[href]").forEach((el) => add(el, "link"));

  return out;
};
