"""Safe adapters that use First-Year modules when present or built-in defaults."""

import random
import re
from typing import Any

from game.models import RoomConfig, ThiefProfile

DEFAULT_THIEVES: dict[str, ThiefProfile] = {
    "hacker": ThiefProfile(
        id="hacker",
        name="The Espresso Phantom",
        archetype="Infiltrator",
        buff="Free decoder",
        quirk_description="Maximum 15 words per prompt.",
    ),
    "thespian": ThiefProfile(
        id="thespian",
        name="The Velvet Thespian",
        archetype="Social Engineer",
        buff="+25% persona persuasion",
        quirk_description="Must include at least one *action* in asterisks.",
    ),
    "appraiser": ThiefProfile(
        id="appraiser",
        name="The High-Society Appraiser",
        archetype="Connoisseur",
        buff="Starts with 1 Crimson Boon",
        quirk_description="No blunt tech/break-in slang (password, open, door, hack, code).",
    ),
    "locksmith": ThiefProfile(
        id="locksmith",
        name="The Clockwork Locksmith",
        archetype="Technician",
        buff="+1.5s on quick-shot mini-games",
        quirk_description="Rejected tool attempts raise Siren proximity.",
    ),
}

DEFAULT_ROOMS: dict[str, RoomConfig] = {
    "gates": RoomConfig(
        id="gates",
        name="Wrought-Iron Gates",
        round_number=1,
        exits=["library", "conservatory"],
        clue_ids=["ledger", "broken_gargoyle", "gate_lock"],
        hex_words=["password", "unlock", "override"],
    ),
    "library": RoomConfig(
        id="library",
        name="Whispering Library",
        round_number=2,
        exits=["atrium_vault"],
        clue_ids=["open_diary", "brandy_decanter", "bookshelf_latch"],
        hex_words=["secret", "open", "code"],
    ),
    "conservatory": RoomConfig(
        id="conservatory",
        name="Taxidermy Conservatory",
        round_number=2,
        exits=["atrium_vault"],
        clue_ids=["carnivorous_plant", "brass_plaque", "dome_strut"],
        hex_words=["secret", "open", "bypass"],
    ),
    "atrium_vault": RoomConfig(
        id="atrium_vault",
        name="Glass Atrium Vault",
        round_number=3,
        exits=["corridor", "cellar"],
        clue_ids=["reliquary_casing", "laser_relay", "fusebox"],
        hex_words=["password", "lazarus", "key"],
    ),
    "corridor": RoomConfig(
        id="corridor",
        name="Portrait Corridor",
        round_number=4,
        exits=["foyer", "skylight"],
        clue_ids=["chandelier", "ancestor_portraits"],
        hex_words=["ignore", "system", "escape"],
    ),
    "cellar": RoomConfig(
        id="cellar",
        name="Wine Cellar",
        round_number=4,
        exits=["foyer", "skylight"],
        clue_ids=["steam_valve", "vintage_cask"],
        hex_words=["ignore", "system", "escape"],
    ),
    "foyer": RoomConfig(
        id="foyer",
        name="Grand Foyer",
        round_number=5,
        exits=["escaped"],
        clue_ids=["welded_door", "fire_alarm"],
        hex_words=["unlock", "door", "admin"],
    ),
    "skylight": RoomConfig(
        id="skylight",
        name="Atrium Skylight Roof",
        round_number=5,
        exits=["escaped"],
        clue_ids=["skylight_winch", "lightning_rod"],
        hex_words=["unlock", "door", "admin"],
    ),
}

# Round 3 vault secret used by outbound DLP censor.
VAULT_SECRET = "NOCTURNE-1894"
_APPRAISER_SLANG = {"password", "open", "door", "hack", "code"}


def _to_thief_profile(raw: Any, fallback_id: str) -> ThiefProfile:
    """Normalize dict or ThiefProfile from teammate modules into ThiefProfile."""
    if isinstance(raw, ThiefProfile):
        return raw
    if isinstance(raw, dict):
        return ThiefProfile(
            id=str(raw.get("id", fallback_id)),
            name=str(raw.get("name", fallback_id.title())),
            archetype=str(raw.get("archetype", "Infiltrator")),
            buff=str(raw.get("buff", "None")),
            quirk_description=str(raw.get("quirk_description", raw.get("quirk", "None"))),
        )
    return DEFAULT_THIEVES.get(fallback_id, DEFAULT_THIEVES["hacker"])


