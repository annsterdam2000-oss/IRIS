"""Cross-platform keyboard input for the IRIS terminal interface."""

from __future__ import annotations

import os
import sys


KEY_SEQUENCES = {
    "\x1b[A": "UP",
    "\x1b[B": "DOWN",
    "\x1b[C": "RIGHT",
    "\x1b[D": "LEFT",
    "\x1bOP": "F1",
    "\x1b[11~": "F1",
    "\x1b[15~": "F5",
}


def parse_key_sequence(value: str) -> str:
    """Convert a terminal key sequence or character to a normalized key."""
    if value in KEY_SEQUENCES:
        return KEY_SEQUENCES[value]
    if value in ("\r", "\n"):
        return "ENTER"
    if value in ("\x1b", "\x03"):
        return "ESC" if value == "\x1b" else "CTRL_C"
    if value == "\t":
        return "TAB"
    if value in ("q", "Q"):
        return "QUIT"
    if value in ("\x7f", "\b"):
        return "BACKSPACE"
    return value.upper() if len(value) == 1 else "UNKNOWN"


def read_key() -> str:
    """Read one key without requiring third-party packages.

    Windows uses msvcrt; POSIX systems temporarily switch the terminal to raw
    mode and restore its previous settings even if input is interrupted.
    """
    if os.name == "nt":
        import msvcrt

        first = msvcrt.getwch()
        if first in ("\\x00", "\\xe0"):
            second = msvcrt.getwch()
            return {"H": "UP", "P": "DOWN", "K": "LEFT", "M": "RIGHT",
                    ";": "F1", "?": "F5"}.get(second, "UNKNOWN")
        return parse_key_sequence(first)

    import select
    import termios
    import tty

    stream = sys.stdin
    if not stream.isatty():
        return "QUIT"
    descriptor = stream.fileno()
    previous = termios.tcgetattr(descriptor)
    try:
        tty.setraw(descriptor)
        first = stream.read(1)
        if first != "\\x1b":
            return parse_key_sequence(first)
        sequence = first
        while len(sequence) < 6 and select.select([stream], [], [], 0.025)[0]:
            sequence += stream.read(1)
        return parse_key_sequence(sequence)
    finally:
        termios.tcsetattr(descriptor, termios.TCSADRAIN, previous)
