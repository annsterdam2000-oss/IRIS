"""Execution helpers for independent diagnostic modules."""

from collections.abc import Callable, Iterable
from typing import TypeAlias

from iris.core.result import DiagnosticResult, Status

DiagnosticModule: TypeAlias = Callable[[], DiagnosticResult]


def run_module(module: DiagnosticModule) -> DiagnosticResult:
    """Run one module and convert unexpected failures into an error result."""
    name = getattr(module, "__name__", module.__class__.__name__)

    try:
        result = module()
        if not isinstance(result, DiagnosticResult):
            raise TypeError("Diagnostic module must return DiagnosticResult")
        return result
    except Exception as exc:  # Keep one module failure from stopping the scan.
        return DiagnosticResult(
            module=name,
            status=Status.ERROR,
            summary="The diagnostic module failed.",
            error=f"{type(exc).__name__}: {exc}",
        )


def run_modules(modules: Iterable[DiagnosticModule]) -> list[DiagnosticResult]:
    """Run modules sequentially; each module is isolated from the others."""
    return [run_module(module) for module in modules]
