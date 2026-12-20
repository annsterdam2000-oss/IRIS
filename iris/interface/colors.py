"""Small ANSI color helpers with a plain-terminal fallback."""

from __future__ import annotations

import os


RESET = "\\x1b[0m"
BOLD = "\\x1b[1m"
DIM = "\\x1b[2m"
CYAN = "\\x1b[36m"
WHITE = "\\x1b[97m"
MUTED = "\\x1b[90m"


def supports_ansi() -> bool:
    """Return whether the current output environment likely supports ANSI."""
    if os.environ.get("NO_COLOR") is not None:
        return False
    if os.environ.get("TERM", "").casefold() == "dumb":
        return False
    return os.environ.get("WT_SESSION") is not None or os.environ.get("TERM") not in (None, "") or os.name == "nt"


def paint(text: str, *styles: str, enabled: bool | None = None) -> str:
    """Wrap text in ANSI styles when color output is enabled."""
    use_color = supports_ansi() if enabled is None else enabled
    if not use_color or not styles:
        return text
    return "".join(styles) + text + RESET
