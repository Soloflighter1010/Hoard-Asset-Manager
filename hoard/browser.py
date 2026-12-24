"""Store sign-ins and the browser Hoard drives to read stores."""
from __future__ import annotations

import json
import os
import plistlib
import re
import shutil
import subprocess
import signal
import sys
import threading
import time
import weakref
from pathlib import Path
from urllib.parse import urlparse

from . import pace
from .net import reachable
from .paths import HERE, data_dir


class Blocked(Exception):
    """The store showed a bot check or refused the automated browser. check: whether it was a check a person can pass
    in the window (a challenge, or a check's page), rather than the store only refusing the page for now (an HTTP 403,
    429 or 503 with no check: busy, or down)."""

    def __init__(self, *args, check: bool = True):
        super().__init__(*args)
        self.check = check


class StoreBlocked(Blocked):
    """The store's website blocked the browser outright, with no check on the page to pass: Cloudflare's "Sorry, you
    have been blocked" (its errors 1005 to 1020: a firewall rule the store set, or its ban on a browser's signature).
    A support report (Payhip, 6.0 beta 4): Hoard took that page for a check, waited for it, and said to pass a check
    that wasn't there. code: Cloudflare's error number; ray: its Ray ID, which the store's support can look up (both
    "" when the page doesn't say them)."""

    def __init__(self, *args, code: str = "", ray: str = ""):
        super().__init__(*args, check=False)
        self.code, self.ray = code, ray


class CheckWindowClosed(Blocked):
    """The window a store's bot check showed in was closed (or its browser went away) before the check let Hoard in:
    most often closed by hand, when the check wouldn't let you through (a support report: Payhip's Cloudflare check,
    which said only "Target page, context or browser has been closed")."""


# ----------------------------------------------------------------------------- browser

def browsers_folder() -> Path:
    """Where Hoard's own browser is kept: Playwright's usual folder for your user account (on Windows,
    %LOCALAPPDATA%\\ms-playwright), outside Hoard's program folder, so an update never removes it."""
    home = Path.home()
    if sys.platform == "win32":
        return Path(os.environ.get("LOCALAPPDATA") or home / "AppData" / "Local") / "ms-playwright"
    if sys.platform == "darwin":
        return home / "Library" / "Caches" / "ms-playwright"
    return Path(os.environ.get("XDG_CACHE_HOME") or home / ".cache") / "ms-playwright"


def use_browsers_folder() -> None:
    """Point Playwright at browsers_folder(), for installing and launching alike. Packaged as an app, Playwright
    otherwise looks inside the program folder when launching, while installing still goes to its usual folder: the
    browser installed but was never found. A folder you've set yourself (PLAYWRIGHT_BROWSERS_PATH) is kept."""
    os.environ.setdefault("PLAYWRIGHT_BROWSERS_PATH", str(browsers_folder()))


class PlaywrightMissing(RuntimeError):
    """Playwright isn't installed. Raised, not an exit: in a task that would end its thread with nothing said."""


def _playwright():
    """Import Playwright's sync API; raises PlaywrightMissing with a clear message when setup hasn't been run."""
    use_browsers_folder()
    try:
        from playwright.sync_api import sync_playwright
    except ImportError:
        raise PlaywrightMissing("Playwright isn't installed. Run Setup.bat (Windows) or ./setup.sh first.") from None
    return sync_playwright


# ----------------------------------------------------------------------------- sign-ins
#
# Each store's sign-in lives in its own browser profile, used by Hoard alone (never your everyday
# browser), in your user account's private app-data folder: Hoard/sign-ins/<store>. Keeping stores
# apart means one store's pages never share a browser with another store's sign-in, signing out of a
# store deletes that store's folder outright, and the two tools can work with different stores at once.
#
# The browser encrypts saved cookies with the operating system's protection: your Windows account
# (DPAPI), the macOS Keychain, or a Linux keyring (the Secret Service or KWallet). On a Linux computer
# without a keyring the browser would fall back to a publicly known key, so Hoard refuses to save
# sign-ins there unless you allow it in config.json ("allow_unprotected_signins").

LEGACY_PROFILE = HERE / ".browser-profile"   # before 1.2: one profile next to the program


STORE_SITES = {
    "booth": ["booth.pm", "pixiv.net"],        # Booth signs in through pixiv
    "gumroad": ["gumroad.com"],
    "jinxxy": ["jinxxy.com"],
    "payhip": ["payhip.com"],
    "itch": ["itch.io"],                       # creators' pages are <creator>.itch.io
}


STORE_ORIGINS = {
    "booth": ["https://booth.pm", "https://accounts.booth.pm", "https://www.pixiv.net", "https://accounts.pixiv.net"],
    "gumroad": ["https://gumroad.com", "https://app.gumroad.com"],
    "jinxxy": ["https://jinxxy.com", "https://www.jinxxy.com"],
    "payhip": ["https://payhip.com"],
    "itch": ["https://itch.io"],
}


def store_label(store: str) -> str:
    """A store's name as people write it."""
    return {"itch": "itch.io"}.get(store, store.title())


# Pages that show whether you're signed in (a sign-in form means you're not), and where to sign out.
STORE_ACCOUNT_PAGES = {
    "booth": "https://accounts.booth.pm/library",
    "gumroad": "https://app.gumroad.com/library",
    "jinxxy": "https://jinxxy.com/my/inventory",
    "payhip": "https://payhip.com/account",
    "itch": "https://itch.io/my-purchases",
}


GUMROAD_SIGN_OUT = "https://app.gumroad.com/logout"   # Gumroad's own sign-out address


SIGN_OUT_JS = r"""
() => {
  const label = /^(log ?out|sign ?out|ログアウト)$/i;
  const items = [...document.querySelectorAll('a, button, [role="menuitem"], input[type="submit"]')];
  const el = items.find(e => label.test((e.innerText || e.value || e.getAttribute('aria-label') || '').trim()))
    || items.find(e => /log_?out|sign_?out/i.test(e.getAttribute('href') || ''));
  if (!el) return false;
  setTimeout(() => el.click(), 0);
  return true;
}
"""


# Playwright normally starts Chromium with a fixed, publicly known cookie key on Linux and macOS.
# Dropping these two switches lets Chromium use the real keyring or Keychain instead.
WEAK_KEY_SWITCHES = ["--password-store=basic", "--use-mock-keychain"]


class ProfileBusy(Exception):
    """The other Hoard tool is using this store's sign-in right now."""


class SigninsUnprotected(Exception):
    """This computer has no keyring to protect sign-ins, and unprotected ones aren't allowed."""


def app_data_dir() -> Path:
    """Hoard's folder in this user account's private app-data location, per operating system."""
    return data_dir()


def _network_location(p: Path) -> bool:
    """A network share or mapped network drive (Windows), where OS protection of sign-ins can't be relied on."""
    if sys.platform != "win32":
        return str(p).startswith("//")
    if str(p).startswith("\\\\"):
        return True
    try:
        import ctypes
        return ctypes.windll.kernel32.GetDriveTypeW(str(p.anchor)) == 4   # DRIVE_REMOTE
    except Exception:
        return False


def signins_root(cfg: dict) -> Path:
    """The folder holding one profile per store: Hoard's private sign-in folder in your app data.

    config.json's profile_dir can move it only in advanced mode (advanced_signin_location: true), because the
    protection of saved sign-ins depends on where they are, and never onto a network share.
    """
    value = (cfg.get("profile_dir") or "").strip()
    if value and Path(value).name != ".browser-profile":  # that name was the pre-1.2 default: ignore it
        if not cfg.get("advanced_signin_location"):
            if not cfg.get("_warned_profile_dir"):
                cfg["_warned_profile_dir"] = True
                print("Note: profile_dir in config.json is ignored unless advanced_signin_location is true; sign-ins "
                      "stay in Hoard's private folder.", flush=True)
            return app_data_dir() / "sign-ins"
        p = Path(os.path.expandvars(value)).expanduser()
        p = p if p.is_absolute() else HERE / p
        if _network_location(p):
            raise SigninsUnprotected(f"Sign-ins can't be kept on a network location ({p}). Remove profile_dir from "
                                     "config.json, or choose a folder on this computer.")
        return p
    return app_data_dir() / "sign-ins"


def profile_dir(cfg: dict, store: str) -> Path:
    """Where one store's sign-in is kept."""
    return signins_root(cfg) / store


def _lock_down(path: Path) -> None:
    """Create a folder and, on Linux and macOS, make it and Hoard's folder readable only by you."""
    path.mkdir(parents=True, exist_ok=True)
    if os.name == "posix":  # Windows keeps app data private to your account already
        for p in (path, path.parent, path.parent.parent):
            if p.name in ("Hoard", "sign-ins") or p == path:
                os.chmod(p, 0o700)


