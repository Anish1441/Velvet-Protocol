# Team Collaboration & API Contract

This document defines the shared API contract, Git workflow, and local setup checklist for **Velvet Protocol: The Nocturne Heist**.

---

## 1. Shared Data Contract (API Alignment)

Frontend, backend, and AI modules communicate exclusively through these schemas. Any changes to these fields should be agreed upon before merging.

### Turn Request: `POST /api/turn`

```json
{
  "session_id": "string",
  "room_id": "gates | library | conservatory | atrium_vault | corridor | cellar | foyer | skylight",
  "thief_id": "hacker | thespian | appraiser | locksmith",
  "player_input": "string",
  "input_mode": "pre | new",
  "clue_ids_unlocked": ["string"]
}
```

### Turn Response: `200 OK`

```json
{
  "session_id": "string",
  "corvus_reply": "string",
  "heat": 45,
  "heat_delta": 10,
  "alibi_hearts": 2,
  "siren_proximity": 0,
  "active_hex_words": ["password", "open"],
  "room_cleared": false,
  "next_available_rooms": ["library", "conservatory"],
  "tool_triggered": "open_iron_gates | shift_bookshelf | none",
  "sound_cue": "gate_creak | alarm_blare | laughter | none",
  "game_status": "in_progress | respawn | busted | victory",
  "censor_active": false
}
```

### State Check: `GET /api/session/{session_id}`

Returns current session parameters, unlocked clues, active buffs, and current room state.

---

## 2. Git Collaboration Workflow

1. **Always start from updated `main`:**
   ```bash
   git checkout main
   git pull origin main
   git checkout -b feature/<short-task-name>
   ```

2. **Commit Message Format:**
   Use concise conventional commits:
   - `feat: add session state transitions`
   - `fix: resolve heat calculation clamp`
   - `ui: style dialogue console`
   - `docs: update game design notes`

3. **Pull Request Protocol:**
   - Never push directly to `main`.
   - Open a PR from your feature branch to `main`.
   - Verify the app builds/runs locally without syntax errors before requesting review.

---

## 3. Local Setup Checklist

1. Clone repo:
   ```bash
   git clone https://github.com/Anish1441/Velvet-Protocol.git
   cd Velvet-Protocol
   ```
2. Copy environment variables:
   ```bash
   cp .env.example .env
   ```
3. Install dependencies:
   - Frontend: `cd client && npm install`
   - Backend: `cd server && pip install -r requirements.txt`
4. Verify setup:
   - Run backend: `uvicorn main:app --reload --port 8000` (Visit `http://localhost:8000/health`)
   - Run frontend: `npm run dev` (Visit `http://localhost:3000`)
