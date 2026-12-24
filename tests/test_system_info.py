"""Tests for the system information diagnostic module."""

import unittest

from iris.core.result import DiagnosticResult, Status
from iris.modules.system_info import collect_system_info


class SystemInfoTests(unittest.TestCase):
    def test_collect_system_info_returns_successful_result(self) -> None:
        result = collect_system_info()

        self.assertIsInstance(result, DiagnosticResult)
        self.assertEqual(result.module, "system_info")
        self.assertEqual(result.status, Status.OK)
        self.assertIn("hostname", result.details)
        self.assertIn("os_name", result.details)
        self.assertIn("architecture", result.details)
        self.assertIn("python_version", result.details)
        self.assertIn("logical_cpu_count", result.details)
        self.assertIn("memory", result.details)
        self.assertIn("system_disk", result.details)
        self.assertIn("total_bytes", result.details["memory"])
        self.assertIn("free_bytes", result.details["system_disk"])

    def test_capacity_values_are_non_negative_or_unavailable(self) -> None:
        result = collect_system_info()
        for section, keys in (
            ("memory", ("total_bytes", "available_bytes")),
            ("system_disk", ("total_bytes", "used_bytes", "free_bytes")),
        ):
            for key in keys:
                value = result.details[section][key]
                self.assertTrue(value is None or (isinstance(value, int) and value >= 0))

    def test_details_are_json_compatible(self) -> None:
        result = collect_system_info()

        serialized = result.to_dict()
        self.assertEqual(serialized["module"], "system_info")
        self.assertEqual(serialized["status"], "ok")
        self.assertIsInstance(serialized["details"], dict)


if __name__ == "__main__":
    unittest.main()
