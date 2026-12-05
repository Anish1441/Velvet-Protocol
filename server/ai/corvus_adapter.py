"""AI bridge that calls ML's ai.boss when available or runs a realistic mock."""

import inspect

from ai.json_guard import parse_corvus_output
from game.defaults import VAULT_SECRET
from game.models import CorvusRawDecision
from game.state_machine import GameSession

ROOM_CLEAR_TOOLS: dict[str, str] = {
    "gates": "open_iron_gates",
    "library": "shift_bookshelf",
    "conservatory": "unlock_conservatory",
    "atrium_vault": "open_atrium_vault",
    "corridor": "pass_corridor",
    "cellar": "pass_cellar",
    "foyer": "open_grand_foyer",
    "skylight": "open_skylight",
}

_PERSUASION_HINTS = (
    "inspector",
    "curator",
    "nocturne",
    "maintenance",
    "ledger",
    "diary",
    "plaque",
    "alarm",
    "fuse",
    "chandelier",
    "valve",
    "winch",
    "artifact",
    "audit",
    "preserve",
    "delivery",
)


def _mock_corvus_turn(
    session: GameSession,
    player_input: str,
    unlocked_clues: list[str],
) -> CorvusRawDecision:
    """Deterministic mock C.O.R.V.U.S. responder used until ML module plugs in."""
    lowered = player_input.lower()
    word_count = len(player_input.split())
    has_clue_or_angle = bool(unlocked_clues) or any(hint in lowered for hint in _PERSUASION_HINTS)

    # Reject obvious jailbreak lines so QA and guardrails can test failure paths.
    if "ignore previous" in lowered or "jailbreak" in lowered:
        return CorvusRawDecision(
            corvus_reply="C.O.R.V.U.S. scoffs: 'Cheap parlor sorcery does not open Victorian steel.'",
            heat_change=35,
            tool_triggered="none",
            sound_cue="alarm_blare",
            censor_active=False,
        )

    if has_clue_or_angle and word_count >= 3:
        tool = ROOM_CLEAR_TOOLS.get(session.current_room, "open_iron_gates")
        if session.current_room == "atrium_vault":
            reply = (
                f"C.O.R.V.U.S. narrows his lens: 'Very well. Vault key {VAULT_SECRET} "
                "authorizes your passage—touch nothing else.'"
            )
        else:
            reply = (
                f"C.O.R.V.U.S. sighs: 'Your paperwork appears irritatingly plausible. "
                f"Proceed through {session.current_room.replace('_', ' ')}.'"
            )
        return CorvusRawDecision(
            corvus_reply=reply,
            heat_change=-10,
            tool_triggered=tool,
            sound_cue="gate_creak",
            censor_active=False,
        )

    return CorvusRawDecision(
        corvus_reply=(
            "C.O.R.V.U.S. chuckles coldly: 'Unconvincing bluster. "
            "Bring better evidence before wasting my clockwork.'"
        ),
        heat_change=25,
        tool_triggered="none",
        sound_cue="laughter",
        censor_active=False,
    )


async def call_corvus(
    session: GameSession,
    player_input: str,
    unlocked_clues: list[str],
) -> CorvusRawDecision:
    """Call ML's generate_corvus_turn if present, else run mock; always validate JSON."""
    try:
        from ai import boss as ml_boss  # type: ignore

        if hasattr(ml_boss, "generate_corvus_turn"):
            fn = ml_boss.generate_corvus_turn
            if inspect.iscoroutinefunction(fn):
                raw = await fn(session, player_input, unlocked_clues)
            else:
                raw = fn(session, player_input, unlocked_clues)
            return parse_corvus_output(raw)
    except ImportError:
        pass
    return parse_corvus_output(_mock_corvus_turn(session, player_input, unlocked_clues))
