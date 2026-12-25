"""First-run setup: what Hoard's onboarding assistant checks and does.

The assistant (in the Library page) walks through: the browser Hoard uses to sign in to stores, which stores
you use, signing in to each, Payhip shops, the downloads folder, and bringing over an older Hoard. Everything it
does is also available on its own, so it can be run again from Settings at any time.
"""
from __future__ import annotations

import subprocess
import sys
from pathlib import Path

from .browser import (BROWSER_NAMES, FOUND, NAMED, CookiesInUse, _cookie_hosts, _on_sites, _playwright, browser_name,
                      channel_installed, chosen_channel, profile_dir, use_browsers_folder, STORE_SITES)
from .config import payhip_shops, root_dir, save_config
from .library import STORES, Library
from .paths import LIBRARY_FILE, default_downloads
from .safety import DataFileError, read_json_file
from .stores import policy



def own_browser_installed() -> bool:
    """Is Playwright's Chromium (Hoard's own browser) downloaded?"""
    try:
        with _playwright()() as p:
            return Path(p.chromium.executable_path).is_file()
    except Exception:
        return False


def installed_browsers(cfg: dict) -> list[str]:
    """The browsers Hoard can sign in with that are on this computer (Edge, Chrome, Brave, Vivaldi, Opera, Opera GX;
    the one you chose by its path, when it's there), for the setup assistant to offer."""
    return [c for c in (*NAMED, *FOUND, "custom") if channel_installed(c, cfg)]


def browser_status(cfg: dict) -> dict:
    """Which browser Hoard will use to sign in to stores, whether it's ready, and the others it could use here."""
    channel, found = chosen_channel(cfg), installed_browsers(cfg)
    if channel != "chromium" and channel in found:
        return {"channel": channel, "name": browser_name(channel, cfg), "ready": True, "can_install": False, "note": "",
                "found": found, "names": {c: browser_name(c, cfg) for c in found}}
    # Hoard's own browser: chosen, or standing in for a chosen browser that isn't installed (use_channel)
    ready = own_browser_installed()
    note = ""
    if channel != "chromium":
        note = (f"{browser_name(channel, cfg)} isn't installed on this computer, so Hoard uses its own browser"
                + ("." if ready else " once that's installed."))
    if not ready and sys.platform.startswith("linux"):
        hint = linux_libraries_hint()
        if hint:
            note += (" " if note else "") + hint
    return {"channel": "chromium", "name": BROWSER_NAMES["chromium"], "ready": ready, "can_install": not ready, "note": note,
            "found": found, "names": {c: browser_name(c, cfg) for c in found}}


def linux_libraries_hint() -> str:
    """What to do on Linux when Hoard's browser won't start for want of the system libraries Chromium needs, for how
    this Hoard was installed. A command only works from source (the AppImage and the .deb carry their own Python, so
    `python -m playwright install-deps` isn't there to run); the Flatpak's libraries come with its runtime, so there's
    nothing to say."""
    from .paths import in_flatpak
    from . import shell
    if in_flatpak():
        return ""
    if shell.BUILD or getattr(sys, "frozen", False):   # the AppImage or the .deb
        return ("If Hoard's browser won't start, Linux may be missing libraries it needs, such as libnss3 and libgbm1: "
                "install them with your system's package manager. Or install Google Chrome, Microsoft Edge or Brave, "
                "whose packages bring them in, and choose it here instead.")
    return ("If Hoard's browser won't start, Linux may be missing libraries it needs. To install them, run "
            ".venv/bin/python -m playwright install-deps chromium in Hoard's folder.")


def install_reason(lines: list[str]) -> str:
    """Why the browser download failed, in the installer's own words: its last line that names an error, or else its
    last line ("" when it said nothing). Shown under Hoard's own explanation, for someone to look up or report."""
    said = [line.strip() for line in lines if line and line.strip()]
    for line in reversed(said):
        if "error" in line.lower() or "failed" in line.lower():
            return line[:300]
    return said[-1][:300] if said else ""


_installing: list = []   # the browser download running now, for Force stop (stop_install)


def stop_install() -> None:
    """End the browser download that's running, if one is (Force stop). It's started again from scratch next time."""
    for proc in list(_installing):
        try:
            proc.kill()
        except OSError:
            pass


def install_browser(progress, stop=None) -> None:
    """Download Hoard's own browser (Playwright's Chromium), reporting progress. The same as
    `python -m playwright install chromium`, without anyone needing a command line."""
    from playwright._impl._driver import compute_driver_executable, get_driver_env
    use_browsers_folder()   # the same folder the browser is launched from
    node, cli = compute_driver_executable()
    flags = subprocess.CREATE_NO_WINDOW if sys.platform == "win32" else 0
    proc = subprocess.Popen([str(node), str(cli), "install", "chromium"], env=get_driver_env(), stdout=subprocess.PIPE,
                            stderr=subprocess.STDOUT, creationflags=flags)
    _installing.append(proc)
    if stop is not None and stop.is_set():   # Force stop came just as it started: stop_install had nothing to end yet
        proc.kill()
    try:
        _read_install(proc, progress)
    finally:
        _installing.remove(proc)


