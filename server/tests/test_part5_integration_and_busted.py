"""Part 5 stress tests: messy ML outputs, busted flows, and session isolation."""

import sys
import types

from fastapi.testclient import TestClient

from main import app, sessions

client = TestClient(app)


def setup_function():
    """Reset in-memory session dictionary before every test."""
    sessions.clear()


def test_busted_respawn_permadeath_and_post_game_lock():
    """Confirm Round 1 respawn -> Round 1 bust, and Round 4 instant permadeath."""
    sess = client.post("/api/session/new", json={"thief_id": "appraiser"}).json()
    sid = sess["session_id"]

    # Five weak bluffs -> 25*4 = 100 triggers first respawn (heat resets to 25, 1 heart left).
    for idx in range(4):
        res = client.post(
            "/api/turn",
            json={
                "session_id": sid,
                "room_id": "gates",
                "thief_id": "appraiser",
                "player_input": f"Excuse attempt number {idx + 1} without clue.",
            },
        ).json()
    assert res["alibi_hearts"] == 1
    assert res["game_status"] == "respawn"
    assert res["heat"] == 25

    # Next 3 weak bluffs -> 25 + 75 = 100 -> 0 hearts -> busted.
    for idx in range(3):
        res = client.post(
            "/api/turn",
            json={
                "session_id": sid,
                "room_id": "gates",
                "thief_id": "appraiser",
                "player_input": f"Second attempt number {idx + 1} without clue.",
            },
        ).json()
    assert res["alibi_hearts"] == 0
    assert res["game_status"] == "busted"

    # Extra turn after busted must not mutate state or crash.
    after = client.post(
        "/api/turn",
        json={
            "session_id": sid,
            "room_id": "gates",
            "thief_id": "appraiser",
            "player_input": "Let me try again!",
        },
    ).json()
    assert after["game_status"] == "busted"
    assert after["heat_delta"] == 0


def test_multi_session_isolation():
    """Confirm concurrent sessions with different thieves never leak state."""
    s1 = client.post("/api/session/new", json={"thief_id": "hacker"}).json()["session_id"]
    s2 = client.post("/api/session/new", json={"thief_id": "thespian"}).json()["session_id"]

    # Hacker fails 15-word cap while Thespian clears Round 1 smoothly.
    r1 = client.post(
        "/api/turn",
        json={
            "session_id": s1,
            "room_id": "gates",
            "thief_id": "hacker",
            "player_input": " ".join(["inspector"] * 18),
        },
    ).json()
    r2 = client.post(
        "/api/turn",
        json={
            "session_id": s2,
            "room_id": "gates",
            "thief_id": "thespian",
            "player_input": "*bows dramatically* I am the fire inspector here.",
            "clue_ids_unlocked": ["ledger"],
        },
    ).json()

    assert r1["heat"] == 15
    assert r1["room_cleared"] is False
    assert r2["heat"] == 0
    assert r2["room_cleared"] is True


def test_ml_plugin_messy_json_brackets_handled_safely():
    """Simulate ML's ai.boss returning ugly/broken JSON and verify API survives."""
    fake_boss = types.ModuleType("ai.boss")
    messy_payloads = iter([
        'Here is JSON:\n```json\n{"corvus_reply": "Watch your step.", "heat_change": "+10",}\n```',
        '{"corvus_reply": "Broken bracket {test}", "heat_change": 15',
        "Completely non-JSON plain text response from tiny model.",
    ])

    async def generate_corvus_turn(_session, _prompt, _clues):
        return next(messy_payloads)

    fake_boss.generate_corvus_turn = generate_corvus_turn
    previous = sys.modules.get("ai.boss")
    sys.modules["ai.boss"] = fake_boss
    try:
        sid = client.post("/api/session/new", json={"thief_id": "locksmith"}).json()["session_id"]
        for i in range(3):
            resp = client.post(
                "/api/turn",
                json={
                    "session_id": sid,
                    "room_id": "gates",
                    "thief_id": "locksmith",
                    "player_input": f"Turn {i} inspection message for warden.",
                },
            )
            assert resp.status_code == 200
            body = resp.json()
            assert len(body["corvus_reply"]) > 0
            assert 0 <= body["heat"] <= 100
    finally:
        if previous is None:
            sys.modules.pop("ai.boss", None)
        else:
            sys.modules["ai.boss"] = previous
