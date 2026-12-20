"""Tests for IRIS terminal interface primitives."""

import unittest

from iris.interface.input import parse_key_sequence
from iris.interface.menu import NavigationMenu
from iris.interface.renderer import render_layout


class KeyParsingTests(unittest.TestCase):
    def test_arrow_and_function_keys(self) -> None:
        self.assertEqual(parse_key_sequence("\\x1b[A"), "UP")
        self.assertEqual(parse_key_sequence("\\x1b[B"), "DOWN")
        self.assertEqual(parse_key_sequence("\\x1bOP"), "F1")
        self.assertEqual(parse_key_sequence("\\x1b[15~"), "F5")

    def test_common_keys(self) -> None:
        self.assertEqual(parse_key_sequence("\\r"), "ENTER")
        self.assertEqual(parse_key_sequence("\\t"), "TAB")
        self.assertEqual(parse_key_sequence("q"), "QUIT")
        self.assertEqual(parse_key_sequence("\\x1b"), "ESC")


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


if __name__ == "__main__":
    unittest.main()
