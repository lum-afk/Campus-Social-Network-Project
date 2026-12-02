// The ONE helper every page uses to call the backend.
// It sends and reads JSON and turns our error format {"detail": "..."} into an Error.
// The auth feature will add the login token here, so every request carries it.

/**
 * Call the Sila API and return the response body.
 * @param {string} path - Path after /api/v1, for example "/health".
 * @param {object} [options] - Optional method and body, for example { method: "POST", body: {...} }.
 * @returns {Promise<any>} The JSON body, or null for an empty response (204).
 * @throws {Error} With the backend's detail message when the request fails.
 */
export async function apiFetch(path, options = {}) {
  const response = await fetch(`/api/v1${path}`, {
    method: options.method ?? "GET",
    headers: { "Content-Type": "application/json" },
    body: options.body === undefined ? undefined : JSON.stringify(options.body),
  });

  const text = await response.text();
  let data = null;
  try {
    data = text ? JSON.parse(text) : null;
  } catch {
    // Not JSON (for example the dev server's own error page): ignore the body,
    // and the status number below still explains what went wrong.
  }

  if (!response.ok) {
    throw new Error(data?.detail ?? `Request failed with status ${response.status}`);
  }
  return data;
}
