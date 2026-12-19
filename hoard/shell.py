"""Hoard's window from its Tauri shell (shell/, Hoard's apps from 5.2.0 beta 6): the shell starts this Hoard
(hoard-server, compiled by Nuitka) with --shell, and the two talk over its standard input and output, one JSON
message to a line. Hoard is the same as in its own pywebview window; only the window is the shell's.

From Hoard to the shell, each line starting with MARK (anything else the shell only logs):
    {"do": "open", "url": ...}            show the window, on Hoard's page (a one-time link)
    {"do": "show"}                        bring it back, in front (a second start of Hoard asks for this)
    {"do": "minimize"}                    to the taskbar (the Dock): Hoard carries on
    {"do": "hide"}                        Hoard is quitting: the window goes now, the shell ends when Hoard has
    {"do": "js", "code": ...}             run a page script (the page asks what to do about a running task)
    {"do": "pick", "id": n, "kind": "folder" or "file", "start": ...}   the system's picker, over the window
    {"do": "update", "url": ..., "version": ...}   get this update (its release's Hoard-update.json), checked against
                                          its signature, while Hoard carries on (hoard/updater.py chose it)
    {"do": "install"}                     Hoard is quitting for it: install it once Hoard has stopped, then open again

From the shell to Hoard:
    {"event": "hello", "updates": bool, "open": ... or null, "actions": [...], "exe": ...}   first, always: what the
                                          shell can do (update this copy itself: not without the updates' key, and
                                          never in the Flatpak), the hoard:// link it was started with (issue #396),
                                          what File Explorer's right-click menu started it for, and the program it is,
                                          for that menu to run (issue #410: hoard/explorer.py)
    {"event": "open", "url": ...}         a hoard:// link, while it runs (a Mac hands them to the app that's open)
    {"event": "closing", "quitting": bool}   the window's close button (quitting: Command-Q on a Mac)
    {"event": "picked", "id": n, "path": ... or null}
    {"event": "dropped", "paths": [...]}  where what was just dropped on the page is (Windows: the page can't know;
                                          hoard/linkdrop.py links a dropped folder into Local from it)
    {"event": "update", "state": "downloading", "got": bytes, "total": bytes or null}, then "ready", or "failed"
    with "why"
    {"event": "note", "text": ...}        what happened to the window, for Hoard's log: on Linux, what it draws with,
                                          and its page stopping (issue #473)
and the end of its input: the shell has gone, so Hoard quits.

Standard input and output are kept for this alone: claim_pipes() takes them before anything prints, and gives
what Hoard and the programs it starts would print or read the null device instead (what Hoard prints goes to its
log, as in the installed app)."""
from __future__ import annotations

import json
import os
import sys
import threading

MARK = "\x1ehoard:"   # (a record separator first: no line Hoard or another program prints starts with it)
BUILD = False         # set by packaging/hoard_shell.py: this copy of Hoard is the shell build (no pywebview)


