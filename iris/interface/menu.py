"""Navigation model for the IRIS terminal interface."""

from __future__ import annotations

from dataclasses import dataclass
from collections.abc import Sequence


@dataclass(frozen=True)
class MenuItem:
    key: str
    label: str
    description: str = ""


DEFAULT_MENU = (
    MenuItem("dashboard", "Dashboard", "Diagnostic overview"),
    MenuItem("system", "System", "Operating system information"),
    MenuItem("interfaces", "Interfaces", "Detected network interfaces"),
    MenuItem("ip", "IP Config", "Local IP address information"),
    MenuItem("gateway", "Gateway", "Default gateway information"),
    MenuItem("dns", "DNS", "DNS configuration"),
    MenuItem("connectivity", "Connectivity", "DNS and TCP connectivity check"),
    MenuItem("scan", "Full Scan", "Run all diagnostic modules"),
    MenuItem("export", "Export", "Save a diagnostic report"),
    MenuItem("settings", "Settings", "Language and display settings"),
)


class NavigationMenu:
    """Simple bounded keyboard navigation over menu items."""

    def __init__(self, items: Sequence[MenuItem] = DEFAULT_MENU) -> None:
        if not items:
            raise ValueError("Navigation menu must contain at least one item")
        self.items = tuple(items)
        self.selected_index = 0

    @property
    def selected(self) -> MenuItem:
        return self.items[self.selected_index]

    def move(self, offset: int) -> MenuItem:
        self.selected_index = (self.selected_index + offset) % len(self.items)
        return self.selected

    def handle_key(self, key: str) -> MenuItem | None:
        if key == "UP":
            return self.move(-1)
        if key == "DOWN":
            return self.move(1)
        if key == "ENTER":
            return self.selected
        return None
