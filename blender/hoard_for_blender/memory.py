"""How much memory there's left, and how much a picture takes, so that a big import can stop before the system runs out and closes Blender.

Windows closes a program that asks for more than the system can give (RAM and page file together), with no crash log; Linux's
out-of-memory killer does the same. Blender keeps an undo step of all an import brings in, as large again, once it's over. So a
scene stops, and is taken back, while there's still room for that. No Blender in this file: the system's own figures, by ctypes
on Windows and /proc on Linux. Elsewhere (macOS), nothing is known, and nothing is stopped.
"""
from __future__ import annotations

import ctypes
import os
import re
import struct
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


def graphics(called: str) -> int | None:
    """Bytes of memory the graphics card of this name has of its own, or None when it can't be told. called: what its driver calls it."""
    if sys.platform == "win32":
        import winreg
        found, cards = [], r"SYSTEM\CurrentControlSet\Control\Class\{4d36e968-e325-11ce-bfc1-08002be10318}"
        for n in range(16):
            try:
                with winreg.OpenKey(winreg.HKEY_LOCAL_MACHINE, rf"{cards}\{n:04d}") as key:
                    name, much = str(winreg.QueryValueEx(key, "DriverDesc")[0]), winreg.QueryValueEx(key, "HardwareInformation.qwMemorySize")[0]
            except OSError:
                continue
            much = int.from_bytes(much, "little") if isinstance(much, bytes) else much
            if isinstance(much, int) and much > 0:
                found.append((name, much))
        return _card(called, found)
    if sys.platform.startswith("linux"):
        found = []
        try:
            for card in sorted(os.listdir("/sys/class/drm")):
                if re.fullmatch(r"card\d+", card):
                    with open(f"/sys/class/drm/{card}/device/mem_info_vram_total", encoding="ascii") as fh:   # (AMD's say so)
                        found.append((card, int(fh.read())))
        except (OSError, ValueError):
            pass
        return found[0][1] if len(found) == 1 and re.search("amd|radeon", called, re.I) else None
    return None


def _card(called: str, found: list) -> int | None:
    """The memory of the card that's called so, of [(its name, how much it has)]. The only one there is, when none is."""
    words = lambda text: re.sub(r"[^a-z0-9]+", " ", text.lower()).strip()   # noqa: E731
    same = [much for name, much in found if words(name) and words(name) in words(called)]
    return max(same) if same else found[0][1] if len(found) == 1 else None


def _tiff(fh, order: str) -> tuple:
    """(how wide, how tall, bits of each colour) a TIFF says it is."""
    fh.seek(4)
    fh.seek(struct.unpack(order + "I", fh.read(4))[0])
    said = {}
    for _ in range(min(struct.unpack(order + "H", fh.read(2))[0], 256)):
        what, kind, many, value = struct.unpack(order + "HHI4s", fh.read(12))
        said[what] = struct.unpack(order + "H2x" if kind == 3 else order + "I", value)[0] if many == 1 else 8
    return said.get(256, 0), said.get(257, 0), said.get(258, 8)


def _jpeg(fh) -> tuple:
    """(how wide, how tall, bits of each colour) a JPEG says it is."""
    fh.seek(2)
    for _ in range(1000):
        mark, kind, size = struct.unpack(">BBH", fh.read(4))
        if mark != 0xFF:
            break
        if 0xC0 <= kind <= 0xCF and kind not in (0xC4, 0xC8, 0xCC):
            bits, tall, wide = struct.unpack(">BHH", fh.read(5))
            return wide, tall, bits
        fh.seek(size - 2, 1)
    return 0, 0, 8


def picture(path: str) -> tuple[int, int]:
    """(bytes a picture takes in Blender once it's looked at, and on the graphics card). A file is far smaller: a 4K one of 2 MB is 64 MB there,
    and 256 MB when it has 16 bits of each colour. By what its file's head says; a guess, by the file's own size, for a kind not known here."""
    size, wide, tall, bits = 0, 0, 0, 8
    try:
        size = os.path.getsize(path)
        with open(path, "rb") as fh:
            head = fh.read(32)
            if head[:8] == b"\x89PNG\r\n\x1a\n":
                wide, tall, bits = struct.unpack(">IIB", head[16:25])
            elif head[:2] == b"\xff\xd8":
                wide, tall, bits = _jpeg(fh)
            elif head[:4] == b"8BPS":
                tall, wide, bits = struct.unpack(">IIH", head[14:24])
            elif head[:4] in (b"II*\0", b"MM\0*"):
                wide, tall, bits = _tiff(fh, "<" if head[:1] == b"I" else ">")
            elif head[:2] == b"BM":
                wide, tall = map(abs, struct.unpack("<ii", head[18:26]))
            elif head[:4] == b"DDS ":
                tall, wide = struct.unpack("<II", head[12:20])
            elif str(path).lower().endswith(".tga"):
                wide, tall = struct.unpack("<HH", head[12:16])
    except OSError:
        return 0, 0
    except struct.error:   # (cut short)
        wide = 0
    many = wide * tall
    if not 0 < many <= 1 << 30:
        return size * 8, size * 8
    return many * (16 if bits > 8 else 4), many * (8 if bits > 8 else 4) * 4 // 3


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
