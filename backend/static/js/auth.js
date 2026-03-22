// ── JWT helpers ──────────────────────────────────────────────────────────────

const TOKEN_KEY = "dv_token";

export function saveToken(token) {
  localStorage.setItem(TOKEN_KEY, token);
}

export function getToken() {
  return localStorage.getItem(TOKEN_KEY);
}

export function clearToken() {
  localStorage.removeItem(TOKEN_KEY);
}

export function isLoggedIn() {
  return !!getToken();
}

/** Redirect to index if not logged in */
export function requireAuth() {
  if (!isLoggedIn()) {
    window.location.href = "/static/index.html";
  }
}

/** Redirect to dashboard if already logged in */
export function redirectIfAuthed() {
  if (isLoggedIn()) {
    window.location.href = "/static/dashboard.html";
  }
}

export function logout() {
  clearToken();
  window.location.href = "/static/index.html";
}
