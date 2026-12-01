import { useEffect, useRef, useState } from "react";
import { Link, useNavigate, useParams } from "react-router-dom";
import { checkAccusation, getEnigmeDetails } from "../api/enigmes";
import { createGame } from "../api/games";
import JoinBox from "../components/JoinBox";
import MurdleGrid from "../components/MurdleGrid";
import { gridSize, makeGrid } from "../utils/grid";
import useGameSocket from "../hooks/useGameSocket";
import { loadDetectiveName, saveDetectiveName } from "../utils/detectiveName";
import truthLogo from "../assets/truth-logo.png";
import lieLogo from "../assets/lie-logo.png";

const ACCUSATION_FIELDS = [
    { key: "suspect", label: "WHO?", list: "suspects", placeholder: "Select suspect..." },
    { key: "weapon", label: "HOW?", list: "weapons", placeholder: "Select weapon..." },
    { key: "location", label: "WHERE?", list: "locations", placeholder: "Select location..." },
    { key: "motive", label: "WHY?", list: "motives", placeholder: "Select motive..." },
];

/**
 * /enigme/:id                -> opens a fresh game and redirects to its URL
 * /enigme/:id/game/:code     -> plays (and survives page refreshes)
 */
export default function EnigmePage() {
    const { id, code } = useParams();
    return code ? <GameView key={code} id={id} code={code} /> : <NewGame id={id} />;
}

function NewGame({ id }) {
    const navigate = useNavigate();
    const [error, setError] = useState(null);

    useEffect(() => {
        let cancelled = false;
        createGame(id)
            .then(data => {
                if (!cancelled) navigate(`/enigme/${id}/game/${data.code}`, { replace: true });
            })
            .catch(err => {
                if (!cancelled) setError(err.status === 404 ? "This case does not exist." : "The archives are unreachable right now.");
            });
        return () => {
            cancelled = true;
        };
    }, [id, navigate]);

    if (error) {
        return (
            <div className="notice-page">
                <p className="notice-text">{error}</p>
                <Link to="/" className="join-button">Back to the cases</Link>
            </div>
        );
    }
    return <p className="loading-text">Opening a new case file...</p>;
}