class ProfileLock:
    """Keeps two Hoard programs from using one store's sign-in at once. The OS drops it if a program crashes."""

    def __init__(self, profile: Path):
        """Prepare a lock file next to the profile; nothing is locked until acquire()."""
        self.path = profile.parent / (profile.name + ".lock")
        self.fh = None

    def acquire(self) -> None:
        """Lock the sign-in for this program, or raise ProfileBusy if another program has it."""
        self.path.parent.mkdir(parents=True, exist_ok=True)
        self.fh = open(self.path, "a+")
        try:
            if os.name == "nt":
                import msvcrt
                self.fh.seek(0)
                msvcrt.locking(self.fh.fileno(), msvcrt.LK_NBLCK, 1)
            else:
                import fcntl
                fcntl.flock(self.fh.fileno(), fcntl.LOCK_EX | fcntl.LOCK_NB)
        except OSError:
            self.fh.close()
            self.fh = None
            raise ProfileBusy(f"The other Hoard tool is using your {store_label(self.path.stem)} sign-in right now. "
                              "Try again when it has finished.")

    def release(self) -> None:
        """Unlock the sign-in. Safe to call more than once."""
        if self.fh:
            try:
                if os.name == "nt":
                    import msvcrt
                    self.fh.seek(0)
                    msvcrt.locking(self.fh.fileno(), msvcrt.LK_UNLCK, 1)
                self.fh.close()
            except OSError:
                pass
            self.fh = None


def _remove_signin(path: Path, seconds: float = 10.0) -> None:
    """Delete a store's sign-in folder, trying again for a few seconds while it can't be: on Windows a browser that
    has just ended (or a virus scan of what it wrote) holds its files a moment longer."""
    deadline = time.monotonic() + seconds
    while True:
        try:
            _remove_tree(path)
        except OSError:   # (a file held a moment longer, or one the browser deleted as this went: tried again)
            pass
        if not path.exists() or time.monotonic() >= deadline:
            return   # (one still there: the caller says so)
        time.sleep(0.5)


def _remove_tree(path: Path) -> None:
    """Delete a folder tree, clearing read-only flags that would otherwise stop Windows deleting it."""
    def retry(func, p, _exc):
        """Make what couldn't be deleted writable, and delete it again."""
        os.chmod(p, 0o700)
        func(p)
    shutil.rmtree(path, onerror=retry)


def _dbus_names() -> set[str]:
    """Names on the desktop's D-Bus session bus, running or startable on demand. Empty without one."""
    if not os.environ.get("DBUS_SESSION_BUS_ADDRESS"):
        return set()
    names: set[str] = set()
    for method in ("ListNames", "ListActivatableNames"):
        for cmd in (["gdbus", "call", "--session", "--dest", "org.freedesktop.DBus", "--object-path",
                     "/org/freedesktop/DBus", "--method", f"org.freedesktop.DBus.{method}"],
                    ["dbus-send", "--session", "--print-reply", "--dest=org.freedesktop.DBus",
                     "/org/freedesktop/DBus", f"org.freedesktop.DBus.{method}"]):
            try:
                out = subprocess.run(cmd, capture_output=True, text=True, timeout=5).stdout
            except (OSError, subprocess.SubprocessError):
                continue
            names |= {a or b for a, b in re.findall(r"'([\w.]+)'|\"([\w.]+)\"", out)}
            break
    return names


_KEYRING_SECONDS = 60.0   # how long linux_keyring's answer is kept
_keyring_seen: tuple[float, str | None] | None = None


def linux_keyring() -> str | None:
    """The keyring Chromium can use on this Linux desktop ("gnome-libsecret" or "kwallet5/6"), or None. Asking the
    session bus starts gdbus (or dbus-send) twice, and the Library page asks on every load, so the answer is kept
    for a minute: a keyring rarely comes or goes while Hoard runs."""
    global _keyring_seen
    if not sys.platform.startswith("linux"):
        return None
    now = time.monotonic()
    if _keyring_seen is None or now - _keyring_seen[0] > _KEYRING_SECONDS:
        _keyring_seen = (now, _find_keyring())
    return _keyring_seen[1]


def _find_keyring() -> str | None:
    """Which keyring Chromium should keep its cookie key in (the --password-store it takes), or None without one."""
    names = _dbus_names()
    if "org.freedesktop.secrets" in names:        # GNOME Keyring, KeePassXC and other Secret Service keyrings
        return "gnome-libsecret"
    if "org.kde.kwalletd6" in names:
        return "kwallet6"
    if "org.kde.kwalletd5" in names:
        return "kwallet5"
    return None


def signin_protection(cfg: dict) -> str:
    """How saved sign-ins are protected on this computer, in words."""
    if cfg.get("advanced_signin_location") and (cfg.get("profile_dir") or "").strip():
        return "kept in a folder you chose; how well they're protected depends on that folder's drive and permissions"
    if sys.platform == "win32":
        return "encrypted by your Windows account"
    if sys.platform == "darwin":
        return "encrypted with your macOS Keychain"
    keyring = linux_keyring()
    if keyring:
        return "encrypted with your " + ("KWallet" if keyring.startswith("kwallet") else "Secret Service keyring")
    if cfg.get("allow_unprotected_signins"):
        return "protected only by folder permissions, because this computer has no keyring"
    return "not saved, because this computer has no keyring to protect them"


class CookiesInUse(Exception):
    """A browser has the profile open, and on Windows it keeps its cookie database to itself until it closes."""


def _cookie_rows(profile: Path, query: str) -> list:
    """Run a read-only query on a profile's cookie database (a copy, so a running browser isn't disturbed).
    Raises CookiesInUse while a browser on Windows has the database open: it can't even be read then."""
    import sqlite3
    import tempfile
    for rel in ("Default/Network/Cookies", "Default/Cookies"):
        db = profile / rel
        if db.is_file():
            with tempfile.TemporaryDirectory() as tmp:
                copy = Path(tmp) / "Cookies"
                try:
                    shutil.copyfile(db, copy)
                except PermissionError as e:   # Windows: the browser opened it without letting others read it
                    raise CookiesInUse(str(e)) from None
                con = sqlite3.connect(f"file:{copy}?mode=ro", uri=True)
                try:
                    return con.execute(query).fetchall()
                except sqlite3.Error:
                    return []
                finally:
                    con.close()
    return []


def unprotected_cookie_count(profile: Path) -> int:
    """On Linux, how many saved cookies use the browser's fixed fallback key ("v10") instead of a keyring ("v11")."""
    if not sys.platform.startswith("linux"):
        return 0
    rows = _cookie_rows(profile, "SELECT encrypted_value, value FROM cookies")
    return sum(1 for enc, plain in rows if (bytes(enc or b"")[:3] == b"v10") or (plain or ""))


def _cookie_hosts(profile: Path) -> set[str]:
    """The sites a profile holds cookies for."""
    return {h.lstrip(".") for (h,) in _cookie_rows(profile, "SELECT DISTINCT host_key FROM cookies")}


def _on_sites(host: str, sites: list[str]) -> bool:
    """True when host is one of the sites, or a subdomain of one."""
    host = host.lstrip(".")
    return any(host == s or host.endswith("." + s) for s in sites)


# The browsers Hoard's store window can be. Playwright starts Microsoft Edge and Google Chrome by name; the rest of the
# Chromium family by their program: Brave, Vivaldi, Opera and Opera GX where their installers put them, or another
# you choose by its program ("custom", in browser_path). Firefox and Safari aren't Chromium, so it can't be them.
# Whichever it is, the window keeps its own sign-ins, apart from the browser you browse with.
NAMED = ("msedge", "chrome")
FOUND = ("brave", "vivaldi", "opera", "opera_gx")
BROWSER_NAMES = {"msedge": "Microsoft Edge", "chrome": "Google Chrome", "brave": "Brave", "vivaldi": "Vivaldi",
                 "opera": "Opera", "opera_gx": "Opera GX", "custom": "The browser you chose", "chromium": "Hoard's own browser"}
# Browsers that aren't Chromium (a program chosen by its path that is one of these is refused)
NOT_CHROMIUM = {"firefox", "firefox-esr", "firefox-bin", "safari", "librewolf", "waterfox", "floorp", "zen",
                "tor", "torbrowser", "palemoon", "seamonkey", "mullvadbrowser"}


def _windows_places(channel: str) -> list[tuple]:
    """Where each browser's installer puts it on Windows (for everyone, or for you alone in your AppData)."""
    pf86, pf, local = (os.environ.get(k) for k in ("ProgramFiles(x86)", "ProgramFiles", "LOCALAPPDATA"))
    return {
        "msedge": [(b, "Microsoft", "Edge", "Application", "msedge.exe") for b in (pf86, pf, local)],
        "chrome": [(b, "Google", "Chrome", "Application", "chrome.exe") for b in (pf86, pf, local)],
        "brave": [(b, "BraveSoftware", "Brave-Browser", "Application", "brave.exe") for b in (pf, pf86, local)],
        "vivaldi": [(b, "Vivaldi", "Application", "vivaldi.exe") for b in (local, pf, pf86)],
        # (opera.exe itself: launcher.exe hands over to it and ends, which a driven browser can't survive)
        "opera": [(local, "Programs", "Opera", "opera.exe"), (pf, "Opera", "opera.exe"), (pf86, "Opera", "opera.exe")],
        "opera_gx": [(local, "Programs", "Opera GX", "opera.exe"), (pf, "Opera GX", "opera.exe")],
    }.get(channel, [])


