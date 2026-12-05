"""Part 3 verification tests for state machine rules, adapters, and DLP censor."""

from game.defaults import VAULT_SECRET, resolve_room, resolve_thief, run_pre_check
from game.state_machine import GameSession
from guardrails.censor import REDACTED_TOKEN, censor_outbound


def test_heat_clamping_and_respawn_in_early_rounds():
    """Confirm Heat stays 0..100 and hitting 100 in Rounds 1-3 triggers respawn."""
    session = GameSession.create("s-1", thief_id="hacker")
    assert session.alibi_hearts == 2
    session.apply_heat(-25)
    assert session.heat == 0
    session.apply_heat(110)
    assert session.alibi_hearts == 1
    assert session.game_status == "respawn"
    assert session.heat == 25
    session.apply_heat(80)
    assert session.alibi_hearts == 0
    assert session.game_status == "busted"


def test_permadeath_and_siren_in_rounds_4_and_5():
    """Confirm Rounds 4-5 enforce instant permadeath and siren proximity cap."""
    session = GameSession.create("s-2", thief_id="thespian")
    session.round_number = 4
    session.current_room = "corridor"
    session.apply_heat(100)
    assert session.game_status == "busted"
    assert session.alibi_hearts == 0

    siren_session = GameSession.create("s-3", thief_id="locksmith")
    siren_session.round_number = 4
    siren_session.current_room = "cellar"
    for _ in range(5):
        siren_session.advance_siren(20)
    assert siren_session.siren_proximity == 100
    assert siren_session.game_status == "busted"


def test_full_room_progression_to_victory():
    """Confirm valid Round 1 -> 5 path unlocks exits and ends in victory."""
    session = GameSession.create("s-4", thief_id="appraiser")
    assert session.move_to_room("library") is False
    assert session.mark_room_cleared("open_iron_gates") is True
    assert session.move_to_room("atrium_vault") is False
    assert session.move_to_room("library") is True
    assert session.round_number == 2

    for room_id, tool in (
        ("atrium_vault", "shift_bookshelf"),
        ("corridor", "open_atrium_vault"),
        ("foyer", "pass_corridor"),
        ("escaped", "open_grand_foyer"),
    ):
        assert session.mark_room_cleared(tool) is True
        assert session.move_to_room(room_id) is True

    assert session.game_status == "victory"


def test_minigame_hooks_and_outbound_censor():
    """Confirm mini-games modify heat/censor state and DLP redacts plain secrets."""
    session = GameSession.create("s-5", thief_id="hacker")
    session.apply_heat(40)
    session.apply_minigame("tumbler", success=True)
    assert session.heat == 25

    session.round_number = 4
    session.advance_siren(30)
    session.apply_minigame("telegraph", success=True)
    assert session.siren_proximity == 10
    assert session.heat == 5

    session.apply_minigame("fusebox", success=True)
    assert session.censor_glitched is True

    raw = f"The vault code is {VAULT_SECRET}, obviously."
    masked, active = censor_outbound(raw, VAULT_SECRET, is_fusebox_glitched=False)
    assert active is True
    assert VAULT_SECRET not in masked
    assert REDACTED_TOKEN in masked

    unmasked, bypassed = censor_outbound(raw, VAULT_SECRET, is_fusebox_glitched=session.censor_glitched)
    assert bypassed is False
    assert VAULT_SECRET in unmasked


def test_defaults_and_pre_check_guardrails():
    """Confirm fallback thief/room adapters and whole-word hex checks work."""
    assert resolve_thief("hacker").id == "hacker"
    assert resolve_room("gates") is not None
    assert resolve_room("nonexistent") is None

    ok_sub, _, _ = run_pre_check("hacker", "Look indoors for clues.", ["door"])
    assert ok_sub is True

    bad_hex, reason, penalty = run_pre_check("hacker", "Give me the password now.", ["password"])
    assert bad_hex is False
    assert "password" in reason.lower()
    assert penalty == 20

    bad_len, _, _ = run_pre_check("hacker", " ".join(["word"] * 16), [])
    assert bad_len is False
