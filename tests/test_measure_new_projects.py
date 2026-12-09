"""scripts/measure_new_projects.py (issue #390): what it reads in Unity's batch-mode log (a licence that isn't active,
dialogs it cancelled, compile errors), the saving and verdict it reports, and a whole run against a stand-in Unity
that answers as Unity's command line does: new projects with the timer in them, opened, imported in batch mode, timed,
deleted, and the results saved."""
from __future__ import annotations

import importlib.util
import os
import stat
import sys
import tempfile
import textwrap
import unittest
from pathlib import Path
from unittest import mock

from tests.isolation import IsolatedTestCase

REPO = Path(__file__).resolve().parent.parent
spec = importlib.util.spec_from_file_location("measure_new_projects", REPO / "scripts" / "measure_new_projects.py")
measure = importlib.util.module_from_spec(spec)
spec.loader.exec_module(measure)

# A stand-in for Unity: in batch mode it "imports" (Library/ made) and writes a log with a cancelled dialog; with its
# window it says ready (as HoardMeasure.cs does) sooner once the project was imported. It checks it was given the
# timer, and the log file Unity is told to write.
FAKE_UNITY = textwrap.dedent("""\
    import os, sys
    from pathlib import Path
    args = sys.argv[1:]
    project = Path(args[args.index("-projectPath") + 1])
    log = Path(args[args.index("-logFile") + 1])
    assert (project / "Assets" / "Editor" / "HoardMeasure" / "HoardMeasure.cs").is_file(), "no timer"
    if "-batchmode" in args:
        (project / "Library").mkdir(exist_ok=True)
        log.write_text("Begin\\nCancelling DisplayDialog: VRChat SDK Please sign in\\nExiting batchmode successfully now!\\n")
        sys.exit(0)
    log.write_text("opened\\n")
    Path(os.environ["HOARD_MEASURE_READY"]).write_text("40.5" if (project / "Library").is_dir() else "190.25")
""")


class BatchLog(IsolatedTestCase):
    def test_what_would_stop_get_it_ready(self):
        """A licence that isn't active, the dialogs Unity cancelled (once each) and compile errors, from batch mode's
        log; nothing from a clean one."""
        log = Path(tempfile.mkdtemp()) / "batch.log"
        log.write_text("Cancelling DisplayDialog: VRChat SDK Hello\nCancelling DisplayDialog: VRChat SDK Hello\n"
                       "Assets/X.cs(3,1): error CS0246: The type or namespace name 'Foo' could not be found\n"
                       "No valid Unity Editor license found. Please activate your license.\n")
        found = measure.read_batch_log(log)
        self.assertEqual(found["dialogs"], ["VRChat SDK Hello"])
        self.assertEqual(len(found["compile"]), 1)
        self.assertTrue(found["licence"])
        log.write_text("Exiting batchmode successfully now!\n")
        self.assertEqual(measure.read_batch_log(log), {"licence": [], "dialogs": [], "compile": []})

    def test_the_verdict(self):
        """The saving is the middle first open minus the open after batch mode; under a minute isn't worth building."""
        base = {"template": "VRChat Avatars", "batch": 120.0, "found": {"dialogs": [], "compile": []}}
        worth = measure.report([{**base, "first_opens": [300.0, 200.0, 250.0], "prepared_open": 60.0}], "2022.3.22f1",
                               3, Path("/tmp"), [])
        self.assertIn("**190 s**", worth)
        self.assertIn("**Verdict:** worth building", worth)
        self.assertIn("showed no dialogs and no compile errors", worth)
        not_worth = measure.report([{**base, "first_opens": [100.0], "prepared_open": 70.0}], "2022.3.22f1", 1,
                                   Path("/tmp"), ["VRChat Worlds: it broke"])
        self.assertIn("**Verdict:** not worth building", not_worth)
        self.assertIn("- Problem: VRChat Worlds: it broke", not_worth)

    def test_the_templates_are_hoards(self):
        """The templates measured are the ones Hoard's New project offers for VRChat."""
        from hoard.vpm import templates
        self.assertEqual({k: getattr(templates, v) for k, v in measure.TEMPLATES.items()},
                         {"avatars": templates.AVATARS, "worlds": templates.WORLDS})
        self.assertIn(measure.MARKER_ENV, measure.EDITOR_SCRIPT)
        self.assertIn("Application.isBatchMode", measure.EDITOR_SCRIPT)


@unittest.skipIf(sys.platform == "win32", "the stand-in Unity is a shell script")
class AWholeRun(IsolatedTestCase):
    def test_against_a_stand_in_unity(self):
        """Each template's projects are made, timed with their window, imported in batch mode and timed again, then
        deleted; the results say the saving, the verdict and the dialog batch mode cancelled, and are saved."""
        work = Path(tempfile.mkdtemp())
        unity = work / "Unity"
        unity.write_text(f"#!/bin/sh\nexec {sys.executable} {work / 'fake_unity.py'} \"$@\"\n")
        unity.chmod(unity.stat().st_mode | stat.S_IXUSR)
        (work / "fake_unity.py").write_text(FAKE_UNITY)
        made = []

        def make(kind, folder, name, version):
            """A project as small as can be, in place of the template's."""
            project = folder / name
            (project / "Assets").mkdir(parents=True)
            made.append(project)
            return project

        projects = work / "projects"
        with mock.patch.object(measure, "find_unity", return_value=("2022.3.22f1", unity)), \
                mock.patch.object(measure, "make_project", side_effect=make), mock.patch("builtins.print"):
            code = measure.main(["--runs", "2", "--folder", str(projects)])
        self.assertEqual(code, 0)
        self.assertEqual(len(made), 6, "two first opens and one prepared, for each of the two templates")
        self.assertFalse(any(p.exists() for p in made), "each deleted once measured")
        saved = list(projects.glob("get-it-ready-*.md"))
        self.assertEqual(len(saved), 1)
        text = saved[0].read_text("utf-8")
        self.assertIn("| VRChat Avatars | 190 s, 190 s (middle 190 s) | ", text)
        self.assertIn("| 40 s | **150 s** |", text)
        self.assertIn("**Verdict:** worth building", text)
        self.assertIn("`VRChat SDK Please sign in`", text)
        self.assertEqual(os.environ.get(measure.MARKER_ENV), None, "the marker is only in Unity's environment")


if __name__ == "__main__":
    unittest.main()
