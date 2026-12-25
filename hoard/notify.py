"""A notification from the system (Windows, macOS, Linux) when the routine check finds something to download while
Hoard runs in the background: a count only, never a product's name (a hidden one stays hidden on screen too).

Each system's own way, without anything to install: on Windows a notification from Hoard's icon in the notification
area (Windows shows it as a toast, and keeps quiet hours), on macOS osascript, on Linux notify-send or, without it,
gdbus. The text goes as arguments, never as part of a script or a command line a shell reads. A system without any
of these just doesn't show one: the pages still say what was found.
"""
from __future__ import annotations

import os
import shutil
import subprocess
import sys
import threading

TITLE = "Hoard"
SHOWN_S = 20   # Windows: how long Hoard's icon stays in the notification area for it


def found_text(counts: dict, lang: str = "en") -> str:
    """What the routine check found, as a notification says it, in Hoard's language (hoard/i18n.py)."""
    from .i18n import say
    new, updates = counts.get("new") or 0, counts.get("updates") or 0
    what = " and ".join(([f"{{0}} new product{'' if new == 1 else 's'}"] if new else [])
                        + ([f"{{{1 if new else 0}}} update{'' if updates == 1 else 's'}"] if updates else []))
    values = [f"{n:,}" for n in (new, updates) if n]
    return say(lang, f"Found {what}. Open Hoard to choose what to download.", *values)


# Where Windows keeps whether it shows apps' notifications at all, for this account: its Settings' Notifications (off:
# 0), and a policy that turns them off (1). Neither there: they're on. The first was checked on Windows 11 with that
# switch turned off (0) and on (1).
_WINDOWS_OFF = ((r"Software\Microsoft\Windows\CurrentVersion\PushNotifications", "ToastEnabled", 0),
                (r"Software\Policies\Microsoft\Windows\CurrentVersion\PushNotifications", "NoToastApplicationNotification", 1))


def blocked() -> bool:
    """Whether Windows is set to show no notifications, from any app: it takes Hoard's as if all were well, and shows
    nothing. False on every other system, and when Windows doesn't say."""
    if sys.platform != "win32":
        return False
    import winreg
    for path, name, off in _WINDOWS_OFF:
        try:
            with winreg.OpenKey(winreg.HKEY_CURRENT_USER, path) as key:
                if winreg.QueryValueEx(key, name)[0] == off:
                    return True
        except OSError:   # (not there: not turned off)
            continue
    return False


def open_system() -> bool:
    """Open Windows' own Settings at Notifications, where they're turned on. False when it can't, as on other systems."""
    if sys.platform != "win32":
        return False
    try:
        os.startfile("ms-settings:notifications")  # noqa: S606 - Windows' own Settings, always this page of it
    except OSError:
        return False
    return True


def show(text: str, title: str = TITLE, answer: bool = False) -> bool:
    """Show a notification, in the background (it never holds up the job that asked). True when one was sent; with
    answer, it waits for the system's, and False says it was refused too (Settings' samples say so)."""
    text, title = str(text)[:250], str(title)[:60]
    if sys.platform == "win32":
        target = _windows
    elif sys.platform == "darwin":
        target = _mac
    elif shutil.which("notify-send") or shutil.which("gdbus"):
        target = _linux
    else:
        return False
    refused = threading.Event()
    sending = threading.Thread(target=_quietly, args=(target, title, text, refused), daemon=True, name="notify")
    sending.start()
    if answer:   # (Windows refuses one at once, and one it takes goes on for as long as it's shown; the others' commands
        sending.join(2 if target is _windows else None)   # end when it's taken or refused, or after _run's 15 seconds)
    return not (answer and refused.is_set())


def _quietly(target, title: str, text: str, refused: threading.Event) -> None:
    """Show a notification, only printing why, and marking it refused, when the system can't: the pages say the same
    thing anyway."""
    try:
        target(title, text)
    except Exception as e:   # only ever a courtesy: the pages say the same
        refused.set()
        print(f"Couldn't show a notification: {e}", flush=True)


def _run(args: list[str]) -> None:
    """Run a notification command, silently and for at most 15 seconds. Raises when it says it failed."""
    done = subprocess.run(args, stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL,
                          timeout=15, check=False)
    if done.returncode:
        raise OSError(f"{args[0]} ended with {done.returncode}")


def _mac(title: str, text: str) -> None:
    """A Mac notification, through AppleScript (the title and text are passed as arguments, never as script)."""
    _run(["osascript", "-e", "on run argv", "-e", "display notification (item 2 of argv) with title (item 1 of argv)",
          "-e", "end run", title, text])


def _gvariant(s: str) -> str:
    """A string as GVariant text, quoted and escaped, for gdbus."""
    return "'" + s.replace("\\", "\\\\").replace("'", "\\'") + "'"


