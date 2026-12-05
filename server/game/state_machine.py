"""Deterministic game state machine for Velvet Protocol."""

from dataclasses import dataclass, field

from game.defaults import resolve_room, resolve_thief
from game.models import GameStatus, RoomConfig, SessionState, ThiefProfile

# Tool names from AI that unlock the current room exit.
CLEAR_ROOM_TOOLS = {
    "open_iron_gates",
    "shift_bookshelf",
    "unlock_conservatory",
    "open_atrium_vault",
    "pass_corridor",
    "pass_cellar",
    "open_grand_foyer",
    "open_skylight",
}


def _clamp_percent(value: int) -> int:
    """Keep meter percentages strictly within 0..100."""
    return max(0, min(100, value))


@dataclass
class GameSession:
    """In-memory state machine tracking Hearts, Heat, Siren, Clues, and Rooms."""

    session_id: str
    thief: ThiefProfile
    current_room: str = "gates"
    round_number: int = 1
    heat: int = 0
    alibi_hearts: int = 2
    siren_proximity: int = 0
    unlocked_clues: list[str] = field(default_factory=list)
    cleared_rooms: list[str] = field(default_factory=list)
    censor_glitched: bool = False
    game_status: GameStatus = "in_progress"
    prompt_history: list[str] = field(default_factory=list)

    @classmethod
    def create(cls, session_id: str, thief_id: str | None = None) -> "GameSession":
        """Initialize a fresh heist session starting at Round 1 (Wrought-Iron Gates)."""
        thief = resolve_thief(thief_id)
        return cls(session_id=session_id, thief=thief)

    def current_room_config(self) -> RoomConfig:
        """Return config for active room, falling back safely if missing."""
        room = resolve_room(self.current_room)
        if room is not None:
            return room
        return RoomConfig(id=self.current_room, name=self.current_room.title(), round_number=self.round_number)

    def record_clues(self, clue_ids: list[str]) -> None:
        """Store newly discovered clues without duplicates."""
        for clue_id in clue_ids:
            if clue_id and clue_id not in self.unlocked_clues:
                self.unlocked_clues.append(clue_id)

    def apply_heat(self, delta: int) -> int:
        """Apply heat delta, trigger heart damage at 100%, and return net applied delta."""
        if self.game_status in {"busted", "victory"}:
            return 0
        previous = self.heat
        updated = previous + delta
        if updated >= 100:
            self.heat = 100
            self.take_damage()
        else:
            self.heat = _clamp_percent(updated)
            if self.game_status == "respawn":
                self.game_status = "in_progress"
        return self.heat - previous

    def take_damage(self) -> GameStatus:
        """Lose 1 Heart in Rounds 1-3, or end game immediately in Rounds 4-5."""
        if self.round_number >= 4:
            self.alibi_hearts = 0
            self.game_status = "busted"
            return self.game_status
        self.alibi_hearts = max(0, self.alibi_hearts - 1)
        if self.alibi_hearts == 0:
            self.game_status = "busted"
        else:
            # Lower heat after a respawn so the player does not stay stuck at 100%.
            self.heat = 25
            self.game_status = "respawn"
        return self.game_status

    def advance_siren(self, step: int = 20) -> None:
        """Increase police siren proximity during late heist Rounds 4-5."""
        if self.round_number < 4 or self.game_status in {"busted", "victory"}:
            return
        self.siren_proximity = _clamp_percent(self.siren_proximity + step)
        if self.siren_proximity >= 100:
            self.game_status = "busted"

    def mark_room_cleared(self, tool_triggered: str) -> bool:
        """Mark active room cleared when AI returns a valid unlock tool."""
        if tool_triggered in CLEAR_ROOM_TOOLS or tool_triggered.startswith(("open_", "unlock_", "shift_", "pass_")):
            if self.current_room not in self.cleared_rooms:
                self.cleared_rooms.append(self.current_room)
            return True
        return self.current_room in self.cleared_rooms

    def move_to_room(self, next_room_id: str) -> bool:
        """Advance into a valid next room (or complete heist on 'escaped')."""
        if self.game_status in {"busted", "victory"}:
            return False
        if self.current_room not in self.cleared_rooms:
            return False
        room = self.current_room_config()
        if next_room_id not in room.exits:
            return False
        if next_room_id == "escaped":
            self.game_status = "victory"
            return True
        target = resolve_room(next_room_id)
        if target is None:
            return False
        self.current_room = target.id
        self.round_number = target.round_number
        self.game_status = "in_progress"
        return True

    def apply_minigame(self, minigame_name: str, success: bool) -> str:
        """Apply quick-shot mini-game outcome onto session rules."""
        if self.game_status in {"busted", "victory"}:
            return "Game has already ended."
        key = minigame_name.strip().lower()
        if not success:
            self.apply_heat(10)
            return "Mini-game missed; suspicion increased."
        if key == "fusebox":
            self.censor_glitched = True
            return "Fusebox shorted; C.O.R.V.U.S. DLP censor disabled for 1 turn."
        if key == "telegraph":
            self.siren_proximity = _clamp_percent(self.siren_proximity - 20)
            self.apply_heat(-20)
            return "Telegraph jammed; heat reduced and siren delayed."
        if key == "tumbler":
            self.apply_heat(-15)
            return "Brass tumbler aligned; suspicion reduced."
        self.apply_heat(-10)
        return "Mini-game succeeded."

    def next_available_rooms(self) -> list[str]:
        """Return exits once current room is cleared, else empty list."""
        if self.current_room in self.cleared_rooms:
            return list(self.current_room_config().exits)
        return []

    def to_state(self) -> SessionState:
        """Export current session snapshot for API responses."""
        room = self.current_room_config()
        return SessionState(
            session_id=self.session_id,
            thief=self.thief,
            current_room=self.current_room,
            round_number=self.round_number,
            heat=self.heat,
            alibi_hearts=self.alibi_hearts,
            siren_proximity=self.siren_proximity,
            unlocked_clues=list(self.unlocked_clues),
            cleared_rooms=list(self.cleared_rooms),
            active_hex_words=list(room.hex_words),
            next_available_rooms=self.next_available_rooms(),
            game_status=self.game_status,
            censor_glitched=self.censor_glitched,
        )
