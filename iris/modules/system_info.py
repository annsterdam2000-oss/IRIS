"""Read-only collection of portable operating-system and hardware information."""

import ctypes
import os
import platform
import shutil
import socket
import sys
from pathlib import Path
from typing import Any

from iris.core.result import DiagnosticResult, Status


def _memory_info() -> dict[str, int | None]:
    """Return physical memory totals in bytes where the platform exposes them."""
    if sys.platform == "win32":
        class MEMORYSTATUSEX(ctypes.Structure):
            _fields_ = [
                ("dwLength", ctypes.c_ulong),
                ("dwMemoryLoad", ctypes.c_ulong),
                ("ullTotalPhys", ctypes.c_ulonglong),
                ("ullAvailPhys", ctypes.c_ulonglong),
                ("ullTotalPageFile", ctypes.c_ulonglong),
                ("ullAvailPageFile", ctypes.c_ulonglong),
                ("ullTotalVirtual", ctypes.c_ulonglong),
                ("ullAvailVirtual", ctypes.c_ulonglong),
                ("ullAvailExtendedVirtual", ctypes.c_ulonglong),
            ]

        status = MEMORYSTATUSEX()
        status.dwLength = ctypes.sizeof(MEMORYSTATUSEX)
        if ctypes.windll.kernel32.GlobalMemoryStatusEx(ctypes.byref(status)):
            return {
                "total_bytes": int(status.ullTotalPhys),
                "available_bytes": int(status.ullAvailPhys),
            }
        return {"total_bytes": None, "available_bytes": None}

    try:
        page_size = os.sysconf("SC_PAGE_SIZE")
        total_pages = os.sysconf("SC_PHYS_PAGES")
        available_pages = os.sysconf("SC_AVPHYS_PAGES")
        return {
            "total_bytes": int(page_size * total_pages),
            "available_bytes": int(page_size * available_pages),
        }
    except (AttributeError, OSError, ValueError):
        return {"total_bytes": None, "available_bytes": None}


def _disk_info() -> dict[str, int | str | None]:
    """Return capacity and free space for the user's system volume."""
    try:
        anchor = Path.home().anchor or Path.cwd().anchor or "/"
        usage = shutil.disk_usage(anchor)
        return {
            "volume": anchor,
            "total_bytes": int(usage.total),
            "used_bytes": int(usage.used),
            "free_bytes": int(usage.free),
        }
    except (OSError, RuntimeError):
        return {
            "volume": None,
            "total_bytes": None,
            "used_bytes": None,
            "free_bytes": None,
        }


def collect_system_info() -> DiagnosticResult:
    """Collect portable system details without requiring elevated privileges."""
    memory = _memory_info()
    disk = _disk_info()
    details: dict[str, Any] = {
        "hostname": socket.gethostname(),
        "os_name": platform.system() or os.name,
        "os_release": platform.release(),
        "os_version": platform.version(),
        "architecture": platform.machine() or "unknown",
        "processor": platform.processor() or platform.uname().processor or "unknown",
        "logical_cpu_count": os.cpu_count(),
        "memory": memory,
        "system_disk": disk,
        "python_version": platform.python_version(),
        "python_implementation": platform.python_implementation(),
        "python_executable": sys.executable,
    }

    memory_available = memory["total_bytes"] is not None
    disk_available = disk["total_bytes"] is not None
    cpu_count_available = details["logical_cpu_count"] is not None
    available = memory_available or disk_available
    details["availability"] = {
        "memory": {
            "available": memory_available,
            "reason": None if memory_available else (
                "Physical memory capacity could not be queried on this platform."
            ),
        },
        "system_disk": {
            "available": disk_available,
            "reason": None if disk_available else (
                "System-volume capacity could not be queried or accessed."
            ),
        },
        "logical_cpu_count": {
            "available": cpu_count_available,
            "reason": None if cpu_count_available else (
                "The operating system did not report a logical CPU count."
            ),
        },
    }
    status = Status.OK if available else Status.WARNING
    summary = (
        "System information collected; some hardware fields are unavailable."
        if available and not (memory_available and disk_available and cpu_count_available)
        else "System and hardware information collected."
        if available
        else "Basic system information collected; hardware capacity details are unavailable."
    )
    return DiagnosticResult(
        module="system_info",
        status=status,
        summary=summary,
        details=details,
    )
