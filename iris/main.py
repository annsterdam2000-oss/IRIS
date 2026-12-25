"""IRIS command-line dashboard and application entry point."""

import argparse
import json
import re
from pathlib import Path
import sys
from collections.abc import Sequence

from iris.core.result import DiagnosticResult, Status
from iris.core.runner import run_modules
from iris.modules.connectivity import collect_connectivity_info
from iris.modules.dns import collect_dns_info
from iris.modules.gateway import collect_gateway_info
from iris.modules.ip_config import collect_ip_config
from iris.modules.network_interfaces import collect_network_interfaces
from iris.modules.system_info import collect_system_info


MODULES = (
    collect_system_info,
    collect_network_interfaces,
    collect_ip_config,
    collect_gateway_info,
    collect_dns_info,
)


TEXT = {
    "en": {
        "title": "IRIS — Network Information Utility",
        "subtitle": "SEE THE NETWORK. UNDERSTAND THE SYSTEM.",
        "scan": "Diagnostic overview",
        "summary": "Summary",
        "details": "Details",
        "exported": "Report saved to",
        "ok": "OK",
        "info": "INFO",
        "warning": "WARNING",
        "error": "ERROR",
        "no_results": "No diagnostic results.",
        "system": "System",
        "interfaces": "Network interfaces",
        "ip": "IP configuration",
        "gateway": "Default gateway",
        "dns": "DNS configuration",
        "connectivity": "Connectivity",
    },
    "ru": {
        "title": "IRIS — сетевая информационная утилита",
        "subtitle": "SEE THE NETWORK. UNDERSTAND THE SYSTEM.",
        "scan": "Обзор диагностики",
        "summary": "Сводка",
        "details": "Подробности",
        "exported": "Отчёт сохранён:",
        "ok": "НОРМА",
        "info": "ИНФО",
        "warning": "ВНИМАНИЕ",
        "error": "ОШИБКА",
        "no_results": "Нет результатов диагностики.",
        "system": "Система",
        "interfaces": "Сетевые интерфейсы",
        "ip": "IP-конфигурация",
        "gateway": "Шлюз по умолчанию",
        "dns": "DNS-конфигурация",
        "connectivity": "Подключение",
    },
}

MODULE_LABELS = {
    "system_info": "system",
    "network_interfaces": "interfaces",
    "ip_config": "ip",
    "gateway_check": "gateway",
    "dns_check": "dns",
    "connectivity": "connectivity",
}


def _parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="iris",
        description="Read-only system and network diagnostics.",
    )
    parser.add_argument("--lang", choices=("en", "ru"), default="en")
    parser.add_argument("--tui", action="store_true", help="Launch the interactive terminal interface.")
    parser.add_argument(
        "--export",
        metavar="FILE",
        help="Save a diagnostic report as .json or .txt.",
    )
    parser.add_argument(
        "--redact",
        action="store_true",
        help="Redact local identifiers from an exported report.",
    )
    parser.add_argument(
        "--json",
        action="store_true",
        help="Write the diagnostic results as JSON to standard output.",
    )
    parser.add_argument(
        "--no-connectivity",
        action="store_true",
        help="Skip the external DNS/TCP connectivity check.",
    )
    parser.add_argument(
        "--details",
        action="store_true",
        help="Show collected details in the dashboard.",
    )
    return parser


def collect_diagnostics(include_connectivity: bool = True) -> list[DiagnosticResult]:
    """Run each diagnostic independently and return its result."""
    modules = list(MODULES)
    if include_connectivity:
        modules.append(collect_connectivity_info)
    return run_modules(modules)


def _status_label(status: Status, language: str) -> str:
    return TEXT[language][status.value]


def render_dashboard(
    results: Sequence[DiagnosticResult],
    language: str = "en",
    show_details: bool = False,
) -> str:
    """Render a compact, dependency-free text dashboard."""
    labels = TEXT[language]
    lines = [
        labels["title"],
        labels["subtitle"],
        "=" * 68,
        labels["scan"],
        "-" * 68,
    ]

    if not results:
        lines.append(labels["no_results"])
        return "\n".join(lines)

    for result in results:
        label_key = MODULE_LABELS.get(result.module)
        module_label = labels[label_key] if label_key else result.module
        status = _status_label(result.status, language)
        lines.append(f"[{status:<7}] {module_label}: {result.summary}")
        if result.error:
            lines.append(f"          Error: {result.error}")
        if show_details and result.details:
            lines.append(f"          {labels['details']}:")
            for key, value in result.details.items():
                lines.append(f"            {key}: {value}")

    counts = {status: sum(item.status == status for item in results) for status in Status}
    lines.extend(
        [
            "-" * 68,
            labels["summary"] + ": "
            + " | ".join(
                f"{_status_label(status, language)}: {count}"
                for status, count in counts.items()
                if count
            ),
        ]
    )
    return "\n".join(lines)


_SENSITIVE_KEYS = {
    "hostname", "python_executable", "address", "mac_address",
    "gateway", "servers", "search_domains", "connected_address", "volume",
}


