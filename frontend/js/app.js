import { api, ApiError } from "./api.js";
import { CATEGORIES } from "./categories.js";
import { el, href, toast } from "./dom.js";
import { clearSession, getUser, onSessionChange, setSession, getToken } from "./session.js";
import { editorView, errorView, listView, loginView, notFoundView, postView, registerView } from "./views.js";

const main = document.getElementById("main");
const sidebar = document.getElementById("sidebar");
const toggle = document.getElementById("sidebar-toggle");
const mobile = window.matchMedia("(max-width: 800px)");

/* ---------- routing ---------- */

const routes = [
  { pattern: /^\/$/, view: (_, q) => listView({ q: q.get("q"), page: q.get("page") }), nav: () => "/" },
  { pattern: /^\/category\/([a-z]+)$/, view: ([slug], q) => listView({ category: slug, q: q.get("q"), page: q.get("page") }), nav: ([slug]) => `/category/${slug}` },
  { pattern: /^\/post\/(\d+)$/, view: ([id]) => postView({ id }), nav: () => null },
  { pattern: /^\/new$/, auth: true, view: () => editorView({}), nav: () => null },
  { pattern: /^\/edit\/(\d+)$/, auth: true, view: ([id]) => editorView({ id }), nav: () => null },
  { pattern: /^\/login$/, view: (_, q) => loginView({ next: q.get("next") }), nav: () => null },
  { pattern: /^\/register$/, view: (_, q) => registerView({ next: q.get("next") }), nav: () => null },
];

let renderCount = 0;

function mount({ title, node }) {
  main.replaceChildren(node);
  document.title = `${title} \u2013 BlogScape`;
  main.removeAttribute("aria-busy");
  main.focus({ preventScroll: true });
  window.scrollTo(0, 0);
}

async function render() {
  const current = ++renderCount;
  const hash = location.hash.replace(/^#/, "") || "/";
  const [path, queryString = ""] = hash.split("?");
  const query = new URLSearchParams(queryString);

  const match = routes.map((route) => ({ route, found: route.pattern.exec(path) })).find((m) => m.found);
  if (!match) {
    mount(notFoundView());
    markActive(null);
    return;
  }
  const params = match.found.slice(1);
  markActive(match.route.nav(params));

  if (match.route.auth && !getUser()) {
    location.replace(href("/login", { next: path }));
    return;
  }

  main.setAttribute("aria-busy", "true");
  main.replaceChildren(el("p", { class: "loading", text: "Loading\u2026" }));
  closeMobileMenu();
  try {
    const result = await match.route.view(params, query);
    if (current === renderCount) mount(result);
  } catch (err) {
    if (current !== renderCount) return;
    if (err instanceof ApiError && err.status === 404) mount(notFoundView(err.message));
    else if (err instanceof ApiError && err.status === 403) mount(notFoundView(err.message));
    else mount(errorView(err, render));
    if (!(err instanceof ApiError)) console.error(err);
  }
}

/* ---------- sidebar ---------- */

let counts = {};

function navLink({ to, icon, label, count }) {
  return el(
    "a",
    { class: "nav-link", href: href(to), "data-nav": to },
    el("img", { src: `assets/icons/${icon}`, alt: "", width: 24, height: 24 }),
    el("span", { class: "label", text: label }),
    count !== undefined && el("span", { class: "count", text: String(count) })
  );
}

function renderNav() {
  const nav = document.getElementById("nav");
  nav.replaceChildren(
    navLink({ to: "/", icon: "home-icon.png", label: "Home" }),
    ...CATEGORIES.map((c) => navLink({ to: `/category/${c.slug}`, icon: c.icon, label: c.label, count: counts[c.slug] }))
  );
  markActive(activeNav);
}

let activeNav = null;
function markActive(path) {
  activeNav = path;
  document.querySelectorAll("#nav .nav-link").forEach((link) => {
    if (link.dataset.nav === path) link.setAttribute("aria-current", "page");
    else link.removeAttribute("aria-current");
  });
}

async function refreshCounts() {
  try {
    const { items } = await api.categories();
    counts = Object.fromEntries(items.map((c) => [c.slug, c.count]));
    renderNav();
  } catch {
    /* counts are decoration; the page itself reports connection problems */
  }
}

function renderAccount() {
  const user = getUser();
  const box = document.getElementById("account");
  if (user) {
    box.replaceChildren(
      el("p", { class: "who", text: `Signed in as ${user.username}` }),
      el("a", { href: href("/new"), text: "Write a post" }),
      el("button", {
        class: "link",
        type: "button",
        text: "Sign out",
        onclick: () => {
          clearSession();
          toast("Signed out.");
          if (location.hash.startsWith("#/new") || location.hash.startsWith("#/edit")) location.hash = href("/");
          else render();
        },
      })
    );
  } else {
    box.replaceChildren(el("a", { href: href("/login"), text: "Sign in" }), el("a", { href: href("/register"), text: "Create account" }));
  }
}

function closeMobileMenu() {
  if (mobile.matches) {
    sidebar.classList.remove("open");
    toggle.setAttribute("aria-expanded", "false");
  }
}

toggle.addEventListener("click", () => {
  if (mobile.matches) {
    const open = sidebar.classList.toggle("open");
    toggle.setAttribute("aria-expanded", String(open));
  } else {
    const collapsed = document.body.classList.toggle("collapsed");
    toggle.setAttribute("aria-expanded", String(!collapsed));
  }
});
mobile.addEventListener("change", () => {
  sidebar.classList.remove("open");
  toggle.setAttribute("aria-expanded", String(mobile.matches ? false : !document.body.classList.contains("collapsed")));
});

/* ---------- boot ---------- */

async function validateSession() {
  if (!getToken()) return;
  try {
    const { user } = await api.me();
    setSession(getToken(), user);
  } catch (err) {
    if (err instanceof ApiError && err.status === 401) {
      clearSession();
      toast("Your session expired. Please sign in again.", "error");
    }
  }
}

window.addEventListener("hashchange", render);
window.addEventListener("posts-changed", refreshCounts);
onSessionChange(renderAccount);
toggle.setAttribute("aria-expanded", mobile.matches ? "false" : "true");
renderNav();
renderAccount();
render();
refreshCounts();
validateSession();
