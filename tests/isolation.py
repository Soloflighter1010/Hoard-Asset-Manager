"""Class-scoped homes for every test, including tests run by ordinary unittest discovery.

The application still has a few paths captured at import time. Rebind all their
aliases together, restore them afterwards, and reject writes through stale paths.
This is test infrastructure: no production process installs the audit hook.
"""
from __future__ import annotations

import atexit
import contextlib
import os
import sys
import tempfile
import threading
import traceback
import unittest
from pathlib import Path
from unittest import mock

def _close_metadata_in(folder) -> None:
    """Close the database of every home inside a folder about to be deleted. Hoard keeps its metadata in SQLite, and
    Windows won't delete a file that's open: a test that gives Hoard a data folder of its own (HOARD_DATA_DIR in a
    TemporaryDirectory) would otherwise fail as its folder is cleaned up."""
    storage = sys.modules.get("hoard.storage")
    if storage is None:
        return
    folders = {Path(os.path.abspath(folder)), Path(folder).resolve()}
    with storage._instances_lock:
        for home in [h for h in storage._instances
                     if any(h == f or f in h.parents or f in h.resolve().parents for f in folders)]:
            storage._instances.pop(home).close()


_cleanup = tempfile.TemporaryDirectory.cleanup


def _closing_cleanup(self) -> None:
    """TemporaryDirectory.cleanup, after closing any database in it (_close_metadata_in)."""
    _close_metadata_in(self.name)
    _cleanup(self)


tempfile.TemporaryDirectory.cleanup = _closing_cleanup

_bootstrap = tempfile.TemporaryDirectory(prefix="hoard-test-imports-")
atexit.register(_bootstrap.cleanup)
os.environ["HOARD_DATA_DIR"] = str(Path(_bootstrap.name) / "data")


def _forms(path) -> frozenset:
    """A folder as it's written and as it resolves: on Windows a temporary folder comes by its short name
    (RUNNER~1) and resolves to the long one, and a write may name it either way."""
    return frozenset({Path(os.path.abspath(path)), Path(path).resolve()})


_protected = set(_forms(_bootstrap.name))
_active: frozenset | None = None
_violations: list[str] = []


def _inside(path: Path, root: Path) -> bool:
    """Compare normalized paths without opening files (safe inside an audit hook)."""
    return path == root or root in path.parents


def _audit(event, args) -> None:
    """Fail a write into another class's home, even when it comes from a worker thread."""
    if _active is None:
        return
    targets = ()
    if event == "open":
        name, mode, flags = args
        if (mode and any(c in mode for c in "wax+")) or flags & (os.O_WRONLY | os.O_RDWR | os.O_CREAT):
            targets = (name,)
    elif event in {"os.mkdir", "os.remove", "os.rmdir", "os.chmod", "os.truncate"}:
        targets = args[:1]
    elif event in {"os.rename", "os.link", "os.symlink"}:
        targets = args[:2]
    elif event == "sqlite3.connect":
        targets = args[:1]
    for name in targets:
        if not isinstance(name, (str, bytes, os.PathLike)):
            continue
        path = Path(os.path.abspath(os.fsdecode(name)))
        if any(_inside(path, root) for root in _protected) and not any(_inside(path, root) for root in _active):
            # who wrote it, and from where: a write from a thread an earlier class left running lands in whichever
            # class is running now, so its stack is what names the class it came from
            where = "".join(traceback.format_stack(sys._getframe(1), limit=12))
            message = (f"Test wrote outside its own app-data folder: {path} (active: {sorted(map(str, _active))}), "
                       f"by the thread {threading.current_thread().name!r}, from:\n{where}")
            _violations.append(message)
            raise AssertionError(message)


sys.addaudithook(_audit)


