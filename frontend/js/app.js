import { api, ApiError } from "./api.js";
import { CATEGORIES } from "./categories.js";
import { avatar, loading } from "./components.js";
import { el, href, toast } from "./dom.js";
import { icon } from "./icons.js";
import { editProfileView, profileView } from "./profile.js";
import { clearSession, getToken, getUser, onSessionChange, setSession } from "./session.js";
import { isTourActive, startTour, tourSeen } from "./tour.js";
import { editorView, errorView, listView, loginView, notFoundView, postView, registerView } from "./views.js";

const main = document.getElementById("main");
const sidebar = document.getElementById("sidebar");
const toggle = document.getElementById("sidebar-toggle");
const mobile = window.matchMedia("(max-width: 800px)");
const $ = (selector) => document.querySelector(selector);

/* ---------- routing ---------- */

const routes = [
  { pattern: /^\/$/, view: (_, q) => listView({ q: q.get("q"), page: q.get("page") }), nav: () => "/" },
  { pattern: /^\/category\/([a-z]+)$/, view: ([slug], q) => listView({ category: slug, q: q.get("q"), page: q.get("page") }), nav: ([slug]) => `/category/${slug}` },
  { pattern: /^\/post\/(\d+)$/, view: ([id]) => postView({ id }), nav: () => null },
  { pattern: /^\/new$/, auth: true, view: (_, q) => editorView({ category: q.get("category") }), nav: () => null },
  { pattern: /^\/edit\/(\d+)$/, auth: true, view: ([id]) => editorView({ id }), nav: () => null },
  { pattern: /^\/u\/([a-z0-9_]+)$/, view: ([name], q) => profileView({ username: name, tab: q.get("tab"), page: q.get("page") }), nav: () => null },
  { pattern: /^\/profile$/, auth: true, redirect: () => href(`/u/${getUser().username}`), nav: () => null },
  { pattern: /^\/settings\/profile$/, auth: true, view: () => editProfileView(), nav: () => null },
  { pattern: /^\/login$/, view: (_, q) => loginView({ next: q.get("next") }), nav: () => null },
  { pattern: /^\/register$/, view: (_, q) => registerView({ next: q.get("next") }), nav: () => null },
];

let renderCount = 0;
let wantsTour = false;

function mount({ title, node }) {
  main.replaceChildren(node);
  document.title = `${title} \u2013 BlogScape`;
  main.removeAttribute("aria-busy");
  if (!isTourActive()) main.focus({ preventScroll: true });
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
  if (match.route.redirect) {
    location.replace(match.route.redirect());
    return;
  }

  main.setAttribute("aria-busy", "true");
  main.replaceChildren(loading());
  setMenu(false);
  try {
    const result = await match.route.view(params, query);
    if (current !== renderCount) return;
    mount(result);
    if (path === "/" && !query.get("q") && (wantsTour || !tourSeen())) {
      wantsTour = false;
      setTimeout(() => current === renderCount && runTour(), 700);
    }
  } catch (err) {
    if (current !== renderCount) return;
    if (err instanceof ApiError && (err.status === 404 || err.status === 403)) mount(notFoundView(err.message));
    else mount(errorView(err, render));
    if (!(err instanceof ApiError)) console.error(err);
  }
}

/* ---------- sidebar ---------- */

let counts = {};
let activeNav = null;

function navLink({ to, iconName, label, count }) {
  return el(
    "a",
    { class: "nav-link", href: href(to), "data-nav": to, title: label },
    icon(iconName, 20),
    el("span", { class: "label", text: label }),
    count !== undefined && el("span", { class: "count", text: String(count) })
  );
}

function renderNav() {
  $("#nav").replaceChildren(
    navLink({ to: "/", iconName: "home", label: "Home" }),
    ...CATEGORIES.map((c) => navLink({ to: `/category/${c.slug}`, iconName: c.slug, label: c.label, count: counts[c.slug] }))
  );
  markActive(activeNav);
}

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

