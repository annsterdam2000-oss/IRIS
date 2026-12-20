"""Read-only network interface discovery using platform-native tools."""

import json
import platform
import re
import shutil
import socket
import subprocess

from iris.core.result import DiagnosticResult, Status

_COMMAND_TIMEOUT = 5


def _is_loopback_name(name: str) -> bool:
    normalized = name.casefold()
    return normalized == "lo" or normalized.startswith("loopback")


def _run_command(command: list[str]) -> str:
    completed = subprocess.run(
        command, capture_output=True, text=True, timeout=_COMMAND_TIMEOUT,
        check=False, shell=False,
    )
    if completed.returncode != 0:
        raise OSError(completed.stderr.strip() or f"Command exited with {completed.returncode}.")
    return completed.stdout


def _parse_ip_json(output: str) -> dict[str, dict]:
    parsed = json.loads(output)
    interfaces = {}
    for item in parsed:
        name = item.get("ifname")
        if not name:
            continue
        addresses = []
        for address in item.get("addr_info", []):
            local = address.get("local")
            if local:
                family = address.get("family", "")
                addresses.append({
                    "family": "IPv4" if family == "inet" else "IPv6" if family == "inet6" else family,
                    "address": local,
                    "prefix_length": address.get("prefixlen"),
                    "scope": address.get("scope"),
                })
        interfaces[name] = {
            "addresses": addresses,
            "mac_address": item.get("address"),
            "operational_state": item.get("operstate"),
            "is_up": "UP" in item.get("flags", []),
        }
    return interfaces


def _parse_ifconfig(output: str) -> dict[str, dict]:
    interfaces = {}
    current = None
    for line in output.splitlines():
        if line and not line[0].isspace() and ":" in line:
            name = line.split(":", 1)[0].split()[0]
            current = {
                "addresses": [], "mac_address": None,
                "operational_state": None,
                "is_up": bool(re.search(r"<[^>]*\bUP\b", line)),
            }
            interfaces[name] = current
            continue
        if current is None:
            continue
        stripped = line.strip()
        if stripped.startswith(("inet ", "inet6 ")):
            parts = stripped.split()
            family = "IPv4" if parts[0] == "inet" else "IPv6"
            address = parts[1] if len(parts) > 1 else None
            prefix = None
            if "prefixlen" in parts:
                try:
                    prefix = int(parts[parts.index("prefixlen") + 1])
                except (ValueError, IndexError):
                    pass
            elif "netmask" in parts:
                mask = parts[parts.index("netmask") + 1]
                try:
                    prefix = int(mask, 16).bit_count() if mask.startswith("0x") else None
                except ValueError:
                    pass
            if address:
                current["addresses"].append({
                    "family": family, "address": address.split("%", 1)[0],
                    "prefix_length": prefix, "scope": None,
                })
        elif stripped.startswith("ether "):
            current["mac_address"] = stripped.split()[1]
        elif stripped.startswith("status:"):
            current["operational_state"] = stripped.partition(":")[2].strip().lower()
    return interfaces


def _parse_windows_json(output: str) -> dict[str, dict]:
    payload = json.loads(output)
    adapters = payload.get("adapters", [])
    addresses = payload.get("addresses", [])
    if isinstance(adapters, dict):
        adapters = [adapters]
    if isinstance(addresses, dict):
        addresses = [addresses]
    interfaces = {}
    by_index = {}
    for adapter in adapters:
        name = adapter.get("Name")
        index = adapter.get("InterfaceIndex")
        if not name:
            continue
        status = adapter.get("Status")
        interfaces[name] = {
            "addresses": [], "mac_address": adapter.get("MacAddress"),
            "operational_state": status,
            "is_up": str(status or "").casefold() == "up",
        }
        if index is not None:
            by_index[int(index)] = name
    for address in addresses:
        name = by_index.get(address.get("InterfaceIndex"))
        ip = address.get("IPAddress")
        if name and ip:
            interfaces[name]["addresses"].append({
                "family": "IPv4" if str(address.get("AddressFamily", "")).casefold() in {"2", "ipv4"} else "IPv6",
                "address": ip, "prefix_length": address.get("PrefixLength"),
                "scope": None,
            })
    return interfaces


def _discover_platform_details() -> tuple[dict[str, dict], str, str | None]:
    system = platform.system()
    if system == "Linux":
        executable = shutil.which("ip")
        if not executable:
            return {}, "socket.if_nameindex", "The 'ip' utility is unavailable; addresses and state were not collected."
        return _parse_ip_json(_run_command([executable, "-j", "address", "show"])), "ip -j address", None
    if system == "Darwin":
        executable = shutil.which("ifconfig")
        if not executable:
            return {}, "socket.if_nameindex", "The 'ifconfig' utility is unavailable; addresses and state were not collected."
        return _parse_ifconfig(_run_command([executable, "-a"])), "ifconfig -a", None
    if system == "Windows":
        executable = shutil.which("powershell") or shutil.which("pwsh")
        if not executable:
            return {}, "socket.if_nameindex", "PowerShell is unavailable; addresses and state were not collected."
        script = (
            "$a = @(Get-NetAdapter | Select-Object Name,InterfaceIndex,Status,MacAddress); "
            "$i = @(Get-NetIPAddress -ErrorAction SilentlyContinue | "
            "Select-Object InterfaceIndex,AddressFamily,IPAddress,PrefixLength); "
            "@{adapters=$a;addresses=$i} | ConvertTo-Json -Depth 4 -Compress"
        )
        output = _run_command([executable, "-NoProfile", "-NonInteractive", "-Command", script])
        return _parse_windows_json(output), "PowerShell NetAdapter/NetIPAddress", None
    return {}, "socket.if_nameindex", f"Per-interface details are not implemented for {system or 'this platform'}."


def collect_network_interfaces() -> DiagnosticResult:
    """List interfaces and enrich them with addresses and state where supported."""
    raw_interfaces = socket.if_nameindex()
    platform_details = {}
    source = "socket.if_nameindex"
    limitation = None
    try:
        platform_details, source, limitation = _discover_platform_details()
    except (OSError, ValueError, json.JSONDecodeError, subprocess.TimeoutExpired) as exc:
        limitation = f"Per-interface details could not be collected: {exc}"

    interfaces = []
    for index, name in raw_interfaces:
        extra = platform_details.get(name, {})
        interfaces.append({
            "index": index,
            "name": name,
            "is_loopback": _is_loopback_name(name),
            "addresses": extra.get("addresses", []),
            "mac_address": extra.get("mac_address"),
            "operational_state": extra.get("operational_state"),
            "is_up": extra.get("is_up"),
        })

    enriched = any(name in platform_details for _, name in raw_interfaces)
    status = Status.OK if interfaces and enriched else Status.INFO
    if interfaces and enriched:
        summary = f"Found {len(interfaces)} network interface(s); per-interface details collected."
    elif interfaces:
        summary = f"Found {len(interfaces)} network interface(s); detailed address/state data is unavailable."
    else:
        summary = "No network interfaces were reported by the operating system."
    details = {
        "count": len(interfaces),
        "interfaces": interfaces,
        "capabilities": {
            "names_and_indices": True,
            "addresses": enriched,
            "operational_state": enriched,
        },
        "source": source,
    }
    if limitation:
        details["limitations"] = limitation
    return DiagnosticResult(
        module="network_interfaces", status=status, summary=summary, details=details,
    )
