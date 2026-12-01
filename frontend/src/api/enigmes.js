import { apiUrl } from "./config";

async function request(path, options) {
    const res = await fetch(apiUrl(path), options);
    if (!res.ok) {
        const error = new Error(`API error ${res.status}`);
        error.status = res.status;
        throw error;
    }
    return res.json();
}

export function getEnigmes() {
    return request("/api/enigmes/");
}

export function getEnigmeDetails(id) {
    return request(`/api/enigmes/${id}/`);
}

// The solution is never sent with the puzzle: the server checks the
// accusation and only reveals the story when it is right.
export function checkAccusation(id, accusation) {
    return request(`/api/enigmes/${id}/check/`, {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify(accusation),
    });
}

export { request };