function accountButton(iconName, label, props = {}) {
  return el("button", { class: "account-link", type: "button", ...props }, icon(iconName, 20), el("span", { class: "label", text: label }));
}

function renderAccount() {
  const user = getUser();
  const tourButton = accountButton("help", "Take the tour", { id: "tour-btn", onclick: replayTour });
  const box = $("#account");
  if (user) {
    box.replaceChildren(
      el("a", { class: "account-user profile-link", href: href(`/u/${user.username}`), title: "Your profile" }, avatar(user, 36), el("span", { class: "label account-name" }, el("strong", { text: user.display_name }), el("small", { text: `@${user.username}` }))),
      el("a", { class: "account-link", href: href("/new") }, icon("pen", 20), el("span", { class: "label", text: "Write a post" })),
      accountButton("logout", "Sign out", {
        onclick: () => {
          clearSession();
          toast("Signed out.");
          if (/^#\/(new|edit|settings)/.test(location.hash)) location.hash = href("/");
          else render();
        },
      }),
      tourButton
    );
  } else {
    box.replaceChildren(
      el("a", { class: "account-link", href: href("/login") }, icon("login", 20), el("span", { class: "label", text: "Sign in" })),
      el("a", { class: "account-link", href: href("/register") }, icon("user", 20), el("span", { class: "label", text: "Create account" })),
      tourButton
    );
  }
}

function setMenu(open) {
  if (!mobile.matches) return;
  sidebar.classList.toggle("open", open);
  toggle.setAttribute("aria-expanded", String(open));
}

toggle.addEventListener("click", () => {
  if (mobile.matches) setMenu(!sidebar.classList.contains("open"));
  else toggle.setAttribute("aria-expanded", String(!document.body.classList.toggle("collapsed")));
});
mobile.addEventListener("change", () => {
  sidebar.classList.remove("open");
  toggle.setAttribute("aria-expanded", String(mobile.matches ? false : !document.body.classList.contains("collapsed")));
});

/* ---------- guided tour ---------- */

function tourSteps() {
  const user = getUser();
  const menu = (open) => () => setMenu(open);
  const steps = [
    { title: "Welcome to BlogScape", body: "Here's a quick tour of the main features. It takes about 30 seconds and you can skip it any time.", prepare: menu(false) },
    {
      title: "Browse by category",
      body: mobile.matches ? "Tap the menu to pick a category, open your profile or sign in." : "Pick a category to read only personal stories, travel, movie, book or restaurant reviews. The numbers show how many posts each has.",
      target: () => $(mobile.matches ? "#sidebar-toggle" : "#nav"),
      prepare: menu(false),
    },
    { title: "Find something specific", body: "Search by a word in a title or post, then press Enter.", target: () => $(".search input"), prepare: menu(false) },
    { title: "Read a post", body: "Every post is a card. Click anywhere on it to read the full post, then press Recommend if you enjoyed it.", target: () => $(".entry"), prepare: menu(false) },
    user
      ? { title: "Write your own", body: "Start a post here. You can use Markdown and preview it before publishing.", target: () => $("#write-btn"), prepare: menu(false) }
      : { title: "Join in", body: "Create a free account to write posts, recommend other people's posts and get your own profile page.", target: () => $('#account a[href="#/register"]'), prepare: menu(true) },
    user && { title: "Your profile", body: "Your photo, bio and posts live here. Posts you recommend from other authors are collected in the Recommendations tab.", target: () => $(".profile-link"), prepare: menu(true) },
    { title: "Need a refresher?", body: "Choose Take the tour any time to see this again.", target: () => $("#tour-btn"), prepare: menu(true) },
  ].filter(Boolean);
  return steps.filter((step) => !step.target || step.target());
}

function runTour() {
  startTour(tourSteps(), { onEnd: () => setMenu(false) });
}

function replayTour() {
  setMenu(false);
  const onHome = (location.hash.replace(/^#/, "") || "/").split("?")[0] === "/" && !location.hash.includes("q=");
  if (onHome) runTour();
  else {
    wantsTour = true;
    location.hash = href("/");
  }
}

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
