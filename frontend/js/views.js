import { api, ApiError } from "./api.js";
import { CATEGORIES, categoryLabel } from "./categories.js";
import { authorLink, avatarPicker, categoryTag, makeField, pagination, postCard, submitForm } from "./components.js";
import { el, formatDate, href, toast } from "./dom.js";
import { icon } from "./icons.js";
import { renderMarkdown } from "./markdown.js";
import { getUser, setSession } from "./session.js";

const PER_PAGE = 10;
const postsChanged = () => window.dispatchEvent(new Event("posts-changed"));
const go = (hash) => {
  location.hash = hash;
};

/* ---------- post list ---------- */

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
  const writeButton = getUser() && el("a", { class: "btn", id: "write-btn", href: href("/new", { category }) }, icon("pen", 18), "Write a post");

  const summary = `${data.total} ${data.total === 1 ? "post" : "posts"}${q ? ` matching \u201c${q}\u201d` : ""}`;
  const node = el(
    "section",
    {},
    el("div", { class: "page-head" }, el("div", {}, el("h1", { text: heading }), el("p", { text: summary })), el("div", { class: "page-actions" }, search, writeButton)),
    data.items.length ? el("div", { class: "grid" }, data.items.map((post) => postCard(post))) : emptyState({ category, q, base }),
    pagination({ base, query: { q }, page: data.page, pages: data.pages })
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
    el("a", { class: "btn", href: href("/new", { category }), text: "Write a post" })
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

function recommendControl(post) {
  const user = getUser();
  const count = el("span", { class: "count" });
  const describe = (n) => (n === 0 ? "Be the first to recommend this" : n === 1 ? "1 person recommends this" : `${n} people recommend this`);
  let total = post.recommend_count;
  count.textContent = describe(total);

  if (user && user.id === post.author.id) return el("div", { class: "recommend-row" }, el("span", { class: "with-icon count" }, icon("star", 16), total ? describe(total) : "No recommendations yet"));
  if (!user) {
    return el("div", { class: "recommend-row" }, el("a", { class: "btn ghost", href: href("/login", { next: `/post/${post.id}` }) }, icon("star", 18), "Recommend"), count);
  }

  let on = post.recommended_by_me;
  const button = el("button", { class: "btn ghost", type: "button" });
  const paint = () => {
    button.setAttribute("aria-pressed", String(on));
    button.replaceChildren(icon("star", 18), on ? "Recommended" : "Recommend");
    count.textContent = describe(total);
  };
  button.addEventListener("click", async () => {
    const wasOn = on;
    on = !on;
    total += on ? 1 : -1;
    paint();
    button.disabled = true;
    try {
      const result = await (on ? api.recommend(post.id) : api.unrecommend(post.id));
      total = result.recommend_count;
      toast(on ? "Added to your recommendations." : "Removed from your recommendations.");
    } catch (err) {
      on = wasOn;
      total += on ? 1 : -1;
      toast(err.message, "error");
    } finally {
      button.disabled = false;
      paint();
    }
  });
  paint();
  return el("div", { class: "recommend-row" }, button, count);
}

export async function postView({ id }) {
  const post = await api.getPost(id);
  const user = getUser();
  const isOwner = user && user.id === post.author.id;
  const edited = new Date(post.updated_at) - new Date(post.created_at) > 60000;
  const node = el(
    "article",
    { class: "post-view" },
    el("a", { class: "back", href: href("/"), text: "\u2190 All posts" }),
    el(
      "header",
      {},
      categoryTag(post),
      el("h1", { text: post.title }),
      el("div", { class: "byline" }, authorLink(post.author, 28), el("div", { class: "meta" }, el("time", { datetime: post.created_at, text: formatDate(post.created_at) }), el("span", { text: `${post.reading_time} min read` }), edited && el("span", { text: `Updated ${formatDate(post.updated_at)}` })))
    ),
    el("div", { class: "prose", html: renderMarkdown(post.content) }),
    recommendControl(post),
    isOwner &&
      el(
        "div",
        { class: "post-actions" },
        el("a", { class: "btn ghost", href: href(`/edit/${post.id}`) }, icon("pen", 16), "Edit post"),
        el("button", { class: "btn ghost", type: "button", onclick: () => confirmDelete(post) }, icon("trash", 16), "Delete post")
      )
  );
  return { title: post.title, node };
}

/* ---------- create / edit ---------- */

export async function editorView({ id, category }) {
  const user = getUser();
  let post = null;
  if (id) {
    post = await api.getPost(id);
    if (!user || post.author.id !== user.id) throw new ApiError(403, "forbidden", "You can only edit your own posts.");
  }
  const initialCategory = post?.category ?? (CATEGORIES.some((c) => c.slug === category) ? category : "personal");

  const fields = {
    title: makeField({ id: "title", label: "Title", hint: "Up to 100 characters.", control: el("input", { type: "text", maxlength: 100, required: true, autocomplete: "off", value: post?.title ?? "" }) }),
    category: makeField({ id: "category", label: "Category", control: el("select", { required: true }, CATEGORIES.map((c) => el("option", { value: c.slug, selected: c.slug === initialCategory, text: c.label }))) }),
  };
  const textarea = el("textarea", { required: true, maxlength: 20000, text: post?.content ?? "" });
  fields.content = makeField({ id: "content", label: "Post", hint: "Markdown works: **bold**, *italic*, # headings, - lists, [links](https://example.com).", control: textarea });
  fields.content.wrap.querySelector("label").classList.add("visually-hidden");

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
  const node = el("section", {}, el("div", { class: "page-head" }, el("h1", { text: post ? "Edit post" : "Write a post" })), form);
  return { title: post ? "Edit post" : "Write a post", node };
}

/* ---------- auth ---------- */

function authForm({ title, intro, fieldDefs, optional, submitLabel, busyLabel, footer, action }) {
  const fields = Object.fromEntries(fieldDefs.map((def) => [def.id, makeField(def)]));
  const optionalFields = Object.fromEntries((optional?.fieldDefs ?? []).map((def) => [def.id, makeField(def)]));
  Object.assign(fields, optionalFields);
  if (optional?.picker) fields.avatar = { setError: optional.picker.setError };

  const alertBox = el("div", { class: "alert", role: "alert", hidden: true });
  const submit = el("button", { class: "btn", type: "submit", text: submitLabel });
  const valuesOf = () => Object.fromEntries(Object.entries(fields).filter(([, f]) => f.control).map(([k, f]) => [k, f.control.value]));
  const form = el(
    "form",
    {
      class: `form ${optional ? "" : "narrow"}`,
      novalidate: true,
      onsubmit: (event) => {
        event.preventDefault();
        submitForm({ button: submit, busyLabel, alertBox, fields, action: () => action({ ...valuesOf(), avatar: optional?.picker?.value() }) });
      },
    },
    alertBox,
    fieldDefs.map((def) => fields[def.id].wrap),
    optional && el("fieldset", { class: "optional" }, el("legend", { text: "About you (optional)" }), optional.picker.node, (optional.fieldDefs ?? []).map((def) => fields[def.id].wrap)),
    el("div", { class: "form-actions" }, submit),
    el("p", { class: "form-foot" }, footer)
  );
  return { title, node: el("section", {}, el("div", { class: "page-head" }, el("div", {}, el("h1", { text: title }), intro && el("p", { text: intro }))), form), fields };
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
    action: async (values) => finishAuth(await api.login({ identifier: values.identifier, password: values.password }), "Signed in.", next),
  });
}

