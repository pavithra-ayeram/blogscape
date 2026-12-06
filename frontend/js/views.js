import { api, ApiError } from "./api.js";
import { CATEGORIES, categoryLabel } from "./categories.js";
import { el, formatDate, href, toast } from "./dom.js";
import { renderMarkdown } from "./markdown.js";
import { getUser, setSession } from "./session.js";

const PER_PAGE = 9;
const postsChanged = () => window.dispatchEvent(new Event("posts-changed"));
const go = (hash) => {
  location.hash = hash;
};

/* ---------- shared pieces ---------- */

function categoryTag(post) {
  return el("a", { class: "tag", "data-cat": post.category, href: href(`/category/${post.category}`), text: post.category_label });
}

function metaLine(post, { detailed = false } = {}) {
  const edited = detailed && new Date(post.updated_at) - new Date(post.created_at) > 60000;
  return el(
    "div",
    { class: "meta" },
    el("span", { class: "author", text: post.author.username }),
    el("time", { datetime: post.created_at, text: formatDate(post.created_at) }),
    el("span", { text: `${post.reading_time} min read` }),
    edited && el("span", { text: `Updated ${formatDate(post.updated_at)}` })
  );
}

function makeField({ id, label, control, hint }) {
  const error = el("p", { class: "error", id: `${id}-error`, role: "alert", hidden: true });
  const describedBy = [hint ? `${id}-hint` : null, `${id}-error`].filter(Boolean).join(" ");
  control.setAttribute("id", id);
  control.setAttribute("name", id);
  control.setAttribute("aria-describedby", describedBy);
  const wrap = el("div", { class: "field" }, el("label", { for: id, text: label }), control, hint && el("p", { class: "hint", id: `${id}-hint`, text: hint }), error);
  return {
    wrap,
    control,
    setError(message) {
      error.textContent = message || "";
      error.hidden = !message;
      control.setAttribute("aria-invalid", message ? "true" : "false");
    },
  };
}

async function submitForm({ button, busyLabel, alertBox, fields, action }) {
  alertBox.hidden = true;
  Object.values(fields).forEach((f) => f.setError(""));
  const idleLabel = button.textContent;
  button.disabled = true;
  button.textContent = busyLabel;
  try {
    await action();
  } catch (err) {
    if (!(err instanceof ApiError)) throw err;
    const invalid = Object.entries(err.fields).filter(([name]) => fields[name]);
    if (invalid.length) {
      invalid.forEach(([name, message]) => fields[name].setError(message));
      fields[invalid[0][0]].control.focus();
    } else {
      alertBox.textContent = err.message;
      alertBox.hidden = false;
    }
  } finally {
    button.disabled = false;
    button.textContent = idleLabel;
  }
}

/* ---------- post list ---------- */

function postEntry(post, { feature = false } = {}) {
  return el(
    "article",
    { class: feature ? "feature" : "entry" },
    categoryTag(post),
    el("h2", {}, el("a", { href: href(`/post/${post.id}`), text: post.title })),
    el("p", { class: "excerpt", text: post.excerpt }),
    metaLine(post)
  );
}

export async function listView({ category, q, page }) {
  const pageNumber = Math.max(1, Number(page) || 1);
  const data = await api.listPosts({ category, q, page: pageNumber, per_page: PER_PAGE });
  const heading = category ? categoryLabel(category) : "All posts";
  const base = category ? `/category/${category}` : "/";

  const search = el(
    "form",
    {
      class: "search",
      role: "search",
      onsubmit: (event) => {
        event.preventDefault();
        go(href(base, { q: new FormData(event.target).get("q").trim() }));
      },
    },
    el("input", { type: "search", name: "q", value: q || "", placeholder: "Search posts", "aria-label": "Search posts" }),
    el("button", { class: "btn ghost", type: "submit", text: "Search" })
  );

  const summary = `${data.total} ${data.total === 1 ? "post" : "posts"}${q ? ` matching \u201c${q}\u201d` : ""}`;
  const node = el(
    "section",
    {},
    el("div", { class: "page-head" }, el("div", {}, el("h1", { text: heading }), el("p", { text: summary })), el("div", { class: "page-actions" }, search)),
    data.items.length
      ? [
          pageNumber === 1 && !q ? postEntry(data.items[0], { feature: true }) : null,
          el("div", { class: "grid" }, (pageNumber === 1 && !q ? data.items.slice(1) : data.items).map((p) => postEntry(p))),
        ]
      : emptyState({ category, q, base }),
    data.pages > 1 &&
      el(
        "nav",
        { class: "pagination", "aria-label": "Pages" },
        el("a", { class: "btn ghost", href: href(base, { q, page: pageNumber - 1 }), "aria-disabled": pageNumber <= 1 ? "true" : null, text: "Newer posts" }),
        el("span", { text: `Page ${data.page} of ${data.pages}` }),
        el("a", { class: "btn ghost", href: href(base, { q, page: pageNumber + 1 }), "aria-disabled": pageNumber >= data.pages ? "true" : null, text: "Older posts" })
      )
  );
  return { title: q ? `Search: ${q}` : heading, node };
}

