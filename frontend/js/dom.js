// Small DOM helpers. Text is always inserted via text nodes, never innerHTML,
// except `html` which is reserved for output of the escaping markdown renderer.
export function el(tag, props = {}, ...children) {
  const node = document.createElement(tag);
  for (const [key, value] of Object.entries(props || {})) {
    if (value === null || value === undefined || value === false) continue;
    if (key === "class") node.className = value;
    else if (key === "text") node.textContent = value;
    else if (key === "html") node.innerHTML = value;
    else if (key.startsWith("on") && typeof value === "function") node.addEventListener(key.slice(2), value);
    else node.setAttribute(key, value === true ? "" : value);
  }
  for (const child of children.flat()) {
    if (child === null || child === undefined || child === false) continue;
    node.append(child instanceof Node ? child : document.createTextNode(String(child)));
  }
  return node;
}

export function formatDate(iso) {
  return new Intl.DateTimeFormat(undefined, { year: "numeric", month: "short", day: "numeric" }).format(new Date(iso));
}

export function toast(message, kind = "info") {
  const region = document.getElementById("toasts");
  const node = el("div", { class: `toast ${kind === "error" ? "error" : ""}`, text: message });
  region.append(node);
  setTimeout(() => node.remove(), 3500);
}

export function href(path, query = {}) {
  const qs = new URLSearchParams();
  for (const [key, value] of Object.entries(query)) {
    if (value !== undefined && value !== null && value !== "" && !(key === "page" && Number(value) === 1)) qs.set(key, value);
  }
  const text = qs.toString();
  return `#${path}${text ? `?${text}` : ""}`;
}