export function registerView({ next }) {
  const nameInput = el("input", { type: "text", autocomplete: "name", required: true, maxlength: 50 });
  const picker = avatarPicker({ user: null, getName: () => nameInput.value.trim() });
  nameInput.addEventListener("input", picker.refresh);
  return authForm({
    title: "Create your account",
    intro: "It takes a minute, and gives you a profile page you can make your own.",
    submitLabel: "Create account",
    busyLabel: "Creating account\u2026",
    fieldDefs: [
      { id: "display_name", label: "Your name", hint: "Shown on your posts and profile.", control: nameInput },
      { id: "username", label: "Username", hint: "3\u201330 letters, numbers or underscores. This is your profile address.", control: el("input", { type: "text", autocomplete: "username", required: true, maxlength: 30 }) },
      { id: "email", label: "Email", hint: "Private. Used only for signing in.", control: el("input", { type: "email", autocomplete: "email", required: true, maxlength: 120 }) },
      { id: "password", label: "Password", hint: "At least 8 characters.", control: el("input", { type: "password", autocomplete: "new-password", required: true, minlength: 8 }) },
    ],
    optional: {
      picker,
      fieldDefs: [
        { id: "bio", label: "Short bio", hint: "Up to 280 characters.", control: el("textarea", { maxlength: 280, rows: 3, class: "short" }) },
        { id: "location", label: "Location", control: el("input", { type: "text", maxlength: 60, autocomplete: "address-level2" }) },
      ],
    },
    footer: ["Already have an account? ", el("a", { href: href("/login", { next }), text: "Sign in" }), "."],
    action: async (values) => {
      const payload = { display_name: values.display_name, username: values.username, email: values.email, password: values.password, bio: values.bio, location: values.location };
      if (typeof values.avatar === "string") payload.avatar = values.avatar;
      finishAuth(await api.register(payload), "Welcome to BlogScape.", next);
    },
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
    node: el("section", { class: "state" }, el("h1", { text: "Couldn't load this page" }), el("p", { text: err instanceof ApiError ? err.message : "Something unexpected happened." }), el("button", { class: "btn", type: "button", text: "Try again", onclick: retry })),
  };
}
