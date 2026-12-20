"""Read-only network interface enumeration using the Python standard library."""

import socket

from iris.core.result import DiagnosticResult, Status


def _is_loopback_name(name: str) -> bool:
    """Return whether an interface name conventionally identifies loopback."""
    normalized = name.casefold()
    return normalized == "lo" or normalized.startswith("loopback")


def collect_network_interfaces() -> DiagnosticResult:
    """List network interface names and indices.

    The standard library exposes interface names and indices portably, but does
    not provide a cross-platform API for interface addresses or operational
    state. Those fields are intentionally not guessed here.
    """
    raw_interfaces = socket.if_nameindex()
    interfaces = [
        {
            "index": index,
            "name": name,
            "is_loopback": _is_loopback_name(name),
        }
        for index, name in raw_interfaces
    ]

    status = Status.OK if interfaces else Status.INFO
    summary = (
        f"Found {len(interfaces)} network interface(s)."
        if interfaces
        else "No network interfaces were reported by the operating system."
    )

    return DiagnosticResult(
        module="network_interfaces",
        status=status,
        summary=summary,
        details={
            "count": len(interfaces),
            "interfaces": interfaces,
            "capabilities": {
                "names_and_indices": True,
                "addresses": False,
                "operational_state": False,
            },
            "limitations": (
                "The Python standard library does not expose interface "
                "addresses or operational state through one portable API."
            ),
        },
    )
