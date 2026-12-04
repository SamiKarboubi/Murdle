<div align="center">

```
╔══════════════════════════════════════════════════════════════╗
║   CASE FILE No. 0451 — "MURDLE"                              ║
║   Nature of the case: multiplayer logic mystery game         ║
║   Status: OPEN — detectives only                             ║
╚══════════════════════════════════════════════════════════════╝
```

**One murder. Four suspects. One grid. And your friends in the same room, in real time.**

<img src="docs/screenshots/investigation.png" alt="An investigation in progress: crossed-out clues on the left, the deduction grid on the right" width="900">

</div>

---

## 📁 Exhibit 1 — Case summary

Murdle is a deduction game: a story, suspects, weapons, locations, motives, a handful of clues and witness statements. **The murderer lies, everyone else tells the truth.** Fill in the deduction grid until only one combination is left, then make your accusation.

What makes it more than a grid on paper:

- 🕵️ **Team investigations**: every game has a 5-character code. Friends type it in (or open the invite link) and everyone sees the same grid, the same crossed-out clues and the same accusations, live.
- 💬 **Interrogation-room chat** with a randomly generated detective name (*Inspector Fogwell*, *Agent Nightjar*…) that you can change.
- ⏱️ **Shared timer**, synced to the server clock, so everyone sees the same time.
- 🔒 **Sealed solution**: it is never sent to the browser. The server checks the accusation and only reveals the story when it is right. No more cheating through the Network tab.
- 🔄 **Refreshing no longer kills the investigation**: the URL holds the game code, and the game survives even when everyone disconnects.

### 📸 Crime scene photos

| Pick a case, or join a friend's | Argue about it in the chat |
|:---:|:---:|
| <img src="docs/screenshots/home.png" alt="Home page with the list of cases and the join box" width="460"> | <img src="docs/screenshots/chat.png" alt="Two detectives discussing the case in the chat" width="400"> |

| On the go: the clues… | …and the grid, one tap away |
|:---:|:---:|
| <img src="docs/screenshots/mobile-clues.png" alt="Clues on a phone, with the floating GRID button" width="260"> | <img src="docs/screenshots/mobile-grid.png" alt="The deduction grid opened as a drawer on a phone" width="260"> |

<details>
<summary>🚨 The solution screen (spoils the demo case!)</summary>

<br>

<img src="docs/screenshots/solution.png" alt="Solution screen with the murder highlighted" width="400">

</details>

---

## 🧩 Exhibit 2 — Warm-up (solve it before reading on)

> **Victim:** the Friday-evening production deploy.
> **Suspects:** `Django`, `Redis`, `React`.
> **Weapons:** a forgotten migration, an expired TTL, a `useEffect` with no cleanup.
> **Locations:** the server room, RAM, the browser.

**Clues**
1. Whoever was in the browser used a `useEffect` with no cleanup.
2. Redis never left RAM.
3. Django has never touched a TTL in its life.
4. Django was seen in the server room.

**Statements** *(the culprit lies, the others tell the truth)*
- **Django:** "Redis was holding the expired TTL."
- **Redis:** "Django was in the browser, I saw him."
- **React:** "I was in the browser."

<details>
<summary>🔎 Open the sealed envelope</summary>

<br>

Clues 2 and 4: Redis is in RAM and Django in the server room, so React is in the browser with the `useEffect` (clue 1). Django doesn't have the TTL (clue 3), so he has the forgotten migration, and Redis has the expired TTL.

Django tells the truth, React tells the truth… **Redis is lying**, so Redis is the culprit. It killed prod in RAM with an expired TTL.

If you enjoyed that, the game is the same thing, only bigger.

</details>

---

## 👥 Exhibit 3 — The usual suspects (the stack)

| Suspect | Role in the case | Alibi |
|---|---|---|
| **Django 6 + DRF** | REST API for the cases, admin for writing new ones | "I just serve the files." |
| **Django Channels + Daphne** | WebSockets for multiplayer games | "I was listening to every conversation. For the game." |
| **Redis** | Game state (grid, chat, timer) + channel layer | "I forget everything after 4 hours. On purpose." |
| **PostgreSQL** *(SQLite locally)* | Cases, suspects, weapons, locations, motives | "I wrote everything down." |
| **React 19 + Vite** | The UI and the deduction grid | "I was only in the browser." |
| **Cloudinary** *(optional)* | Icons in production | "I wasn't even there locally." |
| **nginx** *(Docker)* | Serves the frontend and forwards `/api`, `/ws`, `/admin` to Django | "I just held the door." |

