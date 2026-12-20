"""Read-only default IPv4 gateway discovery for supported desktop platforms."""

import ipaddress
import platform
import re
import subprocess
from pathlib import Path

from iris.core.result import DiagnosticResult, Status


def _gateway_from_linux_proc() -> str | None:
    """Read the Linux IPv4 route table from procfs."""
    route_file = Path("/proc/net/route")
    if not route_file.is_file():
        return None

    lines = route_file.read_text(encoding="ascii").splitlines()
    for line in lines[1:]:
        fields = line.split()
        if len(fields) < 4:
            continue

        interface, destination, gateway, flags = fields[:4]
        try:
            is_default = int(destination, 16) == 0
            is_up = bool(int(flags, 16) & 0x1)
            gateway_value = int(gateway, 16)
        except ValueError:
            continue

        if is_default and is_up and gateway_value:
            packed = gateway_value.to_bytes(4, byteorder="little")
            return str(ipaddress.IPv4Address(packed))

    return None


def _run_read_only_command(*args: str) -> str:
    """Run a bounded, non-shell system query and return its standard output."""
    completed = subprocess.run(
        args,
        capture_output=True,
        text=True,
        encoding="utf-8",
        errors="replace",
        timeout=5,
        check=False,
        shell=False,
    )
    if completed.returncode != 0:
        raise RuntimeError(
            f"Command {' '.join(args)!r} exited with status {completed.returncode}"
        )
    return completed.stdout


def _gateway_from_windows() -> str | None:
    output = _run_read_only_command("route", "print", "-4")
    for line in output.splitlines():
        fields = line.split()
        if len(fields) < 5:
            continue
        if fields[0] == "0.0.0.0" and fields[1] == "0.0.0.0":
            candidate = fields[2]
            try:
                address = ipaddress.IPv4Address(candidate)
            except ipaddress.AddressValueError:
                continue
            if not address.is_unspecified:
                return str(address)
    return None


def _gateway_from_macos() -> str | None:
    output = _run_read_only_command("route", "-n", "get", "default")
    match = re.search(r"^\s*gateway:\s*(\S+)\s*$", output, re.MULTILINE)
    if not match:
        return None

    try:
        return str(ipaddress.IPv4Address(match.group(1)))
    except ipaddress.AddressValueError:
        return None


def collect_gateway_info() -> DiagnosticResult:
    """Discover the default IPv4 gateway without changing network settings."""
    system = platform.system()

    try:
        if system == "Linux":
            gateway = _gateway_from_linux_proc()
            source = "/proc/net/route"
        elif system == "Windows":
            gateway = _gateway_from_windows()
            source = "route print -4"
        elif system == "Darwin":
            gateway = _gateway_from_macos()
            source = "route -n get default"
        else:
            return DiagnosticResult(
                module="gateway_check",
                status=Status.WARNING,
                summary=f"Gateway discovery is not implemented for {system or 'this platform'}.",
                details={"platform": system, "gateway": None},
            )
    except (OSError, RuntimeError, subprocess.SubprocessError) as exc:
        return DiagnosticResult(
            module="gateway_check",
            status=Status.ERROR,
            summary="Could not read the default gateway.",
            details={"platform": system},
            error=f"{type(exc).__name__}: {exc}",
        )

    if gateway is None:
        return DiagnosticResult(
            module="gateway_check",
            status=Status.INFO,
            summary="No default IPv4 gateway was found.",
            details={"platform": system, "gateway": None, "source": source},
        )

    return DiagnosticResult(
        module="gateway_check",
        status=Status.OK,
        summary=f"Default IPv4 gateway: {gateway}",
        details={
            "platform": system,
            "gateway": gateway,
            "ip_version": 4,
            "source": source,
        },
    )
