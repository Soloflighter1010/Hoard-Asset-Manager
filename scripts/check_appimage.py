"""Issue #423: the AppImage opened once, then wouldn't open again. This starts an AppImage with a home folder of its
own, on the screen it's given (in CI: xvfb-run), unpacked each time as CI has no FUSE (APPIMAGE_EXTRACT_AND_RUN, so
it runs from a new place each start, as a mounted one does), and checks that:

1. it starts: its server answers at the address it notes in running.json;
2. a second start while it runs hands over to it and ends, starting no other server;
3. its window ending (killed, as a crash would end it) ends its server, leaving nothing behind (running.json goes);
4. it starts again after that, and again after its window is killed outright;
5. its page crashing (WebKit's page process, killed as a crash in a graphics driver would end it, issue #473) leaves
   Hoard running, with the page loaded again, drawn without the graphics card from then on, and noted in Hoard's log;
6. the next start draws without it from the start, and one with HOARD_PLAIN_DRAWING=0 with it again.

    xvfb-run -a python scripts/check_appimage.py shell/target/release/bundle/appimage/Hoard_*.AppImage
"""
from __future__ import annotations

import json
import os
import signal
import subprocess
import sys
import tempfile
import time
import urllib.error
import urllib.request
from pathlib import Path

WAIT = 180   # seconds a start may take: unpacking the AppImage, then Hoard's server starting


def env_for(home: Path) -> dict:
    """The environment each start gets: its own home (so Hoard's data folder is new), unpacked rather than mounted."""
    env = {k: v for k, v in os.environ.items() if not k.startswith(("XDG_DATA", "XDG_CONFIG", "XDG_CACHE", "HOARD_"))}
    env.update(HOME=str(home), APPIMAGE_EXTRACT_AND_RUN="1", XDG_DATA_HOME=str(home / ".local" / "share"),
               XDG_CONFIG_HOME=str(home / ".config"), XDG_CACHE_HOME=str(home / ".cache"))
    return env


def running(data: Path) -> dict | None:
    """What running.json says (address, pass, the server's pid), or None while there's none."""
    try:
        return json.loads((data / "running.json").read_text("utf-8"))
    except (OSError, ValueError):
        return None


def answers(url: str) -> bool:
    """Does Hoard's server answer at url (any HTTP answer counts: it's up)?"""
    try:
        with urllib.request.urlopen(url, timeout=5):
            return True
    except urllib.error.HTTPError:
        return True
    except OSError:
        return False


def alive(pid: int) -> bool:
    """Is this process still running (and not a zombie waiting to be reaped)?"""
    try:
        return Path(f"/proc/{pid}/stat").read_text().split(") ", 1)[1][0] != "Z"
    except (OSError, IndexError):
        return False


def parent(pid: int) -> int:
    """The process that started this one: Hoard's server's is its window (the Tauri shell)."""
    return int(Path(f"/proc/{pid}/stat").read_text().split(") ", 1)[1].split()[1])


def pages(window: int) -> list[int]:
    """WebKit's page processes (WebKitWebProcess) this window started, however deep (WebKit's sandbox starts them)."""
    found = []
    for entry in Path("/proc").iterdir():
        if not entry.name.isdigit():
            continue
        try:
            if not (entry / "comm").read_text().startswith("WebKitWebProces"):   # (the name, cut to 15 letters)
                continue
            pid = int(entry.name)
            up = pid
            while up > 1:
                up = parent(up)
                if up == window:
                    found.append(pid)
                    break
        except (OSError, ValueError, IndexError):
            continue
    return found


def settled(window: int, seconds: float = 5, within: float = 90) -> list[int]:
    """The window's page processes once they've stayed the same for seconds (none if they don't within). The window
    opens on a page of its own, and WebKit starts page processes as it moves to Hoard's server, another site (and
    may start a spare one after): one killed while WebKit is still starting it ends the whole window, not only its
    page ("readPIDFromPeer: Unexpected short read from PID socket"), which isn't the crash this checks."""
    deadline = time.monotonic() + within
    last, since = None, time.monotonic()
    while time.monotonic() < deadline:
        now = sorted(pages(window))
        if now != last:
            last, since = now, time.monotonic()
        elif now and time.monotonic() - since >= seconds:
            return now
        time.sleep(0.5)
    return []


def logged(data: Path, text: str) -> bool:
    """Does any of Hoard's logs say this?"""
    return any(text in log.read_text("utf-8", "replace") for log in (data / "logs").glob("*.log"))


def newest_logged(data: Path, text: str) -> bool:
    """Does the log written to last (this start's: the earlier starts have stopped) say this? The earlier starts'
    logs say it too, and are kept to be shown if this one fails."""
    logs = list((data / "logs").glob("*.log"))
    return bool(logs) and text in max(logs, key=lambda log: log.stat().st_mtime_ns).read_text("utf-8", "replace")


def waits_for(what, seconds: float = 90) -> bool:
    """Wait until what() is true, for up to seconds."""
    deadline = time.monotonic() + seconds
    while time.monotonic() < deadline:
        if what():
            return True
        time.sleep(0.5)
    return False


def start(app: Path, env: dict, data: Path, out: Path, n: int) -> tuple[subprocess.Popen, dict]:
    """Start the AppImage and wait until its server answers: the process, and what running.json says."""
    proc = subprocess.Popen([str(app)], env=env, stdout=open(out / f"start{n}.log", "wb"), stderr=subprocess.STDOUT)
    deadline = time.monotonic() + WAIT
    while time.monotonic() < deadline:
        info = running(data)
        if info and alive(int(info.get("pid", 0))) and answers(str(info.get("url", ""))):
            return proc, info
        if proc.poll() is not None:
            fail(f"start {n}: the AppImage ended (exit code {proc.returncode}) before Hoard's server answered", data, out)
        time.sleep(1)
    fail(f"start {n}: Hoard's server didn't answer within {WAIT} seconds", data, out)