```mermaid
flowchart LR
    B[Browser<br/>React] -- HTTP /api --> N[nginx]
    B -- WebSocket /ws --> N
    N --> D[Daphne<br/>Django + Channels]
    D -- cases --> P[(PostgreSQL)]
    D -- games, chat, timer --> R[(Redis)]
```

---

## 🔁 Exhibit 4 — Reconstructing the scene (running the project)

### With Docker (recommended): one command, one crime scene

```bash
docker compose up --build
```

Then open **http://localhost:8080**.

On first start, the backend runs the migrations and loads an original demo case, ***Last Call on Le Lunaire*** (a railway baron found dead in the luggage van of a night train). An admin account is created:

| | |
|---|---|
| Admin | http://localhost:8080/admin/ |
| Username | `inspector` |
| Password | `elementary` |

To change these values (do it before going online), copy `.env.example` to `.env` and edit it.

### Without Docker (development)

**Backend** (Python 3.12+, a Redis server running on `localhost:6379`):

```bash
cd backend
python -m venv .venv && source .venv/bin/activate   # Windows: .venv\Scripts\activate
pip install -r requirements-dev.txt
python manage.py migrate
python manage.py seed_demo          # the demo case
python manage.py createsuperuser
daphne -p 8000 backend.asgi:application
```

**Frontend** (Node **20.19+** or **22.12+**, required by Vite 7):

```bash
cd frontend
cp .env.example .env.local          # VITE_API_URL=http://localhost:8000
npm install
npm run dev
```

> Without `VITE_API_URL`, the frontend talks to the production backend (Railway), as before.

---

## 🗝️ Exhibit 5 — Environment variables

**Backend**

| Variable | Default | Purpose |
|---|---|---|
| `DJANGO_SECRET_KEY` | dev key | **Set it in production.** |
| `DJANGO_DEBUG` | `true` without `DATABASE_URL`, `false` otherwise | |
| `DATABASE_URL` | *(SQLite)* | `postgres://user:pass@host:5432/db` |
| `REDIS_URL` | `redis://127.0.0.1:6379/0` | Games + channel layer (Channels switches to Redis as soon as it is set) |
| `CLOUDINARY_URL` | *(empty → local disk)* | Icon storage in production |
| `DJANGO_ALLOWED_HOSTS` | `*` | Comma-separated list |
| `DJANGO_CORS_ALLOWED_ORIGINS` | Vercel + localhost | Same |
| `DJANGO_CSRF_TRUSTED_ORIGINS` | Vercel + Railway + localhost | Same (needed for the admin) |
| `GAME_TTL_SECONDS` | `14400` (4 h) | Lifetime of an idle game |
| `SEED_DEMO` | `false` | `true` → loads the demo case on startup |
| `DJANGO_SUPERUSER_USERNAME` / `_PASSWORD` / `_EMAIL` | | Creates the admin account on startup if it doesn't exist |

**Frontend** (build time)

| Variable | Default | |
|---|---|---|
| `VITE_API_URL` | Railway backend | `/` = same origin (Docker), or a URL (`http://localhost:8000`) |

---

## ✍️ Exhibit 6 — Writing a new case

Everything happens in the Django admin:

1. Create the **Suspects**, **Locations**, **Weapons** and **Motives** (the slug fills itself in). Location, weapon and motive icons are shown **in black** in the grid, so prefer pictograms on a transparent background.
2. Create the **Enigme** and fill in the slug lists, in the display order you want:

```json
// suspects / locations / weapons / motives
["vermeil", "anis", "bastien", "oriel"]

// clues_and_evidence
["Whoever brought the coal shovel had black hair.", "..."]

// statements
[{ "speaker": "Countess Vermeil", "text": "Professor Anis was in the luggage van." }]

// solution
{
  "murder_id": 2,
  "story": "Professor Anis killed ... ",
  "description": "Ferrand had discovered ...",
  "cases": [
    { "id": 1, "suspect": "vermeil", "weapon": "silver-teapot", "location": "dining-car", "motive": "inheritance" },
    { "id": 2, "suspect": "anis",    "weapon": "ticket-punch",  "location": "luggage-van", "motive": "hide-secret" }
  ]
}
```

The **Murderer** column in the admin's case list shows ⚠ when `murder_id` matches no case, so you can spot a broken case before players hit it.

> Author's tip: make sure there is **only one** solution. The demo case was checked by brute force over all 13,824 combinations × 4 possible culprits.

---

## 📡 Exhibit 7 — The protocol (for the curious)

