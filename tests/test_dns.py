"""Tests for DNS configuration inspection and name resolution."""

import socket
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from iris.core.result import Status
from iris.modules.dns import (
    _read_resolv_conf,
    _read_windows_dns,
    collect_dns_info,
)


class DNSConfigTests(unittest.TestCase):
    def test_parses_resolv_conf_and_deduplicates_servers(self) -> None:
        with tempfile.TemporaryDirectory() as directory:
            config_path = Path(directory) / "resolv.conf"
            config_path.write_text(
                "nameserver 1.1.1.1\n"
                "nameserver 2606:4700:4700::1111\n"
                "nameserver 1.1.1.1\n"
                "search example.test internal.test\n"
                "# nameserver 9.9.9.9\n",
                encoding="utf-8",
            )

            result = _read_resolv_conf(config_path)

        self.assertEqual(result["servers"], ["1.1.1.1", "2606:4700:4700::1111"])
        self.assertEqual(result["search_domains"], ["example.test", "internal.test"])

    @patch("iris.modules.dns.subprocess.run")
    def test_parses_windows_dns_servers(self, mock_run) -> None:
        mock_run.return_value.returncode = 0
        mock_run.return_value.stdout = (
            "   DNS Servers . . . . . . . . . . : 192.168.1.1\n"
            "                                       2001:db8::1\n"
            "   NetBIOS over Tcpip. . . . . . . . : Enabled\n"
        )

        result = _read_windows_dns()

        self.assertEqual(result["servers"], ["192.168.1.1", "2001:db8::1"])
        self.assertEqual(mock_run.call_args.args[0], ("ipconfig", "/all"))

    @patch("iris.modules.dns._read_resolv_conf")
    @patch("iris.modules.dns.platform.system", return_value="Linux")
    def test_collects_configuration_without_network_query(
        self, _mock_system, mock_read_config
    ) -> None:
        mock_read_config.return_value = {
            "servers": ["192.168.1.1"],
            "search_domains": ["home.test"],
        }

        result = collect_dns_info()

        self.assertEqual(result.status, Status.OK)
        self.assertEqual(result.details["servers"], ["192.168.1.1"])
        self.assertNotIn("query", result.details)

    @patch("iris.modules.dns._resolve_hostname", return_value=[
        {"address": "203.0.113.10", "version": 4}
    ])
    @patch("iris.modules.dns._read_resolv_conf", return_value={
        "servers": ["1.1.1.1"],
        "search_domains": [],
    })
    @patch("iris.modules.dns.platform.system", return_value="Linux")
    def test_optional_hostname_resolution(
        self, _mock_system, _mock_config, mock_resolve
    ) -> None:
        result = collect_dns_info("example.test")

        mock_resolve.assert_called_once_with("example.test")
        self.assertTrue(result.details["query"]["success"])
        self.assertEqual(result.details["query"]["addresses"][0]["version"], 4)

    @patch("iris.modules.dns._resolve_hostname", side_effect=socket.gaierror("not found"))
    @patch("iris.modules.dns._read_resolv_conf", return_value={
        "servers": ["1.1.1.1"],
        "search_domains": [],
    })
    @patch("iris.modules.dns.platform.system", return_value="Linux")
    def test_failed_resolution_returns_warning(
        self, _mock_system, _mock_config, _mock_resolve
    ) -> None:
        result = collect_dns_info("missing.example.test")

        self.assertEqual(result.status, Status.WARNING)
        self.assertFalse(result.details["query"]["success"])


if __name__ == "__main__":
    unittest.main()