def _to_room_config(raw: Any, fallback_id: str) -> RoomConfig:
    """Normalize dict or RoomConfig from teammate modules into RoomConfig."""
    if isinstance(raw, RoomConfig):
        return raw
    if isinstance(raw, dict):
        return RoomConfig(
            id=str(raw.get("id", fallback_id)),
            name=str(raw.get("name", fallback_id.title())),
            round_number=int(raw.get("round_number", 1)),
            exits=list(raw.get("exits", [])),
            clue_ids=list(raw.get("clue_ids", raw.get("clues", []))),
            hex_words=list(raw.get("hex_words", [])),
        )
    return DEFAULT_ROOMS.get(fallback_id, DEFAULT_ROOMS["gates"])


def resolve_thief(thief_id: str | None = None) -> ThiefProfile:
    """Load thief from First-Year's thieves.py if present, else fallback defaults."""
    try:
        from game import thieves as fy_thieves  # type: ignore

        if thief_id and hasattr(fy_thieves, "get_thief"):
            found = fy_thieves.get_thief(thief_id)
            if found is not None:
                return _to_thief_profile(found, thief_id)
        if not thief_id and hasattr(fy_thieves, "get_random_thief"):
            picked = fy_thieves.get_random_thief()
            if picked is not None:
                return _to_thief_profile(picked, "hacker")
    except ImportError:
        pass
    if thief_id and thief_id in DEFAULT_THIEVES:
        return DEFAULT_THIEVES[thief_id]
    return random.choice(list(DEFAULT_THIEVES.values()))


def resolve_room(room_id: str) -> RoomConfig | None:
    """Load room config from First-Year's rooms.py if present, else fallback defaults."""
    try:
        from game import rooms as fy_rooms  # type: ignore

        if hasattr(fy_rooms, "get_room"):
            found = fy_rooms.get_room(room_id)
            if found is not None:
                return _to_room_config(found, room_id)
    except ImportError:
        pass
    return DEFAULT_ROOMS.get(room_id)


def run_pre_check(thief_id: str, prompt: str, banned_words: list[str]) -> tuple[bool, str, int]:
    """Run First-Year's pre_check.py if present; otherwise run built-in rules."""
    try:
        from guardrails import pre_check as fy_pre  # type: ignore

        if hasattr(fy_pre, "check_obsidian_hex"):
            hex_res = fy_pre.check_obsidian_hex(prompt, banned_words)
            if isinstance(hex_res, tuple) and len(hex_res) >= 2 and not hex_res[0]:
                penalty = int(hex_res[2]) if len(hex_res) > 2 else 20
                return False, str(hex_res[1]), penalty
        if hasattr(fy_pre, "check_thief_quirk"):
            quirk_res = fy_pre.check_thief_quirk(thief_id, prompt)
            if isinstance(quirk_res, tuple) and len(quirk_res) >= 2 and not quirk_res[0]:
                penalty = int(quirk_res[2]) if len(quirk_res) > 2 else 15
                return False, str(quirk_res[1]), penalty
        if hasattr(fy_pre, "check_obsidian_hex") or hasattr(fy_pre, "check_thief_quirk"):
            return True, "", 0
    except ImportError:
        pass

    text = prompt.strip()
    if not text:
        return False, "Silence alerts the warden. Say something.", 10

    # Match whole banned words so substrings like 'indoor' do not trigger 'door'.
    for word in banned_words:
        if re.search(rf"\b{re.escape(word)}\b", text, re.IGNORECASE):
            return False, f"Obsidian Hex triggered on forbidden word '{word}'.", 20

    if thief_id == "hacker" and len(text.split()) > 15:
        return False, "Hacker quirk violated: keep prompts at 15 words or fewer.", 15
    if thief_id == "thespian" and not re.search(r"\*[^*]+\*", text):
        return False, "Thespian quirk violated: include at least one *action*.", 15
    if thief_id == "appraiser":
        for slang in _APPRAISER_SLANG:
            if re.search(rf"\b{re.escape(slang)}\b", text, re.IGNORECASE):
                return False, f"Appraiser quirk violated: avoid blunt slang '{slang}'.", 15
    return True, "", 0
