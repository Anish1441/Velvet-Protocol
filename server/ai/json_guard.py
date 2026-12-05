"""Bulletproof JSON extractor and validator for C.O.R.V.U.S. AI outputs."""

import json
import re
from typing import Any

from game.models import CorvusRawDecision

DEFAULT_FALLBACK_REPLY = (
    "C.O.R.V.U.S. tilts his brass monocle. 'Speak clearly, intruder, or leave.'"
)
_FENCE_RE = re.compile(r"```(?:json)?\s*(.*?)```", re.IGNORECASE | re.DOTALL)


def _strip_code_fences(raw_text: str) -> str:
    """Remove markdown code fences while keeping the inner payload."""
    text = raw_text.strip()
    match = _FENCE_RE.search(text)
    if match:
        return match.group(1).strip()
    # Handle unclosed opening fence like ```json\n{...}
    if text.startswith("```"):
        lines = text.splitlines()
        return "\n".join(lines[1:]).strip()
    return text


def _extract_json_object(text: str) -> str | None:
    """Scan balanced braces safely outside quotes; repair a single missing '}' at EOF."""
    start = text.find("{")
    if start == -1:
        return None
    depth = 0
    in_string = False
    escaped = False
    for index in range(start, len(text)):
        ch = text[index]
        if escaped:
            escaped = False
            continue
        if ch == "\\" and in_string:
            escaped = True
            continue
        if ch == '"':
            in_string = not in_string
            continue
        if not in_string:
            if ch == "{":
                depth += 1
            elif ch == "}":
                depth -= 1
                if depth == 0:
                    return text[start : index + 1]
    # Recover cleanly if the model dropped closing braces at the very end.
    if depth > 0 and not in_string:
        return text[start:] + ("}" * depth)
    return None


def _remove_trailing_commas(json_text: str) -> str:
    """Remove trailing commas before '}' or ']' outside quoted strings."""
    out: list[str] = []
    in_string = False
    escaped = False
    i = 0
    length = len(json_text)
    while i < length:
        ch = json_text[i]
        if escaped:
            out.append(ch)
            escaped = False
            i += 1
            continue
        if ch == "\\" and in_string:
            out.append(ch)
            escaped = True
            i += 1
            continue
        if ch == '"':
            in_string = not in_string
            out.append(ch)
            i += 1
            continue
        if not in_string and ch == ",":
            # Look ahead past whitespace to check if ',' immediately precedes '}' or ']'.
            j = i + 1
            while j < length and json_text[j] in " \t\r\n":
                j += 1
            if j < length and json_text[j] in "}]":
                i += 1
                continue
        out.append(ch)
        i += 1
    return "".join(out)


def _coerce_int(value: Any, default: int = 0) -> int:
    """Convert ints, floats, or '+15' strings into a clamped heat delta."""
    try:
        if isinstance(value, bool):
            return default
        if isinstance(value, (int, float)):
            parsed = round(value)
        elif isinstance(value, str):
            parsed = round(float(value.strip()))
        else:
            return default
    except (ValueError, TypeError):
        return default
    return max(-50, min(50, parsed))


def _coerce_bool(value: Any, default: bool = False) -> bool:
    """Convert bools or 'true'/'false' strings safely."""
    if isinstance(value, bool):
        return value
    if isinstance(value, str):
        lowered = value.strip().lower()
        if lowered in {"true", "1", "yes"}:
            return True
        if lowered in {"false", "0", "no"}:
            return False
    return default


def _coerce_decision(data: dict[str, Any]) -> CorvusRawDecision:
    """Build a valid CorvusRawDecision from arbitrary dict values without throwing."""
    raw_reply = data.get("corvus_reply")
    reply = str(raw_reply).strip() if raw_reply is not None else ""
    if not reply:
        reply = DEFAULT_FALLBACK_REPLY
    raw_tool = data.get("tool_triggered")
    tool = str(raw_tool).strip() if raw_tool else "none"
    raw_cue = data.get("sound_cue")
    cue = str(raw_cue).strip() if raw_cue else "none"
    return CorvusRawDecision(
        corvus_reply=reply,
        heat_change=_coerce_int(data.get("heat_change"), default=0),
        tool_triggered=tool or "none",
        sound_cue=cue or "none",
        censor_active=_coerce_bool(data.get("censor_active"), default=False),
    )


def parse_corvus_output(raw_output: Any) -> CorvusRawDecision:
    """Parse AI dict/string output safely; never raise JSON or bracket errors."""
    if isinstance(raw_output, CorvusRawDecision):
        return raw_output
    if isinstance(raw_output, dict):
        return _coerce_decision(raw_output)
    if not isinstance(raw_output, str) or not raw_output.strip():
        return CorvusRawDecision(corvus_reply=DEFAULT_FALLBACK_REPLY, heat_change=5)

    cleaned = _strip_code_fences(raw_output)
    candidates = [cleaned]
    extracted = _extract_json_object(cleaned)
    if extracted and extracted != cleaned:
        candidates.append(extracted)

    for candidate in candidates:
        for attempt in (candidate, _remove_trailing_commas(candidate)):
            try:
                parsed = json.loads(attempt)
                if isinstance(parsed, dict):
                    return _coerce_decision(parsed)
                if isinstance(parsed, list) and parsed and isinstance(parsed[0], dict):
                    return _coerce_decision(parsed[0])
            except json.JSONDecodeError:
                continue

    # Last-resort fallback: preserve short plain-text reply if model skipped JSON.
    plain = cleaned[:280] if "{" not in cleaned else DEFAULT_FALLBACK_REPLY
    return CorvusRawDecision(corvus_reply=plain or DEFAULT_FALLBACK_REPLY, heat_change=5)
