"""Tests for the IRIS application dashboard and report export."""

import json
from pathlib import Path
import tempfile
import unittest

from iris.core.result import DiagnosticResult, Status
from iris.main import _redact_data, export_report, render_dashboard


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

    def test_redaction_masks_nested_local_identifiers(self) -> None:
        source = {
            "hostname": "workstation-01",
            "interfaces": [{
                "address": "192.168.1.25",
                "mac_address": "aa:bb:cc:dd:ee:ff",
                "is_up": True,
            }],
            "gateway": "192.168.1.1",
            "count": 1,
        }
        redacted = _redact_data(source)
        self.assertEqual(redacted["hostname"], "[REDACTED]")
        self.assertEqual(redacted["interfaces"][0]["address"], "[REDACTED]")
        self.assertEqual(redacted["interfaces"][0]["mac_address"], "[REDACTED]")
        self.assertTrue(redacted["interfaces"][0]["is_up"])
        self.assertEqual(redacted["count"], 1)

    def test_redaction_masks_identifiers_inside_free_text(self) -> None:
        source = {
            "hostname": "private-host",
            "interfaces": [{
                "name": "enp3s0",
                "mac_address": "aa:bb:cc:dd:ee:ff",
                "address": "192.168.1.25",
            }],
            "summary": "private-host on enp3s0 uses 192.168.1.25 and aa:bb:cc:dd:ee:ff",
        }
        redacted = _redact_data(source)
        self.assertEqual(redacted["interfaces"][0]["name"], "[REDACTED]")
        self.assertNotIn("private-host", redacted["summary"])
        self.assertNotIn("enp3s0", redacted["summary"])
        self.assertNotIn("192.168.1.25", redacted["summary"])
        self.assertNotIn("aa:bb:cc:dd:ee:ff", redacted["summary"])
        self.assertIn("[REDACTED-MAC]", redacted["summary"])

    def test_json_export_can_redact_local_identifiers(self) -> None:
        results = [DiagnosticResult(
            module="system_info",
            status=Status.OK,
            summary="System details collected.",
            details={"hostname": "private-host", "python_executable": "/home/user/python"},
        )]
        with tempfile.TemporaryDirectory() as directory:
            destination = Path(directory) / "private.json"
            export_report(results, destination, redact=True)
            content = destination.read_text(encoding="utf-8")
            payload = json.loads(content)

        self.assertEqual(payload[0]["details"]["hostname"], "[REDACTED]")
        self.assertNotIn("/home/user/python", content)

    def test_redacted_text_export_stays_plain_text(self) -> None:
        results = [DiagnosticResult(
            module="gateway_check",
            status=Status.OK,
            summary="Default IPv4 gateway: 192.168.1.1",
            details={"gateway": "192.168.1.1"},
        )]
        with tempfile.TemporaryDirectory() as directory:
            destination = Path(directory) / "private.txt"
            export_report(results, destination, redact=True)
            output = destination.read_text(encoding="utf-8")
        self.assertIn("REDACTED DIAGNOSTIC REPORT", output)
        self.assertIn("[REDACTED-IP]", output)
        self.assertNotIn("192.168.1.1", output)

    def test_unknown_export_extension_is_rejected(self) -> None:
        with tempfile.TemporaryDirectory() as directory:
            destination = Path(directory) / "report.csv"
            with self.assertRaises(ValueError):
                export_report(self.results, destination)


if __name__ == "__main__":
    unittest.main()
