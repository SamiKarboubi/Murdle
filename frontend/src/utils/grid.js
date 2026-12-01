export const EMPTY = 0;

export function makeGrid(rows, cols) {
    return Array.from({ length: rows }, () => Array(cols).fill(EMPTY));
}

// Rows: weapons, locations, motives. Columns: suspects, motives, locations.
export function gridSize({ suspects, weapons, locations, motives }) {
    return {
        rows: weapons.length + locations.length + motives.length,
        cols: suspects.length + motives.length + locations.length,
    };
}