# A Mac's: its app's name (its program is the one its Info.plist names, in Contents/MacOS)
MAC_APPS = {"msedge": "Microsoft Edge", "chrome": "Google Chrome", "brave": "Brave Browser", "vivaldi": "Vivaldi",
            "opera": "Opera", "opera_gx": "Opera GX"}
# Linux's: the commands its packages put on the path
LINUX_COMMANDS = {"msedge": ("microsoft-edge",), "chrome": ("google-chrome",),
                  "brave": ("brave-browser", "brave-browser-stable", "brave"), "vivaldi": ("vivaldi", "vivaldi-stable"),
                  "opera": ("opera",), "opera_gx": ()}


def channel_path(channel: str, cfg: dict | None = None) -> str | None:
    """Where a browser Hoard can sign in with is installed (Edge and Chrome where Playwright looks for them); for
    "custom", the program you chose (cfg's browser_path). None when it isn't."""
    if channel == "custom":
        return custom_program((cfg or {}).get("browser_path"))
    if sys.platform == "win32":
        return next((str(Path(*place)) for place in _windows_places(channel) if place[0] and Path(*place).is_file()), None)
    if sys.platform == "darwin":
        if channel not in MAC_APPS:
            return None
        app = MAC_APPS[channel]
        if channel in NAMED:   # (only in /Applications, where Playwright starts them from)
            path = Path("/Applications") / f"{app}.app" / "Contents" / "MacOS" / app
            return str(path) if path.is_file() else None
        return next((str(found) for home in (Path("/Applications"), Path.home() / "Applications")
                     if (found := mac_app_program(home / f"{app}.app"))), None)
    return next((found for command in LINUX_COMMANDS.get(channel, ()) if (found := shutil.which(command))), None)


def custom_program(value) -> str | None:
    """The program of a browser you chose by its path: the program itself, or a Mac's .app (the program inside it).
    None when it isn't a program on this computer, or is a browser that isn't Chromium (see NOT_CHROMIUM)."""
    value = str(value or "").strip().strip('"')
    if not value or len(value) > 1000:
        return None
    path = Path(os.path.expanduser(value))
    if not path.is_absolute():
        return None
    if path.suffix.lower() == ".app" and path.is_dir():   # a Mac's app: the program inside it
        path = mac_app_program(path)
        if path is None:
            return None
    if not path.is_file() or not_chromium(str(path)):
        return None
    if os.name == "nt" and path.suffix.lower() != ".exe":
        return None
    if os.name != "nt" and not os.access(path, os.X_OK):
        return None
    return str(path)


def mac_app_program(app: Path) -> Path | None:
    """A Mac app's program: the one its Info.plist names (CFBundleExecutable), in Contents/MacOS; None when it isn't
    there."""
    try:
        with open(app / "Contents" / "Info.plist", "rb") as f:
            program = plistlib.load(f).get("CFBundleExecutable") or app.stem
    except (OSError, ValueError, plistlib.InvalidFileException):
        return None
    path = app / "Contents" / "MacOS" / Path(str(program)).name
    return path if path.is_file() else None


def not_chromium(path: str) -> bool:
    """Is this program a browser that isn't Chromium (Firefox, Safari and the like), by its name?"""
    name = Path(path).stem.lower().replace(" ", "")
    return name in NOT_CHROMIUM or name.startswith("firefox")


def browser_name(channel: str, cfg: dict | None = None) -> str:
    """A browser's name, as Settings says it: for one chosen by its path, its program's name (Thorium, say)."""
    if channel == "custom":
        program = custom_program((cfg or {}).get("browser_path"))
        if program:
            app = next((part for part in Path(program).parts if part.lower().endswith(".app")), None)
            return Path(app).stem if app else Path(program).stem.replace("-", " ").title()
    return BROWSER_NAMES.get(channel, BROWSER_NAMES["chromium"])


def channel_installed(channel: str, cfg: dict | None = None) -> bool:
    """Is this browser installed where Hoard looks for it (for "custom", is the program you chose there)?"""
    return channel_path(channel, cfg) is not None


def default_channel() -> str:
    """The browser Hoard uses unless you choose one: Microsoft Edge on Windows, where every PC has it and Windows
    Update keeps it patched; otherwise the Chromium that comes with Playwright."""
    return "msedge" if sys.platform == "win32" and channel_installed("msedge") else "chromium"


def chosen_channel(cfg: dict) -> str:
    """The browser you chose in Settings (or the automatic one)."""
    return cfg.get("browser_channel") or default_channel()


def use_channel(cfg: dict) -> str:
    """The browser Hoard actually starts: the one you chose, or, when that one isn't installed on this computer,
    Hoard's own. (Setup offers to install Hoard's own for exactly that case, so it has to be the one used.)"""
    channel = chosen_channel(cfg)
    return channel if channel == "chromium" or channel_installed(channel, cfg) else "chromium"


# ----------------------------------------------------------------------------- the browser a sign-in was made with
#
# A store's sign-in is a browser's own folder, and one browser can't always use another's: on a Mac and on Linux each
# keeps its own key to the sign-ins it saves (in the Keychain or the keyring), Chrome on Windows ties its own to
# itself, and a browser on an older Chromium may refuse a folder a newer one has used. So each sign-in keeps
# the browser it was made with: Hoard reads and signs out with that one while it's installed, and signing in to that
# store again moves it to the browser chosen now (starting afresh, after signing out with the old one).

def _made_with_file(cfg: dict, store: str) -> Path:
    """Where the browser a store's sign-in works with is noted: beside its folder, as its lock is."""
    profile = profile_dir(cfg, store)
    return profile.parent / (profile.name + ".browser")


def _browser_of(cfg: dict) -> dict:
    """The browser Hoard uses now, as a sign-in notes it: its choice, and the program of one chosen by it."""
    channel = use_channel(cfg)
    return {"channel": channel, **({"program": cfg.get("browser_path") or ""} if channel == "custom" else {})}


def note_signin_browser(cfg: dict, store: str) -> None:
    """Note that this store's sign-in works with the browser Hoard uses now (it was just made with it, or read)."""
    try:
        _made_with_file(cfg, store).write_text(json.dumps(_browser_of(cfg)), "utf-8")
    except (OSError, SigninsUnprotected):
        pass


def signin_browser(cfg: dict, store: str) -> dict | None:
    """The browser this store's sign-in was made with ({"channel"}, and "program" for one chosen by it), or None when
    it wasn't noted (a sign-in from before 5.2.0 beta 8 not read since, or no sign-in)."""
    try:
        made = json.loads(_made_with_file(cfg, store).read_text("utf-8"))
    except (OSError, ValueError, SigninsUnprotected):   # (a sign-in folder that can't be used says so where it's used)
        return None
    if not isinstance(made, dict) or made.get("channel") not in (*NAMED, *FOUND, "custom", "chromium"):
        return None
    return {"channel": made["channel"], **({"program": str(made.get("program") or "")} if made["channel"] == "custom" else {})}


def for_signin(cfg: dict, store: str) -> dict:
    """The settings to open this store's sign-in with: with the browser it was made with while that one is installed
    (it may not be the one chosen now), otherwise as they are."""
    made = signin_browser(cfg, store)
    if not made or made == _browser_of(cfg):
        return cfg
    theirs = {**cfg, "browser_channel": made["channel"], "browser_path": made.get("program", cfg.get("browser_path", ""))}
    # (Hoard's own is taken as there, as use_channel takes it: Set up Hoard installs it)
    return theirs if made["channel"] == "chromium" or channel_installed(made["channel"], theirs) else cfg


def made_with_another(cfg: dict, store: str) -> str | None:
    """The name of the browser this store's sign-in was made with, when that isn't the one Hoard uses now."""
    made = signin_browser(cfg, store)
    try:
        if not made or made == _browser_of(cfg) or not profile_dir(cfg, store).exists():
            return None
    except SigninsUnprotected:
        return None
    return browser_name(made["channel"], {**cfg, "browser_path": made.get("program", "")})


def start_afresh(p, cfg: dict, store: str) -> str | None:
    """Before signing in to a store whose sign-in was made with another browser: sign out of it with that one, so
    the browser chosen now starts afresh (and its sign-in is noted as its own). What signing out said, or None when
    there was nothing to do."""
    return sign_out(p, cfg, store) if made_with_another(cfg, store) else None


