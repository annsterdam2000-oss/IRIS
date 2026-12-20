"""Read-only DNS configuration inspection and optional name-resolution check."""

import ipaddress
import platform
import re
import socket
import subprocess
from pathlib import Path

from iris.core.result import DiagnosticResult, Status


def _read_resolv_conf(path: Path = Path("/etc/resolv.conf")) -> dict[str, list[str]]:
    """Parse common resolver directives from a resolv.conf-style file."""
    nameservers: list[str] = []
    search_domains: list[str] = []

    for raw_line in path.read_text(encoding="utf-8", errors="replace").splitlines():
        line = raw_line.split("#", 1)[0].split(";", 1)[0].strip()
        if not line:
            continue

        fields = line.split()
        if fields[0] == "nameserver" and len(fields) >= 2:
            try:
                address = str(ipaddress.ip_address(fields[1]))
            except ValueError:
                continue
            if address not in nameservers:
                nameservers.append(address)
        elif fields[0] in ("search", "domain") and len(fields) >= 2:
            for domain in fields[1:]:
                if domain not in search_domains:
                    search_domains.append(domain)

    return {"servers": nameservers, "search_domains": search_domains}


def _read_windows_dns() -> dict[str, list[str]]:
    """Read DNS server entries from the Windows ipconfig output.

    The parser recognizes the English 'DNS Servers' label. On localized
    Windows installations, resolver discovery may return an empty list.
    """
    completed = subprocess.run(
        ("ipconfig", "/all"),
        capture_output=True,
        text=True,
        encoding="utf-8",
        errors="replace",
        timeout=5,
        check=False,
        shell=False,
    )
    if completed.returncode != 0:
        raise RuntimeError(f"ipconfig exited with status {completed.returncode}")

    servers: list[str] = []
    collecting = False
    for line in completed.stdout.splitlines():
        label_match = re.match(r"^\s*DNS Servers?(?:\s*\.)*\s*:\s*(.*?)\s*$", line, re.IGNORECASE)
        if label_match:
            collecting = True
            candidate = label_match.group(1)
        elif collecting and line[:1].isspace():
            candidate = line.strip()
        else:
            collecting = False
            continue

        if candidate:
            try:
                address = str(ipaddress.ip_address(candidate))
            except ValueError:
                continue
            if address not in servers:
                servers.append(address)

    return {"servers": servers, "search_domains": []}


def _resolve_hostname(hostname: str) -> list[dict[str, str | int]]:
    """Resolve a hostname using the operating system's configured resolver."""
    records: list[dict[str, str | int]] = []
    seen: set[tuple[int, str]] = set()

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
        if key in seen:
            continue
        seen.add(key)
        records.append({
            "address": address,
            "version": 4 if family == socket.AF_INET else 6,
        })

    return records


def collect_dns_info(hostname: str | None = None) -> DiagnosticResult:
    """Inspect configured DNS servers and optionally resolve a hostname.

    Name resolution is only attempted when the caller explicitly supplies a
    hostname, so collecting configuration alone does not require internet access.
    """
    system = platform.system()

    try:
        if system in ("Linux", "Darwin"):
            config = _read_resolv_conf()
            source = "/etc/resolv.conf"
        elif system == "Windows":
            config = _read_windows_dns()
            source = "ipconfig /all"
        else:
            return DiagnosticResult(
                module="dns_check",
                status=Status.WARNING,
                summary=f"DNS configuration discovery is not implemented for {system or 'this platform'}.",
                details={"platform": system, "servers": []},
            )
    except (OSError, RuntimeError, subprocess.SubprocessError) as exc:
        return DiagnosticResult(
            module="dns_check",
            status=Status.ERROR,
            summary="Could not read DNS configuration.",
            details={"platform": system},
            error=f"{type(exc).__name__}: {exc}",
        )

    details: dict[str, object] = {
        "platform": system,
        "servers": config["servers"],
        "search_domains": config["search_domains"],
        "source": source,
    }

    if hostname is not None:
        details["query"] = {"hostname": hostname}
        try:
            records = _resolve_hostname(hostname)
            details["query"] = {
                "hostname": hostname,
                "success": bool(records),
                "addresses": records,
            }
        except socket.gaierror as exc:
            details["query"] = {
                "hostname": hostname,
                "success": False,
                "addresses": [],
                "error": str(exc),
            }

    server_count = len(config["servers"])
    status = Status.OK if server_count else Status.INFO
    summary = (
        f"Found {server_count} configured DNS server(s)."
        if server_count
        else "No DNS servers were found in the detected configuration."
    )

    query_result = details.get("query")
    if isinstance(query_result, dict) and query_result.get("success") is False:
        status = Status.WARNING
        summary += f" Resolution failed for {hostname!r}."

    return DiagnosticResult(
        module="dns_check",
        status=status,
        summary=summary,
        details=details,
    )