function emptyState({ category, q, base }) {
  if (q) {
    return el("div", { class: "state" }, el("h2", { text: `No posts match \u201c${q}\u201d` }), el("p", { text: "Try a different word, or browse everything." }), el("a", { class: "btn", href: href(base), text: "Clear search" }));
  }
  return el(
    "div",
    { class: "state" },
    el("h2", { text: category ? `No ${categoryLabel(category)} yet` : "No posts yet" }),
    el("p", { text: "Be the first to write one." }),
    el("a", { class: "btn", href: href("/new"), text: "Write a post" })
  );
}

/* ---------- single post ---------- */

function confirmDelete(post) {
  const dialog = el("dialog", { "aria-labelledby": "dialog-title" });
  const confirm = el("button", { class: "btn danger", type: "button", text: "Delete post" });
  confirm.addEventListener("click", async () => {
    confirm.disabled = true;
    confirm.textContent = "Deleting\u2026";
    try {
      await api.deletePost(post.id);
      dialog.close();
      toast("Post deleted.");
      postsChanged();
      go(href("/"));
    } catch (err) {
      confirm.disabled = false;
      confirm.textContent = "Delete post";
      toast(err.message, "error");
    }
  });
  dialog.append(
    el("h2", { id: "dialog-title", text: "Delete this post?" }),
    el("p", { text: `\u201c${post.title}\u201d will be removed for good.` }),
    el("div", { class: "form-actions" }, el("button", { class: "btn ghost", type: "button", text: "Keep post", onclick: () => dialog.close() }), confirm)
  );
  dialog.addEventListener("close", () => dialog.remove());
  document.body.append(dialog);
  dialog.showModal();
}

export async function postView({ id }) {
  const post = await api.getPost(id);
  const user = getUser();
  const isOwner = user && user.id === post.author.id;
  const node = el(
    "article",
    { class: "post-view" },
    el("a", { class: "back", href: href("/"), text: "Back to all posts" }),
    el("header", {}, categoryTag(post), el("h1", { text: post.title }), metaLine(post, { detailed: true })),
    el("div", { class: "prose", html: renderMarkdown(post.content) }),
    isOwner &&
      el(
        "div",
        { class: "post-actions" },
        el("a", { class: "btn ghost", href: href(`/edit/${post.id}`), text: "Edit post" }),
        el("button", { class: "btn ghost", type: "button", text: "Delete post", onclick: () => confirmDelete(post) })
      )
  );
  return { title: post.title, node };
}

/* ---------- create / edit ---------- */

export async function editorView({ id }) {
  const user = getUser();
  let post = null;
  if (id) {
    post = await api.getPost(id);
    if (!user || post.author.id !== user.id) throw new ApiError(403, "forbidden", "You can only edit your own posts.");
  }

  const fields = {
    title: makeField({
      id: "title",
      label: "Title",
      hint: "Up to 100 characters.",
      control: el("input", { type: "text", maxlength: 100, required: true, autocomplete: "off", value: post?.title ?? "" }),
    }),
    category: makeField({
      id: "category",
      label: "Category",
      control: el("select", { required: true }, CATEGORIES.map((c) => el("option", { value: c.slug, selected: c.slug === (post?.category ?? "personal"), text: c.label }))),
    }),
  };
  const textarea = el("textarea", { required: true, maxlength: 20000, text: post?.content ?? "" });
  fields.content = makeField({ id: "content", label: "Post", hint: "Markdown works: **bold**, *italic*, # headings, - lists, [links](https://example.com).", control: textarea });

  const preview = el("div", { class: "preview prose", hidden: true });
  const writeTab = el("button", { type: "button", "aria-pressed": "true", text: "Write" });
  const previewTab = el("button", { type: "button", "aria-pressed": "false", text: "Preview" });
  const showPreview = (on) => {
    writeTab.setAttribute("aria-pressed", String(!on));
    previewTab.setAttribute("aria-pressed", String(on));
    fields.content.wrap.hidden = on;
    preview.hidden = !on;
    if (on) preview.innerHTML = textarea.value.trim() ? renderMarkdown(textarea.value) : "<p>Nothing to preview yet.</p>";
  };
  writeTab.addEventListener("click", () => showPreview(false));
  previewTab.addEventListener("click", () => showPreview(true));

  const alertBox = el("div", { class: "alert", role: "alert", hidden: true });
  const submit = el("button", { class: "btn", type: "submit", text: post ? "Save changes" : "Publish" });
  const form = el(
    "form",
    {
      class: "form",
      novalidate: true,
      onsubmit: (event) => {
        event.preventDefault();
        submitForm({
          button: submit,
          busyLabel: post ? "Saving\u2026" : "Publishing\u2026",
          alertBox,
          fields,
          action: async () => {
            const payload = { title: fields.title.control.value, category: fields.category.control.value, content: textarea.value };
            const saved = post ? await api.updatePost(post.id, payload) : await api.createPost(payload);
            toast(post ? "Changes saved." : "Published.");
            postsChanged();
            go(href(`/post/${saved.id}`));
          },
        });
      },
    },
    alertBox,
    fields.title.wrap,
    fields.category.wrap,
    el("div", { class: "field-row" }, el("span", { class: "label", text: "Post" }), el("div", { class: "tabs" }, writeTab, previewTab)),
    fields.content.wrap,
    preview,
    el("div", { class: "form-actions" }, submit, el("a", { class: "btn ghost", href: post ? href(`/post/${post.id}`) : href("/"), text: "Cancel" }))
  );
  // The "Post" label above is the tab row's label; hide the duplicate label inside the field.
  fields.content.wrap.querySelector("label").classList.add("visually-hidden");

  const node = el("section", {}, el("div", { class: "page-head" }, el("h1", { text: post ? "Edit post" : "Write a post" })), form);
  return { title: post ? "Edit post" : "Write a post", node };
}