def _key_args(cfg: dict) -> list[str]:
    """The switches that make Chromium encrypt a profile's sign-ins with this computer's keyring (Linux only: Windows
    and macOS always use theirs). The same for Hoard's own window and a plain sign-in window, so each can read what
    the other saved."""
    if not sys.platform.startswith("linux"):
        return []
    keyring = linux_keyring()
    if keyring:
        return [f"--password-store={keyring}"]
    if cfg.get("allow_unprotected_signins"):
        return ["--password-store=basic"]   # the user chose this in config.json
    raise SigninsUnprotected(
        "This computer has no keyring to protect store sign-ins, so Hoard won't save them. Install and "
        "unlock one (GNOME Keyring, KeePassXC with Secret Service turned on, or KWallet), then try again. "
        "On a computer without a desktop you can instead set \"allow_unprotected_signins\": true in "
        "config.json; sign-ins are then protected only by your user account's folder permissions.")


FOUND_START_SECONDS = 90   # how long a browser found or chosen by its program has to open its first tab for Hoard


def driven_switches(channel: str, cfg: dict) -> list[str]:
    """What a browser needs to be driven by Hoard, beyond Playwright's own switches. Vivaldi's own interface doesn't
    start under a program driving it: it never opens its first tab, so Playwright waits for it until it gives up
    (a tester saw it; Puppeteer does the same). Started with --disable-vivaldi it's the plain Chromium window, on the
    same profile and its sign-ins. Its sign-in window, which Hoard doesn't drive, is Vivaldi as you know it."""
    program = (channel_path(channel, cfg) or "") if channel == "custom" else ""
    return ["--disable-vivaldi"] if channel == "vivaldi" or "vivaldi" in Path(program).name.lower() else []


def _refuse_retired(store: str) -> None:
    """A store Hoard no longer reaches (stores/policy.py): its browser is never opened, nor its sign-in."""
    from .stores.policy import Retired, online
    if not online(store):
        raise Retired(store)


def _host_rules() -> str:
    """Chromium's switch that makes the hosts of stores Hoard no longer reaches (stores/policy.py) unknown to the store
    browser, as well as the store adapters never opening one for them: a page that links to or loads from them gets
    nothing. Where the computer sends the browser through a proxy, the proxy looks names up instead, and this switch
    doesn't apply; the adapters' refusal still does."""
    from .stores.policy import HOSTS
    rules = [f"MAP {pattern} ~NOTFOUND" for domains in HOSTS.values() for d in domains for pattern in (d, "*." + d)]
    return "--host-resolver-rules=" + ", ".join(rules)


HOST_RULES = _host_rules()


def _launch(p, cfg: dict, profile: Path, headless: bool, timeout: float | None = None):
    """Start Chromium on a profile with the strongest cookie protection this computer offers. timeout: the most
    seconds to wait for it to start (otherwise Playwright's own limit, 3 minutes; FOUND_START_SECONDS for a browser
    started by its program). Force stop ends it while it's starting, too."""
    kwargs = dict(user_data_dir=str(profile), headless=headless, accept_downloads=True,
                  viewport={"width": 1400, "height": 950}, ignore_default_args=WEAK_KEY_SWITCHES)
    channel = use_channel(cfg)
    by_program = not (channel == "chromium" or channel in NAMED)
    timeout = timeout or (FOUND_START_SECONDS if by_program else None)
    if timeout:
        kwargs["timeout"] = timeout * 1000
    args = _key_args(cfg) + driven_switches(channel, cfg) + [HOST_RULES]
    if args:
        kwargs["args"] = args
    # Always named, "chromium" too: without it, Playwright starts a different program when there's no window, its
    # "headless shell", and on a Mac that one always uses a stand-in for the Keychain. Sign-ins saved from the
    # sign-in window (with the real Keychain) then couldn't be read, so every store said "Not signed in" after
    # you'd signed in (issue #33). Named, it's the same Chromium with or without a window. The rest of the Chromium
    # family (Brave, Vivaldi, Opera, one you chose) is started by its program, the same one either way.
    if not by_program:
        kwargs["channel"] = channel
    else:
        kwargs["executable_path"] = channel_path(channel, cfg)
    # Playwright hands the browser over only once its first tab is open, so one that never opens it (or stops
    # answering as it starts) would keep a job waiting up to Playwright's limit: Force stop ends one starting, too
    starting = object()
    with _open_lock:
        _starting[starting] = (p, profile)
    try:
        ctx = p.chromium.launch_persistent_context(**kwargs)
    except Exception as e:
        with _open_lock:
            stopped = starting not in _starting   # (Force stop took it off the list, and ended it)
        if stopped:   # what it says is only its connection being cut: not the browser's fault
            raise RuntimeError("The store's browser was ended (Force stop) as it started.") from e
        if "executable_path" not in kwargs or not str(e).strip():
            raise
        name = browser_name(channel, cfg)
        if type(e).__name__ == "TimeoutError" or "Timeout" in str(e):
            raise RuntimeError(f"{name} didn't open its first tab for Hoard within {timeout:.0f} seconds, so it couldn't "
                               "be used. Choose another browser in Settings, under Browser for store sign-ins.") from e
        said = str(e).strip().splitlines()[0][:200]
        raise RuntimeError(f"{name} couldn't be started for Hoard ({said}). Choose another browser in Settings, under "
                           "Browser for store sign-ins.") from e
    finally:
        with _open_lock:
            ended_starting = _starting.pop(starting, None) is None   # (Force stop took it off the list, and ended it)
    if ended_starting:   # it finished starting just as it was ended: its driver is gone, so it's never used or closed
        try:
            _ended.add(ctx)
        except TypeError:
            pass
        raise RuntimeError("The store's browser was ended (Force stop) as it started.")
    _track(ctx, profile=profile)
    _tabs_from_a_tab(ctx, browser_name(channel, cfg))
    return ctx


NO_NEW_TAB = "Failed to open a new tab"   # what a browser says when it won't open a tab another program asks for


def _tabs_from_a_tab(ctx, name: str) -> None:
    """Some browsers built on Chromium won't open a tab when Hoard asks for one (Vivaldi was seen to: "Failed to open
    a new tab"). For those, a new tab is opened from one that's open, as a link opening in a new tab would be; if
    that doesn't work either, it says to choose another browser."""
    try:
        real_new_page = ctx.new_page
    except AttributeError:   # (a stand-in)
        return

    def new_page(*args, **kwargs):
        """A new tab: asked for, or opened from one already open when the browser won't open one when asked."""
        try:
            return real_new_page(*args, **kwargs)
        except Exception as e:
            if NO_NEW_TAB not in str(e):
                raise
            refused = e
        opener = next((page for page in ctx.pages if not page.is_closed()), None)
        if opener is not None:
            try:
                with ctx.expect_page(timeout=15000) as opened:
                    opener.evaluate("() => { window.open('about:blank', '_blank'); }")
                return opened.value
            except Exception:
                pass
        raise RuntimeError(f"{name} wouldn't open a tab for Hoard ({NO_NEW_TAB.lower()}). Choose another browser in "
                           "Settings, under Browser for store sign-ins.") from refused
    ctx.new_page = new_page


# ----------------------------------------------------------------------------- browsers that stop answering
#
# A store's browser can stop answering (or be ended by something else) while a job waits on it, and some of what a
# job asks a browser (running a script on the page, closing a tab) has no time limit: the job would wait for ever,
# and Stop, which a job notices between steps, could never reach it. end_browsers() ends every browser Hoard has
# open, from any thread, so everything waiting on one fails at once and the job can finish.

_open: dict = {}              # each browser Hoard has open -> {"cleanup": what to do after it's ended (its sign-in's
                              # lock), "profile": the folder it's open on}
_starting: dict = {}          # each browser being started -> (its Playwright, the folder it's starting on)
_ended = weakref.WeakSet()    # browsers ended by force: closing one of those again can wait for ever (each is let
                              # go with the browser itself, so a long-running Hoard doesn't keep them all)
_open_lock = threading.Lock()


def _track(ctx, cleanup=None, profile: Path | None = None) -> None:
    """Keep a browser on the list of those open, so it can be ended from any thread. Closing it again after it was ended
    by force does nothing."""
    try:
        with _open_lock:
            _open[ctx] = {"cleanup": cleanup, "profile": profile}
        real_close = ctx.close
    except (TypeError, AttributeError):   # not a browser Playwright started (a stand-in)
        return

    def close(*args, **kwargs):
        """Close the browser, unless it was already ended by force."""
        if ctx in _ended:
            return None
        return real_close(*args, **kwargs)
    ctx.close = close
    ctx.on("close", lambda _ctx: _forget(ctx))


def _forget(ctx) -> None:
    """Take a browser off the list of those open, once it has closed."""
    with _open_lock:
        _open.pop(ctx, None)


def _driver_pid(ctx) -> int | None:
    """The process of Playwright's driver for this browser (which started it), or None when Playwright doesn't say."""
    try:
        proc = ctx._impl_obj._connection._transport._proc
        if proc.returncode is not None:   # it has ended already: its number may be another program's by now
            return None
        pid = proc.pid
        return pid if isinstance(pid, int) and pid > 0 else None
    except Exception:
        return None


