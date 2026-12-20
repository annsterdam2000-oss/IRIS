"""Tests for network interface enumeration."""

import unittest
from unittest.mock import patch

from iris.core.result import DiagnosticResult, Status
from iris.modules.network_interfaces import collect_network_interfaces


class NetworkInterfacesTests(unittest.TestCase):
    @patch("iris.modules.network_interfaces.socket.if_nameindex")
    def test_collects_interface_names_and_indices(self, mocked_if_nameindex) -> None:
        mocked_if_nameindex.return_value = [
            (1, "lo"),
            (2, "eth0"),
        ]

        result = collect_network_interfaces()

        self.assertIsInstance(result, DiagnosticResult)
        self.assertEqual(result.module, "network_interfaces")
        self.assertEqual(result.status, Status.OK)
        self.assertEqual(result.details["count"], 2)
        self.assertEqual(result.details["interfaces"][0]["name"], "lo")
        self.assertTrue(result.details["interfaces"][0]["is_loopback"])
        self.assertFalse(result.details["interfaces"][1]["is_loopback"])

    @patch("iris.modules.network_interfaces.socket.if_nameindex")
    def test_empty_interface_list_returns_info(self, mocked_if_nameindex) -> None:
        mocked_if_nameindex.return_value = []

        result = collect_network_interfaces()

        self.assertEqual(result.status, Status.INFO)
        self.assertEqual(result.details["count"], 0)

    @patch("iris.modules.network_interfaces.socket.if_nameindex")
    def test_os_error_is_left_for_module_runner(self, mocked_if_nameindex) -> None:
        mocked_if_nameindex.side_effect = OSError("permission or OS error")

        with self.assertRaises(OSError):
            collect_network_interfaces()


if __name__ == "__main__":
    unittest.main()
