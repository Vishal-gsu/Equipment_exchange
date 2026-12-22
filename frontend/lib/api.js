const API = process.env.NEXT_PUBLIC_API_URL || "";

export function appBase() {
  const raw = (process.env.NEXT_PUBLIC_BASE_PATH || "").trim();
  if (!raw || raw === "/") return "";
  const withSlash = raw.startsWith("/") ? raw : `/${raw}`;
  return withSlash.replace(/\/+$/, "");
}

function requestUrl(path) {
  if (API) return `${API}${path}`;
  return `${appBase()}${path}`;
}

export function asset(path) {
  return `${appBase()}${path}`;
}

export function actorId() {
  if (typeof window === "undefined") return "";
  return window.localStorage.getItem("equip_actor") || "";
}

export function setActorId(id) {
  if (!id) window.localStorage.removeItem("equip_actor");
  else window.localStorage.setItem("equip_actor", String(id));
  window.dispatchEvent(new Event("equip-actor"));
}

export function clearDevActor() {
  if (typeof window === "undefined") return;
  window.localStorage.removeItem("equip_actor");
}

export function notifyActor() {
  window.dispatchEvent(new Event("equip-actor"));
}

export function fileUrl(id) {
  if (!id) return "";
  const actor = actorId();
  const query = actor ? `?actor=${encodeURIComponent(actor)}` : "";
  return requestUrl(`/api/files/${id}${query}`);
}

export async function api(path, options = {}) {
  const headers = new Headers(options.headers || {});
  headers.set("X-Requested-With", "equip");
  const id = actorId();
  if (id) headers.set("X-Actor-Id", id);
  let body = options.body;
  if (options.json !== undefined) {
    headers.set("Content-Type", "application/json");
    body = JSON.stringify(options.json);
  }
  const response = await fetch(requestUrl(path), {
    ...options,
    headers,
    body,
    credentials: "include",
    cache: "no-store",
  });
  const text = await response.text();
  let data = null;
  if (text) {
    try {
      data = JSON.parse(text);
    } catch {
      data = { detail: text };
    }
  }
  if (!response.ok) {
    const detail = data && data.detail;
    throw new Error(typeof detail === "string" ? detail : "That did not save.");
  }
  return data;
}
