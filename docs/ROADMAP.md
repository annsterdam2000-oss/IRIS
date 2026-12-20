# IRIS Roadmap

This roadmap describes intended development stages. Items are not complete until implemented and tested.

## 0. Foundation

- [x] Create the repository and initial project documentation
- [x] Define the cross-platform and read-only design principles
- [ ] Establish package structure and contribution conventions
- [ ] Add a minimal test setup

## 1. Core

- [ ] Add platform detection
- [ ] Add application configuration
- [ ] Add language selection (English and Russian)
- [ ] Define a common result format for diagnostic modules
- [ ] Add module-level error isolation and logging

## 2. System and network information

- [ ] System information
- [ ] Network interface enumeration
- [ ] Local IP configuration
- [ ] Default gateway information
- [ ] DNS configuration and name-resolution checks
- [ ] Basic connectivity checks

## 3. Terminal interface

- [ ] Cross-platform keyboard input
- [ ] ANSI rendering with capability detection
- [ ] Persistent navigation panel and workspace
- [ ] Keyboard navigation and help screen
- [ ] Simplified fallback mode

## 4. Reports

- [ ] TXT report export
- [ ] JSON report export
- [ ] Clear handling of unavailable or restricted fields
- [ ] Review reports for accidental disclosure of sensitive local information

## 5. Quality and release

- [ ] Windows, Linux, and macOS testing
- [ ] Unit tests for core modules
- [ ] Documentation and usage examples
- [ ] Select and add an open-source license
- [ ] Prepare the first tagged release