def _end_driver(pid: int) -> bool:
    """End a Playwright driver, and on Windows everything it started (the browser too); elsewhere a browser ends when
    its driver's pipe closes, or, for one that doesn't, end_left_behind ends it."""
    try:
        if sys.platform == "win32":
            subprocess.run(["taskkill", "/F", "/T", "/PID", str(pid)], capture_output=True, timeout=15,
                           creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0))
        else:
            os.kill(pid, signal.SIGKILL)
        return True
    except (OSError, subprocess.SubprocessError):
        return False


def end_browsers(wait: bool = False, only: set[str] | None = None) -> int:
    """End every store browser Hoard has open or is starting (only: just those on these sign-in folders), and
    Playwright's driver for it. Every call waiting on
    one then fails at once ("Connection closed"), so a job stuck on a browser that stopped answering (or that never
    finished starting) can finish. A browser still on its folder a moment later (one that doesn't quit when Playwright
    lets go of it) is ended as well: in the background, or, with wait (Hoard closing), before this returns. Returns how
    many were ended."""
    with _open_lock:
        # (a browser's sign-in folder, or whether it's among those to end)
        mine = lambda profile: only is None or (profile is not None and str(profile) in only)  # noqa: E731
        found = [(ctx, kept) for ctx, kept in _open.items() if mine(kept.get("profile"))]
        starting = [(p, profile) for p, profile in _starting.values() if mine(profile)]
        for ctx, _kept in found:
            _open.pop(ctx, None)
        for k in [k for k, (_p, profile) in _starting.items() if mine(profile)]:
            _starting.pop(k)
    ended, pids, profiles = 0, set(), []
    for ctx, kept in found:
        if kept.get("profile"):   # (its browser, named now: one started on the folder later is never ended for it)
            profiles.append((kept["profile"], _lock_pid(kept["profile"])))
        try:
            _ended.add(ctx)
        except TypeError:   # (a stand-in that can't be weakly held: never closed twice anyway)
            pass
        pid = _driver_pid(ctx)
        if pid and pid not in pids:
            pids.add(pid)
            ended += _end_driver(pid)
        if kept.get("cleanup"):
            try:
                kept["cleanup"]()
            except Exception:
                pass
    for p, profile in starting:
        profiles.append((profile, _lock_pid(profile)))
        pid = _driver_pid(p)   # (a Playwright's driver is found as a browser's is)
        if pid and pid not in pids:
            pids.add(pid)
            ended += _end_driver(pid)
    # On Windows the driver was ended with everything it started. Elsewhere a browser that doesn't quit when its
    # driver's pipe closes is ended by its process, as its folder's lock names it (in the background: a request
    # asking for Force stop doesn't wait on it)
    left = [(profile, pid) for profile, pid in profiles if pid]
    if left and wait:
        end_left_behind(left)
    elif left:
        threading.Thread(target=end_left_behind, args=(left,), name="Ending browsers left behind", daemon=True).start()
    return ended


def _lock_pid(profile: Path) -> int | None:
    """The browser on this folder, by its process, as Chromium names it in the folder's lock (macOS, Linux); None on
    Windows, for none, for another computer's, and for a process that isn't a browser started on this folder (a lock
    left behind by a browser that ended can name a process that's another program's by now)."""
    if os.name == "nt" or not _profile_in_use(profile):
        return None
    try:
        import socket
        host, _, pid = os.readlink(profile / "SingletonLock").rpartition("-")
        pid = int(pid) if host == socket.gethostname() and pid.isdigit() and int(pid) > 1 else None
    except (OSError, ValueError):
        return None
    return pid if pid and _started_on(pid, profile) else None


def _started_on(pid: int, profile: Path) -> bool:
    """Was this process started on this folder (its command line names it, as Hoard and Playwright start a
    browser)? False when that can't be told."""
    wanted = f"--user-data-dir={profile}"
    try:
        if sys.platform.startswith("linux"):
            return wanted in Path(f"/proc/{pid}/cmdline").read_bytes().decode("utf-8", "replace").split("\0")
        said = subprocess.run(["ps", "-ww", "-o", "command=", "-p", str(pid)], capture_output=True, text=True,
                              timeout=5).stdout
        return re.search(r"(^|\s)" + re.escape(wanted) + r"(\s|$)", said.strip()) is not None   # (a path with spaces)
    except (OSError, subprocess.SubprocessError, ValueError):
        return False


def _let_go(profile: Path, seconds: float, pid: int | None = None) -> bool:
    """Wait (at most seconds) until no browser is on this folder (or, given pid, until that one isn't). True when
    none is."""
    deadline = time.monotonic() + seconds
    while _profile_in_use(profile) if pid is None else _lock_pid(profile) == pid:
        if time.monotonic() >= deadline:
            return False
        time.sleep(0.2)
    return True


def end_left_behind(profiles, grace: float = 3.0) -> None:
    """A browser still on one of these folders (after its driver was ended, or left behind) is ended: given grace
    seconds to quit as it should, then asked to, then, 3 seconds later, made to. profiles: folders, or (folder,
    process) pairs, when only that browser is to be ended (a browser started on the folder since is left alone)."""
    for item in profiles:
        profile, pid = item if isinstance(item, tuple) else (item, None)
        if _let_go(profile, grace, pid):
            continue
        end_profile_browser(profile, pid=pid)
        if not _let_go(profile, 3.0, pid):
            end_profile_browser(profile, hard=True, pid=pid)
            _let_go(profile, 3.0, pid)


_migrated = False


def old_signins_waiting(cfg: dict) -> bool:
    """Are there sign-ins saved by an older version (one profile for every store) still to be split up? Until they
    are, a store without a folder of its own may still be signed in."""
    root = signins_root(cfg)
    value = (cfg.get("profile_dir") or "").strip()
    legacy = [LEGACY_PROFILE] + ([Path(os.path.expandvars(value)).expanduser()]
                                 if value and Path(value).name == ".browser-profile" else [])
    return ((root / "Local State").exists() or (root / "Default").exists()
            or (root.parent / (root.name + ".old")).exists() or (root.parent / (root.name + ".moving")).exists()
            or any((x if x.is_absolute() else HERE / x).is_dir() for x in legacy))


def _migrate_old_signins(p, cfg: dict) -> None:
    """Split sign-ins saved by older versions (one profile for every store) into a profile per store."""
    global _migrated
    if _migrated:
        return
    root = signins_root(cfg)
    old_places = []   # (folder, how it was started)
    if (root / "Local State").exists() or (root / "Default").exists():   # 1.2 to 1.5: one shared profile
        shared = root.parent / (root.name + ".old")
        guard = ProfileLock(root)                     # the lock those versions used
        guard.acquire()
        try:
            if shared.exists():
                _remove_tree(shared)
            staging = root.parent / (root.name + ".moving")
            os.replace(root, staging)
            root.mkdir(parents=True, exist_ok=True)
            os.replace(staging, shared)
        finally:
            guard.release()
        old_places.append((shared, "1.2"))
    elif (root.parent / (root.name + ".old")).exists():  # an earlier move that stopped part-way
        old_places.append((root.parent / (root.name + ".old"), "1.2"))
    value = (cfg.get("profile_dir") or "").strip()
    legacy = [LEGACY_PROFILE]
    if value and Path(value).name == ".browser-profile":
        v = Path(os.path.expandvars(value)).expanduser()
        legacy.append(v if v.is_absolute() else HERE / v)
    old_places += [(o, "1.0") for o in dict.fromkeys(x.resolve() for x in legacy) if o.is_dir()]

    for old, era in old_places:
        # read with the key it was saved under: 1.0 used Playwright's defaults, later ones the real keyring (and so
        # the same Chromium as its window, see _launch)
        start = {} if era == "1.0" else {"ignore_default_args": WEAK_KEY_SWITCHES, "channel": "chromium"}
        src = p.chromium.launch_persistent_context(str(old), headless=True, **start)
        try:
            cookies = src.cookies()
        finally:
            src.close()
        for store, sites in STORE_SITES.items():
            mine = [c for c in cookies if _on_sites(c["domain"], sites)]
            if not mine:
                continue
            target = profile_dir(cfg, store)
            lock = ProfileLock(target)
            lock.acquire()
            try:
                _lock_down(target)
                dst = _launch(p, cfg, target, headless=True)
                try:
                    dst.add_cookies(mine)
                finally:
                    dst.close()
            finally:
                lock.release()
        _remove_tree(old)
        print(f"Moved your sign-ins from {old} into a separate folder for each store under {root}", flush=True)
    _migrated = True


