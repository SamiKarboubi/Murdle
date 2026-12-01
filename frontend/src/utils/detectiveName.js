const TITLES = ["Inspector", "Detective", "Sergeant", "Agent", "Doctor", "Captain", "Constable", "Professor"];
const NAMES = ["Marbleheart", "Quill", "Fogwell", "Vantablack", "Larkspur", "Ashcombe", "Pennywhistle",
    "Grimsby", "Corvid", "Moonhollow", "Saffron", "Blackwood", "Hargreave", "Tinsel", "Wexley", "Nightjar"];

const STORAGE_KEY = "murdle:detective-name";

function pick(list) {
    return list[Math.floor(Math.random() * list.length)];
}

export function randomDetectiveName() {
    return `${pick(TITLES)} ${pick(NAMES)}`;
}

export function loadDetectiveName() {
    try {
        const saved = localStorage.getItem(STORAGE_KEY);
        if (saved) return saved;
        const name = randomDetectiveName();
        localStorage.setItem(STORAGE_KEY, name);
        return name;
    } catch {
        return randomDetectiveName();
    }
}

export function saveDetectiveName(name) {
    try {
        localStorage.setItem(STORAGE_KEY, name);
    } catch {
        // Private mode: the name just won't survive a reload.
    }
}
