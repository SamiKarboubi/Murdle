import { useState } from "react";
import { useNavigate } from "react-router-dom";
import { getGame } from "../api/games";

export default function JoinBox({ currentCode }) {
    const navigate = useNavigate();
    const [joinCode, setJoinCode] = useState("");
    const [error, setError] = useState(null);
    const [busy, setBusy] = useState(false);

    async function join(e) {
        e.preventDefault();
        const target = joinCode.trim().toUpperCase();
        if (target.length !== 5 || target === currentCode) return;
        setBusy(true);
        setError(null);
        try {
            const game = await getGame(target);
            setJoinCode("");
            navigate(`/enigme/${game.enigme_id}/game/${game.code}`);
        } catch (err) {
            setError(err.status === 404 ? "No game with this code. Check for typos." : "Could not reach the server.");
        } finally {
            setBusy(false);
        }
    }

    return (
        <form className="join-box" onSubmit={join}>
            <div className="join-row">
                <input
                    className="join-input"
                    placeholder="Enter game code"
                    value={joinCode}
                    onChange={e => setJoinCode(e.target.value.toUpperCase().replace(/[^A-Z0-9]/g, ""))}
                    maxLength={5}
                    aria-label="Game code"
                />
                <button className="join-button" type="submit" disabled={busy || joinCode.length !== 5}>
                    {busy ? "..." : "JOIN A GAME"}
                </button>
            </div>
            {error && <p className="join-error">{error}</p>}
        </form>
    );
}