function GameView({ id, code }) {
    const navigate = useNavigate();
    const [enigme, setEnigme] = useState(null);
    const [loadError, setLoadError] = useState(null);
    const [solution, setSolution] = useState(null);
    const [checking, setChecking] = useState(false);
    const [checkError, setCheckError] = useState(null);
    const [gridOpen, setGridOpen] = useState(false);

    const { status, state, chat, players, enigmeId, startTime, updateState, sendChat } = useGameSocket(code);

    useEffect(() => {
        let cancelled = false;
        setEnigme(null);
        setLoadError(null);
        getEnigmeDetails(id)
            .then(data => !cancelled && setEnigme(data))
            .catch(err => !cancelled && setLoadError(err.status === 404 ? "This case does not exist." : "The archives are unreachable right now."));
        return () => {
            cancelled = true;
        };
    }, [id]);

    useEffect(() => {
        if (enigme) document.title = `${enigme.title} · Murdle`;
        return () => {
            document.title = "Murdle";
        };
    }, [enigme]);

    // A code typed by hand may belong to another case: follow it there.
    useEffect(() => {
        if (enigmeId && String(enigmeId) !== String(id)) {
            navigate(`/enigme/${enigmeId}/game/${code}`, { replace: true });
        }
    }, [enigmeId, id, code, navigate]);

    // First detective in the room draws the empty grid.
    useEffect(() => {
        if (!enigme || !state) return;
        const { rows, cols } = gridSize(enigme);
        const grid = state.grid;
        if (!grid || grid.length !== rows || grid[0]?.length !== cols) {
            updateState({ grid: makeGrid(rows, cols) });
        }
    }, [enigme, state, updateState]);

    // Someone else solved it: fetch the story for us too.
    useEffect(() => {
        if (state?.result !== true || solution) return;
        checkAccusation(id, state.accusation)
            .then(res => res.correct && setSolution(res.solution))
            .catch(() => {});
    }, [state?.result, state?.accusation, solution, id]);

    if (loadError) {
        return (
            <div className="notice-page">
                <p className="notice-text">{loadError}</p>
                <Link to="/" className="join-button">Back to the cases</Link>
            </div>
        );
    }

    if (status === "not-found") {
        return (
            <div className="notice-page">
                <p className="notice-text">Game <strong>{code}</strong> has gone cold. It expired or never existed.</p>
                <button className="join-button" onClick={() => navigate(`/enigme/${id}`)}>Open a new game</button>
                <Link to="/" className="homepage-link-text">Back to the cases</Link>
            </div>
        );
    }

    if (!enigme) return <p className="loading-text">Loading...</p>;

    const solved = state?.result === true;
    const accusation = state?.accusation ?? {};
    const accusationComplete = ACCUSATION_FIELDS.every(f => accusation[f.key]);

    function setAccusation(key, value) {
        const patch = { accusation: { ...accusation, [key]: value } };
        // A new guess makes the old "wrong!" stamp irrelevant.
        if (state?.result === false) patch.result = null;
        updateState(patch);
    }

    function toggleCrossed(i) {
        if (!state) return;
        updateState({ crossed: { ...state.crossed, [i]: !state.crossed?.[i] } });
    }

    function cycleTruth(i) {
        if (!state) return;
        updateState({
            checkedTruth: { ...state.checkedTruth, [i]: ((state.checkedTruth?.[i] ?? 0) + 1) % 3 },
        });
    }

    async function handleSubmit() {
        if (!state || !accusationComplete || solved || checking) return;
        setChecking(true);
        setCheckError(null);
        try {
            const res = await checkAccusation(id, accusation);
            const attempts = (state.attempts ?? 0) + 1;
            if (res.correct) {
                const elapsed = Math.max(0, Math.floor((Date.now() - (startTime ?? Date.now())) / 1000));
                setSolution(res.solution);
                updateState({
                    result: true,
                    attempts,
                    solutionTime: { minutes: Math.floor(elapsed / 60), seconds: elapsed % 60 },
                });
            } else {
                updateState({ result: false, attempts });
            }
        } catch {
            setCheckError("The forensics lab did not answer. Try again in a moment.");
        } finally {
            setChecking(false);
        }
    }

    return (
        <div className="enigme-page">
            <div className="enigme-page-content">
                <span className="homepage-link">
                    <span className="dot">•</span>
                    <Link to="/" className="homepage-link-text">Return to homepage</Link>
                </span>

                <GameBanner
                    code={code}
                    status={status}
                    players={players}
                    startTime={startTime}
                    solvedTime={solved ? state?.solutionTime : null}
                    onNewGame={() => navigate(`/enigme/${id}`)}
                />

                <JoinBox currentCode={code} />

                <div className="title-box"><h1 className="enigme-title">{enigme.title}</h1></div>
                <div className="story-box">
                    <p className="intro">{enigme.story}</p>
                </div>

                <Section title="SUSPECTS">
                    <div className="grid-4">
                        {enigme.suspects.map(s => (
                            <Card key={s.slug} icon={s.icon} name={s.name} description={s.description}
                                details={[s.height, s.handedness, s.eye_color, s.hair_color, s.sign]} />
                        ))}
                    </div>
                </Section>

                <Section title="LOCATIONS">
                    <div className="grid-4">
                        {enigme.locations.map(l => (
                            <Card key={l.slug} icon={l.icon} name={l.name} description={l.description} details={[l.indoor]} />
                        ))}
                    </div>
                </Section>

                <Section title="WEAPONS">
                    <div className="grid-4">
                        {enigme.weapons.map(w => (
                            <Card key={w.slug} icon={w.icon} name={w.name} description={w.description} details={[w.weight, w.material]} />
                        ))}
                    </div>
                </Section>

                <Section title="MOTIVES">
                    <div className="grid-2">
                        {enigme.motives.map(m => (
                            <Card key={m.slug} icon={m.icon} name={m.name} description={m.description} />
                        ))}
                    </div>
                </Section>

                <Section title="CLUES & EVIDENCE">
                    <p className="hint-text">Click a clue once you have used it to cross it out.</p>
                    <div className="clues-box">
                        <ul className="clue-list">
                            {enigme.clues_and_evidence.map((c, i) => (
                                <li key={i}>
                                    <span className="bullet">•</span>
                                    <Clickable onActivate={() => toggleCrossed(i)} className={state?.crossed?.[i] ? "crossed" : ""}>
                                        {c}
                                    </Clickable>
                                </li>
                            ))}
                        </ul>
                    </div>
                </Section>

                <Section title="STATEMENTS">
                    <span className="clues-story">(Remember: the murderer is lying. The others are telling the truth.)</span>
                    <p className="hint-text">Click a statement to mark it as true, then as a lie.</p>
                    <div className="statements-box">
                        <ul className="statement-list">
                            {enigme.statements.map((s, i) => (
                                <li key={i}>
                                    <span className="speaker">{s.speaker}:</span>
                                    <Clickable className="statement-text" onActivate={() => cycleTruth(i)}>{s.text}</Clickable>
                                    {state?.checkedTruth?.[i] === 1 && (
                                        <span className="checked"><img src={truthLogo} alt="true" /></span>
                                    )}
                                    {state?.checkedTruth?.[i] === 2 && (
                                        <span className="checked"><img src={lieLogo} alt="lie" /></span>
                                    )}
                                </li>
                            ))}
                        </ul>
                    </div>
                </Section>

                <div className="accusation-section">
                    <h2 className="accusation-title">Make Your Accusation</h2>
                    <div className="accusation-box">
                        {ACCUSATION_FIELDS.map(field => (
                            <div className="select-group" key={field.key}>
                                <label className="select-label" htmlFor={`accuse-${field.key}`}>{field.label}</label>
                                <select
                                    id={`accuse-${field.key}`}
                                    className="accusation-select"
                                    value={accusation[field.key] ?? ""}
                                    disabled={solved || !state}
                                    onChange={e => setAccusation(field.key, e.target.value)}
                                >
                                    <option value="">{field.placeholder}</option>
                                    {enigme[field.list].map(item => (
                                        <option key={item.slug} value={item.slug}>{item.name}</option>
                                    ))}
                                </select>
                            </div>
                        ))}

                        <button
                            disabled={solved || !accusationComplete || checking || !state}
                            className="accuse-button"
                            onClick={handleSubmit}
                        >
                            {checking ? "CHECKING THE EVIDENCE..." : "MAKE YOUR ACCUSATION"}
                        </button>
                        {!accusationComplete && !solved && (
                            <p className="hint-text centered">Pick a suspect, a weapon, a location and a motive.</p>
                        )}

                        {checkError && <div className="error-message result-message"><p>{checkError}</p></div>}

                        {state?.result === false && (
                            <div className="error-message result-message">
                                <span className="result-icon">✖</span>
                                <p>Wrong accusation. Try again.</p>
                                {state.attempts > 1 && <p className="attempts">{state.attempts} accusations so far.</p>}
                            </div>
                        )}

                        {solved && (
                            <>
                                <div className="success-message result-message">
                                    <span className="result-icon">✔</span>
                                    <h3>You found the real solution!</h3>
                                </div>
                                <SolutionBox enigme={enigme} solution={solution} state={state} />
                            </>
                        )}
                    </div>
                </div>

                <ChatBox chat={chat} onSend={sendChat} disabled={status !== "open"} />
            </div>

            <MurdleGrid
                suspects={enigme.suspects}
                weapons={enigme.weapons}
                locations={enigme.locations}
                motives={enigme.motives}
                grid={state?.grid}
                savedGrid={state?.savedGrid}
                onGridChange={grid => updateState({ grid })}
                onSaveGrid={savedGrid => updateState({ savedGrid })}
                onRestoreGrid={grid => updateState({ grid })}
                open={gridOpen}
                onClose={() => setGridOpen(false)}
            />
            <button className="grid-toggle" onClick={() => setGridOpen(o => !o)} aria-label="Toggle the deduction grid">
                {gridOpen ? "✕ CLOSE GRID" : "✎ GRID"}
            </button>
        </div>
    );
}

