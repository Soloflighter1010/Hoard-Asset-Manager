"""How much memory there's left, so that a big import can stop before the system runs out and closes Blender.

Windows closes a program that asks for more than the system can give (RAM and page file together), with no crash log; Linux's
out-of-memory killer does the same. Blender keeps an undo step of all an import brings in, as large again, once it's over. So a
scene stops, and is taken back, while there's still room for that. No Blender in this file: the system's own figures, by ctypes
on Windows and /proc on Linux. Elsewhere (macOS), nothing is known, and nothing is stopped.
"""
from __future__ import annotations

import ctypes
import os
import sys

FLOOR = 1 << 30                  # left for Blender and the rest of the system, at least
UNDO = 0.75                      # of what an import has grown Blender by: what its undo step takes, near enough


class _Status(ctypes.Structure):
    """Windows' MEMORYSTATUSEX."""
    _fields_ = [("length", ctypes.c_ulong), ("load", ctypes.c_ulong), ("total", ctypes.c_ulonglong), ("physical", ctypes.c_ulonglong),
                ("total_commit", ctypes.c_ulonglong), ("commit", ctypes.c_ulonglong), ("total_virtual", ctypes.c_ulonglong),
                ("virtual", ctypes.c_ulonglong), ("extended", ctypes.c_ulonglong)]


class _Counters(ctypes.Structure):
    """Windows' PROCESS_MEMORY_COUNTERS_EX."""
    _fields_ = [("size", ctypes.c_ulong), ("faults", ctypes.c_ulong), *((name, ctypes.c_size_t) for name in (
        "peak_set", "working_set", "peak_paged_pool", "paged_pool", "peak_nonpaged_pool", "nonpaged_pool", "page_file", "peak_page_file",
        "private"))]


def _proc(path: str, field: str) -> int | None:
    """A figure from one of Linux's /proc files, in bytes."""
    try:
        with open(path, encoding="ascii", errors="replace") as fh:
            for line in fh:
                if line.startswith(field + ":"):
                    return int(line.split()[1]) * 1024
    except (OSError, ValueError, IndexError):
        pass
    return None


def available() -> int | None:
    """Bytes the system can still give to programs, or None when it can't be told. On Windows, what can still be committed: RAM and
    the page file, which is what runs out."""
    if sys.platform == "win32":
        status = _Status()
        status.length = ctypes.sizeof(_Status)
        try:
            if ctypes.windll.kernel32.GlobalMemoryStatusEx(ctypes.byref(status)):
                return int(status.commit)
        except (AttributeError, OSError):
            pass
        return None
    if sys.platform.startswith("linux"):
        return _proc("/proc/meminfo", "MemAvailable")
    return None


def used() -> int | None:
    """Bytes this Blender has of its own, or None when it can't be told."""
    if sys.platform == "win32":
        counters = _Counters()
        counters.size = ctypes.sizeof(_Counters)
        try:
            kernel = ctypes.windll.kernel32
            kernel.GetCurrentProcess.restype = ctypes.c_void_p   # (a handle is as wide as a pointer: an int would be cut short)
            kernel.K32GetProcessMemoryInfo.argtypes = [ctypes.c_void_p, ctypes.POINTER(_Counters), ctypes.c_ulong]
            if kernel.K32GetProcessMemoryInfo(kernel.GetCurrentProcess(), ctypes.byref(counters), counters.size):
                return int(counters.private)
        except (AttributeError, OSError):
            pass
        return None
    if sys.platform.startswith("linux"):
        return _proc(f"/proc/{os.getpid()}/status", "VmRSS")
    return None


class Watch:
    """While something big comes in: is there room for it to go on, and for its undo step once it's in?"""

    def __init__(self):
        self.began = used()

    def grown(self) -> int:
        """How much more Blender has since this began."""
        now = used()
        return max(now - self.began, 0) if now is not None and self.began is not None else 0

    def short(self, more: int = 0) -> bool:
        """Would going on, with more to come, leave too little? False when that can't be told."""
        free = available()
        return free is not None and free < FLOOR + int(self.grown() * UNDO) + more
