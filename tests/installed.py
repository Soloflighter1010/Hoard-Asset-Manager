"""What some tests need that a contributor may not have installed yet (not tests themselves: unittest only collects
test_*.py): Playwright, Apprise, and Node.js with the JavaScript tools that check the translations. Without one
here, the tests that need it are skipped, saying what to install, rather than ending in errors. On CI (GitHub
Actions sets CI) nothing is skipped for this: everything is installed there, so one that's missing fails its tests.
"""
from __future__ import annotations

import importlib.util
import os
import shutil
import unittest
from pathlib import Path

REPO = Path(__file__).resolve().parent.parent


def on_ci() -> bool:
    """Are the tests running on CI, where everything they need is installed?"""
    return bool(os.environ.get("CI"))


def has_module(name: str) -> bool:
    """Is this Python module installed here (without importing it)?"""
    try:
        return importlib.util.find_spec(name) is not None
    except (ImportError, ValueError):
        return False


def has_node_modules(*names: str) -> bool:
    """Are Node.js and these of the repository's JavaScript tools (npm ci) installed here?"""
    return shutil.which("node") is not None and all((REPO / "node_modules" / name).is_dir() for name in names)


PLAYWRIGHT = has_module("playwright")
APPRISE = has_module("apprise")
ACORN = has_node_modules("acorn")
WHY = {"playwright": "Playwright (pip install -r requirements.txt, then python -m playwright install chromium)",
       "apprise": "Apprise (pip install -r requirements.txt)",
       "acorn": "Node.js and the JavaScript tools (npm ci)"}


def missing(*needed: str) -> list[str]:
    """Which of these (keys of WHY) aren't installed here; none on CI, so there their tests run and fail."""
    have = {"playwright": PLAYWRIGHT, "apprise": APPRISE, "acorn": ACORN}
    return [] if on_ci() else [WHY[n] for n in needed if not have[n]]


def needs(*needed: str):
    """A test, or a class of them, that needs these (keys of WHY): skipped where one isn't installed, never on CI."""
    absent = missing(*needed)
    return unittest.skip("needs " + " and ".join(absent)) if absent else (lambda test: test)


def require(test: unittest.TestCase, *needed: str) -> None:
    """In a test (or one of its subtests): skip the rest where one of these isn't installed, never on CI."""
    absent = missing(*needed)
    if absent:
        test.skipTest("needs " + " and ".join(absent))