function GameBanner({ code, status, players, startTime, solvedTime, onNewGame }) {
    const [copied, setCopied] = useState(false);

    async function copyLink() {
        try {
            await navigator.clipboard.writeText(window.location.href);
            setCopied(true);
            setTimeout(() => setCopied(false), 2000);
        } catch {
            window.prompt("Copy this link:", window.location.href);
        }
    }

    const statusLabel = {
        connecting: "Connecting...",
        open: `${players} detective${players > 1 ? "s" : ""} on the case`,
        reconnecting: "Connection lost, reconnecting...",
    }[status];

    return (
        <div className="game-code-container">
            <p className="game-code-label">Share this code to play with your friends:</p>
            <p className="game-code-value">{code}</p>
            <div className="game-code-actions">
                <button className="small-button" onClick={copyLink}>{copied ? "LINK COPIED ✔" : "COPY INVITE LINK"}</button>
                <button className="small-button ghost" onClick={onNewGame}>NEW GAME</button>
            </div>
            <div className="game-meta">
                <span className={`status-dot status-${status}`} />
                <span>{statusLabel}</span>
                <span className="game-meta-sep">|</span>
                <span>⏱ {solvedTime ? formatDuration(solvedTime.minutes * 60 + solvedTime.seconds) : <Timer startTime={startTime} />}</span>
            </div>
        </div>
    );
}

