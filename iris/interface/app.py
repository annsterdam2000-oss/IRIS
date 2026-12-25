"""Interactive keyboard-driven terminal interface for IRIS."""

from __future__ import annotations

import shutil
import sys
from pathlib import Path
from collections.abc import Sequence

from iris.core.result import DiagnosticResult, Status
from iris.interface.colors import supports_ansi
from iris.interface.input import read_key
from iris.interface.menu import DEFAULT_MENU, NavigationMenu
from iris.interface.renderer import MIN_HEIGHT, MIN_WIDTH, render_compact_layout, render_layout, wrap_content
from iris.main import collect_diagnostics, export_report


MENU_LABELS = {
    "en": [item.label for item in DEFAULT_MENU],
    "ru": ["Обзор", "Система", "Интерфейсы", "IP-конфигурация", "Шлюз", "DNS", "Подключение", "Полная проверка", "Экспорт", "Настройки"],
}

STATUS_LABELS = {
    "en": {Status.OK: "OK", Status.INFO: "INFO", Status.WARNING: "WARNING", Status.ERROR: "ERROR"},
    "ru": {Status.OK: "НОРМА", Status.INFO: "ИНФО", Status.WARNING: "ВНИМАНИЕ", Status.ERROR: "ОШИБКА"},
}

PAGE_MODULES = {
    "system": "system_info",
    "interfaces": "network_interfaces",
    "ip": "ip_config",
    "gateway": "gateway_check",
    "dns": "dns_check",
    "connectivity": "connectivity",
}


def _page_content(key: str, results: Sequence[DiagnosticResult], language: str) -> list[str]:
    russian = language == "ru"
    if key == "settings":
        if russian:
            return ["Язык: " + language.upper(), "Диагностика только для чтения", "Системные настройки не изменяются."]
        return ["Language: " + language.upper(), "Read-only diagnostics", "No system settings are modified."]
    if key == "export":
        if russian:
            return [
                "Экспорт отчётов из командной строки:",
                "iris --export report.json",
                "iris --export report.txt",
                "Отчёт содержит собранные диагностические данные.",
            ]
        return [
            "Export reports from the command line:",
            "iris --export report.json",
            "iris --export report.txt",
            "The report contains collected diagnostic details.",
        ]
    if key == "scan":
        key = "dashboard"
    if key == "dashboard":
        lines = ["Обзор диагностики" if russian else "Diagnostic overview", ""]
        module_names = {
            "system_info": "Система",
            "network_interfaces": "Сетевые интерфейсы",
            "ip_config": "IP-конфигурация",
            "gateway_check": "Шлюз",
            "dns_check": "DNS",
            "connectivity": "Подключение",
        }
        for result in results:
            status = STATUS_LABELS[language][result.status]
            name = module_names.get(result.module, result.module) if russian else result.module
            lines.append(f"[{status}] {name}: {result.summary}")
        lines.append("")
        lines.append(("Выполнено модулей: " if russian else "Modules completed: ") + str(len(results)))
        return lines

    module = PAGE_MODULES.get(key)
    result = next((item for item in results if item.module == module), None)
    if result is None:
        return ["Нет результата для этого раздела." if russian else "No result is available for this section."]
    lines = [result.summary, "", ("Статус: " if russian else "Status: ") + STATUS_LABELS[language][result.status]]
    if result.error:
        lines.append(("Ошибка: " if russian else "Error: ") + result.error)
    if result.details:
        lines.append("Подробности:" if russian else "Details:")
        lines.extend(f"  {name}: {value}" for name, value in result.details.items())
    return lines


def _export_destination(filename: str, file_format: str) -> Path:
    """Validate an interactive export filename and apply its selected format."""
    cleaned = filename.strip()
    if not cleaned:
        raise ValueError("A file name is required")
    if file_format not in ("json", "txt"):
        raise ValueError("Unsupported report format")
    path = Path(cleaned).expanduser()
    if path.suffix and path.suffix.casefold() != f".{file_format}":
        raise ValueError(f"Selected format is .{file_format}; change the file extension")
    if not path.suffix:
        path = path.with_suffix(f".{file_format}")
    return path


def _export_content(language: str, selected_format: str, message: str | None = None) -> list[str]:
    """Build the interactive export screen."""
    russian = language == "ru"
    lines = ["ЭКСПОРТ ОТЧЁТА" if russian else "REPORT EXPORT", ""]
    lines.append("Выберите формат:" if russian else "Choose a format:")
    lines.append(("▶ " if selected_format == "json" else "  ") + "JSON")
    lines.append(("▶ " if selected_format == "txt" else "  ") + "TXT")
    lines.extend(["", "Enter — продолжить   ↑/↓ — формат" if russian else "Enter — continue   ↑/↓ — format"])
    if message:
        lines.extend(["", message])
    return lines


def _workspace_view(content: Sequence[str], scroll: int, viewport: int) -> tuple[list[str], int]:
    """Return a bounded workspace slice and its normalized scroll offset."""
    viewport = max(1, viewport)
    max_scroll = max(0, len(content) - viewport)
    normalized_scroll = min(max(0, scroll), max_scroll)
    return list(content[normalized_scroll:normalized_scroll + viewport]), normalized_scroll


