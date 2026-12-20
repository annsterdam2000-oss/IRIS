"""Tests for cross-platform network interface discovery."""

import unittest
from unittest.mock import patch

from iris.core.result import DiagnosticResult, Status
from iris.modules.network_interfaces import (
    _parse_ifconfig,
    _parse_ip_json,
    _parse_windows_json,
    collect_network_interfaces,
)


class NetworkInterfacesTests(unittest.TestCase):
    @patch("iris.modules.network_interfaces._discover_platform_details")
    @patch("iris.modules.network_interfaces.socket.if_nameindex")
    def test_collects_interfaces_and_platform_details(self, mocked_names, mocked_details) -> None:
        mocked_names.return_value = [(1, "lo"), (2, "eth0")]
        mocked_details.return_value = ({
            "eth0": {
                "addresses": [{"family": "IPv4", "address": "192.0.2.10", "prefix_length": 24, "scope": "global"}],
                "mac_address": "00:11:22:33:44:55",
                "operational_state": "up",
                "is_up": True,
            }
        }, "test source", None)

        result = collect_network_interfaces()

        self.assertIsInstance(result, DiagnosticResult)
        self.assertEqual(result.module, "network_interfaces")
        self.assertEqual(result.status, Status.OK)
        self.assertEqual(result.details["count"], 2)
        self.assertTrue(result.details["interfaces"][0]["is_loopback"])
        self.assertEqual(result.details["interfaces"][1]["addresses"][0]["address"], "192.0.2.10")
        self.assertEqual(result.details["interfaces"][1]["mac_address"], "00:11:22:33:44:55")

    @patch("iris.modules.network_interfaces._discover_platform_details")
    @patch("iris.modules.network_interfaces.socket.if_nameindex", return_value=[(1, "eth0")])
    def test_missing_platform_data_is_reported_without_losing_names(self, mocked_names, mocked_details) -> None:
        mocked_details.return_value = ({}, "socket.if_nameindex", "tool unavailable")
        result = collect_network_interfaces()
        self.assertEqual(result.status, Status.INFO)
        self.assertEqual(result.details["interfaces"][0]["name"], "eth0")
        self.assertEqual(result.details["limitations"], "tool unavailable")

    @patch("iris.modules.network_interfaces.socket.if_nameindex", return_value=[])
    @patch("iris.modules.network_interfaces._discover_platform_details", return_value=({}, "socket.if_nameindex", None))
    def test_empty_interface_list_returns_info(self, mocked_details, mocked_names) -> None:
        result = collect_network_interfaces()
        self.assertEqual(result.status, Status.INFO)
        self.assertEqual(result.details["count"], 0)

    @patch("iris.modules.network_interfaces.socket.if_nameindex", side_effect=OSError("OS error"))
    def test_name_enumeration_error_is_left_for_module_runner(self, mocked_names) -> None:
        with self.assertRaises(OSError):
            collect_network_interfaces()

    def test_linux_ip_json_parser(self) -> None:
        result = _parse_ip_json('[{"ifname":"eth0","flags":["BROADCAST","UP"],"operstate":"UP","address":"aa:bb","addr_info":[{"family":"inet","local":"192.0.2.5","prefixlen":24,"scope":"global"},{"family":"inet6","local":"2001:db8::5","prefixlen":64,"scope":"global"}]}]')
        self.assertEqual(result["eth0"]["operational_state"], "UP")
        self.assertTrue(result["eth0"]["is_up"])
        self.assertEqual([item["family"] for item in result["eth0"]["addresses"]], ["IPv4", "IPv6"])

    def test_ifconfig_parser(self) -> None:
        output = "en0: flags=8863<UP,BROADCAST> mtu 1500\n\tether aa:bb:cc:dd:ee:ff\n\tinet 192.0.2.8 netmask 0xffffff00\n\tinet6 2001:db8::8 prefixlen 64\n\tstatus: active\n"
        result = _parse_ifconfig(output)
        self.assertTrue(result["en0"]["is_up"])
        self.assertEqual(result["en0"]["mac_address"], "aa:bb:cc:dd:ee:ff")
        self.assertEqual(result["en0"]["operational_state"], "active")
        self.assertEqual(len(result["en0"]["addresses"]), 2)

    def test_windows_json_parser(self) -> None:
        output = '{"adapters":[{"Name":"Ethernet","InterfaceIndex":7,"Status":"Up","MacAddress":"aa-bb"}],"addresses":[{"InterfaceIndex":7,"AddressFamily":2,"IPAddress":"192.0.2.9","PrefixLength":24},{"InterfaceIndex":7,"AddressFamily":23,"IPAddress":"2001:db8::9","PrefixLength":64}]}'
        result = _parse_windows_json(output)
        self.assertTrue(result["Ethernet"]["is_up"])
        self.assertEqual(result["Ethernet"]["mac_address"], "aa-bb")
        self.assertEqual([item["family"] for item in result["Ethernet"]["addresses"]], ["IPv4", "IPv6"])


if __name__ == "__main__":
    unittest.main()
