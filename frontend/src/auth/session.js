// Keeps the login token in the browser, so the user stays logged in after a page reload.

const TOKEN_KEY = "sila_token";

/** Return the saved login token, or null if the user is not logged in. */
export function getToken() {
  return localStorage.getItem(TOKEN_KEY);
}

/** Save the login token after a successful login. */
export function saveToken(token) {
  localStorage.setItem(TOKEN_KEY, token);
}

/** Forget the login token. This is how logout works: the browser stops sending it. */
export function clearToken() {
  localStorage.removeItem(TOKEN_KEY);
}
