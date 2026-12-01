import { request } from "./enigmes";

export function createGame(enigmeId) {
    return request("/api/enigmes/games/create/", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ enigme_id: enigmeId }),
    });
}

export function getGame(code) {
    return request(`/api/enigmes/games/${encodeURIComponent(code.trim().toUpperCase())}/`);
}