function Timer({ startTime }) {
    const [now, setNow] = useState(() => Date.now());
    useEffect(() => {
        const t = setInterval(() => setNow(Date.now()), 1000);
        return () => clearInterval(t);
    }, []);
    if (!startTime) return "--:--";
    return formatDuration(Math.max(0, Math.floor((now - startTime) / 1000)));
}

function formatDuration(totalSeconds) {
    const h = Math.floor(totalSeconds / 3600);
    const m = Math.floor((totalSeconds % 3600) / 60);
    const s = totalSeconds % 60;
    const pad = n => String(n).padStart(2, "0");
    return h ? `${h}:${pad(m)}:${pad(s)}` : `${pad(m)}:${pad(s)}`;
}

function SolutionBox({ enigme, solution, state }) {
    if (!solution) return <p className="loading-text">Opening the sealed envelope...</p>;

    const find = (list, slug) => enigme[list].find(x => x.slug === slug);
    const time = state?.solutionTime;
    const attempts = state?.attempts ?? 1;

    return (
        <div className="solution-box">
            <h3 className="solution-title">SOLUTION</h3>
            {time && (
                <p className="solution-time">
                    Solved in {time.minutes} minute{time.minutes !== 1 ? "s" : ""} and {time.seconds} second{time.seconds !== 1 ? "s" : ""}
                    {attempts > 1 ? `, after ${attempts} accusations.` : ", on the first accusation. Impressive."}
                </p>
            )}
            <p className="solution-story">{solution.story}</p>
            <p className="solution-description">{solution.description}</p>
            <div className="solution-grid" style={{ gridTemplateColumns: `repeat(${solution.cases.length}, 1fr)` }}>
                {solution.cases.map(c => {
                    const isMurder = c.id === solution.murder_id;
                    const parts = [
                        find("suspects", c.suspect),
                        find("weapons", c.weapon),
                        find("locations", c.location),
                        find("motives", c.motive),
                    ].filter(Boolean);
                    return (
                        <div key={c.id} className={`solution-case ${isMurder ? "murder" : ""}`}>
                            {isMurder && <span className="murder-tag">MURDER</span>}
                            {parts.map(p => (
                                <img key={p.slug} src={p.icon} alt={p.name} title={p.name} className="solution-icon" />
                            ))}
                        </div>
                    );
                })}
            </div>
        </div>
    );
}