def launch_context(p, cfg: dict, headless: bool, store: str):
    """Open Hoard's browser with one store's saved sign-in: the browser it was made with, while that one is
    installed (see for_signin). Close it with ctx.close()."""
    _refuse_retired(store)
    _migrate_old_signins(p, cfg)
    target = profile_dir(cfg, store)
    lock = ProfileLock(target)
    lock.acquire()
    try:
        _lock_down(target)
        ctx = _launch(p, for_signin(cfg, store), target, headless)
    except BaseException:
        lock.release()
        raise
    ctx.on("close", lambda _ctx: lock.release())
    pace.count_requests(ctx)   # (what its pages ask Jinxxy for counts toward Jinxxy's limit: issue #262)
    with _open_lock:
        if ctx in _open:   # ended by force, it never says it closed: its sign-in is let go then
            _open[ctx]["cleanup"] = lock.release
    return ctx


# ----------------------------------------------------------------------------- signing in, in a plain window
#
# Google (and so "Sign in with Google" on a store), and some others, refuse to sign in from a browser another program
# is driving, which Hoard's usual window is (issue #21). So a sign-in opens the same browser as an ordinary window,
# not driven by anything, on the same store's profile: it keeps its sign-in there, encrypted the same way, and Hoard
# reads it once the window is closed, as before.

def browser_program(p, cfg: dict) -> str:
    """The program of the browser Hoard uses (see use_channel)."""
    channel = use_channel(cfg)
    path = p.chromium.executable_path if channel == "chromium" else channel_path(channel, cfg)
    if not path or not Path(path).is_file():
        raise RuntimeError("Hoard's browser isn't installed yet. Open Settings, choose Set up Hoard again, and install it.")
    return str(path)


def end_profile_browser(profile: Path, hard: bool = False, pid: int | None = None) -> None:
    """End the browser running on this profile, if one is (Force stop of a sign-in, or one left behind). Only a
    browser on this computer, on this exact profile, is ended; given pid, only while it's that one. hard: at once,
    not asked to quit (on Windows it always is)."""
    if not _profile_in_use(profile):
        return
    try:
        if os.name != "nt":
            on_it = _lock_pid(profile)
            if on_it and (pid is None or on_it == pid):
                os.kill(on_it, signal.SIGKILL if hard else signal.SIGTERM)
        else:   # the browser's processes are the ones started with this profile (passed in the environment, unquoted)
            script = ("$p = '--user-data-dir=' + $env:HOARD_PROFILE; Get-CimInstance Win32_Process | "
                      "Where-Object { $_.CommandLine -and $_.CommandLine.Contains($p) } | "
                      "ForEach-Object { Stop-Process -Id $_.ProcessId -Force -ErrorAction SilentlyContinue }")
            subprocess.run(["powershell", "-NoProfile", "-NonInteractive", "-Command", script], capture_output=True,
                           timeout=20, env={**os.environ, "HOARD_PROFILE": str(profile)},
                           creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0))
    except (OSError, ValueError, subprocess.SubprocessError):
        pass


def _profile_in_use(profile: Path) -> bool:
    """Is a browser running on this profile? Chromium keeps a lock in it while it's open: a link named SingletonLock
    (macOS, Linux), or a file named lockfile held open (Windows)."""
    if os.name != "nt":
        link = profile / "SingletonLock"
        if not os.path.lexists(link):
            return False
        # "<computer>-<process>": left behind by a browser that ended without tidying up (it crashed, or was ended)
        # when that process is gone. Chromium itself takes such a lock over; so does this.
        try:
            host, _, pid = os.readlink(link).rpartition("-")
            import socket
            if host == socket.gethostname() and pid.isdigit():
                os.kill(int(pid), 0)
        except ProcessLookupError:
            return False
        except (OSError, ValueError):
            pass   # another computer's, or can't be checked: in use
        return True
    lock = profile / "lockfile"
    if not lock.exists():
        return False
    try:
        with open(lock, "a"):
            return False
    except OSError:
        return True


def _without_sandbox(channel: str) -> bool:
    """Must a plain window start without Chromium's own sandbox, as Hoard's window always does (Playwright's
    default)? Only on Linux, where it can't start: inside the Flatpak's sandbox, as root, or, for Playwright's
    Chromium, where the system stops programs without their own AppArmor profile from using what the sandbox needs
    (Ubuntu 23.10 and later; installed Chrome, Edge, Brave, Vivaldi and Opera have a profile, so they keep theirs;
    a browser you chose by its path may not)."""
    if not sys.platform.startswith("linux"):
        return False
    from .paths import in_flatpak
    if in_flatpak() or os.geteuid() == 0:
        return True
    if channel in ("chromium", "custom"):   # (Brave's, Vivaldi's and Opera's packages bring a profile, as Chrome's do)
        try:
            return Path("/proc/sys/kernel/apparmor_restrict_unprivileged_userns").read_text().strip() == "1"
        except OSError:
            return False
    return False


# The groups Chromium's sandboxed processes run as on Windows ("ALL APPLICATION PACKAGES" and "ALL RESTRICTED
# APPLICATION PACKAGES"): they must be able to read the browser's folder, or its network service can't start.
SANDBOX_GROUPS = ("*S-1-15-2-1", "*S-1-15-2-2")


def _let_sandbox_read(program: str) -> bool:
    """Windows: let Chromium's sandbox read Playwright's Chromium, as its installer would. Playwright downloads it
    into your AppData without that (it always starts it without the sandbox), and a plain window's network service
    then can't start ("Sandbox cannot access executable"): nothing loads. Installed Edge and Chrome already allow
    it. True when it's allowed (or it's not Windows)."""
    if os.name != "nt":
        return True
    folder = os.path.dirname(program)
    try:
        for group in SANDBOX_GROUPS:
            done = subprocess.run(["icacls", folder, "/grant", f"{group}:(OI)(CI)(RX)", "/T", "/C", "/Q"],
                                  capture_output=True, timeout=120, creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0))
            if done.returncode != 0:
                return False
        return True
    except (OSError, subprocess.SubprocessError):
        return False


class SignInWindow:
    """A store's sign-in, in the browser's own window (not driven by Hoard). Holds the store's profile lock until
    it's closed."""

    def __init__(self, p, cfg: dict, store: str, urls: list[str], popen=subprocess.Popen):
        _refuse_retired(store)
        _migrate_old_signins(p, cfg)
        self.profile = profile_dir(cfg, store)
        self.popen = popen
        self.lock = ProfileLock(self.profile)
        self.lock.acquire()
        try:
            _lock_down(self.profile)
            program = browser_program(p, cfg)
            self.base = [program, f"--user-data-dir={self.profile}", "--no-first-run",
                         "--no-default-browser-check", *_key_args(cfg), HOST_RULES]
            channel = use_channel(cfg)
            if _without_sandbox(channel) or (channel == "chromium" and not _let_sandbox_read(program)):
                self.base.append("--no-sandbox")
            self.proc = popen(self.base + list(urls), stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL,
                              stderr=subprocess.DEVNULL, close_fds=True)
        except BaseException:
            self.lock.release()
            raise

    def open(self, url: str) -> None:
        """Open a link in the window (the browser passes it to the one already open on this profile)."""
        self.popen(self.base + [url], stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL,
                   close_fds=True)

    def is_open(self) -> bool:
        """Whether the window is still open: its process, or another browser using its profile."""
        return self.proc.poll() is None or _profile_in_use(self.profile)

    def wait_released(self, timeout: float = 20.0) -> None:
        """Once the window has closed: wait (a little) until its cookie database can be read. On Windows the browser's
        last process, or a virus scan of the file it just wrote, can hold it a moment longer, and Hoard reading the
        profile then would find no sign-in."""
        deadline = time.monotonic() + timeout
        while True:
            try:
                _cookie_rows(self.profile, "SELECT 1 LIMIT 1")
                return
            except CookiesInUse:
                if time.monotonic() > deadline:
                    return
                time.sleep(0.5)

    def end(self) -> None:
        """Close the window (Force stop), and everything it started. The program Hoard started may have handed the
        window to a browser already open on this profile and ended, so the browser holding the profile is ended
        too: on macOS and Linux it's named in the profile's SingletonLock; on Windows it's found by its profile."""
        try:
            if sys.platform == "win32":
                subprocess.run(["taskkill", "/F", "/T", "/PID", str(self.proc.pid)], capture_output=True, timeout=15,
                               creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0))
            else:
                self.proc.kill()
        except (OSError, subprocess.SubprocessError, AttributeError):
            pass
        end_profile_browser(self.profile)

    def close(self) -> None:
        """Let go of the profile (the window closed, or Hoard is stopping)."""
        self.lock.release()


def check_saved_signin(cfg: dict, store: str) -> None:
    """After signing in: make sure the saved sign-in really is encrypted, or delete it and say why. One that is
    kept notes the browser it was made with."""
    target = profile_dir(cfg, store)
    if cfg.get("allow_unprotected_signins") or not unprotected_cookie_count(target):
        if target.exists():
            note_signin_browser(cfg, store)
        return
    _remove_tree(target)
    _made_with_file(cfg, store).unlink(missing_ok=True)
    raise SigninsUnprotected(
        f"Your {store_label(store)} sign-in was saved without your keyring's protection (the keyring may be locked), so "
        "Hoard deleted it. Unlock your keyring and sign in again.")


