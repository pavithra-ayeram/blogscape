import { clearSession, getToken } from "./session.js";

const BASE = (window.BLOGSCAPE_API_URL || "/api").replace(/\/$/, "");
const TIMEOUT_MS = 60000; // free hosting can take ~50s to wake up

export class ApiError extends Error {
  constructor(status, code, message, fields) {
    super(message);
    this.status = status;
    this.code = code;
    this.fields = fields || {};
  }
}

async function request(path, { method = "GET", body, auth = false, params } = {}) {
  const url = new URL(BASE + path, location.href);
  for (const [key, value] of Object.entries(params || {})) {
    if (value !== undefined && value !== null && value !== "") url.searchParams.set(key, value);
  }
  const headers = { Accept: "application/json" };
  if (body !== undefined) headers["Content-Type"] = "application/json";
  const token = getToken();
  if (auth && token) headers.Authorization = `Bearer ${token}`;

  const controller = new AbortController();
  const timer = setTimeout(() => controller.abort(), TIMEOUT_MS);
  let res;
  try {
    res = await fetch(url, { method, headers, body: body === undefined ? undefined : JSON.stringify(body), signal: controller.signal });
  } catch {
    throw new ApiError(0, "network", "Can't reach the server. If it was idle it may need a minute to wake up \u2014 try again shortly.");
  } finally {
    clearTimeout(timer);
  }

  const data = res.status === 204 ? null : await res.json().catch(() => null);
  if (!res.ok) {
    const err = data?.error || {};
    if (res.status === 401 && auth && ["token_expired", "invalid_token"].includes(err.code)) clearSession();
    throw new ApiError(res.status, err.code || "error", err.message || res.statusText || "Something went wrong.", err.fields);
  }
  return data;
}

export const avatarSrc = (user) =>
  user && user.avatar_version ? `${BASE}/users/${encodeURIComponent(user.username)}/avatar?v=${user.avatar_version}` : null;

export const api = {
  listPosts: (params) => request("/posts", { params }),
  getPost: (id) => request(`/posts/${id}`, { auth: true }), // token (if any) lets the API say whether you recommended it
  recommend: (id) => request(`/posts/${id}/recommend`, { method: "POST", auth: true }),
  unrecommend: (id) => request(`/posts/${id}/recommend`, { method: "DELETE", auth: true }),
  createPost: (post) => request("/posts", { method: "POST", body: post, auth: true }),
  updatePost: (id, post) => request(`/posts/${id}`, { method: "PUT", body: post, auth: true }),
  deletePost: (id) => request(`/posts/${id}`, { method: "DELETE", auth: true }),
  categories: () => request("/categories"),
  register: (payload) => request("/auth/register", { method: "POST", body: payload }),
  login: (payload) => request("/auth/login", { method: "POST", body: payload }),
  me: () => request("/auth/me", { auth: true }),
  getProfile: (username) => request(`/users/${encodeURIComponent(username)}`),
  updateProfile: (payload) => request("/users/me", { method: "PUT", body: payload, auth: true }),
};
