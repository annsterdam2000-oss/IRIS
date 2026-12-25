"""Tests for the system information diagnostic module."""

import unittest
from unittest.mock import patch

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
        self.assertIn("availability", result.details)
        self.assertIn("memory", result.details["availability"])
        self.assertIn("system_disk", result.details["availability"])

    def test_capacity_values_are_non_negative_or_unavailable(self) -> None:
        result = collect_system_info()
        for section, keys in (
            ("memory", ("total_bytes", "available_bytes")),
            ("system_disk", ("total_bytes", "used_bytes", "free_bytes")),
        ):
            for key in keys:
                value = result.details[section][key]
                self.assertTrue(value is None or (isinstance(value, int) and value >= 0))

    @patch("iris.modules.system_info.os.cpu_count", return_value=None)
    @patch("iris.modules.system_info._disk_info", return_value={
        "volume": None, "total_bytes": None, "used_bytes": None, "free_bytes": None,
    })
    @patch("iris.modules.system_info._memory_info", return_value={
        "total_bytes": None, "available_bytes": None,
    })
    def test_unavailable_fields_include_reasons(self, mocked_memory, mocked_disk, mocked_cpu) -> None:
        result = collect_system_info()

        self.assertEqual(result.status, Status.WARNING)
        availability = result.details["availability"]
        for field in ("memory", "system_disk", "logical_cpu_count"):
            self.assertFalse(availability[field]["available"])
            self.assertTrue(availability[field]["reason"])

    def test_details_are_json_compatible(self) -> None:
        result = collect_system_info()

        serialized = result.to_dict()
        self.assertEqual(serialized["module"], "system_info")
        self.assertEqual(serialized["status"], "ok")
        self.assertIsInstance(serialized["details"], dict)


if __name__ == "__main__":
    unittest.main()
