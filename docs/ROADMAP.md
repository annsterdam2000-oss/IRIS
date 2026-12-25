# IRIS Roadmap

This roadmap describes intended development stages. Items are not complete until implemented and tested.

## 0. Foundation

- [x] Create the repository and initial project documentation
- [x] Define the cross-platform and read-only design principles
- [ ] Establish package structure and contribution conventions
- [x] Add a minimal test setup

## 1. Core

- [ ] Add centralized platform detection
- [ ] Add application configuration
- [x] Add language selection (English and Russian)
- [x] Define a common result format for diagnostic modules
- [x] Add module-level error isolation (logging remains future work)

## 2. System and network information

- [x] System information
- [x] Network interface enumeration (names and indices)
- [x] Per-interface IPv4/IPv6 addresses, MAC addresses, and adapter state where supported
- [x] Local IP configuration (hostname-based view)
- [x] Default gateway information (IPv4)
- [x] DNS configuration and name-resolution checks
- [x] Basic connectivity checks

## 3. Terminal interface

- [x] Cross-platform keyboard input
- [x] ANSI rendering with capability detection
- [x] Persistent navigation panel and workspace
- [x] Keyboard navigation and help screen
- [x] Workspace line wrapping and bounded scrolling
- [x] Simplified fallback mode (single-column layout for small terminals)

## 4. Reports

- [x] TXT report export
- [x] JSON report export
- [x] Clear handling of unavailable or restricted fields (module status, limitations, and per-field availability reasons)
- [x] Review reports for accidental disclosure of sensitive local information (recursive redaction and free-text identifier coverage)

## 5. Quality and release

- [x] Automated CI test matrix on Windows, Linux, and macOS (Python 3.11 and 3.12)
- [ ] Manual interactive-terminal checks on Windows, Linux, and macOS
- [x] Documentation and basic usage examples
- [x] Select and add an open-source license (MIT)
- [ ] Prepare the first tagged release
