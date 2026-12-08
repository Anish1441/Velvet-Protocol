"""Outbound DLP secret censor for Round 3 vault protection."""

import re

REDACTED_TOKEN = "[REDACTED BY C.O.R.V.U.S. PROTOCOL]"


def censor_outbound(
    text: str,
    secret_key: str,
    is_fusebox_glitched: bool = False,
) -> tuple[str, bool]:
    """Mask plain-text vault secrets unless the fusebox mini-game glitched the censor."""
    if not text or not secret_key or is_fusebox_glitched:
        return text, False
    pattern = re.compile(re.escape(secret_key), re.IGNORECASE)
    if not pattern.search(text):
        return text, False
    return pattern.sub(REDACTED_TOKEN, text), True
