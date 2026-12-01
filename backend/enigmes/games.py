"""
Shared helpers for multiplayer games stored in Redis.

A game is spread over a few keys so that concurrent players do not overwrite
each other's work:

    game:<code>          JSON metadata   {"enigme_id": ..., "created": ...}
    game:<code>:state    HASH            one JSON-encoded field per state key
    game:<code>:chat     LIST            JSON chat messages (last CHAT_HISTORY)
    game:<code>:start    STRING          unix time of the first connection
    game:<code>:players  INT             number of open sockets

Every key shares the same TTL, refreshed on each activity, so an abandoned
game silently disappears while a page refresh never kills a running one.
"""

import json
import secrets

from django.conf import settings

# No 0/O or 1/I: codes are read aloud and typed by friends.
CODE_ALPHABET = "ABCDEFGHJKLMNPQRSTUVWXYZ23456789"
CODE_LENGTH = 5

CHAT_HISTORY = 50
CHAT_MAX_LENGTH = 200
AUTHOR_MAX_LENGTH = 30
STATE_MAX_BYTES = 64 * 1024

STATE_FIELDS = (
    "grid",
    "savedGrid",
    "accusation",
    "crossed",
    "checkedTruth",
    "result",
    "solutionTime",
    "attempts",
)


def ttl():
    return settings.GAME_TTL_SECONDS


def normalize_code(code):
    return (code or "").strip().upper()


def generate_code():
    return "".join(secrets.choice(CODE_ALPHABET) for _ in range(CODE_LENGTH))


def keys(code):
    base = f"game:{code}"
    return {
        "meta": base,
        "state": f"{base}:state",
        "chat": f"{base}:chat",
        "start": f"{base}:start",
        "players": f"{base}:players",
    }


def initial_state():
    return {
        "grid": None,
        "savedGrid": None,
        "accusation": {},
        "crossed": {},
        "checkedTruth": {},
        "result": None,
        "solutionTime": None,
        "attempts": 0,
    }


def encode_state(state):
    """Turn a state dict into a Redis hash mapping (JSON per field)."""
    return {field: json.dumps(value) for field, value in state.items()}


def decode_state(raw):
    state = initial_state()
    for field, value in (raw or {}).items():
        try:
            state[field] = json.loads(value)
        except (TypeError, ValueError):
            continue
    return state


def clean_patch(patch):
    """Keep only known state fields, and refuse absurdly large payloads."""
    if not isinstance(patch, dict):
        return {}
    cleaned = {k: v for k, v in patch.items() if k in STATE_FIELDS}
    if len(json.dumps(cleaned)) > STATE_MAX_BYTES:
        return {}
    return cleaned


def clean_chat_message(text, author, timestamp):
    if not isinstance(text, str):
        return None
    text = text.strip()[:CHAT_MAX_LENGTH]
    if not text:
        return None
    author = author.strip()[:AUTHOR_MAX_LENGTH] if isinstance(author, str) else ""
    return {"author": author or "Anonymous detective", "text": text, "ts": timestamp}