function ChatBox({ chat, onSend, disabled }) {
    const [message, setMessage] = useState("");
    const [name, setName] = useState(loadDetectiveName);
    const [editingName, setEditingName] = useState(false);
    const historyRef = useRef(null);

    useEffect(() => {
        const el = historyRef.current;
        if (el) el.scrollTop = el.scrollHeight;
    }, [chat.length]);

    function send(e) {
        e.preventDefault();
        if (!message.trim()) return;
        if (onSend(message.trim(), name)) setMessage("");
    }

    function commitName(value) {
        const clean = value.trim().slice(0, 30);
        if (clean) {
            setName(clean);
            saveDetectiveName(clean);
        }
        setEditingName(false);
    }

    return (
        <div className="chat-section">
            <h2 className="chat-title">Chat</h2>
            <div className="chat-box">
                <p className="chat-identity">
                    You are{" "}
                    {editingName ? (
                        <input
                            className="chat-name-input"
                            defaultValue={name}
                            autoFocus
                            maxLength={30}
                            onBlur={e => commitName(e.target.value)}
                            onKeyDown={e => {
                                if (e.key === "Enter") commitName(e.target.value);
                                if (e.key === "Escape") setEditingName(false);
                            }}
                        />
                    ) : (
                        <button className="chat-name" onClick={() => setEditingName(true)} title="Change your name">
                            {name} ✎
                        </button>
                    )}
                </p>
                <ul className="chat-history" ref={historyRef}>
                    {chat.length === 0 && <li className="chat-empty">No messages yet. Share a theory!</li>}
                    {chat.map((c, i) => (
                        <li key={i} className={c.author === name ? "mine" : ""}>
                            <span className="bullet">•</span>
                            <span className="chat-message">
                                {c.author && <strong className="chat-author">{c.author}</strong>}
                                {c.ts && <span className="chat-time">{formatClock(c.ts)}</span>}
                                <span>{c.text}</span>
                            </span>
                        </li>
                    ))}
                </ul>
                <form className="chat-send" onSubmit={send}>
                    <input
                        className="chat-input"
                        placeholder={disabled ? "Reconnecting..." : "Send a message"}
                        value={message}
                        maxLength={200}
                        onChange={e => setMessage(e.target.value)}
                    />
                    <button className="chat-button" type="submit" disabled={disabled}>Send</button>
                </form>
            </div>
        </div>
    );
}

function formatClock(ts) {
    return new Date(ts * 1000).toLocaleTimeString([], { hour: "2-digit", minute: "2-digit" });
}

function Clickable({ onActivate, className = "", children }) {
    return (
        <span
            role="button"
            tabIndex={0}
            className={`clickable ${className}`}
            onClick={onActivate}
            onKeyDown={e => {
                if (e.key === "Enter" || e.key === " ") {
                    e.preventDefault();
                    onActivate();
                }
            }}
        >
            {children}
        </span>
    );
}

function Section({ title, children }) {
    return (
        <div className="section">
            <h2 className="section-title">{title}</h2>
            <div className="section-content">{children}</div>
        </div>
    );
}

function Card({ icon, name, description, details }) {
    const shownDetails = (details ?? []).filter(Boolean);
    return (
        <div className="murdle-card">
            <img src={icon} alt={name} className="card-icon" />
            <h4 className="card-title">{name}</h4>
            {description && <p className="card-description">{description}</p>}
            {shownDetails.length > 0 && <div className="card-details">{shownDetails.join(" - ")}</div>}
        </div>
    );
}
