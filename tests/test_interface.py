"""Tests for IRIS terminal interface primitives."""

import unittest
from pathlib import Path

from iris.core.result import DiagnosticResult, Status
from iris.interface.app import _export_destination, _export_content, _page_content, _workspace_view
from iris.interface.input import parse_key_sequence
from iris.interface.menu import NavigationMenu
from iris.interface.renderer import render_compact_layout, render_layout, wrap_content


class KeyParsingTests(unittest.TestCase):
    def test_arrow_and_function_keys(self) -> None:
        self.assertEqual(parse_key_sequence("\x1b[A"), "UP")
        self.assertEqual(parse_key_sequence("\x1b[B"), "DOWN")
        self.assertEqual(parse_key_sequence("\x1bOP"), "F1")
        self.assertEqual(parse_key_sequence("\x1b[15~"), "F5")

    def test_common_keys(self) -> None:
        self.assertEqual(parse_key_sequence("\r"), "ENTER")
        self.assertEqual(parse_key_sequence("\t"), "TAB")
        self.assertEqual(parse_key_sequence("q"), "QUIT")
        self.assertEqual(parse_key_sequence("\x1b"), "ESC")


class NavigationMenuTests(unittest.TestCase):
    def test_menu_wraps_at_boundaries(self) -> None:
        menu = NavigationMenu()
        self.assertEqual(menu.selected.key, "dashboard")
        menu.move(-1)
        self.assertEqual(menu.selected.key, "settings")
        menu.move(1)
        self.assertEqual(menu.selected.key, "dashboard")

    def test_enter_returns_selected_item(self) -> None:
        menu = NavigationMenu()
        menu.move(1)
        self.assertEqual(menu.handle_key("ENTER").key, "system")

    def test_empty_menu_is_rejected(self) -> None:
        with self.assertRaises(ValueError):
            NavigationMenu(())


class ExportInterfaceTests(unittest.TestCase):
    def test_export_destination_adds_selected_extension(self) -> None:
        self.assertEqual(_export_destination("reports/session", "json"), Path("reports/session.json"))

    def test_export_destination_accepts_matching_extension_case_insensitively(self) -> None:
        self.assertEqual(_export_destination("report.JSON", "json"), Path("report.JSON"))

    def test_export_destination_rejects_mismatched_extension(self) -> None:
        with self.assertRaises(ValueError):
            _export_destination("report.txt", "json")

    def test_export_destination_rejects_empty_filename(self) -> None:
        with self.assertRaises(ValueError):
            _export_destination("  ", "txt")

    def test_export_screen_shows_both_formats_and_selection(self) -> None:
        content = _export_content("ru", "txt")
        self.assertIn("▶ TXT", content)
        self.assertTrue(any("JSON" in line for line in content))


class WorkspaceViewTests(unittest.TestCase):
    def test_workspace_scroll_is_clamped_to_last_page(self) -> None:
        visible, offset = _workspace_view([str(i) for i in range(10)], 99, 4)
        self.assertEqual(offset, 6)
        self.assertEqual(visible, ["6", "7", "8", "9"])

    def test_workspace_scroll_does_not_go_below_zero(self) -> None:
        visible, offset = _workspace_view(["a", "b", "c"], -5, 2)
        self.assertEqual(offset, 0)
        self.assertEqual(visible, ["a", "b"])


class PageContentTests(unittest.TestCase):
    def test_russian_dashboard_labels_are_localized(self) -> None:
        output = _page_content("dashboard", [], "ru")
        self.assertIn("Обзор диагностики", output[0])
        self.assertTrue(any("Выполнено модулей" in line for line in output))

    def test_connectivity_page_uses_connectivity_result(self) -> None:
        result = DiagnosticResult(
            module="connectivity",
            status=Status.OK,
            summary="TCP connection succeeded.",
            details={"tcp_connected": True},
        )
        output = _page_content("connectivity", [result], "en")
        self.assertIn("TCP connection succeeded.", output)
        self.assertIn("Status: OK", output)


class RendererTests(unittest.TestCase):
    def test_layout_contains_sidebar_and_workspace(self) -> None:
        output = render_layout(
            "Dashboard", ["Dashboard", "System"], 0,
            ["Diagnostic overview", "System details"],
            width=70, height=14, color=False,
        )
        self.assertIn("Dashboard", output)
        self.assertIn("Diagnostic overview", output)
        self.assertIn("F5 Refresh", output)

    def test_layout_enforces_minimum_dimensions(self) -> None:
        output = render_layout("Test", ["One"], 0, [], width=10, height=2, color=False)
        self.assertIn("IRIS", output)

    def test_long_workspace_lines_are_wrapped(self) -> None:
        lines = wrap_content(["network diagnostic information " * 3], 20)
        self.assertGreater(len(lines), 1)
        self.assertTrue(all(len(line) <= 20 for line in lines))

    def test_custom_footer_is_rendered(self) -> None:
        output = render_layout(
            "Обзор", ["Обзор"], 0, [], width=70, height=14,
            color=False, footer="F1 Справка  Q Выход",
        )
        self.assertIn("F1 Справка", output)

    def test_compact_layout_stays_within_small_terminal_bounds(self) -> None:
        output = render_compact_layout(
            "Диагностика", ["Обзор", "Система", "Сеть", "Экспорт"], 2,
            ["A long diagnostic value that must wrap across the narrow terminal."],
            width=20, height=6, color=False,
        )
        lines = output.splitlines()
        self.assertLessEqual(len(lines), 6)
        self.assertTrue(all(len(line) <= 20 for line in lines))
        self.assertIn("> Сеть", output)

    def test_compact_workspace_wraps_content_and_limits_height(self) -> None:
        output = render_compact_layout(
            "System", ["Overview", "System"], 1,
            ["diagnostic-value-" * 5, "Second line"],
            width=16, height=5, focused="workspace", color=False,
        )
        lines = output.splitlines()
        self.assertLessEqual(len(lines), 5)
        self.assertTrue(all(len(line) <= 16 for line in lines))
        self.assertIn("diagnostic", output)

    def test_compact_layout_handles_extremely_small_dimensions(self) -> None:
        output = render_compact_layout(
            "IRIS", ["Overview"], 0, [], width=1, height=2, color=False,
        )
        self.assertLessEqual(len(output.splitlines()), 2)
        self.assertTrue(all(len(line) <= 1 for line in output.splitlines()))


if __name__ == "__main__":
    unittest.main()