/* ---------- auth ---------- */

function authForm({ title, fieldDefs, submitLabel, busyLabel, footer, action }) {
  const fields = Object.fromEntries(fieldDefs.map((def) => [def.id, makeField(def)]));
  const alertBox = el("div", { class: "alert", role: "alert", hidden: true });
  const submit = el("button", { class: "btn", type: "submit", text: submitLabel });
  const form = el(
    "form",
    {
      class: "form narrow",
      novalidate: true,
      onsubmit: (event) => {
        event.preventDefault();
        submitForm({
          button: submit,
          busyLabel,
          alertBox,
          fields,
          action: () => action(Object.fromEntries(Object.entries(fields).map(([k, f]) => [k, f.control.value]))),
        });
      },
    },
    alertBox,
    Object.values(fields).map((f) => f.wrap),
    el("div", { class: "form-actions" }, submit),
    el("p", { class: "form-foot" }, footer)
  );
  return { title, node: el("section", {}, el("div", { class: "page-head" }, el("h1", { text: title })), form) };
}

function finishAuth(result, message, next) {
  setSession(result.token, result.user);
  toast(message);
  go(next && next.startsWith("/") ? `#${next}` : href("/"));
}

export function loginView({ next }) {
  return authForm({
    title: "Sign in",
    submitLabel: "Sign in",
    busyLabel: "Signing in\u2026",
    fieldDefs: [
      { id: "identifier", label: "Username or email", control: el("input", { type: "text", autocomplete: "username", required: true }) },
      { id: "password", label: "Password", control: el("input", { type: "password", autocomplete: "current-password", required: true }) },
    ],
    footer: ["New here? ", el("a", { href: href("/register", { next }), text: "Create an account" }), "."],
    action: async (values) => finishAuth(await api.login(values), "Signed in.", next),
  });
}

export function registerView({ next }) {
  return authForm({
    title: "Create an account",
    submitLabel: "Create account",
    busyLabel: "Creating account\u2026",
    fieldDefs: [
      { id: "username", label: "Username", hint: "3\u201330 letters, numbers or underscores.", control: el("input", { type: "text", autocomplete: "username", required: true, maxlength: 30 }) },
      { id: "email", label: "Email", control: el("input", { type: "email", autocomplete: "email", required: true, maxlength: 120 }) },
      { id: "password", label: "Password", hint: "At least 8 characters.", control: el("input", { type: "password", autocomplete: "new-password", required: true, minlength: 8 }) },
    ],
    footer: ["Already have an account? ", el("a", { href: href("/login", { next }), text: "Sign in" }), "."],
    action: async (values) => finishAuth(await api.register(values), "Account created.", next),
  });
}

/* ---------- fallbacks ---------- */

export function notFoundView(message = "That page doesn't exist.") {
  return {
    title: "Not found",
    node: el("section", { class: "state" }, el("h1", { text: "Not found" }), el("p", { text: message }), el("a", { class: "btn", href: href("/"), text: "Back to all posts" })),
  };
}

export function errorView(err, retry) {
  return {
    title: "Something went wrong",
    node: el(
      "section",
      { class: "state" },
      el("h1", { text: "Couldn't load this page" }),
      el("p", { text: err instanceof ApiError ? err.message : "Something unexpected happened." }),
      el("button", { class: "btn", type: "button", text: "Try again", onclick: retry })
    ),
  };
}
