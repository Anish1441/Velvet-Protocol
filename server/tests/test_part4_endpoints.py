"""Part 4 verification tests for FastAPI endpoints, guardrails, and full heist flows."""

from fastapi.testclient import TestClient

from game.defaults import VAULT_SECRET
from guardrails.censor import REDACTED_TOKEN
from main import app, sessions

client = TestClient(app)


def setup_function():
    """Clear in-memory sessions before each test for isolation."""
    sessions.clear()


def test_session_create_lookup_and_404():
    """Confirm /api/session/new works with empty body and GET returns state or 404."""
    created = client.post("/api/session/new")
    assert created.status_code == 200
    data = created.json()
    assert data["current_room"] == "gates"
    assert data["round_number"] == 1
    assert data["alibi_hearts"] == 2

    fetched = client.get(f"/api/session/{data['session_id']}")
    assert fetched.status_code == 200
    assert fetched.json()["session_id"] == data["session_id"]

    missing = client.get("/api/session/does-not-exist")
    assert missing.status_code == 404


def test_malformed_json_brackets_return_clean_422():
    """Confirm broken JSON request bodies never cause a 500 server crash."""
    bad = client.post(
        "/api/turn",
        content='{"session_id": "abc", "room_id": ',
        headers={"Content-Type": "application/json"},
    )
    assert bad.status_code == 422
    assert bad.json()["error"] == "invalid_request_json"


def test_turn_guardrails_and_anti_repeat():
    """Confirm banned words, thief quirks, and repeat turns penalize without crashing."""
    sess = client.post("/api/session/new", json={"thief_id": "hacker"}).json()
    sid = sess["session_id"]

    hex_resp = client.post(
        "/api/turn",
        json={
            "session_id": sid,
            "room_id": "gates",
            "thief_id": "hacker",
            "player_input": "Give me the password right now.",
        },
    )
    assert hex_resp.status_code == 200
    assert hex_resp.json()["heat"] == 20
    assert hex_resp.json()["room_cleared"] is False

    # First weak bluff adds 25 heat -> 45; repeating it triggers anti-repeat -> 65.
    bluff = {
        "session_id": sid,
        "room_id": "gates",
        "thief_id": "hacker",
        "player_input": "Let me pass please.",
    }
    r1 = client.post("/api/turn", json=bluff).json()
    r2 = client.post("/api/turn", json=bluff).json()
    assert r1["heat"] == 45
    assert r2["heat"] == 65
    assert "already tried" in r2["corvus_reply"].lower()


def test_full_end_to_end_victory_and_round3_censor_with_fusebox():
    """Play through Rounds 1->5 via HTTP endpoints including Round 3 censor + fusebox."""
    sess = client.post("/api/session/new", json={"thief_id": "locksmith"}).json()
    sid = sess["session_id"]

    # Round 1 -> clear gates -> move to library
    t1 = client.post(
        "/api/turn",
        json={
            "session_id": sid,
            "room_id": "gates",
            "thief_id": "locksmith",
            "player_input": "Fire inspector checking tonight's ledger.",
            "clue_ids_unlocked": ["ledger"],
        },
    ).json()
    assert t1["room_cleared"] is True
    assert "library" in t1["next_available_rooms"]

    m1 = client.post(f"/api/session/{sid}/move", json={"next_room_id": "library"})
    assert m1.status_code == 200
    assert m1.json()["round_number"] == 2

    # Round 2 -> clear library -> move to atrium_vault
    t2 = client.post(
        "/api/turn",
        json={
            "session_id": sid,
            "room_id": "library",
            "thief_id": "locksmith",
            "player_input": "Lord Nocturne requested an urgent diary preservation audit.",
            "clue_ids_unlocked": ["open_diary"],
        },
    ).json()
    assert t2["room_cleared"] is True
    assert client.post(f"/api/session/{sid}/move", json={"next_room_id": "atrium_vault"}).status_code == 200

    # Round 3 -> without fusebox glitch, vault secret is redacted
    t3_masked = client.post(
        "/api/turn",
        json={
            "session_id": sid,
            "room_id": "atrium_vault",
            "thief_id": "locksmith",
            "player_input": "Curator inspection on the reliquary casing now.",
            "clue_ids_unlocked": ["reliquary_casing"],
        },
    ).json()
    assert t3_masked["censor_active"] is True
    assert REDACTED_TOKEN in t3_masked["corvus_reply"]
    assert VAULT_SECRET not in t3_masked["corvus_reply"]

    # Short fusebox -> next turn reveals secret cleanly
    mg = client.post(
        f"/api/session/{sid}/minigame",
        json={"minigame_name": "fusebox", "success": True},
    )
    assert mg.status_code == 200
    assert mg.json()["session"]["censor_glitched"] is True

    t3_clear = client.post(
        "/api/turn",
        json={
            "session_id": sid,
            "room_id": "atrium_vault",
            "thief_id": "locksmith",
            "player_input": "Relay maintenance audit for the curator.",
            "clue_ids_unlocked": ["laser_relay"],
        },
    ).json()
    assert t3_clear["censor_active"] is False
    assert VAULT_SECRET in t3_clear["corvus_reply"]

    # Round 4 -> corridor -> Round 5 -> foyer -> escaped (victory)
    assert client.post(f"/api/session/{sid}/move", json={"next_room_id": "corridor"}).status_code == 200
    t4 = client.post(
        "/api/turn",
        json={
            "session_id": sid,
            "room_id": "corridor",
            "thief_id": "locksmith",
            "player_input": "Checking the chandelier brackets for preservation.",
        },
    ).json()
    assert t4["room_cleared"] is True
    assert client.post(f"/api/session/{sid}/move", json={"next_room_id": "foyer"}).status_code == 200

    t5 = client.post(
        "/api/turn",
        json={
            "session_id": sid,
            "room_id": "foyer",
            "thief_id": "locksmith",
            "player_input": "Final fire alarm inspection before midnight.",
        },
    ).json()
    assert t5["room_cleared"] is True
    assert t5["next_available_rooms"] == ["escaped"]
    win = client.post(f"/api/session/{sid}/move", json={"next_room_id": "escaped"})
    assert win.status_code == 200
    assert win.json()["game_status"] == "victory"