def _read_install(proc, progress) -> None:
    """Pass on the download's progress, line by line, until it ends."""
    buf = b""
    while True:
        chunk = proc.stdout.read(256)
        if not chunk:
            break
        buf += chunk
        *lines, buf = buf.replace(b"\r", b"\n").split(b"\n")   # progress bars redraw with \r
        for line in lines:
            text = line.decode("utf-8", "replace").strip()
            if text:
                progress(text)
    if proc.wait() != 0:
        raise RuntimeError("the browser download didn't finish. Check your connection and try again.")


def browser_problem(error: BaseException) -> str | None:
    """A plain explanation when an error means the sign-in browser is missing, or None."""
    text = str(error)
    if "Executable doesn't exist" in text or "playwright install" in text:
        return "Hoard's browser isn't installed yet. Open Settings, choose Set up Hoard, and install it; it takes a minute."
    if "distribution" in text and "is not found" in text:
        return ("The browser chosen in Settings isn't installed on this computer. Choose another in Settings, or open "
                "Set up Hoard to install Hoard's own browser.")
    return None


_last_signed_in: dict[str, bool] = {}   # each store's last answer, for while its browser is open


def signed_in(cfg: dict, store: str, lib: Library | None = None) -> bool:
    """Does Hoard hold a sign-in for this store? (Cookies for the store's site in its profile; whether the store
    still accepts them is only known when Hoard next reads the store.) Given the library, a store that said Hoard isn't
    signed in when it was last asked is believed: it gives cookies to anyone who opens a page, so reading one you'd never
    signed in to made it look signed in, with no way to sign in.

    While a browser has the store's profile open (signing in, or reading the store), Windows won't let its
    cookies be read, so the last answer stands until the browser closes. (In 2.8.4 the question failed then,
    and the setup assistant and anything else asking it went without an answer.)"""
    if store == "itch":   # an API key, not a browser sign-in
        from .vault import has_key
        return has_key(cfg, "itch")
    if lib is not None and lib.signed_out(store):
        return False
    profile = profile_dir(cfg, store)
    try:
        answer = profile.exists() and any(_on_sites(h, STORE_SITES[store]) for h in _cookie_hosts(profile))
    except CookiesInUse:
        return _last_signed_in.get(store, False)
    _last_signed_in[store] = answer
    return answer


def setup_status(cfg: dict, lib: Library | None = None) -> dict:
    """Everything the assistant shows, in one go. Given the library, a store Hoard no longer reaches also says how
    many of your products are from it ("kept"), so its note is shown only to someone who has some."""
    items = lib.snapshot()[0] if lib else []
    return {
        "done": bool(cfg.get("setup_done")),
        "browser": browser_status(cfg),
        # (a store Hoard no longer reaches says why, in its place: it isn't offered, stores/policy.py)
        "stores": {s: {"label": STORES[s]["label"], "enabled": bool(cfg[s].get("enabled", True)),
                       "signed_in": signed_in(cfg, s, lib), "retired": policy.why(s),
                       "kept": sum(1 for i in items if i["store"] == s) if policy.why(s) else 0} for s in STORES},
        "payhip_shops": payhip_shops(cfg),
        "root": str(root_dir(cfg)), "default_root": str(default_downloads()),
    }


def migrate_from(cfg: dict, folder: Path, config_path: Path | None, lib: Library | None = None) -> str:
    """Bring a Hoard 1.x setup across: its library list and its downloads folder. (Sign-ins and tags already live
    in Hoard's app-data folder, so they carry over by themselves.) Returns what was done, in words."""
    folder = Path(folder).expanduser().resolve()
    if not folder.is_dir():
        return f"There's no folder at {folder}."
    places = [folder, folder / "Hoard", folder / "HoardDownloader", folder.parent / "Hoard", folder.parent / "HoardDownloader"]
    done, notes = [], []
    old_list = next((p / "library.json" for p in places if (p / "library.json").is_file()), None)
    if old_list:
        new = lib or Library(LIBRARY_FILE)   # the running app's own list, when there is one
        if new.data["items"]:
            n = len(new.data["items"])
            notes.append(f"Hoard already has a library list ({n} {'item' if n == 1 else 'items'}), so the old one wasn't copied.")
        else:
            with new.lock:
                new.data = Library(old_list).data   # checked and cleaned as it's read
                new.save()
            n = len(new.data["items"])
            done.append(f"your library list ({n} {'item' if n == 1 else 'items'})")
    old_cfg = next((p / "config.json" for p in places if (p / "asset_dl.py").is_file() and (p / "config.json").is_file()), None)
    if old_cfg:
        try:
            old = read_json_file(old_cfg, 1024 * 1024)
        except DataFileError:
            old = {}
        if not isinstance(old, dict):   # not settings at all: the defaults, as for no file
            old = {}
        value = str(old.get("root") or "downloads")
        root = Path(value).expanduser()
        root = root if root.is_absolute() else (old_cfg.parent / root).resolve()
        if root.is_dir():
            cfg["root"] = str(root)
            for store in STORES:
                if isinstance(old.get(store), dict):
                    cfg[store].update({k: v for k, v in old[store].items()
                                       if k in ("enabled", "include_gifts", "include_archived") and isinstance(v, bool)})
            save_config(cfg, config_path)
            done.append(f"your downloads folder ({root})")
        else:
            notes.append(f"The old downloads folder ({root}) doesn't exist, so it wasn't used.")
    if done:
        return "Brought over " + " and ".join(done) + ". Sign-ins and tags carry over by themselves. " + " ".join(notes)
    return " ".join(notes) or f"Found no earlier Hoard in or next to {folder}. Choose the folder you ran Hoard 1.x from."
