// Where the Django backend lives.
//  - not set      -> the production backend on Railway (historical default)
//  - "" or "/"    -> same origin (Docker: nginx proxies /api and /ws)
//  - any URL      -> that backend, e.g. http://localhost:8000 for local dev
const PRODUCTION_API = "https://web-production-5392.up.railway.app";

const raw = import.meta.env.VITE_API_URL;
const configured = raw === undefined ? PRODUCTION_API : raw.trim();

export const API_URL = configured === "/" ? "" : configured.replace(/\/+$/, "");

export function apiUrl(path) {
    return `${API_URL}${path}`;
}

export function wsUrl(path) {
    if (API_URL) return API_URL.replace(/^http/, "ws") + path;
    const protocol = window.location.protocol === "https:" ? "wss" : "ws";
    return `${protocol}://${window.location.host}${path}`;
}
