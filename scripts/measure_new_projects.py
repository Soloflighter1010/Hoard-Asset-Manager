"""Measure what "Get it ready" (issue #390) would save, as docs/PREPARING-NEW-PROJECTS.md's "How to measure" says:
how long a new project's first open in Unity takes, against the same open after Unity has imported the project in
the background first (batch mode). Run it on the computer you make VRChat projects on, with the Creator Companion (or
ALCOM) set up and Unity 2022.3 installed through Unity Hub (signed in, so its licence is active):

    python scripts/measure_new_projects.py                  the Avatars and Worlds templates, each opened 3 times
    python scripts/measure_new_projects.py --runs 1         quicker: each opened once
    python scripts/measure_new_projects.py --templates avatars --folder D:/Unity/measure

For each template it makes new projects exactly as Hoard's New project does (the template, then its packages), in
a folder of their own, and:

1. opens a new one in Unity, with its window, and times it until Unity has nothing left to import or compile,
   --runs times, a new project each time;
2. makes one more, has Unity import it in batch mode (no window: what Get it ready would run), timed, then opens it
   with its window, timed the same way.

The saving is (1)'s middle time minus (2)'s open. Under a minute, Get it ready isn't worth building (issue #390).
Unity's log for each step goes in the project's Logs folder. Batch mode's is read for what would stop Get it ready:
a licence that isn't active, compile errors, and dialogs a package tried to show (Unity cancels them in batch mode,
so nobody would see them).

To time an open, the script puts one small editor script in each project (Assets/Editor/HoardMeasure.cs, the same in
every project, so each open compiles it). Once Unity has had nothing to import or compile for 5 seconds, it notes the
time and closes Unity. In batch mode it does nothing.

Nothing of yours is changed: the projects aren't added to your project list, and each is deleted once measured
(--keep keeps them). The results are printed and saved beside the projects, as Markdown to paste into issue #390.
Expect 30 to 90 minutes with the defaults, mostly Unity importing; leave the computer otherwise idle meanwhile.
"""
from __future__ import annotations

import argparse
import os
import platform
import re
import shutil
import statistics
import subprocess
import sys
import tempfile
import time
from datetime import datetime
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

WORTH = 60.0          # seconds: a saving under this isn't worth Get it ready (issue #390)
QUIET = 5.0           # seconds Unity must have nothing to import or compile, to count as ready
MARKER_ENV = "HOARD_MEASURE_READY"
TEMPLATES = {"avatars": "AVATARS", "worlds": "WORLDS"}   # (hoard/vpm/templates.py's names for VRChat's templates)
NAMES = {"avatars": "VRChat Avatars", "worlds": "VRChat Worlds"}

# The editor script that times an open: once Unity has had nothing to import or compile for QUIET seconds, it writes
# how long after Unity started that quiet began, and closes Unity. In batch mode, and without MARKER_ENV, it does
# nothing (so a project kept with --keep opens as usual).
EDITOR_SCRIPT = """// Hoard: times this project's open in Unity, for scripts/measure_new_projects.py (issue #390). Safe to delete.
#if UNITY_EDITOR
using System;
using System.Globalization;
using System.IO;
using UnityEditor;
using UnityEngine;

[InitializeOnLoad]
static class HoardMeasure
{
    static readonly string Marker = Environment.GetEnvironmentVariable("%(env)s");
    static double quietSince = -1;

    static HoardMeasure()
    {
        if (Application.isBatchMode || string.IsNullOrEmpty(Marker)) return;
        EditorApplication.update += Tick;
    }

    static void Tick()
    {
        double now = EditorApplication.timeSinceStartup;
        if (EditorApplication.isCompiling || EditorApplication.isUpdating) { quietSince = -1; return; }
        if (quietSince < 0) { quietSince = now; return; }
        if (now - quietSince < %(quiet)s) return;
        EditorApplication.update -= Tick;
        File.WriteAllText(Marker, quietSince.ToString("R", CultureInfo.InvariantCulture));
        EditorApplication.Exit(0);
    }
}
#endif
""" % {"env": MARKER_ENV, "quiet": f"{QUIET:.1f}"}


class Problem(Exception):
    """Something that stops the measuring, in words to show."""


# ---- Unity, and projects as Hoard makes them

