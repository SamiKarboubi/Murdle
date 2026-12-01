import { useCallback, useEffect, useRef, useState } from "react";
import { wsUrl } from "../api/config";

const CLOSE_GAME_NOT_FOUND = 4004;
const MAX_CHAT = 50;

// Old games stored chat messages as plain strings.
function normalizeMessage(message) {
    if (typeof message === "string") return { author: "", text: message, ts: null };
    return message;
}

/**
 * Connects to a multiplayer game and keeps its shared state in sync.
 *
 * status: "connecting" | "open" | "reconnecting" | "not-found"
 *
 * Mount one instance per game code (the page uses key={code}), so the state
 * never leaks from one game to another.
 */
export default function useGameSocket(code) {
    const socketRef = useRef(null);
    const [status, setStatus] = useState("connecting");
    const [state, setState] = useState(null);
    const [chat, setChat] = useState([]);
    const [players, setPlayers] = useState(0);
    const [enigmeId, setEnigmeId] = useState(null);
    // Start of the game, already converted to this browser's clock.
    const [startTime, setStartTime] = useState(null);

    useEffect(() => {
        if (!code) return undefined;

        let disposed = false;
        let retries = 0;
        let retryTimer = null;

        function connect() {
            const ws = new WebSocket(wsUrl(`/ws/game/${code}/`));
            socketRef.current = ws;

            ws.onmessage = event => {
                let data;
                try {
                    data = JSON.parse(event.data);
                } catch {
                    return;
                }

                switch (data.type) {
                    case "init": {
                        retries = 0;
                        // Server and browser clocks rarely agree: measure the gap
                        // once so the timer is the same for every detective.
                        const offset = data.serverTime ? Date.now() - data.serverTime * 1000 : 0;
                        setStartTime(data.startTime * 1000 + offset);
                        setState(data.state);
                        setChat((data.chat ?? []).map(normalizeMessage));
                        setPlayers(data.players ?? 1);
                        setEnigmeId(data.enigmeId ?? null);
                        setStatus("open");
                        break;
                    }
                    case "patch":
                        setState(prev => (prev ? { ...prev, ...data.patch } : prev));
                        break;
                    case "state":
                        setState(data.state);
                        break;
                    case "message":
                        setChat(prev => [...prev, normalizeMessage(data.message)].slice(-MAX_CHAT));
                        break;
                    case "presence":
                        setPlayers(data.players);
                        break;
                    default:
                        break;
                }
            };

            ws.onclose = event => {
                if (disposed) return;
                if (event.code === CLOSE_GAME_NOT_FOUND) {
                    setStatus("not-found");
                    return;
                }
                setStatus("reconnecting");
                const delay = Math.min(1000 * 2 ** retries, 10000);
                retries += 1;
                retryTimer = setTimeout(connect, delay);
            };
        }

        connect();

        return () => {
            disposed = true;
            clearTimeout(retryTimer);
            socketRef.current?.close();
            socketRef.current = null;
        };
    }, [code]);

    const send = useCallback(payload => {
        const ws = socketRef.current;
        if (ws && ws.readyState === WebSocket.OPEN) {
            ws.send(JSON.stringify(payload));
            return true;
        }
        return false;
    }, []);

    // Only the changed keys travel over the wire, so two detectives editing
    // different things never overwrite each other.
    const updateState = useCallback(partial => {
        setState(prev => (prev ? { ...prev, ...partial } : prev));
        send({ type: "patch", patch: partial });
    }, [send]);

    const sendChat = useCallback((text, author) => send({ type: "chat", chat: text, author }), [send]);

    return { status, state, chat, players, enigmeId, startTime, updateState, sendChat };
}
