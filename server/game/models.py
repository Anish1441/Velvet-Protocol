"""Shared Pydantic data models for Velvet Protocol API, game engine, and AI."""

from typing import Literal

from pydantic import AliasChoices, BaseModel, Field

GameStatus = Literal["in_progress", "respawn", "busted", "victory"]
InputMode = Literal["pre", "new"]


class ThiefProfile(BaseModel):
    """Playable character definition with starting perk and prompt quirk."""

    id: str
    name: str
    archetype: str
    buff: str
    quirk_description: str


class RoomConfig(BaseModel):
    """Static museum room layout, allowed exits, clues, and banned words."""

    id: str
    name: str
    round_number: int = Field(ge=1, le=5)
    exits: list[str] = Field(default_factory=list)
    clue_ids: list[str] = Field(default_factory=list)
    hex_words: list[str] = Field(default_factory=list)


class TurnRequest(BaseModel):
    """Payload sent by frontend when player submits a prompt in a room."""

    session_id: str = Field(min_length=1)
    room_id: str = Field(min_length=1)
    thief_id: str = Field(min_length=1)
    player_input: str
    input_mode: InputMode = "new"
    # Accept both clue_ids_unlocked (contract) and clues_unlocked (legacy alias).
    clue_ids_unlocked: list[str] = Field(
        default_factory=list,
        validation_alias=AliasChoices("clue_ids_unlocked", "clues_unlocked"),
    )


class TurnResponse(BaseModel):
    """Canonical response returned to frontend after every player turn."""

    session_id: str
    corvus_reply: str
    heat: int = Field(ge=0, le=100)
    heat_delta: int
    alibi_hearts: int = Field(ge=0)
    siren_proximity: int = Field(ge=0, le=100)
    active_hex_words: list[str] = Field(default_factory=list)
    room_cleared: bool
    next_available_rooms: list[str] = Field(default_factory=list)
    tool_triggered: str = "none"
    sound_cue: str = "none"
    game_status: GameStatus = "in_progress"
    censor_active: bool = False


class SessionState(BaseModel):
    """Full snapshot returned on session creation and GET /api/session/{id}."""

    session_id: str
    thief: ThiefProfile
    current_room: str
    round_number: int = Field(ge=1, le=5)
    heat: int = Field(default=0, ge=0, le=100)
    alibi_hearts: int = Field(default=2, ge=0)
    siren_proximity: int = Field(default=0, ge=0, le=100)
    unlocked_clues: list[str] = Field(default_factory=list)
    cleared_rooms: list[str] = Field(default_factory=list)
    active_hex_words: list[str] = Field(default_factory=list)
    next_available_rooms: list[str] = Field(default_factory=list)
    game_status: GameStatus = "in_progress"
    censor_glitched: bool = False


class CorvusRawDecision(BaseModel):
    """Strict output contract expected from the AI/ML C.O.R.V.U.S. module."""

    corvus_reply: str
    heat_change: int = Field(default=0, ge=-50, le=50)
    tool_triggered: str = "none"
    sound_cue: str = "none"
    censor_active: bool = False


class NewSessionRequest(BaseModel):
    """Optional payload for starting a new heist session."""

    thief_id: str | None = None


class MoveRoomRequest(BaseModel):
    """Payload for moving into an unlocked adjacent room."""

    next_room_id: str = Field(min_length=1)


class MinigameRequest(BaseModel):
    """Payload reporting quick-shot mini-game outcome."""

    minigame_name: Literal["tumbler", "fusebox", "telegraph"]
    success: bool


class MinigameResponse(BaseModel):
    """Response returned after applying a mini-game outcome."""

    message: str
    session: SessionState