class Shell:
    """The line to the Tauri shell: messages out (send), its events in (listen, on its own thread)."""

    def __init__(self, out_fd: int, inp):
        self._out, self._inp = out_fd, inp
        self._lock = threading.Lock()
        self._picks: dict[int, list] = {}   # id -> [Event, path]
        self._n = 0
        self.on_closing = lambda quitting: None
        self.on_gone = lambda: None
        self.on_update = lambda event: None
        self.on_link = lambda url: None
        self.on_dropped = lambda paths: None
        self.gone = threading.Event()
        self.can_update = False   # (the shell's hello says: this copy can update itself)
        self.hello = threading.Event()   # the shell's hello has come (its first line)
        self.link: str | None = None     # the hoard:// link it was started with, from its hello
        self.actions: list[dict] = []    # what File Explorer's menu started it for (explorer.actions), from its hello
        self.exe: str | None = None      # the shell's own program, for that menu to run
        self._listening = False
        self._order = threading.RLock()  # events in the order they came, those before start() held until then
        self._started, self._early = False, []

    def send(self, **message) -> None:
        """One message to the shell (dropped once it's gone)."""
        if self.gone.is_set():
            return
        line = (MARK + json.dumps(message, ensure_ascii=True) + "\n").encode("ascii")
        try:
            with self._lock:
                os.write(self._out, line)
        except OSError:   # (the shell has gone)
            self._ended()

    def listen(self, hold: bool = False) -> None:
        """Read the shell's events until its input ends, on a thread of its own (once: again does nothing). Its hello
        is taken at once; with hold, the rest wait for start() (run_app listens for the hello before Hoard is up)."""
        with self._order:
            if self._listening:
                return
            self._listening, self._started = True, not hold
        threading.Thread(target=self._read, daemon=True, name="shell").start()

    def start(self) -> None:
        """Hoard is ready for the shell's events (its handlers are in place): those that came before go first."""
        with self._order:
            self._started, early, self._early = True, self._early, []
            for event in early:
                self._event(event)

    def _read(self) -> None:
        """Each line from the shell, as an event, until it ends."""
        try:
            for line in self._inp:
                try:
                    event = json.loads(line)
                except ValueError:
                    continue
                if isinstance(event, dict):
                    self._event(event)
        except (OSError, ValueError):
            pass
        self._ended()

    def _event(self, event: dict) -> None:
        """One event from the shell: its hello, the close button, a picker's answer, or a link to open."""
        kind = event.get("event")
        if kind == "hello":
            self.can_update = event.get("updates") is True
            link = event.get("open")
            self.link = link if isinstance(link, str) and link else None
            from . import explorer
            self.actions = explorer.actions(event.get("actions"))
            exe = event.get("exe")
            self.exe = exe if isinstance(exe, str) and 0 < len(exe) <= 1000 and os.path.isabs(exe) else None
            self.hello.set()
            if self.link:
                self._event({"event": "open", "url": self.link})
            return
        with self._order:
            if not self._started:
                self._early.append(event)
                return
            try:
                self._handle(kind, event)
            except Exception as e:   # (one event that goes wrong never ends what the shell says next)
                print(f"The shell's {kind!r} event couldn't be handled: {type(e).__name__}: {e}", flush=True)

    def _handle(self, kind, event: dict) -> None:
        """One event, once Hoard is ready for it."""
        if kind == "open":
            url = event.get("url")
            if isinstance(url, str) and url:
                self.on_link(url)
        elif kind == "update":
            self.on_update(event)
        elif kind == "closing":
            self.on_closing(bool(event.get("quitting")))
        elif kind == "note":   # (into Hoard's log: one line, of a sensible length)
            text = event.get("text")
            if isinstance(text, str) and text.strip():
                print("The window: " + " ".join(text.split())[:1000], flush=True)
        elif kind == "dropped":   # (where what was dropped on the page is: hoard/linkdrop.py)
            paths = event.get("paths")
            if isinstance(paths, list):
                self.on_dropped(paths)
        elif kind == "picked":
            waiting = self._picks.get(event.get("id"))
            if waiting:
                path = event.get("path")
                waiting[1] = path if isinstance(path, str) and path else None
                waiting[0].set()

    def _ended(self) -> None:
        """The shell has gone: any picker waiting gets nothing, and Hoard is told (once)."""
        if self.gone.is_set():
            return
        self.gone.set()
        for waiting in list(self._picks.values()):   # (a picker that was open: nothing was chosen)
            waiting[0].set()
        self.on_gone()

    def get_update(self, url: str, version: str, progress, timeout: float = 60 * 60) -> None:
        """Have the shell download this update and check it against its signature, saying how far it's got
        (progress(got, total)); raises if it can't. Once it returns, Hoard can quit for it (send(do="install"))."""
        done, result = threading.Event(), {}

        def on_update(event: dict):
            """The shell's word on the update: how far it's got, then that it's here (or why not)."""
            state = event.get("state")
            if state == "downloading":
                got, total = event.get("got"), event.get("total")
                progress(got if isinstance(got, int) else 0, total if isinstance(total, int) else None)
            elif state in ("ready", "failed"):
                result.update(event)
                done.set()
        self.on_update = on_update
        self.send(do="update", url=url, version=version)
        waited = 0.0
        while not done.wait(1):
            waited += 1
            if self.gone.is_set():
                raise RuntimeError("Hoard's window has closed")
            if waited > timeout:
                raise RuntimeError("the download took more than an hour")
        if result.get("state") != "ready":
            why = result.get("why")
            raise RuntimeError(why[:300] if isinstance(why, str) and why else "the update didn't download")

    def pick(self, kind: str, start: str = "") -> str | None:
        """The system's own folder (or file) picker, over the window: the chosen path, or None if cancelled."""
        with self._lock:
            self._n += 1
            n = self._n
        waiting = self._picks[n] = [threading.Event(), None]
        self.send(do="pick", id=n, kind="file" if kind == "file" else "folder", start=str(start or ""))
        waiting[0].wait()
        self._picks.pop(n, None)
        return waiting[1]