def find_unity(wanted: str | None) -> tuple[str, Path]:
    """The Unity editor to measure with: the version asked for, else the newest VRChat's templates are made for
    that's installed. Returns (version, program)."""
    from hoard.vpm import environment, templates, unity
    try:
        database = environment.database(environment.Settings.load().folder)["unityVersions"]
    except Exception:
        database = []
    editors = {e["version"]: Path(e["path"]) for e in unity.find_editors(database)}
    order = [wanted] if wanted else list(templates.VRCHAT_UNITY)
    for version in order:
        if version in editors:
            return version, unity.program(editors[version])
    have = ", ".join(sorted(editors)) or "none"
    raise Problem(f"Unity {' or '.join(order)} isn't installed (found: {have}). Install it with Unity Hub, or "
                  f"name an installed one with --unity.")


def make_project(kind: str, folder: Path, name: str, version: str) -> Path:
    """A new project from VRChat's template, as Hoard's New project makes it: the template, then its packages
    (hoard/vpm/api.py's Service._create, without adding it to your project list)."""
    from hoard.vpm import api, environment, resolve, templates, unity
    from hoard.vpm.version import UnityVersion
    service = api.Service()
    settings = service.settings()
    editors = unity.find_editors(environment.database(settings.folder)["unityVersions"])
    service._fetch_missing()
    project = templates.create(settings.folder, sorted({e["version"] for e in editors}), getattr(templates, TEMPLATES[kind]), folder, name,
                               UnityVersion.parse(version))
    service._apply(project, resolve.repair(project, service.collection()))
    return Path(project.folder)


def add_timer(project: Path) -> None:
    """Put the editor script that times an open in the project."""
    folder = project / "Assets" / "Editor" / "HoardMeasure"
    folder.mkdir(parents=True, exist_ok=True)
    (folder / "HoardMeasure.cs").write_text(EDITOR_SCRIPT, "utf-8")


# ---- opening in Unity

def run_unity(program: Path, args: list[str], timeout: float, env: dict | None = None) -> tuple[int | None, float]:
    """Start Unity with these arguments and wait for it to end, for at most timeout seconds (then it's ended).
    Returns its exit code (None when it was ended) and the seconds it ran."""
    started = time.monotonic()
    proc = subprocess.Popen([str(program), *args], stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL,
                            stderr=subprocess.DEVNULL, env={**os.environ, **(env or {})})
    try:
        code = proc.wait(timeout=timeout)
    except subprocess.TimeoutExpired:
        proc.kill()
        proc.wait()
        code = None
    return code, time.monotonic() - started


def open_with_window(program: Path, project: Path, label: str, timeout: float) -> float:
    """Open the project in Unity with its window and wait for it to be ready (HoardMeasure.cs says when, and closes
    Unity). Returns the seconds from Unity starting to the project being ready."""
    marker = project / "Logs" / f"hoard-measure-{label}.ready"
    marker.parent.mkdir(parents=True, exist_ok=True)
    marker.unlink(missing_ok=True)
    log = project / "Logs" / f"hoard-measure-{label}.log"
    code, ran = run_unity(program, ["-projectPath", str(project), "-logFile", str(log)], timeout,
                          {MARKER_ENV: str(marker)})
    if marker.is_file():
        try:
            return float(marker.read_text("utf-8").strip())
        except ValueError:
            pass
    if code is None:
        raise Problem(f"Unity didn't finish opening {project.name} within {timeout / 60:.0f} minutes. Something may "
                      f"have been waiting on you (a dialog?). Its log: {log}")
    raise Problem(f"Unity closed before {project.name} was ready (exit code {code}, after {ran:.0f} s). {said(log)}"
                  f"Its log: {log}")


def import_in_batch_mode(program: Path, project: Path, timeout: float) -> tuple[float, dict]:
    """What Get it ready would run: Unity imports the project with no window, then quits. Returns the seconds it
    took and what its log says that would matter (licence, compile errors, dialogs it cancelled)."""
    log = project / "Logs" / "hoard-measure-batchmode.log"
    log.parent.mkdir(parents=True, exist_ok=True)
    code, ran = run_unity(program, ["-batchmode", "-quit", "-projectPath", str(project), "-logFile", str(log)], timeout)
    found = read_batch_log(log)
    found["exit"] = code
    if code is None:
        raise Problem(f"Batch mode didn't finish within {timeout / 60:.0f} minutes: it may wait on something. "
                      f"Its log: {log}")
    if found["licence"]:
        raise Problem(f"Unity's licence isn't active for batch mode ({found['licence'][0]}). Sign in to Unity Hub, "
                      f"open any project once, then run this again. Its log: {log}")
    if code != 0:
        raise Problem(f"Batch mode ended with exit code {code}. {said(log)}Its log: {log}")
    return ran, found