def _signed_out_page(page) -> bool:
    """True when the open page is a sign-in page."""
    url = page.url.lower()
    return any(w in url for w in ("login", "sign_in", "signin")) or page.locator("input[type=password]").count() > 0


def _end_store_session(p, cfg: dict, profile: Path, store: str) -> bool:
    """Ask the store to end the session (best effort), with the browser the sign-in was made with: another may not
    be able to read it, and would see itself as signed out already. True when the store then shows this browser as
    signed out. A store Hoard no longer reaches (stores/policy.py) isn't asked: False, as offline."""
    from .stores.policy import online
    if not online(store):
        return False
    try:
        ctx = _launch(p, for_signin(cfg, store), profile, headless=True, timeout=45)
    except Exception:
        return False
    try:
        page = ctx.pages[0] if ctx.pages else ctx.new_page()
        if store == "gumroad":
            page.goto(GUMROAD_SIGN_OUT, wait_until="domcontentloaded", timeout=20000)
        else:
            page.goto(STORE_ACCOUNT_PAGES[store], wait_until="domcontentloaded", timeout=20000)
            settle(page)
            if _signed_out_page(page):
                return True  # the store already treats this browser as signed out
            if not page.evaluate(SIGN_OUT_JS):
                return False
        settle(page, 1500)
        page.goto(STORE_ACCOUNT_PAGES[store], wait_until="domcontentloaded", timeout=20000)
        settle(page)
        return _signed_out_page(page)
    except Exception:
        return False
    finally:
        try:
            ctx.close()
        except Exception:
            pass


def sign_out(p, cfg: dict, store: str, online: bool | None = None) -> str:
    """Sign out of a store (or "all"): end the session on the store's side when possible, delete the saved
    sign-in, check nothing is left behind, and say what was done."""
    if store == "all":
        done = [sign_out(p, cfg, s, online) for s in STORE_SITES]
        root = signins_root(cfg)
        for extra in (root.parent / (root.name + ".old"), LEGACY_PROFILE):
            if extra.exists():
                _remove_tree(extra)
        return "\n".join(done)
    label = store_label(store)
    target = profile_dir(cfg, store)
    if store == "itch":   # signs in with an API key, not a browser (a browser sign-in from 2.5.0 is removed too)
        from .vault import forget_key
        had = forget_key(cfg, "itch")
        if target.exists():
            _remove_tree(target)
        if not had:
            return f"{label}: no saved API key."
        return (f"{label}: deleted the saved API key. It still works until you delete it on itch.io too "
                "(Settings, API keys), so do that if you're done with it.")
    if not target.exists():
        _made_with_file(cfg, store).unlink(missing_ok=True)
        from . import kept_pages
        kept_pages.forget(store)
        return f"{label}: no saved sign-in."
    from .stores.policy import online as store_online
    retired = not store_online(store)   # (one Hoard no longer reaches: its sign-in is deleted here, the store never asked)
    if online is None:
        online = not retired and reachable(store)
    online = online and not retired
    # made with a browser that isn't installed any more, it can't be read: the store isn't told, and that's said (the
    # browser chosen now would find itself signed out, and say the store had confirmed it)
    gone = made_with_another(cfg, store) if for_signin(cfg, store) is cfg else None
    lock = ProfileLock(target)
    lock.acquire()
    try:
        # no Hoard program has it (that's the lock): a browser still on it was left behind (one that didn't quit when
        # Hoard let go of it, or a sign-in window's), and would keep its files, or hand the one started below to itself
        end_left_behind([target], grace=0)
        try:
            count = (_cookie_rows(target, "SELECT COUNT(*) FROM cookies") or [(0,)])[0][0]
        except CookiesInUse:   # a browser still has it open; deleting the folder below says so if it can't
            count = None
        remote = _end_store_session(p, cfg, target, store) if online and not gone else None
        end_left_behind([target])
        _remove_signin(target)
        if not target.exists():
            _made_with_file(cfg, store).unlink(missing_ok=True)
            from . import kept_pages
            kept_pages.forget(store)   # (a page kept for a report goes with the sign-in)
    finally:
        lock.release()
    if target.exists():
        raise RuntimeError(f"Couldn't delete {target}. Close any Hoard window using it and try again.")
    # no other store's folder should hold this store's cookies; if one somehow does, clear them there too
    for other in STORE_SITES:
        other_dir = profile_dir(cfg, other)
        try:
            theirs = other != store and other_dir.exists() and any(_on_sites(h, STORE_SITES[store]) for h in _cookie_hosts(other_dir))
        except CookiesInUse:   # in use by a browser: it's open for that store, so its cookies are that store's
            theirs = False
        if theirs and not store_online(other):   # (a sign-in Hoard no longer uses, stores/policy.py: deleted, not opened)
            _forget_signin(cfg, other)
        elif theirs:
            ctx = launch_context(p, cfg, True, other)
            try:
                for site in STORE_SITES[store]:
                    ctx.clear_cookies(domain=re.compile(rf"(^|\.){re.escape(site)}$"))
            finally:
                ctx.close()
    said = (f"{label}: deleted the saved sign-in ({count} {'cookie' if count == 1 else 'cookies'}, plus the store's site data)."
            if count is not None else f"{label}: deleted the saved sign-in and the store's site data.")
    if gone:
        return said + (f" It was made with {gone}, which isn't installed any more, so {label} wasn't told; sign out on "
                       "its website to end that session.")
    if remote:
        return said + f" {label} also confirmed you're signed out."
    if retired:
        return said + f" Hoard no longer contacts {label}, so it wasn't told; sign out on its website to end that session."
    if remote is None:
        return said + f" You're offline, so {label} wasn't told; sign out on its website to end that session."
    return said + f" Couldn't sign out on {label}'s side; sign out on its website to end that session there too."


launch = launch_context


def forget_retired_signins(cfg: dict) -> list[str]:
    """Delete Hoard's saved sign-in for each store it no longer reaches (stores/policy.py), on this computer alone: the
    store is never asked to end the session (that would be reaching it). A browser still on it is ended first. Run as
    Hoard starts; nothing to do once they're gone. Returns the stores whose sign-in was deleted."""
    from .stores.policy import RETIRED
    done = []
    for store in RETIRED:
        try:
            gone = _forget_signin(cfg, store)
        except (SigninsUnprotected, ProfileBusy):   # (being deleted by a sign-out right now, or nowhere safe to look)
            continue
        if gone:
            done.append(store)
            print(f"Deleted Hoard's saved {store_label(store)} sign-in: Hoard no longer reaches {store_label(store)}. "
                  f"Sign out on its website to end that session.", flush=True)
        elif gone is False:
            print(f"Couldn't delete Hoard's saved {store_label(store)} sign-in: it's tried again next time.", flush=True)
    return done


def _forget_signin(cfg: dict, store: str) -> bool | None:
    """Delete a store's saved sign-in on this computer alone, holding its lock, without opening a browser on it or
    asking the store: True once it's gone, False if it couldn't be, None if there was none. Raises ProfileBusy if
    another Hoard program has it."""
    from . import kept_pages
    target = profile_dir(cfg, store)
    if not target.exists():
        return None
    lock = ProfileLock(target)
    lock.acquire()
    try:
        end_left_behind([target], grace=0)
        _remove_signin(target)
        if target.exists():
            return False
        _made_with_file(cfg, store).unlink(missing_ok=True)
        kept_pages.forget(store)
        return True
    finally:
        lock.release()


def settle(page, ms: int = 700) -> None:
    """Give a page time to finish loading: wait for the network to go quiet (at most 15 s), then ms more."""
    try:
        page.wait_for_load_state("networkidle", timeout=15000)
    except Exception:
        pass
    page.wait_for_timeout(ms)


BOT_CHECK_TITLES = ("just a moment", "attention required", "access denied", "verify you are human", "are you a robot")


# Cloudflare's block page, as it shows on a store's website: not a challenge (nothing on it to pass), but its error
# page saying you've been blocked ("block_headline"), or one of its access errors (1005 to 1020: a banned network,
# country or browser signature, a firewall rule, or 1015, too many requests). Its error number and Ray ID, when shown.
CLOUDFLARE_BLOCK_JS = r"""() => {
  const q = s => document.querySelector(s);
  if (q("iframe[src*='challenges.cloudflare.com'], #challenge-form, #cf-challenge-running, #challenge-stage")) return null;
  if (!q("#cf-error-details, #cf-wrapper")) return null;
  const text = ((document.body && document.body.innerText) || "").slice(0, 20000);
  const code = (((q(".cf-error-code") || {}).textContent || "").match(/\d{4}/) || text.match(/Error\s+(10\d\d)\b/) || [])[0] || "";
  const number = (code.match(/\d{4}/) || [""])[0];
  const blocked = !!q("[data-translate='block_headline']") || /you have been blocked/i.test(text);
  if (!blocked && !(+number >= 1005 && +number <= 1020)) return null;   // (5xx and the like: the site down, not a block)
  const ray = (text.match(/Ray ID:?\s*([0-9a-f]{12,20})/i) || [])[1] || "";
  return { code: number, ray };
}"""


