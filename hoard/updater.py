"""Updating Hoard: is there a newer release on GitHub, and, for the installed Windows app, getting and running it.

What it asks, and when: GitHub's list of Hoard's releases (api.github.com), when you choose Check for updates in
Settings, or once a day when Hoard starts if you've turned on "Check for updates automatically" (off unless you
do). GitHub sees your IP address and "Hoard/<version>", as with any page you open there; nothing else is sent.

Updating (only in the app installed with Hoard-Setup, on Windows): the new version's Hoard-Setup-<version>.exe is
downloaded through egress (https to public addresses only, redirects checked one at a time) into updates/ in
Hoard's app-data folder, and only kept when its SHA-256 matches both the one GitHub lists for the file and the
release's SHA256SUMS-windows.txt. Hoard then quits cleanly (a download in progress resumes next time), runs it,
and the installer opens the new Hoard when it's done. Your settings, library, sign-ins and downloads aren't
touched: an update replaces only the program files.

The Tauri and Nuitka build (hoard/shell.py) is updated by its window instead, with Tauri's updater: Hoard picks the
release as above, and the window downloads the file for this computer that the release's Hoard-update.json lists, keeps
it only when it matches its signature (made with a key only the release workflow holds; its public half is built into
the window), and installs it once Hoard has quit cleanly, then opens the new Hoard. Not in the Flatpak, which Flatpak
itself updates.

Everything else is told there's a newer version, with a link to it and which file to get (how_to_update): the
Mac app its .pkg for this Mac's chip, the Flatpak its .flatpak bundle, a copy from the portable zip (no longer
published from 4.3.6: antivirus engines kept flagging it) the installer, and pip or source the releases page.
"""
from __future__ import annotations

from . import storage

import hashlib
import json
import re
import subprocess
import sys
import threading
import time
from pathlib import Path
from urllib.parse import urlparse

from . import __version__, egress
from .paths import data_dir
from .versions import TAG, is_beta, version_of  # noqa: F401  (one definition: hoard/versions.py)
from .safety import DataFileError
from .storage import read_document as read_json_file, write_document as write_file_safely

REPO = "Soloflighter1010/Hoard-Asset-Manager"
API = "https://api.github.com"
RELEASES_PAGE = f"https://github.com/{REPO}/releases"
SETUP_NAME = "Hoard-Setup-{}.exe"
SUMS_NAME = "SHA256SUMS-windows.txt"
# The Tauri and Nuitka build updates through its window (shell/src/main.rs: Tauri's updater): a release's manifest of
# its files for each system and their signatures, checked against the key built into the window. Hoard chooses the
# release (its channel, what's new); the window downloads, checks and installs it.
UPDATE_NAME = "Hoard-update.json"
DOWNLOADS = f"https://github.com/{REPO}/releases/download/"
MAX_SETUP = 400 * 1024 * 1024
MAX_SUMS = 64 * 1024
DAY = 24 * 60 * 60
INSTALLER_ARGS = ("/SILENT", "/SP-", "/NORESTART", "/RELAUNCH=1")   # see packaging/hoard.iss: RelaunchAfterUpdate
# 5.2.0 beta 5 is the last Hoard built with PyInstaller (its window pywebview's). The versions after it are built with
# Tauri and Nuitka, and install as a new app: their installer isn't this one's, so this Hoard never installs one of
# them itself. It says to uninstall it first (your library, settings and sign-ins aren't the program's, and stay),
# then install the new one: Settings' Hoard updates, and a note under the bar (the page: moving_kind).
LAST_BUILT_THIS_WAY = "5.2.0-beta.5"


class UpdateRefused(Exception):
    """A download that isn't the file the release says it is, or a release Hoard can't use."""


def newer(candidate: str, than: str | None = None) -> bool:
    """Is candidate a newer version than than (this copy's, unless given: read when asked, not when Hoard started)?"""
    a, b = version_of(candidate), version_of(than if than is not None else __version__)
    return bool(a and b and a > b)


def _file_path() -> Path:
    """Where the last update check is kept (when, and what it found)."""
    return data_dir() / "update.json"


def updates_dir() -> Path:
    """Where an installer is downloaded and checked before it runs."""
    return data_dir() / "updates"


def installed_copy() -> bool:
    """Is this the app Hoard-Setup installed on Windows (not the portable zip, pip or source)? The installer
    leaves its uninstaller next to Hoard.exe; the portable zip never has one."""
    if sys.platform != "win32" or not getattr(sys, "frozen", False):
        return False
    return any(Path(sys.executable).parent.glob("unins*.exe"))


