"""Tests for basic connectivity diagnostics."""

import socket
import unittest
from unittest.mock import MagicMock, patch

from iris.core.result import Status
from iris.modules.connectivity import collect_connectivity_info


class ConnectivityTests(unittest.TestCase):
    @patch("iris.modules.connectivity.socket.socket")
    @patch("iris.modules.connectivity.socket.getaddrinfo")
    def test_dns_and_tcp_connection_succeed(self, mock_getaddrinfo, mock_socket) -> None:
        mock_getaddrinfo.return_value = [
            (socket.AF_INET, socket.SOCK_STREAM, 6, "", ("203.0.113.10", 443))
        ]
        connection = MagicMock()
        mock_socket.return_value.__enter__.return_value = connection

        result = collect_connectivity_info("example.test")

        self.assertEqual(result.status, Status.OK)
        self.assertTrue(result.details["dns_resolved"])
        self.assertTrue(result.details["tcp_connected"])
        self.assertEqual(result.details["connected_address"], "203.0.113.10")
        connection.connect.assert_called_once_with(("203.0.113.10", 443))
        mock_socket.return_value.__exit__.assert_called_once()

    @patch("iris.modules.connectivity.socket.socket")
    @patch("iris.modules.connectivity.socket.getaddrinfo")
    def test_tcp_failure_after_dns_success_returns_warning(
        self, mock_getaddrinfo, mock_socket
    ) -> None:
        mock_getaddrinfo.return_value = [
            (socket.AF_INET, socket.SOCK_STREAM, 6, "", ("203.0.113.10", 443))
        ]
        connection = MagicMock()
        connection.connect.side_effect = TimeoutError("timed out")
        mock_socket.return_value.__enter__.return_value = connection

        result = collect_connectivity_info("example.test")

        self.assertEqual(result.status, Status.WARNING)
        self.assertTrue(result.details["dns_resolved"])
        self.assertFalse(result.details["tcp_connected"])
        self.assertIn("TimeoutError", result.error)

    @patch(
        "iris.modules.connectivity.socket.getaddrinfo",
        side_effect=socket.gaierror("name resolution failed"),
    )
    def test_dns_failure_returns_error(self, _mock_getaddrinfo) -> None:
        result = collect_connectivity_info("missing.example.test")

        self.assertEqual(result.status, Status.ERROR)
        self.assertFalse(result.details["dns_resolved"])
        self.assertFalse(result.details["tcp_connected"])

    def test_invalid_port_is_rejected(self) -> None:
        with self.assertRaises(ValueError):
            collect_connectivity_info("example.test", port=70000)

    def test_invalid_hostname_is_rejected(self) -> None:
        with self.assertRaises(ValueError):
            collect_connectivity_info("bad host")


if __name__ == "__main__":
    unittest.main()
