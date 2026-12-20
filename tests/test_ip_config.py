"""Tests for IP configuration collection."""

import socket
import unittest
from unittest.mock import patch

from iris.core.result import DiagnosticResult, Status
from iris.modules.ip_config import collect_ip_config


class IPConfigTests(unittest.TestCase):
    @patch("iris.modules.ip_config.socket.gethostname", return_value="test-host")
    @patch("iris.modules.ip_config.socket.getaddrinfo")
    def test_collects_and_groups_ipv4_and_ipv6(self, mocked_getaddrinfo, _mocked_hostname) -> None:
        mocked_getaddrinfo.return_value = [
            (socket.AF_INET, socket.SOCK_STREAM, 6, "", ("192.168.1.20", 0)),
            (socket.AF_INET6, socket.SOCK_STREAM, 6, "", ("2001:db8::10", 0, 0, 0)),
            (socket.AF_INET, socket.SOCK_STREAM, 6, "", ("192.168.1.20", 0)),
        ]

        result = collect_ip_config()

        self.assertIsInstance(result, DiagnosticResult)
        self.assertEqual(result.module, "ip_config")
        self.assertEqual(result.status, Status.OK)
        self.assertEqual(result.details["hostname"], "test-host")
        self.assertEqual(result.details["count"], 2)
        self.assertEqual(len(result.details["ipv4"]), 1)
        self.assertEqual(len(result.details["ipv6"]), 1)
        self.assertTrue(result.details["ipv4"][0]["is_private"])

    @patch("iris.modules.ip_config.socket.gethostname", return_value="test-host")
    @patch("iris.modules.ip_config.socket.getaddrinfo", return_value=[])
    def test_no_addresses_returns_info(self, _mocked_getaddrinfo, _mocked_hostname) -> None:
        result = collect_ip_config()

        self.assertEqual(result.status, Status.INFO)
        self.assertEqual(result.details["count"], 0)

    @patch("iris.modules.ip_config.socket.gethostname", return_value="test-host")
    @patch(
        "iris.modules.ip_config.socket.getaddrinfo",
        side_effect=socket.gaierror("name resolution failed"),
    )
    def test_resolution_error_is_left_for_module_runner(
        self, _mocked_getaddrinfo, _mocked_hostname
    ) -> None:
        with self.assertRaises(socket.gaierror):
            collect_ip_config()


if __name__ == "__main__":
    unittest.main()
