# IRIS Roadmap

This roadmap describes intended development stages. Items are not complete until implemented and tested.

## 0. Foundation

- [x] Create the repository and initial project documentation
- [x] Define the cross-platform and read-only design principles
- [ ] Establish package structure and contribution conventions
- [x] Add a minimal test setup

## 1. Core

- [ ] Add platform detection
- [ ] Add application configuration
- [x] Add language selection (English and Russian)
- [x] Define a common result format for diagnostic modules
- [x] Add module-level error isolation (logging remains future work)

## 2. System and network information

- [x] System information
- [x] Network interface enumeration (names and indices)\n- [x] Per-interface IPv4/IPv6 addresses, MAC addresses, and adapter state where supported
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
- [ ] Simplified fallback mode

## 4. Reports

- [x] TXT report export
- [x] JSON report export
- [ ] Clear handling of unavailable or restricted fields
- [ ] Review reports for accidental disclosure of sensitive local information

## 5. Quality and release

- [ ] Windows, Linux, and macOS testing
- [x] Unit tests for core modules
- [ ] Documentation and usage examples
- [ ] Select and add an open-source license
- [ ] Prepare the first tagged release