def cloudflare_block(page) -> dict | None:
    """Whether the page is Cloudflare's block page, which no check on it lets you past: {"code": its error number,
    "ray": its Ray ID} ("" for what it doesn't say), or None for any other page (a challenge you can pass among them)."""
    try:
        found = page.evaluate(CLOUDFLARE_BLOCK_JS)
    except Exception:
        return None
    if not isinstance(found, dict):
        return None
    return {k: re.sub(r"[^0-9a-fA-F]", "", str(found.get(k) or ""))[:20] for k in ("code", "ray")}


def blocked_by(host: str, found: dict) -> StoreBlocked:
    """The error for a store's website that blocked the browser (found: cloudflare_block's)."""
    said = ", ".join(x for x in (f"Cloudflare error {found['code']}" if found.get("code") else "Cloudflare",
                                 f"Ray ID {found['ray']}" if found.get("ray") else "") if x)
    return StoreBlocked(f"{host} blocked the browser ({said})", code=found.get("code") or "", ray=found.get("ray") or "")


def refuse_if_blocked(page, url: str) -> None:
    """Raise StoreBlocked when the page is Cloudflare's block page (cloudflare_block): a check that ended on it didn't let
    the browser in, and its page isn't the store's (read as one, a Payhip shop came out empty, and its products left
    the list)."""
    found = cloudflare_block(page)
    if found is not None:
        raise blocked_by(urlparse(url).hostname or "the store", found)


def still_checking(page) -> bool:
    """Is the page still a bot check (a challenge, or a check page's title)? Cloudflare's block page isn't one: there's
    nothing on it to pass (cloudflare_block)."""
    if cloudflare_block(page) is not None:
        return False
    try:
        title = page.title().lower()
        challenge = page.locator("iframe[src*='challenges.cloudflare.com'], #challenge-form, "
                                 "#cf-wrapper, #cf-challenge-running").count() > 0
    except Exception:
        return False
    return challenge or any(t in title for t in BOT_CHECK_TITLES)


def goto_past_check(page, url: str, wait_s: float, progress=lambda m: None):
    """goto, but when the store shows a bot check in a visible window, wait (up to wait_s) for you to complete it."""
    try:
        return goto(page, url)
    except Blocked as e:
        if wait_s <= 0 or isinstance(e, StoreBlocked):   # (blocked outright: no check to wait for)
            raise
    progress("The store is checking the browser. Complete the check in the window that opened")
    deadline = time.time() + wait_s
    try:
        while time.time() < deadline:
            page.wait_for_timeout(1500)
            if not still_checking(page):
                refuse_if_blocked(page, url)   # (the check ended on Cloudflare's block page: not let in)
                if urlparse(page.url).path.rstrip("/") != urlparse(url).path.rstrip("/"):
                    return goto(page, url)   # the check sent you elsewhere afterwards: go back to the page wanted
                return None
    except Blocked:
        raise
    except Exception as e:
        if page_gone(page, e):
            raise CheckWindowClosed("its window was closed before the check let Hoard in") from None
        raise
    raise Blocked("the check wasn't completed in time")


def page_gone(page, error: BaseException) -> bool:
    """Whether a page's window, or its whole browser, is gone (closed by hand, or the browser ended), going by the page
    and the error a call on it raised (Playwright's TargetClosedError)."""
    try:
        if page.is_closed():
            return True
    except Exception:
        return True
    return type(error).__name__ == "TargetClosedError" or "has been closed" in str(error)


MAX_PAGE_TEXT = 3 * 1024 * 1024   # a store page's HTML, read in the browser, at most (as wishlists.MAX_PRODUCT_PAGE)


def browser_page(page, url: str, hosts: tuple, wait_s: float, progress=lambda m: None) -> tuple[str, str] | None:
    """Issue #387: a store's public page read in Hoard's own browser for that store, where Hoard's plain request is
    refused (a bot check): only an https address on those hosts, and only if it ends up on one; a check showing in
    the window waits for you to complete it (goto_past_check). (Its HTML, "text/html"), or None."""
    parts = urlparse(url)
    if parts.scheme != "https" or (parts.hostname or "").lower() not in hosts:
        return None
    goto_past_check(page, url, wait_s, progress)
    settle(page, 500)
    refuse_if_blocked(page, url)
    if still_checking(page):
        raise Blocked("the store's check wasn't completed")
    end = urlparse(page.url)
    if end.scheme != "https" or (end.hostname or "").lower() not in hosts:
        return None
    if end.path.rstrip("/") != parts.path.rstrip("/"):   # (a product taken down: its store shows another page, #478)
        raise PageLoadError(f"{end.hostname} showed another page instead ({end.path or '/'}): the product may have been "
                            "taken down", "moved")
    return page.content()[:MAX_PAGE_TEXT], "text/html"


class PageLoadError(RuntimeError):
    """A page that didn't load: the browser's own reason (code: ERR_TOO_MANY_REDIRECTS, ...), and the addresses it
    went through on the way (hops: (status, address), each redirect in turn)."""

    def __init__(self, message: str, code: str = "", hops=()):
        super().__init__(message)
        self.code, self.hops = code, list(hops)


# The browser's reason for an error page, from the page itself: when a page fails partway through its redirects (a
# loop that crosses from one site to another, say), the browser shows its own error page instead, and all Playwright
# says is that the navigation "is interrupted by another navigation to chrome-error://chromewebdata/".
ERROR_PAGE_CODE_JS = """() => {
  try { if (window.loadTimeData && loadTimeData.data_ && loadTimeData.data_.errorCode) return loadTimeData.data_.errorCode; } catch (e) {}
  const el = document.querySelector('.error-code, #error-code');
  return el ? el.textContent.trim() : '';
}"""


def error_page_code(page) -> str:
    """ERR_... from the browser's error page when that's what's showing, else ''."""
    try:
        if not str(page.url).startswith(("chrome-error:", "edge-error:")):
            return ""
        code = str(page.evaluate(ERROR_PAGE_CODE_JS) or "")
    except Exception:
        return ""
    m = re.search(r"ERR_[A-Z0-9_]+", code)
    return m.group(0) if m else ""


def hops_text(hops) -> str:
    """The addresses a page went through, briefly (no query strings: they can carry sign-in tokens)."""
    out = []
    for status, url in list(hops)[:12]:
        u = urlparse(url)
        out.append(f"{status} {u.hostname or ''}{u.path}")
    return " -> ".join(out) + (" -> ..." if len(hops) > 12 else "")


def goto(page, url: str):
    """Navigate and fail loudly on an error or bot-check page, so it never looks like an empty library. A page that
    doesn't load at all raises PageLoadError, with the browser's reason and the redirects it went through."""
    hops = []
    pace.before(url)   # (Jinxxy's: kept to its limit, issue #262)

    def seen(r):
        """Note each page the main frame goes to, to say where a page that didn't load was sent."""
        try:
            if r.request.is_navigation_request() and r.frame == page.main_frame:
                hops.append((r.status, r.url))
        except Exception:
            pass
    try:
        page.on("response", seen)
    except Exception:   # (a page that can't report its responses still loads)
        pass
    try:
        resp = page.goto(url, wait_until="domcontentloaded")
    except Exception as e:
        text = str(e)
        m = re.search(r"net::(ERR_[A-Z0-9_]+)", text)
        code = (m.group(1) if m else "") or error_page_code(page)
        if code or "chrome-error://" in text:
            raise PageLoadError(f"net::{code or 'ERR_FAILED'} at {url}", code, hops) from None
        raise
    finally:
        try:
            page.remove_listener("response", seen)
        except Exception:
            pass
    status = resp.status if resp is not None else 200
    try:
        title = page.title().lower()
        challenge = page.locator("iframe[src*='challenges.cloudflare.com'], #challenge-form, "
                                 "#cf-wrapper, #cf-challenge-running").count() > 0
    except Exception:
        title, challenge = "", False
    if challenge or any(t in title for t in BOT_CHECK_TITLES) or status in (403, 429, 503):
        found = cloudflare_block(page)
        if found is not None:
            raise blocked_by(urlparse(url).hostname or "the store", found)
        raise Blocked(f"{urlparse(url).hostname} answered HTTP {status}" if status >= 400 else "bot check",
                      check=challenge or any(t in title for t in BOT_CHECK_TITLES))
    if status >= 400:
        raise RuntimeError(f"{urlparse(url).hostname} answered HTTP {status}")
    return resp


def has_password_field(page) -> bool:
    """True when the page shows a password box, which here means a sign-in form."""
    try:
        return page.locator("input[type=password]").count() > 0
    except Exception:
        return False