SHELL: Shell | None = None


def claim_pipes() -> Shell:
    """Keep standard input and output for the shell alone, before anything prints: Hoard's own (and those of the
    programs it starts, which would otherwise share them) become the null device."""
    global SHELL
    out_fd, in_fd = os.dup(1), os.dup(0)   # (new descriptors aren't passed on to other programs: PEP 446)
    null_out, null_in = os.open(os.devnull, os.O_WRONLY), os.open(os.devnull, os.O_RDONLY)
    os.dup2(null_out, 1)
    os.dup2(null_in, 0)
    os.close(null_out)
    os.close(null_in)
    if sys.platform == "win32":   # (Windows hands a program's own standard handles to what it starts, not its fds)
        try:
            import ctypes
            import msvcrt
            k32 = ctypes.windll.kernel32
            k32.SetStdHandle(-11, msvcrt.get_osfhandle(1))   # STD_OUTPUT_HANDLE
            k32.SetStdHandle(-12, msvcrt.get_osfhandle(1))   # STD_ERROR_HANDLE
            k32.SetStdHandle(-10, msvcrt.get_osfhandle(0))   # STD_INPUT_HANDLE
        except Exception:
            pass
    SHELL = Shell(out_fd, os.fdopen(in_fd, "r", encoding="utf-8", errors="replace"))
    return SHELL


def open_in_shell(srv, shell: Shell) -> None:
    """Hoard in the shell's window, as open_window does it in pywebview's: the one-time link to its page, the close
    button's choice, the picker, and Quit Hoard. Blocks until Hoard is quitting, or the shell has gone."""
    from .app import close_decision
    leaving = threading.Event()

    def quit_app():
        """Quit Hoard from its page: the window goes at once, and Hoard stops (then the shell ends)."""
        leaving.set()
        shell.send(do="hide")

    def closing(quitting: bool):
        """The window's close button (or Command-Q), decided as in pywebview's window."""
        if leaving.is_set():
            return
        decision = close_decision(srv, quitting=quitting)
        if decision == "quit":
            quit_app()
        elif decision == "background":
            shell.send(do="minimize")
        else:   # something's running: the page asks what to do (stop it first, the background, or now)
            shell.send(do="js", code="window.dispatchEvent(new Event('hoard-close'))")

    srv.show_window = lambda: shell.send(do="show")
    srv.hide_window = lambda: shell.send(do="minimize")
    srv.quit_app = quit_app
    srv.pick_path = shell.pick
    shell.on_closing = closing
    shell.on_gone = leaving.set
    shell.on_link = srv.ask_open
    drops = getattr(srv, "window_drops", None)   # (where what's dropped on the page is: hoard/linkdrop.py)
    if drops is not None:
        shell.on_dropped = drops.note
    shell.listen()
    if shell.gone.is_set():   # (it went while Hoard was starting, before on_gone was this: Hoard quits now)
        leaving.set()
    shell.start()
    shell.send(do="open", url=srv.entry_url())
    leaving.wait()