def can_update_itself() -> bool:
    """Can this copy install an update itself? The Windows app Hoard-Setup installed; or the Tauri and Nuitka build,
    when its window says it can (with the updates' key, and not the Flatpak, which Flatpak updates)."""
    from . import shell
    if shell.BUILD:
        return bool(shell.SHELL and shell.SHELL.can_update)
    return installed_copy()


def built_another_way(version: str) -> bool:
    """Is version one of the Tauri and Nuitka builds after this one (any version after LAST_BUILT_THIS_WAY)? Never
    in the Tauri and Nuitka build itself: it's built that way already, and has nothing to uninstall to move."""
    from . import shell
    return not shell.BUILD and newer(version, LAST_BUILT_THIS_WAY)


def moving_kind() -> str:
    """Which copy of the last PyInstaller build this is, for what to uninstall before the new Hoard: "windows"
    (installed with Hoard-Setup), "mac" (the .pkg's app), "flatpak", "portable" (a copy from the old portable zip);
    "" for pip or source, which aren't built this way and have nothing to uninstall, and for the Tauri and Nuitka
    build, which is the new way already (it's frozen too, and its Flatpak is a Flatpak: the note showed in it)."""
    from .paths import in_flatpak
    from . import shell
    if shell.BUILD:
        return ""
    if in_flatpak():
        return "flatpak"
    if not getattr(sys, "frozen", False):
        return ""
    if sys.platform == "darwin":
        return "mac"
    if sys.platform == "win32":
        return "windows" if installed_copy() else "portable"
    return ""


def how_to_update(version: str) -> str:
    """What to download to update a copy of Hoard that can't update itself, for this kind of copy."""
    from .paths import in_flatpak
    from . import shell
    if shell.BUILD:   # (the Tauri and Nuitka build, when it can't update itself: no version in these, to translate)
        if in_flatpak():
            return ("Download the new Hoard's .flatpak from its release and open it, or run flatpak install with it. "
                    "It replaces this one, and your library, settings, sign-ins and downloads stay.")
        return ("Download the new Hoard for your system from its release (the installer, the .dmg, the AppImage or "
                "the .deb) and install it over this one. Your library, settings, sign-ins and downloads stay.")
    if in_flatpak():
        return (f"Download Hoard-{version}-linux-x86_64.flatpak from the releases page and open it, or run "
                f"flatpak install Hoard-{version}-linux-x86_64.flatpak. It replaces this one.")
    if sys.platform == "darwin" and getattr(sys, "frozen", False):
        import platform
        chip = "apple-silicon" if platform.machine() == "arm64" else "intel"
        return (f"Download Hoard-{version}-macos-{chip}.pkg from the releases page and open it. It replaces this "
                "one in Applications.")
    if sys.platform == "win32" and getattr(sys, "frozen", False):   # a copy from the portable zip
        return (f"Download Hoard-Setup-{version}.exe from the releases page and run it: the portable zip isn't "
                "published any more. Your settings, library and downloads carry over, and from then on Hoard "
                "updates itself. Delete this folder afterwards.")
    return "Download it from the releases page and install it over this one."


def _session():
    """A session for GitHub's API, through egress, saying it's Hoard."""
    s = egress.session(f"Hoard/{__version__}")
    s.headers.update({"Accept": "application/vnd.github+json", "X-GitHub-Api-Version": "2022-11-28"})
    return s


def _for_this_computer(release: dict) -> bool:
    """Is there anything in this release for this computer? The Mac app's question: betas aren't made for Macs for now
    (24 December 2026: release.yml), and one without a Mac's files isn't an update for it."""
    from . import shell
    if sys.platform != "darwin" or not shell.BUILD:
        return True
    return any("-macos-" in str(a.get("name")) for a in release.get("assets") or [] if isinstance(a, dict))


def pick_latest(releases, betas: bool = False) -> dict | None:
    """The newest published Hoard release in GitHub's list: not a draft, tagged vX.Y.Z, and not a pre-release
    unless betas (Settings: Get beta updates), when a beta, tagged vX.Y.Z-beta.N, counts too (in the Mac app, one with
    files for a Mac)."""
    best = None
    for r in releases if isinstance(releases, list) else []:
        if not isinstance(r, dict) or r.get("draft"):
            continue
        tag = str(r.get("tag_name") or "")
        if not betas and (r.get("prerelease") or is_beta(tag)):
            continue
        if is_beta(tag) and not _for_this_computer(r):
            continue
        v = version_of(tag) if tag.startswith("v") else None
        if v and (best is None or v > best[0]):
            best = (v, r)
    return best[1] if best else None


