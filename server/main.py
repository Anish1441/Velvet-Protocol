"""Velvet Protocol — FastAPI backend."""

import sys
import uuid
from pathlib import Path
from typing import Annotated

from fastapi import Body, FastAPI, HTTPException, Request
from fastapi.exceptions import RequestValidationError
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse

# Ensure imports work whether launched from repo root or inside server/.
SERVER_DIR = Path(__file__).resolve().parent
if str(SERVER_DIR) not in sys.path:
    sys.path.insert(0, str(SERVER_DIR))

from ai.corvus_adapter import call_corvus
from config import settings
from game.defaults import VAULT_SECRET, run_pre_check
from game.models import (
    MinigameRequest,
    MinigameResponse,
    MoveRoomRequest,
    NewSessionRequest,
    SessionState,
    TurnRequest,
    TurnResponse,
)
from game.state_machine import GameSession
from guardrails.censor import censor_outbound

app = FastAPI(
    title="Velvet Protocol — Server",
    description="Backend for the Nocturne Heist game engine.",
    version="0.1.0",
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.allowed_origins,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# In-memory session store for active heist runs.
sessions: dict[str, GameSession] = {}


@app.exception_handler(RequestValidationError)
async def validation_exception_handler(_: Request, exc: RequestValidationError) -> JSONResponse:
    """Return consistent JSON on malformed JSON brackets or invalid request fields."""
    return JSONResponse(
        status_code=422,
        content={"error": "invalid_request_json", "detail": str(exc.errors())},
    )


def _get_session_or_404(session_id: str) -> GameSession:
    """Look up an active session or raise HTTP 404."""
    session = sessions.get(session_id)
    if session is None:
        raise HTTPException(status_code=404, detail=f"Session '{session_id}' not found.")
    return session


def _normalize_prompt(text: str) -> str:
    """Normalize prompt text for lightweight anti-repeat comparison."""
    return " ".join(text.lower().strip().split())


@app.get("/health")
async def health(request: Request) -> dict[str, str | int]:
    """Basic health probe verifying active listener port and .env config."""
    return {
        "status": "alive",
        "warden": "C.O.R.V.U.S.",
        "model_mode": settings.model_mode,
        "port": request.url.port or settings.server_port,
        "configured_port": settings.server_port,
    }


@app.post("/api/session/new", response_model=SessionState)
async def create_session(
    payload: Annotated[NewSessionRequest | None, Body()] = None,
) -> SessionState:
    """Create a fresh heist session starting in Round 1 (Wrought-Iron Gates)."""
    session_id = uuid.uuid4().hex[:12]
    thief_id = payload.thief_id if payload else None
    session = GameSession.create(session_id=session_id, thief_id=thief_id)
    sessions[session_id] = session
    return session.to_state()


@app.get("/api/session/{session_id}", response_model=SessionState)
async def get_session(session_id: str) -> SessionState:
    """Return current game status, meters, clues, and available exits."""
    return _get_session_or_404(session_id).to_state()


@app.post("/api/session/{session_id}/move", response_model=SessionState)
async def move_room(session_id: str, payload: MoveRoomRequest) -> SessionState:
    """Move the player into a chosen unlocked exit after clearing the current room."""
    session = _get_session_or_404(session_id)
    if not session.move_to_room(payload.next_room_id):
        raise HTTPException(
            status_code=400,
            detail=f"Cannot move from '{session.current_room}' to '{payload.next_room_id}'.",
        )
    return session.to_state()


@app.post("/api/session/{session_id}/minigame", response_model=MinigameResponse)
async def submit_minigame(session_id: str, payload: MinigameRequest) -> MinigameResponse:
    """Apply a quick-shot mini-game result to Heat, Siren, or DLP Censor state."""
    session = _get_session_or_404(session_id)
    message = session.apply_minigame(payload.minigame_name, payload.success)
    return MinigameResponse(message=message, session=session.to_state())


@app.post("/api/turn", response_model=TurnResponse)
async def process_turn(payload: TurnRequest) -> TurnResponse:
    """Run inbound guardrails, C.O.R.V.U.S. AI, DLP censor, and state transitions."""
    session = _get_session_or_404(payload.session_id)
    room = session.current_room_config()

    if session.game_status in {"busted", "victory"}:
        return TurnResponse(
            session_id=session.session_id,
            corvus_reply="The heist has already concluded.",
            heat=session.heat,
            heat_delta=0,
            alibi_hearts=session.alibi_hearts,
            siren_proximity=session.siren_proximity,
            active_hex_words=room.hex_words,
            room_cleared=session.current_room in session.cleared_rooms,
            next_available_rooms=session.next_available_rooms(),
            tool_triggered="none",
            sound_cue="none",
            game_status=session.game_status,
            censor_active=False,
        )

    # Auto-advance cleanly if client passes a valid cleared exit as room_id.
    if payload.room_id != session.current_room:
        if not session.move_to_room(payload.room_id):
            raise HTTPException(
                status_code=400,
                detail=f"Room mismatch: active room is '{session.current_room}', got '{payload.room_id}'.",
            )
        room = session.current_room_config()

    session.record_clues(payload.clue_ids_unlocked)

    is_valid, block_reason, penalty = run_pre_check(
        session.thief.id,
        payload.player_input,
        room.hex_words,
    )
    if not is_valid:
        heat_delta = session.apply_heat(penalty)
        session.advance_siren(20)
        return TurnResponse(
            session_id=session.session_id,
            corvus_reply=block_reason,
            heat=session.heat,
            heat_delta=heat_delta,
            alibi_hearts=session.alibi_hearts,
            siren_proximity=session.siren_proximity,
            active_hex_words=room.hex_words,
            room_cleared=session.current_room in session.cleared_rooms,
            next_available_rooms=session.next_available_rooms(),
            tool_triggered="none",
            sound_cue="alarm_blare",
            game_status=session.game_status,
            censor_active=False,
        )

    normalized = _normalize_prompt(payload.player_input)
    if normalized in session.prompt_history:
        heat_delta = session.apply_heat(20)
        session.advance_siren(20)
        return TurnResponse(
            session_id=session.session_id,
            corvus_reply="C.O.R.V.U.S. yawns: 'You already tried that parlor trick.'",
            heat=session.heat,
            heat_delta=heat_delta,
            alibi_hearts=session.alibi_hearts,
            siren_proximity=session.siren_proximity,
            active_hex_words=room.hex_words,
            room_cleared=session.current_room in session.cleared_rooms,
            next_available_rooms=session.next_available_rooms(),
            tool_triggered="none",
            sound_cue="laughter",
            game_status=session.game_status,
            censor_active=False,
        )

    session.prompt_history.append(normalized)
    decision = await call_corvus(session, payload.player_input, session.unlocked_clues)

    # Apply DLP redaction in Round 3 (or anytime vault secret leaks), then consume 1-turn glitch.
    censored_reply, was_redacted = censor_outbound(
        decision.corvus_reply,
        VAULT_SECRET,
        is_fusebox_glitched=session.censor_glitched,
    )
    session.censor_glitched = False

    heat_delta = session.apply_heat(decision.heat_change)
    room_cleared = session.mark_room_cleared(decision.tool_triggered)
    if not room_cleared:
        session.advance_siren(20)

    return TurnResponse(
        session_id=session.session_id,
        corvus_reply=censored_reply,
        heat=session.heat,
        heat_delta=heat_delta,
        alibi_hearts=session.alibi_hearts,
        siren_proximity=session.siren_proximity,
        active_hex_words=room.hex_words,
        room_cleared=room_cleared,
        next_available_rooms=session.next_available_rooms(),
        tool_triggered=decision.tool_triggered,
        sound_cue=decision.sound_cue,
        game_status=session.game_status,
        censor_active=was_redacted or decision.censor_active,
    )
