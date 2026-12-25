# IRIS

**Network Information Utility**

> SEE THE NETWORK. UNDERSTAND THE SYSTEM.

IRIS is a cross-platform, read-only network information and diagnostics utility written in Python. The current version provides a command-line dashboard, an interactive keyboard-driven terminal interface, and TXT/JSON report export.

## Goals

- Support Windows, Linux, and macOS.
- Provide an interactive keyboard-driven terminal interface.
- Inspect local system and network configuration.
- Run basic connectivity and DNS diagnostics.
- Export diagnostic reports in TXT and JSON formats.
- Continue running when an individual diagnostic module fails.
- Use Python's standard library wherever practical.

## Design principles

- **Read-only by default:** IRIS displays information and runs diagnostics; it does not change system or network configuration.
- **Least privilege:** normal operation should not require administrator/root permissions. Any feature that genuinely needs elevated privileges must explain why.
- **Resilient modules:** a failure in one check should not prevent other checks from completing.
- **Cross-platform behavior:** platform-specific differences should be handled explicitly.
- **Clear output:** report unavailable or permission-restricted information rather than silently hiding it.

## Features

| Module | Purpose |
| --- | --- |
| System information | Operating system, version, architecture, processor, logical CPU count, physical memory, and system-volume capacity |
| Network interfaces | Interface names, indices, IPv4/IPv6 addresses, MAC addresses, and adapter state where supported |
| IP configuration | Hostname-resolved local IPv4/IPv6 addresses |
| Gateway | Default gateway information and basic checks |
| DNS | Resolver configuration and name-resolution checks |
| Connectivity | DNS resolution and one TCP connection to a configured target |
| Reports | Export diagnostic results to TXT or JSON |

Implemented checks: system and hardware information (including CPU count, physical memory, and system-volume capacity where supported). System reports include per-field availability flags and an explanation when optional hardware values cannot be queried. Network interface enumeration with per-interface addresses and state where platform tools are available, hostname-based IP information, default IPv4 gateway discovery, DNS configuration inspection, and a basic DNS/TCP connectivity check. The connectivity check contacts one configured target (`example.com:443` by default); it does not scan ports.

## Interface

The TUI uses a persistent navigation panel and a separate workspace. Launch it with:\n\n```bash\npython -m iris --tui\n```

| Key | Action |
| --- | --- |
| ↑ / ↓ | Navigate |
| Enter | Open selected section / run Full Scan |
| Esc | Go back |
| Tab | Switch focus |
| F1 | Help |
| F5 | Refresh |
| Q | Quit |

In the **Export** section, press Enter to open the filename prompt. Use ↑ / ↓ to choose JSON or TXT, then enter a destination path. The matching extension is added automatically when omitted; an existing file requires overwrite confirmation. The TUI asks whether local identifiers should be redacted before saving. For CLI exports, add `--redact`, for example `python -m iris --export report.json --redact`. Redaction masks hostnames, local addresses, MAC addresses, gateway/DNS values, and the Python executable path while preserving the report structure.

The TUI uses only the Python standard library. On terminals narrower than 40 columns or shorter than 10 rows, it switches to a compact single-column layout to avoid drawing beyond the available screen. It requires an interactive terminal; if one is unavailable, IRIS prints a clear error and exits.

## Localization

English is the default language. Both the CLI and TUI support Russian. Select it with:

```bash
python -m iris --lang ru
python -m iris --tui
python -m iris --tui --lang ru
```

English can be selected explicitly with `--lang en`.

## Requirements

- Python 3.11 or newer
- No third-party runtime dependencies are intended

## Project status

IRIS is in active early development. The shared result model, resilient module runner, initial diagnostic modules, CLI dashboard, interactive TUI foundation, and TXT/JSON export are implemented. Per-interface discovery uses Linux `ip -j address`, macOS `ifconfig`, or Windows PowerShell networking cmdlets when available; if a platform tool is unavailable or fails, IRIS retains interface names and reports the limitation. IP configuration remains a separate hostname-based view. Unit tests run automatically through GitHub Actions on Windows, Linux, and macOS with Python 3.11 and 3.12. The automated test matrix covers Windows, Linux, and macOS with Python 3.11 and 3.12. Manual interactive-terminal checks are still recommended.

## License

IRIS is released under the [MIT License](LICENSE). See the `LICENSE` file for the full license text.