def _asset(release: dict, name: str) -> dict | None:
    """The release's file of this name, if it has one."""
    return next((a for a in release.get("assets") or [] if isinstance(a, dict) and a.get("name") == name), None)


def describe(release: dict) -> dict:
    """What the page shows about a release."""
    version = str(release["tag_name"])[1:]   # (pick_latest only gives releases tagged as a Hoard version)
    url = str(release.get("html_url") or "")
    return {"version": version, "notes": str(release.get("body") or "")[:4000],
            "url": url if url.startswith(f"https://github.com/{REPO}/") else RELEASES_PAGE,
            "published": str(release.get("published_at") or "")[:40],
            # (one built another way is never installed by this one: it's another app, uninstall this one first)
            "has_installer": bool(_asset(release, SETUP_NAME.format(version)) and _asset(release, SUMS_NAME))
                             and not built_another_way(version),
            # the Tauri and Nuitka build's update: its manifest, from Hoard's own releases only
            "update_url": _update_url(release)}


def _update_url(release: dict) -> str:
    """The address of a release's Hoard-update.json, if it has one on Hoard's own releases."""
    url = str((_asset(release, UPDATE_NAME) or {}).get("browser_download_url") or "")
    return url if url.startswith(DOWNLOADS) and url.endswith("/" + UPDATE_NAME) else ""


def fetch_latest(betas: bool = False) -> dict | None:
    """Ask GitHub for Hoard's releases (one request) and return the newest, or None when there's none."""
    r = egress.get(_session(), f"{API}/repos/{REPO}/releases", [urlparse(API).hostname], params={"per_page": 30},
                   timeout=20)
    if r.status_code == 403 or r.status_code == 429:
        raise RuntimeError("GitHub asked Hoard to slow down. Try again in an hour.")
    r.raise_for_status()
    try:
        return pick_latest(r.json(), betas)
    except ValueError:
        raise RuntimeError("GitHub's answer wasn't the list of releases Hoard asked for") from None


def parse_sums(text: str) -> dict[str, str]:
    """SHA256SUMS lines ("<64 hex>  <name>") as {name: hash}."""
    sums = {}
    for line in text.splitlines():
        m = re.fullmatch(r"([0-9a-fA-F]{64})\s+\*?(\S.*?)\s*", line.strip().lstrip("\ufeff"))
        if m:
            sums[m[2]] = m[1].lower()
    return sums


