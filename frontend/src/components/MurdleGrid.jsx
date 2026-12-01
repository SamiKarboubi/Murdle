import resetLogo from "../assets/reset-logo.png";
import saveLogo from "../assets/save-logo.png";
import restoreLogo from "../assets/restore-logo.png";
import { EMPTY, gridSize, makeGrid } from "../utils/grid";

const CROSS = 1;
const CHECK = 2;
const MAYBE = 3;
const CYCLE = ["", "✖", "✔", "?"];

/*
 * The grid is one big matrix shaped like an L:
 *
 *               SUSPECTS | MOTIVES | LOCATIONS
 *   WEAPONS   |    x     |    x    |     x
 *   LOCATIONS |    x     |    x    |
 *   MOTIVES   |    x     |         |
 *
 * Each "x" is an independent section: a ✔ only rules out its own row and
 * column *inside that section*.
 */
function buildLayout({ suspects, weapons, locations, motives }) {
    const rowGroups = [
        { key: "weapons", start: 0, size: weapons.length, maxCol: suspects.length + motives.length + locations.length },
        { key: "locations", start: weapons.length, size: locations.length, maxCol: suspects.length + motives.length },
        { key: "motives", start: weapons.length + locations.length, size: motives.length, maxCol: suspects.length },
    ];
    const colGroups = [
        { start: 0, size: suspects.length },
        { start: suspects.length, size: motives.length },
        { start: suspects.length + motives.length, size: locations.length },
    ];

    const rowGroupOf = r => rowGroups.find(g => r >= g.start && r < g.start + g.size);
    const colGroupOf = c => colGroups.find(g => c >= g.start && c < g.start + g.size);

    function isVisible(r, c) {
        const group = rowGroupOf(r);
        return Boolean(group) && c < group.maxCol;
    }

    function sectionBounds(r, c) {
        if (!isVisible(r, c)) return null;
        const rg = rowGroupOf(r);
        const cg = colGroupOf(c);
        return {
            rowStart: rg.start, rowEnd: rg.start + rg.size,
            colStart: cg.start, colEnd: cg.start + cg.size,
        };
    }

    // Last column of the suspects and motives blocks get a thicker border.
    const sectionEndCols = new Set([suspects.length - 1, suspects.length + motives.length - 1]);

    return { isVisible, sectionBounds, sectionEndCols };
}

function hasCheckInRow(grid, r, bounds, exceptCol) {
    for (let c = bounds.colStart; c < bounds.colEnd; c++) {
        if (c !== exceptCol && grid[r]?.[c] === CHECK) return true;
    }
    return false;
}

function hasCheckInCol(grid, c, bounds, exceptRow) {
    for (let r = bounds.rowStart; r < bounds.rowEnd; r++) {
        if (r !== exceptRow && grid[r]?.[c] === CHECK) return true;
    }
    return false;
}

