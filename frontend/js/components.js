import { ApiError, avatarSrc } from "./api.js";
import { el, formatDate, href } from "./dom.js";
import { icon } from "./icons.js";
import { fileToAvatarDataUrl } from "./image.js";

/* ---------- avatars ---------- */

const tone = (name) => [...name].reduce((sum, ch) => sum + ch.charCodeAt(0), 0) % 6;

/** src: undefined = use the user's saved picture, null = none (initial only), string = explicit image. */
export function avatar(user, size = 36, src = undefined) {
  const name = user.display_name || user.username || "?";
  const url = src === undefined ? avatarSrc(user) : src;
  const node = el("span", { class: "avatar", style: `--size:${size}px`, "data-tone": tone(user.username || name) }, name.trim().charAt(0).toUpperCase());
  if (url) {
    const img = el("img", { src: url, alt: "", width: size, height: size, loading: "lazy", decoding: "async" });
    img.addEventListener("error", () => img.remove());
    node.append(img);
  }
  return node;
}

/** value(): undefined = unchanged, null = remove, string = new picture (data URL). */
export function avatarPicker({ user, getName }) {
  let value;
  const preview = el("div", { class: "avatar-preview" });
  const message = el("p", { class: "error", role: "alert", hidden: true });
  const input = el("input", { type: "file", accept: "image/png,image/jpeg,image/webp,image/gif", class: "visually-hidden", tabindex: "-1", "aria-hidden": "true" });
  const remove = el("button", { class: "btn ghost small", type: "button", text: "Remove" });

  const refresh = () => {
    const name = getName() || user?.display_name || user?.username || "?";
    const src = typeof value === "string" ? value : value === null ? null : undefined;
    preview.replaceChildren(avatar({ ...(user || {}), display_name: name, username: user?.username || name }, 80, src));
    const hasPicture = typeof value === "string" || (value === undefined && user?.avatar_version);
    remove.hidden = !hasPicture;
  };
  input.addEventListener("change", async () => {
    const file = input.files[0];
    if (!file) return;
    message.hidden = true;
    try {
      value = await fileToAvatarDataUrl(file);
      refresh();
    } catch (err) {
      message.textContent = err.message;
      message.hidden = false;
    }
    input.value = "";
  });
  remove.addEventListener("click", () => {
    value = user?.avatar_version ? null : undefined;
    refresh();
  });
  const choose = el("button", { class: "btn ghost small", type: "button", onclick: () => input.click() }, icon("camera", 16), "Upload photo");
  refresh();
  return {
    node: el("div", { class: "field avatar-field" }, el("span", { class: "label", text: "Profile picture" }), el("div", { class: "avatar-row" }, preview, el("div", {}, el("div", { class: "avatar-actions" }, choose, remove), el("p", { class: "hint", text: "Optional. Square photos work best." }), message)), input),
    value: () => value,
    refresh,
    setError(text) {
      message.textContent = text || "";
      message.hidden = !text;
    },
  };
}

/* ---------- forms ---------- */

export function makeField({ id, label, control, hint }) {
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

export async function submitForm({ button, busyLabel, alertBox, fields, action }) {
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
      fields[invalid[0][0]].control?.focus?.();
    } else {
      alertBox.textContent = err.message;
      alertBox.hidden = false;
    }
  } finally {
    button.disabled = false;
    button.textContent = idleLabel;
  }
}

/* ---------- posts ---------- */

export function categoryTag(post) {
  return el("a", { class: "tag", "data-cat": post.category, href: href(`/category/${post.category}`), text: post.category_label });
}

export function authorLink(author, size = 24) {
  return el("a", { class: "author-link", href: href(`/u/${author.username}`) }, avatar(author, size), el("span", { text: author.display_name }));
}

/** Every post is the same card; the whole card is clickable through the title link. */
export function postCard(post) {
  return el(
    "article",
    { class: "entry" },
    categoryTag(post),
    el("h2", {}, el("a", { href: href(`/post/${post.id}`), text: post.title })),
    el("p", { class: "excerpt", text: post.excerpt }),
    el(
      "div",
      { class: "meta" },
      authorLink(post.author, 22),
      el("time", { datetime: post.created_at, text: formatDate(post.created_at) }),
      el("span", { text: `${post.reading_time} min read` }),
      post.recommend_count > 0 && el("span", { class: "with-icon", title: `${post.recommend_count} recommended` }, icon("star", 14), String(post.recommend_count))
    )
  );
}

export const loading = () => el("p", { class: "loading", text: "Loading\u2026" });

export function pagination({ base, query, page, pages }) {
  if (pages <= 1) return null;
  return el(
    "nav",
    { class: "pagination", "aria-label": "Pages" },
    el("a", { class: "btn ghost", href: href(base, { ...query, page: page - 1 }), "aria-disabled": page <= 1 ? "true" : null, text: "Newer posts" }),
    el("span", { text: `Page ${page} of ${pages}` }),
    el("a", { class: "btn ghost", href: href(base, { ...query, page: page + 1 }), "aria-disabled": page >= pages ? "true" : null, text: "Older posts" })
  );
}
