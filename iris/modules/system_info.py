"""Read-only collection of basic operating-system information."""

import os
import platform
import socket
import sys

from iris.core.result import DiagnosticResult, Status


def collect_system_info() -> DiagnosticResult:
    """Collect portable system details without requiring elevated privileges."""
    details = {
        "hostname": socket.gethostname(),
        "os_name": platform.system() or os.name,
        "os_release": platform.release(),
        "os_version": platform.version(),
        "architecture": platform.machine() or "unknown",
        "processor": platform.processor() or "unknown",
        "python_version": platform.python_version(),
        "python_implementation": platform.python_implementation(),
        "python_executable": sys.executable,
    }

    return DiagnosticResult(
        module="system_info",
        status=Status.OK,
        summary="Basic system information collected.",
        details=details,
    )
