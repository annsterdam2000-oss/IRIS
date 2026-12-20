"""IRIS command-line dashboard and application entry point."""

import argparse
import json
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


def export_report(results: Sequence[DiagnosticResult], destination: str | Path) -> Path:
    """Write results as JSON or plain text, based on the file extension."""
    path = Path(destination)
    suffix = path.suffix.casefold()

    if suffix == ".json":
        payload = [result.to_dict() for result in results]
        content = json.dumps(payload, ensure_ascii=False, indent=2)
    elif suffix == ".txt":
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
            path = export_report(results, args.export)
        except (OSError, ValueError) as exc:
            print(f"IRIS: {type(exc).__name__}: {exc}", file=sys.stderr)
            return 2
        print(f"{TEXT[args.lang]['exported']} {path}", file=sys.stderr)

    return 1 if any(item.status == Status.ERROR for item in results) else 0


if __name__ == "__main__":
    raise SystemExit(main())
