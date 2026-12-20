"""Layout rendering for the IRIS split-pane terminal interface."""

from __future__ import annotations

from collections.abc import Sequence

from iris.interface.colors import BOLD, CYAN, DIM, MUTED, paint


MIN_WIDTH = 40
MIN_HEIGHT = 10
SIDEBAR_WIDTH = 22


def _fit(text: str, width: int) -> str:
    """Clip a line to the available width and pad it to a fixed width."""
    if width <= 0:
        return ""
    clean = str(text).replace("\n", " ").replace("\r", " ")
    return clean[:width].ljust(width)


def render_layout(
    title: str,
    menu_items: Sequence[str],
    selected_index: int,
    content: Sequence[str],
    width: int = 100,
    height: int = 28,
    *,
    focused: str = "menu",
    color: bool = True,
) -> str:
    """Render a persistent sidebar and a separate workspace pane."""
    width = max(MIN_WIDTH, width)
    height = max(MIN_HEIGHT, height)
    sidebar = min(SIDEBAR_WIDTH, max(14, width // 3))
    workspace = max(1, width - sidebar - 7)
    inner_height = height - 4
    lines = [paint(" IRIS ", BOLD, CYAN, enabled=color) + " " + paint(title, DIM, enabled=color)]
    lines.append("+" + "-" * (sidebar + 1) + "+" + "-" * (workspace + 2) + "+")

    visible_menu = list(menu_items)[:inner_height]
    visible_content = list(content)[:inner_height]
    for row in range(inner_height):
        if row < len(visible_menu):
            marker = ">" if row == selected_index else " "
            label = f"{marker} {visible_menu[row]}"
            if row == selected_index and focused == "menu":
                label = paint(label, BOLD, CYAN, enabled=color)
        else:
            label = ""
        body = visible_content[row] if row < len(visible_content) else ""
        lines.append("| " + _fit(label, sidebar) + " | " + _fit(body, workspace) + " |")

    lines.append("+" + "-" * (sidebar + 1) + "+" + "-" * (workspace + 2) + "+")
    footer = "↑/↓ Navigate  Enter Select  Tab Focus  F1 Help  F5 Refresh  Q Quit"
    lines.append(paint(footer[:width], MUTED, enabled=color))
    return "\n".join(lines)
