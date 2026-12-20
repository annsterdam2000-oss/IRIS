"""Basic, read-only connectivity checks using the Python standard library."""

import socket
import time

from iris.core.result import DiagnosticResult, Status


def _validate_target(hostname: str, port: int) -> None:
    """Validate a single host/port target before attempting a connection."""
    if not hostname or hostname.strip() != hostname or any(char.isspace() for char in hostname):
        raise ValueError("hostname must be a non-empty value without whitespace")
    if not 1 <= port <= 65535:
        raise ValueError("port must be between 1 and 65535")


def collect_connectivity_info(
    hostname: str = "example.com",
    port: int = 443,
    timeout: float = 3.0,
) -> DiagnosticResult:
    """Check DNS resolution and one TCP connection to a single target.

    The check performs no port scanning and sends no application data. It only
    resolves the supplied hostname and attempts one TCP handshake per resolved
    address until a connection succeeds.
    """
    _validate_target(hostname, port)
    if timeout <= 0:
        raise ValueError("timeout must be greater than zero")

    started = time.monotonic()
    try:
        resolved = socket.getaddrinfo(
            hostname,
            port,
            family=socket.AF_UNSPEC,
            type=socket.SOCK_STREAM,
        )
    except socket.gaierror as exc:
        elapsed_ms = round((time.monotonic() - started) * 1000, 2)
        return DiagnosticResult(
            module="connectivity",
            status=Status.ERROR,
            summary=f"DNS resolution failed for {hostname}.",
            details={
                "hostname": hostname,
                "port": port,
                "dns_resolved": False,
                "tcp_connected": False,
                "elapsed_ms": elapsed_ms,
            },
            error=f"{type(exc).__name__}: {exc}",
        )

    addresses: list[str] = []
    seen: set[tuple[int, str]] = set()
    for family, _socktype, _protocol, _canonname, sockaddr in resolved:
        if family not in (socket.AF_INET, socket.AF_INET6):
            continue
        key = (family, sockaddr[0])
        if key not in seen:
            seen.add(key)
            addresses.append(sockaddr[0])

    if not addresses:
        elapsed_ms = round((time.monotonic() - started) * 1000, 2)
        return DiagnosticResult(
            module="connectivity",
            status=Status.ERROR,
            summary=f"No usable IP addresses were returned for {hostname}.",
            details={
                "hostname": hostname,
                "port": port,
                "dns_resolved": True,
                "addresses": [],
                "tcp_connected": False,
                "elapsed_ms": elapsed_ms,
            },
        )

    last_error: OSError | None = None
    connected_address: str | None = None
    for family, _socktype, protocol, _canonname, sockaddr in resolved:
        if family not in (socket.AF_INET, socket.AF_INET6):
            continue
        try:
            with socket.socket(family, socket.SOCK_STREAM, protocol) as connection:
                connection.settimeout(timeout)
                connection.connect(sockaddr)
            connected_address = sockaddr[0]
            break
        except OSError as exc:
            last_error = exc

    elapsed_ms = round((time.monotonic() - started) * 1000, 2)
    connected = connected_address is not None

    return DiagnosticResult(
        module="connectivity",
        status=Status.OK if connected else Status.WARNING,
        summary=(
            f"TCP connection to {hostname}:{port} succeeded."
            if connected
            else f"DNS succeeded, but TCP connection to {hostname}:{port} failed."
        ),
        details={
            "hostname": hostname,
            "port": port,
            "dns_resolved": True,
            "addresses": addresses,
            "tcp_connected": connected,
            "connected_address": connected_address,
            "elapsed_ms": elapsed_ms,
            "timeout_seconds": timeout,
        },
        error=(
            f"{type(last_error).__name__}: {last_error}"
            if last_error is not None and not connected
            else None
        ),
    )
