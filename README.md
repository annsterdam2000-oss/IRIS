# IRIS

**Network Information Utility**

> SEE THE NETWORK. UNDERSTAND THE SYSTEM.

IRIS is a cross-platform network information and diagnostics utility written in Python. It is designed to present useful system and network details through an interactive terminal interface and generate readable diagnostic reports.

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

## Planned features

| Module | Purpose |
| --- | --- |
| System information | Operating system, version, architecture, and device name |
| Network interfaces | Available interfaces and their state |
| IP configuration | Local IPv4/IPv6 addresses and subnet information |
| Gateway | Default gateway information and basic checks |
| DNS | Resolver configuration and name-resolution checks |
| Connectivity | Basic local-network and internet reachability checks |
| Reports | Export diagnostic results to TXT or JSON |

Implemented diagnostic modules: System information, network interface names/indices, hostname-based IP information, default IPv4 gateway discovery, DNS configuration inspection, and a basic DNS/TCP connectivity check. The implementation is still evolving; see the project status below.

## Interface

The planned TUI uses a persistent navigation panel and a separate workspace.

| Key | Action |
| --- | --- |
| ↑ / ↓ | Navigate |
| Enter | Open selected section |
| Esc | Go back |
| Tab | Switch focus |
| F1 | Help |
| F5 | Refresh |
| Q | Quit |

A simplified non-interactive mode is planned for terminals that cannot support the full interface.

## Localization

English is the default language. Russian can be selected with:

```bash
python -m iris --lang ru
```

English can be selected explicitly with `--lang en`.

## Requirements

- Python 3.11 or newer
- No third-party runtime dependencies are intended

## Project status

IRIS is in active early development. The shared result model, module runner, initial diagnostic modules, and unit tests are present. The interactive TUI, complete per-interface address/state discovery, and TXT/JSON report export are not implemented yet. Tests have been added, but should be run locally on Windows, Linux, and macOS before treating cross-platform behavior as verified.

## License

A license has not yet been selected. Until one is added, the project is not granted an open-source license by this README.