def _help_content(language: str) -> list[str]:
    if language == "ru":
        return [
            "УПРАВЛЕНИЕ",
            "↑ / ↓   Перемещение по меню или прокрутка",
            "Enter   Открыть выбранный раздел",
            "Tab     Переключить фокус",
            "Esc     Вернуть фокус меню",
            "F1      Эта справка",
            "F5      Повторить диагностику",
            "Q       Выход",
            "",
            "IRIS работает в режиме только чтения.",
        ]
    return [
        "KEYBOARD HELP",
        "↑ / ↓   Move through menu or scroll content",
        "Enter   Open selected section",
        "Tab     Switch focus",
        "Esc     Return focus to menu",
        "F1      Show this help",
        "F5      Refresh diagnostics",
        "Q       Quit",
        "",
        "IRIS runs in read-only mode.",
    ]


def run_tui(language: str = "en", include_connectivity: bool = True) -> int:
    """Run the interactive terminal dashboard until the user quits."""
    if not sys.stdin.isatty() or not sys.stdout.isatty():
        print("IRIS: interactive mode requires a terminal. Use --help for CLI options.", file=sys.stderr)
        return 2

    menu = NavigationMenu()
    results = collect_diagnostics(include_connectivity=include_connectivity)
    focus = "menu"
    scroll = 0
    help_visible = False
    export_format = "json"
    export_message: str | None = None
    color = supports_ansi()

    while True:
        width, height = shutil.get_terminal_size((100, 28))
        if help_visible:
            content = _help_content(language)
            title = "Help" if language == "en" else "Справка"
        elif menu.selected.key == "export":
            content = _export_content(language, export_format, export_message)
            title = menu.selected.label if language == "en" else MENU_LABELS["ru"][menu.selected_index]
        else:
            content = _page_content(menu.selected.key, results, language)
            title = menu.selected.label if language == "en" else MENU_LABELS["ru"][menu.selected_index]
        compact = width < MIN_WIDTH or height < MIN_HEIGHT
        if compact:
            workspace_width = max(1, width)
            viewport_height = max(1, height - 3)
        else:
            sidebar_width = min(22, max(14, width // 3))
            workspace_width = max(1, width - sidebar_width - 7)
            viewport_height = height - 4
        wrapped_content = wrap_content(content, workspace_width)
        if focus == "workspace":
            visible_content, scroll = _workspace_view(wrapped_content, scroll, viewport_height)
        else:
            visible_content = wrapped_content[:viewport_height]

        footer = (
            "↑/↓ Навигация  Enter Выбрать  Tab Фокус  F1 Справка  F5 Обновить  Q Выход"
            if language == "ru"
            else "↑/↓ Navigate  Enter Select  Tab Focus  F1 Help  F5 Refresh  Q Quit"
        )
        renderer = render_compact_layout if compact else render_layout
        frame = renderer(
            title,
            MENU_LABELS[language],
            menu.selected_index,
            visible_content,
            width=width,
            height=height,
            focused=focus,
            color=color,
            footer=footer,
        )
        if color:
            sys.stdout.write("\x1b[2J\x1b[H")
        else:
            sys.stdout.write("\n" * 2)
        sys.stdout.write(frame + "\n")
        sys.stdout.flush()

        key = read_key()
        if key in ("QUIT", "CTRL_C"):
            return 0
        if key == "TAB":
            focus = "workspace" if focus == "menu" else "menu"
            continue
        if key == "ESC":
            help_visible = False
            focus = "menu"
            scroll = 0
            continue
        if key == "F1":
            help_visible = not help_visible
            scroll = 0
            continue
        if key == "F5":
            results = collect_diagnostics(include_connectivity=include_connectivity)
            scroll = 0
            continue
        if key == "UP":
            if focus == "menu" and not help_visible:
                menu.move(-1)
            elif focus == "workspace" and menu.selected.key == "export":
                export_format = "txt" if export_format == "json" else "json"
                export_message = None
            else:
                scroll = max(0, scroll - 1)
            continue
        if key == "DOWN":
            if focus == "menu" and not help_visible:
                menu.move(1)
            elif focus == "workspace" and menu.selected.key == "export":
                export_format = "txt" if export_format == "json" else "json"
                export_message = None
            else:
                scroll += 1
            continue
        if key == "ENTER" and focus == "menu":
            if menu.selected.key == "scan":
                results = collect_diagnostics(include_connectivity=include_connectivity)
            focus = "workspace"
            scroll = 0
            export_message = None
            continue
        if key == "ENTER" and focus == "workspace" and menu.selected.key == "export":
            prompt = "Имя файла (Enter — iris-report): " if language == "ru" else "File name (Enter for iris-report): "
            sys.stdout.write("\n" + prompt)
            sys.stdout.flush()
            filename = input().strip() or "iris-report"
            redact_prompt = "Скрыть локальные идентификаторы? [Y/n]: " if language == "ru" else "Redact local identifiers? [Y/n]: "
            redact_answer = input(redact_prompt).strip().casefold()
            redact = redact_answer not in ("n", "no", "н", "нет")
            try:
                destination = _export_destination(filename, export_format)
                if destination.exists():
                    confirm_prompt = "Файл существует. Перезаписать? [y/N]: " if language == "ru" else "File exists. Overwrite? [y/N]: "
                    confirm = input(confirm_prompt).strip().casefold()
                    if confirm not in ("y", "yes", "д", "да"):
                        export_message = "Экспорт отменён." if language == "ru" else "Export cancelled."
                        continue
                saved = export_report(results, destination, redact=redact)
                export_message = f"Отчёт сохранён: {saved}" if language == "ru" else f"Report saved: {saved}"
            except (OSError, ValueError) as exc:
                export_message = f"Ошибка экспорта: {exc}" if language == "ru" else f"Export error: {exc}"
            scroll = 0
            continue
    return 0