LICENCE = re.compile(r"No valid Unity Editor license|License is not active|licen[cs]e.*(?:not|isn.t) (?:valid|found|active)"
                     r"|Cannot load ULF license", re.I)
DIALOG = re.compile(r"Cancelling DisplayDialog: (.*)")
COMPILE = re.compile(r"error CS\d+: .*|Scripts have compiler errors\.")


def read_batch_log(log: Path) -> dict:
    """What batch mode's log says that would stop Get it ready, or that someone would want to know: the licence,
    dialogs a package tried to show (cancelled, as nobody can answer them), and compile errors."""
    try:
        text = log.read_text("utf-8", "replace")
    except OSError:
        text = ""
    unique = lambda items: list(dict.fromkeys(i.strip() for i in items))[:20]  # noqa: E731
    return {"licence": unique(m.group(0) for m in LICENCE.finditer(text)),
            "dialogs": unique(m.group(1) for m in DIALOG.finditer(text)),
            "compile": unique(m.group(0) for m in COMPILE.finditer(text))}


def said(log: Path) -> str:
    """The last error line in a Unity log, as a sentence to add, or nothing."""
    try:
        lines = log.read_text("utf-8", "replace").splitlines()
    except OSError:
        return ""
    errors = [line.strip() for line in lines if re.search(r"error|exception|aborting", line, re.I)]
    return f"Its log's last error: {errors[-1][:300]} " if errors else ""


# ---- the measuring, and what it says

def measure(kind: str, program: Path, version: str, folder: Path, runs: int, timeout: float, keep: bool, say) -> dict:
    """Measure one template: runs first opens of new projects, then one prepared in batch mode and opened."""
    stamp = datetime.now().strftime("%H%M%S")
    result = {"template": NAMES[kind], "first_opens": [], "batch": None, "prepared_open": None, "found": {}}

    def fresh(n: str) -> Path:
        """A new project, with the timer in it."""
        say(f"  Making a new {NAMES[kind]} project ({n})")
        project = make_project(kind, folder, f"Hoard measure {kind} {stamp} {n}", version)
        add_timer(project)
        return project

    def done_with(project: Path) -> None:
        """Delete a measured project, unless --keep."""
        if not keep:
            shutil.rmtree(project, ignore_errors=True)

    for i in range(1, runs + 1):
        project = fresh(f"open {i}")
        say(f"  Opening it in Unity ({i} of {runs}): first open, as today")
        seconds = open_with_window(program, project, "open", timeout)
        result["first_opens"].append(seconds)
        say(f"    ready after {seconds:.0f} s")
        done_with(project)
    project = fresh("prepared")
    say("  Importing it in batch mode, as Get it ready would")
    result["batch"], result["found"] = import_in_batch_mode(program, project, timeout)
    say(f"    imported in {result['batch']:.0f} s")
    say("  Opening it in Unity: first open after that")
    result["prepared_open"] = open_with_window(program, project, "prepared-open", timeout)
    say(f"    ready after {result['prepared_open']:.0f} s")
    done_with(project)
    return result


def saving(result: dict) -> float:
    """What Get it ready saves on a template's first open: the middle first open, minus the open after batch mode."""
    return statistics.median(result["first_opens"]) - result["prepared_open"]