def _is_ip_or_mac(value: str) -> bool:
    """Identify network addresses handled by their dedicated text masks."""
    return bool(
        re.fullmatch(r"(?:\\d{1,3}\\.){3}\\d{1,3}", value)
        or re.fullmatch(r"(?:[0-9a-fA-F]{1,4}:){2,}[0-9a-fA-F:]{0,}", value)
        or re.fullmatch(r"(?:[0-9a-fA-F]{2}[:-]){5}[0-9a-fA-F]{2}", value)
    )


def _collect_sensitive_values(value: object, key: str | None = None) -> set[str]:
    """Collect non-address identifiers so they can also be masked in free text."""
    values: set[str] = set()
    if key in _SENSITIVE_KEYS or key == "name":
        if isinstance(value, str) and value and value != "[REDACTED]" and not _is_ip_or_mac(value):
            values.add(value)
        elif isinstance(value, list):
            values.update(
                item for item in value
                if isinstance(item, str)
                and item
                and item != "[REDACTED]"
                and not _is_ip_or_mac(item)
            )
    if isinstance(value, dict):
        for name, item in value.items():
            values.update(_collect_sensitive_values(item, name))
    elif isinstance(value, list):
        for item in value:
            values.update(_collect_sensitive_values(item))
    return values


def _redact_data(
    value: object,
    key: str | None = None,
    sensitive_values: set[str] | None = None,
) -> object:
    """Recursively redact local identifiers while preserving report structure."""
    if sensitive_values is None:
        sensitive_values = _collect_sensitive_values(value)
    if key in _SENSITIVE_KEYS or key == "name":
        if isinstance(value, list):
            return ["[REDACTED]" for _ in value]
        return "[REDACTED]"
    if isinstance(value, dict):
        return {
            name: _redact_data(item, name, sensitive_values)
            for name, item in value.items()
        }
    if isinstance(value, list):
        return [_redact_data(item, None, sensitive_values) for item in value]
    if isinstance(value, str):
        for identifier in sorted(sensitive_values, key=len, reverse=True):
            pattern = rf"(?<![\w.-]){re.escape(identifier)}(?![\w.-])"
            value = re.sub(pattern, "[REDACTED]", value, flags=re.IGNORECASE)
        value = re.sub(
            r"(?<![\w.])(?:\d{1,3}\.){3}\d{1,3}(?![\w.])",
            "[REDACTED-IP]",
            value,
        )
        value = re.sub(
            r"(?<![\w:])(?:[0-9a-fA-F]{1,4}:){2,}[0-9a-fA-F:]{0,}(?![\w:])",
            "[REDACTED-IP]",
            value,
        )
        value = re.sub(
            r"(?<![0-9a-fA-F])(?:[0-9a-fA-F]{2}[:-]){5}[0-9a-fA-F]{2}(?![0-9a-fA-F])",
            "[REDACTED-MAC]",
            value,
        )
    return value


def export_report(
    results: Sequence[DiagnosticResult],
    destination: str | Path,
    redact: bool = False,
) -> Path:
    """Write results as JSON or plain text, optionally redacting local identifiers."""
    path = Path(destination)
    suffix = path.suffix.casefold()
    payload = [result.to_dict() for result in results]
    if redact:
        payload = _redact_data(payload)

    if suffix == ".json":
        content = json.dumps(payload, ensure_ascii=False, indent=2)
    elif suffix == ".txt":
        if redact:
            lines = ["IRIS — REDACTED DIAGNOSTIC REPORT", "=" * 68]
            for item in payload:
                lines.append(f"[{str(item['status']).upper()}] {item['module']}: {item['summary']}")
                if item.get("error"):
                    lines.append(f"Error: {item['error']}")
                if item.get("details"):
                    lines.append("Details:")
                    lines.extend(f"  {name}: {value}" for name, value in item["details"].items())
            content = "\n".join(lines)
        else:
            content = render_dashboard(results, show_details=True)
    else:
        raise ValueError("Report extension must be .json or .txt")

    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(content + "\n", encoding="utf-8")
    return path


def main(argv: Sequence[str] | None = None) -> int:
    """Run IRIS and display or export the collected diagnostic results."""
    args = _parser().parse_args(argv)
    if args.tui:
        from iris.interface.app import run_tui

        return run_tui(language=args.lang, include_connectivity=not args.no_connectivity)
    results = collect_diagnostics(include_connectivity=not args.no_connectivity)

    if args.json:
        print(json.dumps([item.to_dict() for item in results], ensure_ascii=False, indent=2))
    else:
        print(render_dashboard(results, language=args.lang, show_details=args.details))

    if args.export:
        try:
            path = export_report(results, args.export, redact=args.redact)
        except (OSError, ValueError) as exc:
            print(f"IRIS: {type(exc).__name__}: {exc}", file=sys.stderr)
            return 2
        print(f"{TEXT[args.lang]['exported']} {path}", file=sys.stderr)

    return 1 if any(item.status == Status.ERROR for item in results) else 0


if __name__ == "__main__":
    raise SystemExit(main())
