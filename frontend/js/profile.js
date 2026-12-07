import { api } from "./api.js";
import { avatar, avatarPicker, makeField, pagination, postCard, submitForm } from "./components.js";
import { el, formatDate, href, toast } from "./dom.js";
import { icon } from "./icons.js";
import { getToken, getUser, setSession } from "./session.js";

const PER_PAGE = 6;

export async function profileView({ username, tab, page }) {
  const showRecs = tab === "recommendations";
  const pageNumber = Math.max(1, Number(page) || 1);
  const [profile, posts] = await Promise.all([
    api.getProfile(username),
    api.listPosts(showRecs ? { recommended_by: username, page: pageNumber, per_page: PER_PAGE } : { author: username, page: pageNumber, per_page: PER_PAGE }),
  ]);
  const { user, stats } = profile;
  const me = getUser();
  const isOwn = me && me.username === user.username;
  const base = `/u/${user.username}`;

  const tabLink = (label, count, active, query) =>
    el("a", { class: "profile-tab", href: href(base, query), "aria-current": active ? "page" : null }, label, el("span", { class: "count-pill", text: String(count) }));

  const empty = showRecs
    ? el(
        "div",
        { class: "state" },
        el("h2", { text: isOwn ? "You haven't recommended any posts yet" : "No recommendations yet" }),
        el("p", { text: isOwn ? "Open a post you enjoyed and press Recommend. It will be collected here." : "Posts this person recommends will show up here." }),
        isOwn && el("a", { class: "btn", href: href("/") }, "Browse posts")
      )
    : el(
        "div",
        { class: "state" },
        el("h2", { text: isOwn ? "You haven't written anything yet" : "No posts yet" }),
        el("p", { text: isOwn ? "Your first post is a few minutes away." : "Check back soon." }),
        isOwn && el("a", { class: "btn", href: href("/new") }, icon("pen", 16), "Write your first post")
      );

  const node = el(
    "section",
    { class: "profile" },
    el(
      "header",
      { class: "profile-head" },
      avatar(user, 96),
      el(
        "div",
        { class: "profile-info" },
        el("h1", { text: user.display_name }),
        el("p", { class: "handle", text: `@${user.username}` }),
        user.bio && el("p", { class: "bio", text: user.bio }),
        el("div", { class: "meta" }, user.location && el("span", { class: "with-icon" }, icon("mapPin", 15), user.location), el("span", { class: "with-icon" }, icon("calendar", 15), `Joined ${formatDate(user.created_at)}`))
      ),
      isOwn && el("div", { class: "profile-actions" }, el("a", { class: "btn ghost", href: href("/settings/profile") }, icon("settings", 16), "Edit profile"), el("a", { class: "btn", href: href("/new") }, icon("pen", 16), "Write a post"))
    ),
    el(
      "dl",
      { class: "stats" },
      el("div", {}, el("dd", { text: String(stats.posts) }), el("dt", { text: stats.posts === 1 ? "Post" : "Posts" })),
      el("div", {}, el("dd", { text: String(stats.recommendations) }), el("dt", { text: stats.recommendations === 1 ? "Recommendation" : "Recommendations" }))
    ),
    el("nav", { class: "profile-tabs", "aria-label": "Profile sections" }, tabLink("Posts", stats.posts, !showRecs, {}), tabLink("Recommendations", stats.recommendations, showRecs, { tab: "recommendations" })),
    posts.items.length
      ? el("div", {}, el("div", { class: "grid" }, posts.items.map((post) => postCard(post))), pagination({ base, query: showRecs ? { tab: "recommendations" } : {}, page: posts.page, pages: posts.pages }))
      : empty
  );
  return { title: isOwn ? "Your profile" : user.display_name, node };
}

export async function editProfileView() {
  const { user } = await api.me();
  const nameInput = el("input", { type: "text", required: true, maxlength: 50, autocomplete: "name", value: user.display_name });
  const picker = avatarPicker({ user, getName: () => nameInput.value.trim() });
  nameInput.addEventListener("input", picker.refresh);

  const fields = {
    display_name: makeField({ id: "display_name", label: "Your name", control: nameInput }),
    bio: makeField({ id: "bio", label: "Short bio", hint: `${(user.bio || "").length}/280`, control: el("textarea", { maxlength: 280, rows: 4, class: "short", text: user.bio || "" }) }),
    location: makeField({ id: "location", label: "Location", control: el("input", { type: "text", maxlength: 60, value: user.location || "" }) }),
    avatar: { setError: picker.setError },
  };
  const counter = fields.bio.wrap.querySelector(".hint");
  fields.bio.control.addEventListener("input", () => {
    counter.textContent = `${fields.bio.control.value.length}/280`;
  });

  const alertBox = el("div", { class: "alert", role: "alert", hidden: true });
  const submit = el("button", { class: "btn", type: "submit", text: "Save profile" });
  const form = el(
    "form",
    {
      class: "form",
      novalidate: true,
      onsubmit: (event) => {
        event.preventDefault();
        submitForm({
          button: submit,
          busyLabel: "Saving\u2026",
          alertBox,
          fields,
          action: async () => {
            const payload = { display_name: nameInput.value, bio: fields.bio.control.value, location: fields.location.control.value };
            const picked = picker.value();
            if (picked !== undefined) payload.avatar = picked; // string = replace, null = remove
            const result = await api.updateProfile(payload);
            setSession(getToken(), result.user);
            toast("Profile saved.");
            location.hash = href(`/u/${result.user.username}`);
          },
        });
      },
    },
    alertBox,
    picker.node,
    fields.display_name.wrap,
    el("div", { class: "field" }, el("span", { class: "label", text: "Username" }), el("p", { class: "static-value", text: `@${user.username}` }), el("p", { class: "hint", text: "Your username and email can't be changed here." })),
    fields.bio.wrap,
    fields.location.wrap,
    el("div", { class: "form-actions" }, submit, el("a", { class: "btn ghost", href: href(`/u/${user.username}`), text: "Cancel" }))
  );
  return { title: "Edit profile", node: el("section", {}, el("div", { class: "page-head" }, el("h1", { text: "Edit profile" })), form) };
}

