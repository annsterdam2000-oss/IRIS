"""Read-only collection of host IP address information."""

import ipaddress
import socket

from iris.core.result import DiagnosticResult, Status


def _describe_address(address: str, family: int) -> dict[str, str | int | bool]:
    """Build a JSON-compatible description of an IP address."""
    parsed = ipaddress.ip_address(address)
    return {
        "address": str(parsed),
        "version": parsed.version,
        "family": "IPv4" if family == socket.AF_INET else "IPv6",
        "is_loopback": parsed.is_loopback,
        "is_private": parsed.is_private,
        "is_link_local": parsed.is_link_local,
    }


def collect_ip_config() -> DiagnosticResult:
    """Collect IP addresses returned for the local hostname.

    This is a portable hostname-based view, not a complete per-interface
    configuration dump. Some operating systems do not publish every adapter
    address through hostname resolution.
    """
    hostname = socket.gethostname()
    discovered: dict[tuple[int, str], dict[str, str | int | bool]] = {}

    for family, _socktype, _protocol, _canonname, sockaddr in socket.getaddrinfo(
        hostname,
        None,
        family=socket.AF_UNSPEC,
        type=socket.SOCK_STREAM,
    ):
        if family not in (socket.AF_INET, socket.AF_INET6):
            continue

        address = sockaddr[0]
        key = (family, address)
        if key not in discovered:
            discovered[key] = _describe_address(address, family)

    addresses = sorted(
        discovered.values(),
        key=lambda item: (int(item["version"]), str(item["address"])),
    )
    ipv4 = [item for item in addresses if item["version"] == 4]
    ipv6 = [item for item in addresses if item["version"] == 6]

    status = Status.OK if addresses else Status.INFO
    summary = (
        f"Found {len(ipv4)} IPv4 and {len(ipv6)} IPv6 address(es) for the local hostname."
        if addresses
        else "No IP addresses were returned for the local hostname."
    )

    return DiagnosticResult(
        module="ip_config",
        status=status,
        summary=summary,
        details={
            "hostname": hostname,
            "count": len(addresses),
            "ipv4": ipv4,
            "ipv6": ipv6,
            "addresses": addresses,
            "source": "socket.getaddrinfo(hostname)",
            "limitations": (
                "This is hostname-based resolution and may not include every "
                "address assigned to every network interface."
            ),
        },
    )
