"""Tests for the IRIS application dashboard and report export."""

import json
from pathlib import Path
import tempfile
import unittest

from iris.core.result import DiagnosticResult, Status
from iris.main import export_report, render_dashboard


class DashboardTests(unittest.TestCase):
    def setUp(self) -> None:
        self.results = [
            DiagnosticResult(
                module="system_info",
                status=Status.OK,
                summary="Basic system information collected.",
                details={"hostname": "test-host"},
            ),
            DiagnosticResult(
                module="gateway_check",
                status=Status.INFO,
                summary="No default IPv4 gateway was found.",
            ),
        ]

    def test_dashboard_uses_requested_language(self) -> None:
        output = render_dashboard(self.results, language="ru")
        self.assertIn("Обзор диагностики", output)
        self.assertIn("Система", output)
        self.assertIn("Шлюз по умолчанию", output)

    def test_dashboard_hides_details_by_default(self) -> None:
        output = render_dashboard(self.results)
        self.assertNotIn("hostname:", output)

    def test_dashboard_can_show_details(self) -> None:
        output = render_dashboard(self.results, show_details=True)
        self.assertIn("hostname: test-host", output)

    def test_json_export_is_valid(self) -> None:
        with tempfile.TemporaryDirectory() as directory:
            destination = Path(directory) / "report.json"
            export_report(self.results, destination)
            payload = json.loads(destination.read_text(encoding="utf-8"))

        self.assertEqual(len(payload), 2)
        self.assertEqual(payload[0]["module"], "system_info")
        self.assertEqual(payload[0]["status"], "ok")

    def test_text_export_contains_dashboard(self) -> None:
        with tempfile.TemporaryDirectory() as directory:
            destination = Path(directory) / "report.txt"
            export_report(self.results, destination)
            output = destination.read_text(encoding="utf-8")

        self.assertIn("Diagnostic overview", output)
        self.assertIn("hostname: test-host", output)

    def test_unknown_export_extension_is_rejected(self) -> None:
        with tempfile.TemporaryDirectory() as directory:
            destination = Path(directory) / "report.csv"
            with self.assertRaises(ValueError):
                export_report(self.results, destination)


if __name__ == "__main__":
    unittest.main()