def ended(proc: subprocess.Popen, server: int, data: Path, out: Path, what: str) -> None:
    """Wait for Hoard to have stopped after its window ended: its server gone, running.json taken away, the AppImage
    ended (and its unpacked copy tidied)."""
    deadline = time.monotonic() + 90
    while time.monotonic() < deadline:
        if not alive(server) and running(data) is None and proc.poll() is not None:
            return
        time.sleep(0.5)
    fail(f"{what}: Hoard was left running (server {'alive' if alive(server) else 'gone'}, running.json "
         f"{'still there' if running(data) else 'gone'}, AppImage {'running' if proc.poll() is None else 'ended'})", data, out)


def fail(why: str, data: Path, out: Path):
    """Say what went wrong, with the end of Hoard's logs and of what the AppImage printed, and stop."""
    print(f"FAILED: {why}", flush=True)
    for log in sorted((data / "logs").glob("*.log")) + sorted(out.glob("start*.log")):
        print(f"--- {log.name}\n" + log.read_text("utf-8", "replace")[-3000:], flush=True)
    sys.exit(1)


def main(argv: list[str]) -> int:
    """Start, hand over, end and start again, as the module says."""
    if len(argv) != 1 or not Path(argv[0]).is_file():
        print(__doc__)
        return 2
    app = Path(argv[0]).resolve()
    app.chmod(0o755)
    home = Path(tempfile.mkdtemp(prefix="hoard-appimage-"))
    out = home / "printed"
    out.mkdir()
    env, data = env_for(home), home / ".local" / "share" / "Hoard"

    proc, info = start(app, env, data, out, 1)
    server = int(info["pid"])
    print(f"1. It started: its server answers at {info['url']}", flush=True)

    second = subprocess.run([str(app)], env=env, stdout=open(out / "start2.log", "wb"), stderr=subprocess.STDOUT,
                            timeout=WAIT)
    if second.returncode != 0:
        fail(f"a second start while it ran ended with exit code {second.returncode}, not handing over", data, out)
    again = running(data)
    if not again or int(again["pid"]) != server or not alive(server):
        fail("a second start while it ran started another server, or stopped the first", data, out)
    print("2. A second start handed over to it, and ended", flush=True)

    os.kill(parent(server), signal.SIGTERM)
    ended(proc, server, data, out, "its window ended")
    print("3. Its window ended, and Hoard stopped with it, leaving nothing behind", flush=True)

    proc, info = start(app, env, data, out, 3)
    server = int(info["pid"])
    os.kill(parent(server), signal.SIGKILL)
    ended(proc, server, data, out, "its window killed")
    proc, info = start(app, env, data, out, 4)
    server = int(info["pid"])
    print("4. It started again, and again after its window was killed outright", flush=True)

    window, plain = parent(server), data / "plain-drawing.txt"
    if not waits_for(lambda: newest_logged(data, "drawing with the graphics card"), 30):
        fail("Hoard's log didn't say what the window draws with", data, out)
    first = settled(window)   # (not while WebKit is still starting one: see settled)
    if not first:
        fail("its window had no page process (WebKitWebProcess) that stayed, to crash", data, out)
    for pid in first:
        os.kill(pid, signal.SIGKILL)   # (ended outright, as a crash ends it: WebKit takes SIGSEGV for its own use)
    if not waits_for(lambda: plain.is_file()):
        fail("its page crashed, and the window didn't keep drawing without the graphics card"
             + ("" if alive(window) else " (the window itself ended)"), data, out)
    if not waits_for(lambda: any(pid not in first for pid in pages(window))):
        fail("its page crashed, and wasn't loaded again", data, out)
    if not alive(server) or proc.poll() is not None:
        fail("its page crashed once, and Hoard stopped", data, out)
    for said in ("The window's page crashed", "From now on the window draws without the graphics card"):
        if not waits_for(lambda: logged(data, said), 30):
            fail(f"Hoard's log doesn't say: {said}", data, out)
    print("5. Its page crashed: Hoard carried on, drawing it again without the graphics card, and its log says so",
          flush=True)
    os.kill(window, signal.SIGTERM)
    ended(proc, server, data, out, "the crashed page's window ended")

    for log in (data / "logs").glob("*.log"):   # (so what the next starts log is theirs alone)
        log.unlink()
    proc, info = start(app, env, data, out, 5)
    server = int(info["pid"])
    if not waits_for(lambda: logged(data, "drawing without the graphics card"), 30):
        fail("after its page crashed, the next start didn't draw without the graphics card", data, out)
    os.kill(parent(server), signal.SIGTERM)
    ended(proc, server, data, out, "the plain start's window ended")
    for log in (data / "logs").glob("*.log"):
        log.unlink()
    proc, info = start(app, {**env, "HOARD_PLAIN_DRAWING": "0"}, data, out, 6)
    server = int(info["pid"])
    if plain.is_file() or not waits_for(lambda: logged(data, "drawing with the graphics card"), 30):
        fail("HOARD_PLAIN_DRAWING=0 didn't draw with the graphics card again", data, out)
    print("6. The next start drew without it from the start, and one with HOARD_PLAIN_DRAWING=0 with it again",
          flush=True)
    os.kill(parent(server), signal.SIGTERM)
    ended(proc, server, data, out, "the last start's window ended")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