def sha256_of(path: Path) -> str:
    """A file's SHA-256, read a megabyte at a time."""
    h = hashlib.sha256()
    with open(path, "rb") as fh:
        for chunk in iter(lambda: fh.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


def expected_hash(release: dict, name: str, sums_text: str) -> str:
    """The SHA-256 a release's file must have: the one in its SHA256SUMS file, and the one GitHub lists for the file
    (when it does) must agree. Raises UpdateRefused when there's no hash, or they don't."""
    from_sums = parse_sums(sums_text).get(name)
    if not from_sums:
        raise UpdateRefused(f"the release's {SUMS_NAME} doesn't list {name}, so it can't be checked")
    digest = str((_asset(release, name) or {}).get("digest") or "")
    if digest.startswith("sha256:") and digest[7:].lower() != from_sums:
        raise UpdateRefused(f"GitHub and the release's {SUMS_NAME} disagree about {name}")
    return from_sums


def download_installer(release: dict, progress=lambda m: None) -> Path:
    """Download a release's Hoard-Setup and check it (see the module's notes). Returns where it is. A file that
    doesn't check out is deleted, never run."""
    info = describe(release)
    name = SETUP_NAME.format(info["version"])
    setup, sums = _asset(release, name), _asset(release, SUMS_NAME)
    if not setup or not sums:
        raise UpdateRefused(f"Hoard {info['version']} has no Windows installer to update with")
    size = setup.get("size")
    if not isinstance(size, int) or not 0 < size <= MAX_SETUP:
        raise UpdateRefused("the installer isn't a size Hoard expects")
    sess = egress.session(f"Hoard/{__version__}")   # files come from GitHub's file hosts: nothing but the name
    progress("Checking the release")
    r = egress.get(sess, str(sums.get("browser_download_url") or ""), [], stay_on_sites=False, timeout=30)
    r.raise_for_status()
    if len(r.content) > MAX_SUMS:
        raise UpdateRefused(f"the release's {SUMS_NAME} is too large")
    want = expected_hash(release, name, r.content.decode("utf-8", "replace"))
    folder = updates_dir()
    folder.mkdir(parents=True, exist_ok=True)
    dest = folder / name
    progress(f"Downloading Hoard {info['version']}")
    try:
        egress.download(sess, str(setup.get("browser_download_url") or ""), dest, [], desc=name)
        if dest.stat().st_size != size:
            raise UpdateRefused("the installer isn't the size GitHub lists for it")
        if sha256_of(dest) != want:
            raise UpdateRefused("the installer doesn't match the release's checksum, so Hoard deleted it")
    except BaseException:
        dest.unlink(missing_ok=True)
        dest.with_name(dest.name + ".part").unlink(missing_ok=True)
        raise
    write_file_safely(dest.with_name(dest.name + ".sha256"), want)
    return dest


def ready_installer(path: Path) -> bool:
    """Is path a downloaded installer that still matches the checksum it was checked against?"""
    try:
        want = path.with_name(path.name + ".sha256").read_text("utf-8").strip()
        return (path.parent == updates_dir() and path.is_file() and not path.is_symlink()
                and re.fullmatch(r"[0-9a-f]{64}", want) is not None and sha256_of(path) == want)
    except OSError:
        return False


def run_installer(path: Path) -> bool:
    """Start a checked installer, on its own, after Hoard has stopped. It closes nothing of yours (Hoard has already
    quit) and opens the new Hoard when it's finished. Returns whether it started."""
    if not ready_installer(path):
        print(f"Didn't run {path.name}: it no longer matches its checksum.")
        return False
    flags = 0
    if sys.platform == "win32":
        flags = subprocess.DETACHED_PROCESS | subprocess.CREATE_NEW_PROCESS_GROUP
    try:
        subprocess.Popen([str(path), *INSTALLER_ARGS], close_fds=True, creationflags=flags, cwd=str(path.parent))
    except OSError as e:
        print(f"Couldn't start the update ({e}). It's in {path.parent}: run it yourself.")
        return False
    print(f"Updating with {path.name}")
    return True


def tidy() -> None:
    """Delete installers for this version or older: an update that finished leaves its installer behind."""
    folder = updates_dir()
    if not folder.is_dir():
        return
    for f in folder.iterdir():
        m = re.fullmatch(r"Hoard-Setup-(\d+\.\d+\.\d+(?:-beta\.\d+)?)\.exe(\.sha256|\.part)?", f.name)
        if m and not newer(m[1]):
            try:
                f.unlink()
            except OSError:
                pass


class Updates:
    """The server's view of updates: the last check, and an update being downloaded. One at a time."""

    def __init__(self, cfg: dict):
        self.cfg = cfg
        self._lock = threading.Lock()
        try:
            saved = read_json_file(_file_path()) if storage.is_file(_file_path()) else {}
        except (DataFileError, OSError):
            saved = {}
        saved = saved if isinstance(saved, dict) else {}
        latest = saved.get("latest")
        latest = latest if isinstance(latest, dict) and version_of(latest.get("version")) else None
        checked = saved.get("checked")
        checked = float(checked) if isinstance(checked, (int, float)) else 0.0
        self.state = {"current": __version__, "checked": checked, "latest": latest, "busy": False, "message": "",
                      "error": ""}
        self.pending: Path | None = None   # checked and waiting to run once Hoard has stopped
        self.on_available = None   # (version): a newer Hoard was found (issue #230)
        self._told = ""
        self.scheduler = None

    def view(self, can_install: bool) -> dict:
        """The update state, for the page: whether a newer version is available (a beta only with beta updates on), and
        whether this copy can install it."""
        latest = self.state["latest"]
        if latest and is_beta(latest.get("version")) and not self.cfg.get("beta_updates"):
            latest = None   # found while beta updates were on, and they've been turned off since
        available = bool(latest and newer(latest.get("version", "")))
        from . import shell
        installable = latest and (latest.get("update_url") if shell.BUILD else latest.get("has_installer"))
        return {**self.state, "latest": latest, "available": available, "can_install": bool(can_install and available
                and installable and not built_another_way(latest.get("version", ""))),
                "auto": bool(self.cfg.get("check_for_updates")),
                # the last Hoard built this way: which copy (what to uninstall), and whether the newer one is the new way
                "moving_kind": moving_kind(), "moving": bool(available and built_another_way(latest.get("version", ""))),
                "releases_page": RELEASES_PAGE, "how": how_to_update(latest["version"]) if available else "",
                "betas": bool(self.cfg.get("beta_updates")), "beta": bool(available and is_beta(latest["version"]))}

    def _save(self) -> None:
        """Keep when Hoard last checked and what it found."""
        try:
            write_file_safely(_file_path(), json.dumps({"checked": self.state["checked"], "latest": self.state["latest"]}))
        except OSError:
            pass

    def check(self) -> dict:
        """Ask GitHub now. Raises when it can't be reached or answers strangely; the last answer is kept. A newer
        version is news, once a run (issue #230: on_available, for notifications through Apprise)."""
        release = fetch_latest(bool(self.cfg.get("beta_updates")))
        with self._lock:
            self.state.update(checked=time.time(), latest=describe(release) if release else None, error="")
            self._save()
        latest = self.view(False)
        if latest["available"] and latest["latest"]["version"] != self._told and self.on_available:
            self._told = latest["latest"]["version"]
            try:
                self.on_available(self._told)
            except Exception:  # noqa: BLE001 - news never stops a check
                pass
        return self.state

    def due(self) -> bool:
        """Are automatic checks on (Settings, Updates: on unless you turn them off)?"""
        return bool(self.cfg.get("check_for_updates"))

    def check_in_background(self, every: float = DAY) -> None:
        """When Hoard starts, while automatic checks are on: a check, in the background so nothing waits for GitHub,
        then one a day for as long as Hoard stays open (it often does, in the taskbar). A check that fails (offline,
        say) is said in Hoard's log, and tried again next time."""
        from .scheduler import Scheduler
        if self.scheduler is None:
            self.scheduler = Scheduler(persistent=False)
        self.scheduler.add("hoard-update-check", "Checking Hoard updates", lambda context: self.check() if self.due() else None,
                           every=every)

    def start_install(self, on_ready) -> str | None:
        """Download and check the newest release's installer in the background, then call on_ready() (which quits
        Hoard, so it runs). Returns why it can't start, or None."""
        with self._lock:
            if self.state["busy"]:
                return "Hoard is already getting the update."
            self.state.update(busy=True, message="Starting", error="")

        def run():
            """Find the newest release, download and check its installer, then let Hoard close so it runs."""
            try:
                release = fetch_latest(bool(self.cfg.get("beta_updates")))
                if not release or not newer(describe(release)["version"]):
                    raise UpdateRefused("Hoard is up to date.")
                if built_another_way(describe(release)["version"]):   # (another app: uninstall this one first)
                    raise UpdateRefused("Hoard is built a new way from this version: uninstall this one, then install it.")
                self.state["latest"] = describe(release)
                from . import shell
                if shell.BUILD:   # (the window gets it, checks its signature and installs it once Hoard has quit)
                    self._through_shell(shell.SHELL, self.state["latest"])
                    self.state.update(message="Closing Hoard to update")
                    shell.SHELL.send(do="install")
                    on_ready()
                    return
                path = download_installer(release, lambda m: self.state.update(message=m))
                self.pending = path
                self.state.update(message="Closing Hoard to update")
                on_ready()
            except Exception as e:
                why = str(e) if isinstance(e, (UpdateRefused, egress.UnsafeRequest)) else f"{type(e).__name__}: {e}"
                print(f"The update didn't download ({why})")
                self.state.update(busy=False, message="", error=f"The update didn't download: {why}"[:400])
        from .scheduler import Scheduler
        if self.scheduler is None:
            self.scheduler = Scheduler(persistent=False)
        self.scheduler.call("Installing Hoard update", run)
        return None


    def _through_shell(self, window, latest: dict) -> None:
        """The Tauri and Nuitka build's update, by its window: downloaded and checked against its signature, with how
        far it's got said as the installer's download is. Raises if it can't be had."""
        if window is None or not window.can_update:
            raise UpdateRefused("this copy of Hoard can't update itself: download the new one from its release")
        if not latest.get("update_url"):
            raise UpdateRefused("the release has no update for this build: download it from its release")
        version = latest["version"]

        def progress(got: int, total: int | None):
            """How far the window has got, said in Settings as the installer's download is."""
            mb = lambda n: f"{n / (1024 * 1024):.0f} MB"
            self.state.update(message=f"Downloading Hoard {version}" + (f" ({mb(got)} of {mb(total)})" if total else ""))
        progress(0, None)
        window.get_update(latest["update_url"], version, progress)


def finish(updates: "Updates | None") -> bool:
    """After Hoard has stopped: run the installer that was downloaded, if there is one."""
    path = getattr(updates, "pending", None)
    return bool(path) and run_installer(path)


__all__ = ["Updates", "finish", "tidy", "installed_copy", "newer", "pick_latest", "RELEASES_PAGE"]
