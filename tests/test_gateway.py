"""Tests for default gateway discovery."""

import unittest
from unittest.mock import patch

from iris.core.result import Status
from iris.modules.gateway import (
    _gateway_from_linux_proc,
    _gateway_from_macos,
    _gateway_from_windows,
    collect_gateway_info,
)


class GatewayTests(unittest.TestCase):
    @patch("iris.modules.gateway.Path.read_text")
    @patch("iris.modules.gateway.Path.is_file", return_value=True)
    def test_linux_default_route_is_decoded(self, _mock_is_file, mock_read_text) -> None:
        mock_read_text.return_value = (
            "Iface Destination Gateway Flags RefCnt Use Metric Mask\n"
            "eth0 00000000 0101A8C0 0003 0 0 100 00000000\n"
        )

        self.assertEqual(_gateway_from_linux_proc(), "192.168.1.1")

    @patch("iris.modules.gateway._run_read_only_command")
    def test_windows_default_route_is_parsed(self, mock_command) -> None:
        mock_command.return_value = (
            "Network Destination Netmask Gateway Interface Metric\n"
            "0.0.0.0 0.0.0.0 192.168.0.1 192.168.0.20 25\n"
        )

        self.assertEqual(_gateway_from_windows(), "192.168.0.1")

    @patch("iris.modules.gateway._run_read_only_command")
    def test_macos_default_route_is_parsed(self, mock_command) -> None:
        mock_command.return_value = "   gateway: 10.0.0.1\n"

        self.assertEqual(_gateway_from_macos(), "10.0.0.1")

    @patch("iris.modules.gateway.platform.system", return_value="Plan9")
    def test_unsupported_platform_returns_warning(self, _mock_system) -> None:
        result = collect_gateway_info()

        self.assertEqual(result.status, Status.WARNING)
        self.assertIsNone(result.details["gateway"])

    @patch("iris.modules.gateway._gateway_from_linux_proc", return_value=None)
    @patch("iris.modules.gateway.platform.system", return_value="Linux")
    def test_missing_gateway_returns_info(self, _mock_system, _mock_gateway) -> None:
        result = collect_gateway_info()

        self.assertEqual(result.status, Status.INFO)
        self.assertIsNone(result.details["gateway"])


if __name__ == "__main__":
    unittest.main()