**HTTP**

| Method | Route | |
|---|---|---|
| `GET` | `/api/enigmes/` | List of cases (title, teaser, number of suspects) |
| `GET` | `/api/enigmes/<id>/` | One case, **without the solution** |
| `POST` | `/api/enigmes/<id>/check/` | `{suspect, weapon, location, motive}` → `{correct}` (+ `solution` when right) |
| `POST` | `/api/enigmes/games/create/` | `{enigme_id}` → `{code}` |
| `GET` | `/api/enigmes/games/<code>/` | Finds the case behind a code (to join from the home page) |

**WebSocket** `/ws/game/<code>/`

| Direction | Message |
|---|---|
| ⬅ server | `init`: full state, chat, `startTime`, `serverTime`, connected players |
| ➡ client | `{"type": "patch", "patch": {"grid": [...]}}`: only the changed keys travel |
| ⬅ server | `patch` (relayed to the **other** players), `message` (chat), `presence` (player count) |
| ⬅ server | close code **4004**: the game does not exist or has expired |

In Redis, a game is spread over several keys (`game:<code>`, `:state` as a hash, `:chat` as a list, `:start`, `:players`), so two detectives editing different things at the same time no longer overwrite each other.

---

## 🩺 Exhibit 8 — Autopsy report (what was fixed)

<details>
<summary>Bugs found at the scene, and what was done about them</summary>

<br>

**Backend**
- `requirements.txt` was UTF-16 encoded → rewritten as UTF-8.
- `POST /games/create/` crashed (500) without `enigme_id` and accepted unknown ids → 400/404 validation.
- Game codes could collide and overwrite a running game → `SET NX` + an alphabet without `0/O/1/I`.
- The game was **deleted as soon as the last player disconnected**: a single refresh in solo mode wiped the progress → games now live until their TTL.
- Every Redis write **removed the TTL** (games never expired) → TTL refreshed on every activity.
- The timer restarted if everyone left and came back → `SET NX` on the start time.
- Synchronous Redis calls inside an async consumer (blocking every player) → `redis.asyncio`.
- The whole state was written on every action, so chat and grid could overwrite each other → Redis hash + partial patches.
- The solution was sent to the browser → server-side check.
- Hard-coded secret key, inconsistent `CORS`/`CSRF` settings, Cloudinary required even locally → everything goes through environment variables.
- `__pycache__` files were still tracked by git despite the `.gitignore`.

**Frontend**
- The WebSocket was never closed when leaving the page (connection leak) and never reconnected.
- An invalid code left the page stuck on "Initializing grid...".
- Joining a code from another case showed the wrong case.
- Clicking a clue before the connection was ready crashed the page.
- Grid borders assumed exactly 4 items per category.
- A ✖ cell could look locked while still clickable (lock computed over the whole row instead of the section).
- Removing a ✔ also cleared ✖ marks still justified by another ✔.
- On mobile, the grid was pinned **over the whole page**, hiding the clues → drawer opened with a floating button.
- On mobile, pages overflowed to the right and the grid's row icons were cut off.
- An incomplete accusation counted as wrong; the solution grid was fixed at 4 columns.

</details>

---

## 🧪 Exhibit 9 — Second opinion (tests)

```bash
cd backend
pip install -r requirements-dev.txt
python manage.py test enigmes
```

The tests cover the API (list, detail without solution, accusation check, game creation and lookup) and the WebSocket (unknown code → 4004, sync between two players, no echo to the sender, chat, game surviving after everyone leaves). Redis is faked with `fakeredis`, nothing to install.

```bash
cd frontend
npm run lint
npm run build
```

---

## 🚚 Exhibit 10 — Deployment

- **Backend** on Railway (`Procfile` → `start.sh` → Daphne). Variables to set: `DATABASE_URL`, `REDIS_URL`, `CLOUDINARY_URL`, `DJANGO_SECRET_KEY`.
- **Frontend** on Vercel (`vercel.json` handles SPA routing). **Automatic deployments are currently turned off**: pushing to GitHub does not deploy the frontend. To turn them back on, remove the `git.deploymentEnabled` setting from `frontend/vercel.json`.

> ⚠️ The WebSocket protocol changed (partial patches, new Redis keys): deploy **the backend and the frontend together**. The backend still accepts the old `state` messages, so an old frontend won't break, but it won't get the new features.

---

<div align="center">

*Unofficial fan project. Murdle is a puzzle book series by G. T. Karber: if you like this repo, the books are even better.*

`CASE CLOSED?` — not while there are suspects left.

</div>
