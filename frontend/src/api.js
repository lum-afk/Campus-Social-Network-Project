// The ONE helper every page uses to call the backend.
// It sends and reads JSON and turns our error format {"detail": "..."} into an Error.
// It also adds the saved login token, so every request carries it.

import { getToken } from "./auth/session.js";

/**
 * Call the Sila API and return the response body.
 * @param {string} path - Path after /api/v1, for example "/health".
 * @param {object} [options] - Optional method and body, for example { method: "POST", body: {...} }.
 * @returns {Promise<any>} The JSON body, or null for an empty response (204).
 * @throws {Error} With the backend's detail message when the request fails.
 */
export async function apiFetch(path, options = {}) {
  const headers = { "Content-Type": "application/json" };
  const token = getToken();
  if (token) {
    headers.Authorization = `Bearer ${token}`;
  }

  const response = await fetch(`/api/v1${path}`, {
    method: options.method ?? "GET",
    headers,
    body: options.body === undefined ? undefined : JSON.stringify(options.body),
  });

  const text = await response.text();
  let data = null;
  try {
    data = text ? JSON.parse(text) : null;
  } catch {
    // Not JSON. On an error, ignore the body: the status number below explains it.
    // On a success, something is set up wrong (for example the /api proxy is missing).
    if (response.ok) {
      throw new Error("The server's reply was not JSON. Is the backend running behind /api?");
    }
  }

  if (!response.ok) {
    throw new Error(data?.detail ?? `Request failed with status ${response.status}`);
  }
  return data;
}