export default function MurdleGrid({ suspects, weapons, locations, motives, grid, savedGrid, onGridChange, onSaveGrid, onRestoreGrid, open, onClose }) {
    const items = { suspects, weapons, locations, motives };
    const { rows: totalRows, cols: totalCols } = gridSize(items);
    const { isVisible, sectionBounds, sectionEndCols } = buildLayout(items);

    const containerClass = `murdle-grid-container ${open ? "open" : ""}`;

    if (!grid) {
        return <div className={containerClass}><p className="grid-loading">Sharpening pencils...</p></div>;
    }

    const colItems = [...suspects, ...motives, ...locations];
    const rowItems = [...weapons, ...locations, ...motives];

    function isLocked(r, c) {
        if (grid[r]?.[c] !== CROSS) return false;
        const bounds = sectionBounds(r, c);
        return Boolean(bounds) && (hasCheckInRow(grid, r, bounds, c) || hasCheckInCol(grid, c, bounds, r));
    }

    function toggle(r, c) {
        const bounds = sectionBounds(r, c);
        if (!bounds || isLocked(r, c)) return;

        const copy = grid.map(row => [...row]);
        const current = copy[r][c] ?? EMPTY;
        const next = (current + 1) % CYCLE.length;
        copy[r][c] = next;

        if (current === CHECK) {
            // Remove the ✖ this ✔ had placed, but keep those still justified
            // by another ✔ on their own row or column.
            for (let i = bounds.colStart; i < bounds.colEnd; i++) {
                if (i !== c && copy[r][i] === CROSS && !hasCheckInCol(copy, i, bounds, r)) {
                    copy[r][i] = EMPTY;
                }
            }
            for (let i = bounds.rowStart; i < bounds.rowEnd; i++) {
                if (i !== r && copy[i][c] === CROSS && !hasCheckInRow(copy, i, bounds, c)) {
                    copy[i][c] = EMPTY;
                }
            }
        }

        if (next === CHECK) {
            for (let i = bounds.colStart; i < bounds.colEnd; i++) {
                if (i !== c && (copy[r][i] === EMPTY || copy[r][i] === MAYBE)) copy[r][i] = CROSS;
            }
            for (let i = bounds.rowStart; i < bounds.rowEnd; i++) {
                if (i !== r && (copy[i][c] === EMPTY || copy[i][c] === MAYBE)) copy[i][c] = CROSS;
            }
        }

        onGridChange(copy);
    }

    function resetGrid() {
        if (grid.some(row => row.some(v => v !== EMPTY)) && !window.confirm("Erase the whole grid?")) return;
        onGridChange(makeGrid(totalRows, totalCols));
    }

    function saveGrid() {
        onSaveGrid(grid.map(row => [...row]));
    }

    function restoreGrid() {
        if (!savedGrid) return;
        onRestoreGrid(savedGrid.map(row => [...row]));
    }

    function renderSection(label, sectionItems, rowOffset) {
        return (
            <div className="grid-section">
                <div className="row-header-group">
                    <div className="row-label-header">
                        <div className="row-label">{label}</div>
                        <div className="row-icons">
                            {sectionItems.map(item => (
                                <div key={item.slug} className="row-icon-cell" title={item.name}>
                                    <img src={item.icon} alt={item.name} className="row-icon" />
                                </div>
                            ))}
                        </div>
                    </div>
                </div>
                <div className="grid-cells-group">
                    {sectionItems.map((rowItem, i) => {
                        const r = rowOffset + i;
                        return (
                            <div key={rowItem.slug} className="grid-row">
                                {colItems.map((colItem, c) => {
                                    if (!isVisible(r, c)) {
                                        return <div key={c} className="grid-cell-hidden"></div>;
                                    }
                                    const value = grid[r]?.[c] ?? EMPTY;
                                    const classes = [
                                        "grid-cell",
                                        isLocked(r, c) && "locked",
                                        value === CHECK && "checked",
                                        value === MAYBE && "maybe",
                                        sectionEndCols.has(c) && "border",
                                    ].filter(Boolean).join(" ");
                                    return (
                                        <div
                                            key={c}
                                            className={classes}
                                            title={`${rowItems[r].name} × ${colItem.name}`}
                                            onClick={() => toggle(r, c)}
                                        >
                                            {CYCLE[value]}
                                        </div>
                                    );
                                })}
                            </div>
                        );
                    })}
                </div>
            </div>
        );
    }

    function renderHeader(label, headerItems, className, iconClass = "") {
        return (
            <div className={`header-section ${className}`}>
                <div className="header-label">{label}</div>
                <div className="header-icons">
                    {headerItems.map(item => (
                        <div key={item.slug} className="header-icon-cell" title={item.name}>
                            <img src={item.icon} alt={item.name} className={`header-icon ${iconClass}`} />
                        </div>
                    ))}
                </div>
            </div>
        );
    }

    return (
        <div className={containerClass}>
            {onClose && (
                <button className="grid-close" onClick={onClose} aria-label="Close the grid">✕</button>
            )}
            <div className="grid-wrapper">
                <div className="grid-header-row">
                    <div className="grid-corner"></div>
                    {renderHeader("SUSPECTS", suspects, "suspects-header", "suspect-icon")}
                    {renderHeader("MOTIVES", motives, "motives-header")}
                    {renderHeader("LOCATIONS", locations, "locations-header")}
                </div>

                <div className="grid-body">
                    {renderSection("WEAPONS", weapons, 0)}
                    {renderSection("LOCATIONS", locations, weapons.length)}
                    {renderSection("MOTIVES", motives, weapons.length + locations.length)}
                </div>
            </div>
            <div className="grid-buttons">
                <button onClick={resetGrid} title="Reset the grid" aria-label="Reset the grid">
                    <img src={resetLogo} alt="" />
                </button>
                <button onClick={saveGrid} title="Save a snapshot" aria-label="Save a snapshot">
                    <img src={saveLogo} alt="" />
                </button>
                <button onClick={restoreGrid} disabled={!savedGrid} title="Restore the snapshot" aria-label="Restore the snapshot">
                    <img src={restoreLogo} alt="" />
                </button>
            </div>
        </div>
    );
}
