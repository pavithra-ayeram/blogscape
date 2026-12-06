// Where the API lives. On Render this file is regenerated at build time from the API_URL env var.
window.BLOGSCAPE_API_URL =
  window.BLOGSCAPE_API_URL ||
  (["localhost", "127.0.0.1"].includes(location.hostname)
    ? "http://localhost:5000/api"
    : "https://blogscape-api.onrender.com/api");
