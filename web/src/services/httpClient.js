import { API_BASE_URL } from "../config/api.js";

function csrfToken() {
    if (typeof document === "undefined") return null;
    const meta = document.querySelector('meta[name="csrf-token"]');
    if (meta?.content) return meta.content;

    const cookie = document.cookie
        .split(";")
        .map(value => value.trim())
        .find(value => value.startsWith("csrftoken="));
    return cookie ? decodeURIComponent(cookie.slice("csrftoken=".length)) : null;
}

export function apiUrl(path) {
    if (/^https?:\/\//i.test(path)) return path;
    return `${API_BASE_URL}/${String(path).replace(/^\/+/, "")}`;
}

export async function apiFetch(path, options = {}) {
    const method = (options.method || "GET").toUpperCase();
    const headers = new Headers(options.headers || {});
    headers.set("Accept", "application/json");

    if (options.body != null && !(options.body instanceof FormData) && !headers.has("Content-Type")) {
        headers.set("Content-Type", "application/json");
    }

    if (!["GET", "HEAD", "OPTIONS"].includes(method)) {
        const token = csrfToken();
        if (token) headers.set("X-CSRFToken", token);
    }

    const response = await fetch(apiUrl(path), {
        ...options,
        method,
        headers,
        credentials: "include"
    });

    if (response.status === 204) return null;

    const contentType = response.headers.get("content-type") || "";
    const body = contentType.includes("application/json")
        ? await response.json()
        : await response.text();

    if (!response.ok) {
        const error = new Error(body?.error?.message || "The server request failed.");
        error.status = response.status;
        error.code = body?.error?.code;
        error.details = body?.error;
        error.request_id = body?.request_id;
        throw error;
    }

    return body;
}