def _linux(title: str, text: str) -> None:
    """A Linux desktop notification, through notify-send, or straight to the notification service without it. Its
    text can hold a store's product's name (issue #457), and a notification service may read the text as markup (a
    link, say): <, > and & are shown as look-alikes that are only letters."""
    text = text.replace("&", "＆").replace("<", "‹").replace(">", "›")
    if shutil.which("notify-send"):
        _run(["notify-send", "--app-name=Hoard", "--icon=io.github.soloflighter1010.Hoard", "--", title, text])
    else:   # (the Flatpak, and desktops without libnotify's tools): the same, straight to the notification service
        _run(["gdbus", "call", "--session", "--dest", "org.freedesktop.Notifications",
              "--object-path", "/org/freedesktop/Notifications", "--method", "org.freedesktop.Notifications.Notify",
              _gvariant("Hoard"), "0", _gvariant("io.github.soloflighter1010.Hoard"), _gvariant(title), _gvariant(text), "[]", "{}", "-1"])


def _windows(title: str, text: str) -> None:
    """A balloon from an icon of Hoard's own in the notification area, there just long enough to show it."""
    import ctypes
    import time
    from ctypes import wintypes

    class GUID(ctypes.Structure):
        """Windows' GUID structure, for NOTIFYICONDATAW."""
        _fields_ = [("Data1", wintypes.DWORD), ("Data2", wintypes.WORD), ("Data3", wintypes.WORD),
                    ("Data4", ctypes.c_ubyte * 8)]

    class NOTIFYICONDATAW(ctypes.Structure):
        """What Shell_NotifyIconW takes: the icon in the notification area, and the balloon it shows."""
        _fields_ = [("cbSize", wintypes.DWORD), ("hWnd", wintypes.HWND), ("uID", wintypes.UINT),
                    ("uFlags", wintypes.UINT), ("uCallbackMessage", wintypes.UINT), ("hIcon", wintypes.HICON),
                    ("szTip", wintypes.WCHAR * 128), ("dwState", wintypes.DWORD), ("dwStateMask", wintypes.DWORD),
                    ("szInfo", wintypes.WCHAR * 256), ("uTimeoutOrVersion", wintypes.UINT),
                    ("szInfoTitle", wintypes.WCHAR * 64), ("dwInfoFlags", wintypes.DWORD), ("guidItem", GUID),
                    ("hBalloonIcon", wintypes.HICON)]

    NIM_ADD, NIM_DELETE = 0, 2
    NIF_ICON, NIF_TIP, NIF_INFO = 0x2, 0x4, 0x10
    NIIF_INFO, NIIF_RESPECT_QUIET_TIME = 0x1, 0x80
    HWND_MESSAGE = wintypes.HWND(-3)

    user32, shell32 = ctypes.WinDLL("user32", use_last_error=True), ctypes.WinDLL("shell32", use_last_error=True)
    user32.CreateWindowExW.restype = wintypes.HWND
    user32.CreateWindowExW.argtypes = [wintypes.DWORD, wintypes.LPCWSTR, wintypes.LPCWSTR, wintypes.DWORD,
                                       ctypes.c_int, ctypes.c_int, ctypes.c_int, ctypes.c_int, wintypes.HWND,
                                       wintypes.HMENU, wintypes.HINSTANCE, wintypes.LPVOID]
    user32.DestroyWindow.argtypes = [wintypes.HWND]
    user32.LoadIconW.restype = wintypes.HICON
    user32.LoadIconW.argtypes = [wintypes.HINSTANCE, wintypes.LPVOID]
    shell32.ExtractIconW.restype = wintypes.HICON
    shell32.ExtractIconW.argtypes = [wintypes.HINSTANCE, wintypes.LPCWSTR, wintypes.UINT]
    shell32.Shell_NotifyIconW.restype = wintypes.BOOL
    shell32.Shell_NotifyIconW.argtypes = [wintypes.DWORD, ctypes.POINTER(NOTIFYICONDATAW)]
    user32.DestroyIcon.argtypes = [wintypes.HICON]

    # a message-only window (nothing on screen) for the icon to belong to, in this thread
    hwnd = user32.CreateWindowExW(0, "STATIC", "Hoard", 0, 0, 0, 0, 0, HWND_MESSAGE, None, None, None)
    if not hwnd:
        raise OSError(ctypes.get_last_error(), "no window for the notification")
    icon = shell32.ExtractIconW(None, sys.executable, 0) if getattr(sys, "frozen", False) else None
    own = bool(icon) and icon > 1   # (1: not an icon file)
    try:
        nid = NOTIFYICONDATAW()
        nid.cbSize = ctypes.sizeof(NOTIFYICONDATAW)
        nid.hWnd, nid.uID = hwnd, 1
        nid.uFlags = NIF_ICON | NIF_TIP | NIF_INFO
        nid.hIcon = icon if own else user32.LoadIconW(None, ctypes.c_void_p(32512))   # IDI_APPLICATION
        nid.szTip, nid.szInfoTitle, nid.szInfo = TITLE, title[:63], text[:255]
        nid.dwInfoFlags = NIIF_INFO | NIIF_RESPECT_QUIET_TIME
        if not shell32.Shell_NotifyIconW(NIM_ADD, ctypes.byref(nid)):
            raise OSError(ctypes.get_last_error(), "the notification area refused it")
        time.sleep(SHOWN_S)
        shell32.Shell_NotifyIconW(NIM_DELETE, ctypes.byref(nid))
    finally:
        if own:
            user32.DestroyIcon(icon)
        user32.DestroyWindow(hwnd)
