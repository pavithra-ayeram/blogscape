// Holds the signed-in user's token. localStorage can be unavailable (private mode), so fall back to memory.
const KEY = "blogscape.session";
let memory = null;
const bus = new EventTarget();

function read() {
  try {
    const raw = localStorage.getItem(KEY);
    return raw ? JSON.parse(raw) : null;
  } catch {
    return memory;
  }
}

function write(value) {
  memory = value;
  try {
    if (value) localStorage.setItem(KEY, JSON.stringify(value));
    else localStorage.removeItem(KEY);
  } catch {
    /* ignore: memory copy is enough for this tab */
  }
  bus.dispatchEvent(new Event("change"));
}

export const getToken = () => read()?.token ?? null;
export const getUser = () => read()?.user ?? null;
export const setSession = (token, user) => write({ token, user });
export const clearSession = () => {
  if (read()) write(null);
};
export const onSessionChange = (fn) => bus.addEventListener("change", fn);