class TestHome(contextlib.ExitStack):
    """Own a class's data, downloads and VCC folders, and restore imported path aliases."""

    def __enter__(self):
        global _active
        super().__enter__()
        from hoard import paths, safety
        old = paths.DATA
        original_default = paths.default_downloads
        self.root = Path(self.enter_context(tempfile.TemporaryDirectory(prefix="hoard-test-class-")))
        data, downloads = self.root / "data", self.root / "downloads" / "Hoard"
        data.mkdir()
        downloads.mkdir(parents=True)
        self.enter_context(mock.patch.dict(os.environ, {
            "HOARD_DATA_DIR": str(data), "HOARD_VCC_DIR": str(self.root / "vcc"),
        }))
        # from-import aliases must move too: changing paths.THUMB_DIR alone would
        # leave library.THUMB_DIR pointing into a previous test's directory.
        for name, module in list(sys.modules.items()):
            if name.startswith("hoard.") and module is not None:
                for attr, value in list(vars(module).items()):
                    if isinstance(value, Path) and _inside(value, old):
                        self.enter_context(mock.patch.object(module, attr, data / value.relative_to(old)))
                    elif value is paths.default_downloads and module is not paths:
                        self.enter_context(mock.patch.object(module, attr, lambda: downloads))
        current_default = lambda: downloads
        self.enter_context(mock.patch.object(paths, "default_downloads", current_default))
        self.enter_context(mock.patch.object(safety, "_integrity_key", None))
        self.enter_context(mock.patch.object(safety, "_sealed_ids", None))
        self.enter_context(mock.patch.dict(safety._EXTRA_SITES, {}, clear=True))
        _protected.update(_forms(self.root))
        self._previous, _active = _active, _forms(self.root)
        start = len(_violations)
        self.callback(self._check_guard, start)
        self.callback(self._restore_new_aliases, old, data, original_default, current_default)
        self.callback(self._close_metadata)
        return self

    @staticmethod
    def _restore_new_aliases(old, data, original_default, current_default):
        """A module first imported inside this fixture must not retain its deleted home."""
        for name, module in list(sys.modules.items()):
            if name.startswith("hoard.") and module is not None:
                for attr, value in list(vars(module).items()):
                    if isinstance(value, Path) and _inside(value, data):
                        setattr(module, attr, old / value.relative_to(data))
                    elif value is current_default:
                        setattr(module, attr, original_default)

    @staticmethod
    def _close_metadata():
        """Close database connections before their home or sealing key is restored."""
        scheduler = sys.modules.get("hoard.scheduler")
        if scheduler is not None:
            scheduler.close_all()
            _wait_for_tasks(scheduler)
        module = sys.modules.get("hoard.storage")
        if module is not None:
            module.close_all()

    def __exit__(self, *exc):
        """Allow our own temporary-folder cleanup, then restore an enclosing fixture."""
        global _active
        _active = None
        try:
            return super().__exit__(*exc)
        finally:
            _active = self._previous

    @staticmethod
    def _check_guard(start):
        """Report worker-thread violations as class cleanup failures too."""
        if len(_violations) > start:
            raise AssertionError("\n".join(_violations[start:]))


TASK_WAIT = 60   # seconds a test's task threads get to finish as it ends, past Scheduler.close's own ten


def _wait_for_tasks(scheduler) -> None:
    """Wait for the task threads still running once the schedulers are closed, while this test's own folder is still
    Hoard's home: one running past Scheduler.close's ten seconds (a job finishing slowly on a busy runner) went on to
    write its history into the shared bootstrap folder, and the guard blamed whichever test was running then. One
    still running after TASK_WAIT is reported here, by name, against the test that started it."""
    import time
    deadline = time.monotonic() + TASK_WAIT
    for instance in list(scheduler._instances):
        for worker in list(instance._workers):
            if worker is threading.current_thread():
                continue
            worker.join(timeout=max(0.0, deadline - time.monotonic()))
            if worker.is_alive():
                _violations.append(f"A task's thread was still running {TASK_WAIT} s after its test ended: "
                                   f"{worker.name!r}")


class IsolatedTestCase(unittest.TestCase):
    """Give subclasses a fresh home before their existing setUpClass, without requiring super()."""

    def __init_subclass__(cls, **kwargs):
        super().__init_subclass__(**kwargs)
        original = getattr(cls, "setUpClass").__func__
        # Inherited fixtures still belong to the concrete subclass. Unwrap our
        # parent's wrapper so it does not create a second home around that fixture.
        original = getattr(original, "_hoard_original", original)

        @classmethod
        def isolated_setup(current):
            """Enter before class fixtures; unittest runs cleanups even if setup fails."""
            home = TestHome().__enter__()
            current.addClassCleanup(home.close)
            current.test_home = home.root
            original(current)
        isolated_setup.__func__._hoard_original = original
        cls.setUpClass = isolated_setup

    def fresh_home(self) -> Path:
        """A home of this test's own, inside its class's: for a test whose metadata must start from nothing. (In SQLite
        a product's identity outlives what's kept about it, so in a class's one home its tests would meet each other's
        products: a Local "Kit" added by each is a new product, with a key of its own.) Returns its folder."""
        home = TestHome().__enter__()
        self.addCleanup(home.close)
        return home.root