def report(results: list[dict], version: str, runs: int, folder: Path, problems: list[str]) -> str:
    """The results as Markdown, for issue #390."""
    lines = ["## Get it ready (#390): measured", "",
             f"- When: {datetime.now():%Y-%m-%d %H:%M}",
             f"- Computer: {platform.system()} {platform.release()}, {os.cpu_count()} logical CPUs, "
             f"projects on {folder.anchor or folder}",
             f"- Unity {version}; each template's first open measured {runs} time{'s' if runs != 1 else ''}",
             "", "| Template | First open, as today | Batch-mode import | Open after it | Saving |",
             "|---|---|---|---|---|"]
    for r in results:
        opens = ", ".join(f"{s:.0f} s" for s in r["first_opens"])
        middle = f" (middle {statistics.median(r['first_opens']):.0f} s)" if len(r["first_opens"]) > 1 else ""
        lines.append(f"| {r['template']} | {opens}{middle} | {r['batch']:.0f} s | {r['prepared_open']:.0f} s | "
                     f"**{saving(r):.0f} s** |")
    lines.append("")
    if results:
        least = min(saving(r) for r in results)
        lines.append(f"**Verdict:** {'worth building' if least >= WORTH else 'not worth building'}: the smallest "
                     f"saving is {least:.0f} s, against the {WORTH:.0f} s the issue asks for.")
        lines.append("")
    for r in results:
        found = r["found"]
        if found.get("dialogs"):
            lines.append(f"- {r['template']}: in batch mode, Unity cancelled these dialogs (nobody would see them): "
                         + "; ".join(f"`{d[:160]}`" for d in found["dialogs"]))
        if found.get("compile"):
            lines.append(f"- {r['template']}: compile errors in batch mode: "
                         + "; ".join(f"`{c[:160]}`" for c in found["compile"][:5]))
        if not found.get("dialogs") and not found.get("compile"):
            lines.append(f"- {r['template']}: batch mode showed no dialogs and no compile errors.")
    for p in problems:
        lines.append(f"- Problem: {p}")
    return "\n".join(lines) + "\n"


def main(argv: list[str] | None = None) -> int:
    """Measure each template asked for, print the results and save them beside the projects."""
    ap = argparse.ArgumentParser(description=__doc__.split("\n\n")[0], formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--templates", default="avatars,worlds", help="avatars, worlds, or both (avatars,worlds)")
    ap.add_argument("--runs", type=int, default=3, help="first opens to time for each template (default 3)")
    ap.add_argument("--unity", help="the Unity version to use (default: the newest installed of VRChat's)")
    ap.add_argument("--folder", help="where to make the projects (default: your projects' folder, else a temporary one)")
    ap.add_argument("--timeout", type=float, default=60, help="minutes to wait for one open or import (default 60)")
    ap.add_argument("--keep", action="store_true", help="keep the projects made (they're deleted by default)")
    args = ap.parse_args(argv)
    kinds = [k.strip() for k in args.templates.split(",") if k.strip()]
    if not kinds or any(k not in TEMPLATES for k in kinds) or args.runs < 1:
        ap.error("--templates is avatars, worlds or both, and --runs at least 1")

    def say(text: str) -> None:
        """Say how it's going."""
        print(text, flush=True)

    try:
        version, program = find_unity(args.unity)
    except Problem as e:
        say(str(e))
        return 2
    folder = Path(args.folder) if args.folder else None
    if folder is None:
        try:
            from hoard.vpm import environment
            chosen = environment.Settings.load().default_project_path()
            folder = Path(chosen) / "Hoard measure" if chosen else None
        except Exception:
            folder = None
    folder = folder or Path(tempfile.gettempdir()) / "Hoard measure"
    folder.mkdir(parents=True, exist_ok=True)
    say(f"Unity {version} ({program}); projects in {folder}")
    results, problems = [], []
    for kind in kinds:
        say(f"{NAMES[kind]}:")
        try:
            results.append(measure(kind, program, version, folder, args.runs, args.timeout * 60, args.keep, say))
        except Problem as e:
            problems.append(f"{NAMES[kind]}: {e}")
            say(f"  Stopped: {e}")
        except Exception as e:   # (a template or package that couldn't be made: said, and the next one measured)
            problems.append(f"{NAMES[kind]}: {type(e).__name__}: {e}")
            say(f"  Stopped: {type(e).__name__}: {e}")
    text = report(results, version, args.runs, folder, problems)
    out = folder / f"get-it-ready-{datetime.now():%Y%m%d-%H%M}.md"
    out.write_text(text, "utf-8")
    say("\n" + text + f"\nSaved as {out}: paste it into issue #390.")
    return 0 if results and not problems else 1


if __name__ == "__main__":
    sys.exit(main())
