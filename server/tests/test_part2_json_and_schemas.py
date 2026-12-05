"""Part 2 verification tests for schemas and broken/messy AI JSON guard."""

import pytest
from pydantic import ValidationError

from ai.json_guard import DEFAULT_FALLBACK_REPLY, parse_corvus_output
from game.models import (
    CorvusRawDecision,
    SessionState,
    ThiefProfile,
    TurnRequest,
    TurnResponse,
)


def test_turn_request_accepts_contract_and_alias():
    """Confirm TurnRequest validates both official and alias clue keys."""
    req1 = TurnRequest(
        session_id="sess-1",
        room_id="gates",
        thief_id="hacker",
        player_input="Check boiler inspection log.",
        input_mode="pre",
        clue_ids_unlocked=["ledger_date"],
    )
    req2 = TurnRequest(
        session_id="sess-2",
        room_id="library",
        thief_id="thespian",
        player_input="*bows* Evening, curator.",
        clues_unlocked=["diary_page"],
    )
    assert req1.clue_ids_unlocked == ["ledger_date"]
    assert req2.clue_ids_unlocked == ["diary_page"]
    with pytest.raises(ValidationError):
        TurnRequest(session_id="", room_id="gates", thief_id="hacker", player_input="hi")


def test_turn_response_and_session_state_bounds():
    """Confirm TurnResponse and SessionState enforce bounds and valid statuses."""
    resp = TurnResponse(
        session_id="sess-1",
        corvus_reply="Proceed, if you dare.",
        heat=35,
        heat_delta=-10,
        alibi_hearts=2,
        siren_proximity=0,
        active_hex_words=["password"],
        room_cleared=True,
        next_available_rooms=["library", "conservatory"],
        tool_triggered="open_iron_gates",
        sound_cue="gate_creak",
        game_status="in_progress",
        censor_active=False,
    )
    assert resp.heat == 35
    session = SessionState(
        session_id="sess-1",
        thief=ThiefProfile(
            id="hacker",
            name="The Espresso Phantom",
            archetype="Infiltrator",
            buff="Free decoder",
            quirk_description="Max 15 words.",
        ),
        current_room="gates",
        round_number=1,
    )
    assert session.alibi_hearts == 2
    with pytest.raises(ValidationError):
        TurnResponse(
            session_id="sess-1",
            corvus_reply="Oops",
            heat=150,
            heat_delta=10,
            alibi_hearts=2,
            siren_proximity=0,
            room_cleared=False,
        )


def test_json_guard_handles_valid_and_markdown_fences():
    """Confirm fenced JSON and surrounding prose parse cleanly."""
    fenced = """Sure! Here is the response:
```json
{
  "corvus_reply": "Ah, an inspector with ink on his cuffs.",
  "heat_change": -10,
  "tool_triggered": "open_iron_gates",
  "sound_cue": "gate_creak",
  "censor_active": false
}
```
Let me know if you need more!"""
    result = parse_corvus_output(fenced)
    assert isinstance(result, CorvusRawDecision)
    assert result.heat_change == -10
    assert result.tool_triggered == "open_iron_gates"
    assert result.censor_active is False


def test_json_guard_repairs_trailing_commas_missing_braces_and_nested_braces():
    """Confirm common LLM bracket/comma mistakes never crash parsing."""
    trailing_comma = """{
      "corvus_reply": "Curator {Nocturne} left no note for you!",
      "heat_change": "+15",
      "tool_triggered": "none",
      "sound_cue": "laughter",
      "censor_active": "true",
    }"""
    res1 = parse_corvus_output(trailing_comma)
    assert res1.corvus_reply == "Curator {Nocturne} left no note for you!"
    assert res1.heat_change == 15
    assert res1.censor_active is True

    missing_closing_brace = '{"corvus_reply": "Hold it right there.", "heat_change": 20'
    res2 = parse_corvus_output(missing_closing_brace)
    assert res2.corvus_reply == "Hold it right there."
    assert res2.heat_change == 20
    assert res2.tool_triggered == "none"


def test_json_guard_survives_garbage_empty_and_dict_inputs():
    """Confirm broken strings, empty input, extreme ints, and dicts never raise."""
    for bad in ("", "   ", "{{{{not json at all", None, 12345, '{"corvus_reply": ""}'):
        res = parse_corvus_output(bad)
        assert isinstance(res, CorvusRawDecision)
        assert len(res.corvus_reply) > 0

    clamped = parse_corvus_output({"corvus_reply": "Alarm!", "heat_change": 999, "tool_triggered": None})
    assert clamped.heat_change == 50
    assert clamped.tool_triggered == "none"

    plain_text = parse_corvus_output("Stay back from the vault.")
    assert plain_text.corvus_reply == "Stay back from the vault."
    assert plain_text.heat_change == 5

    broken_json_only = parse_corvus_output('{"corvus_reply": "cut off mid str')
    assert broken_json_only.corvus_reply == DEFAULT_FALLBACK_REPLY

    list_wrapped = parse_corvus_output('[{"corvus_reply": "Array response.", "heat_change": -5}]')
    assert list_wrapped.corvus_reply == "Array response."
    assert list_wrapped.heat_change == -5
