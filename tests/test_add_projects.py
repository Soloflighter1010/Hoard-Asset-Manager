"""Issue #477: the Unity projects you have, added to Projects at once: the projects in a folder of them found (it, or
the folders in it, two down), those listed already said apart, each added on its own (one that can't be doesn't stop
the rest), and adding them again adds nothing twice."""
from __future__ import annotations

import http.client
import json
import os
import shutil
import tempfile
import threading
import unittest
from pathlib import Path
from unittest import mock

from tests.isolation import IsolatedTestCase
from hoard import config, server
from hoard.safety import ACCESS_HEADER
from hoard.vpm import listing


def project(folder: Path, version: str = "2022.3.22f1") -> Path:
    """A Unity project's folders, as Unity makes them."""
    for part in ("Assets", "Packages", "ProjectSettings"):
        (folder / part).mkdir(parents=True, exist_ok=True)
    (folder / "ProjectSettings" / "ProjectVersion.txt").write_text(f"m_EditorVersion: {version}\n")
    return folder


class Found(IsolatedTestCase):
    """listing.find_projects and listing.add_many."""

    def setUp(self):
        self.tmp = Path(tempfile.mkdtemp())
        self.addCleanup(shutil.rmtree, self.tmp, True)
        self.vcc = self.tmp / "vcc"
        self.vcc.mkdir()
        (self.vcc / "settings.json").write_text(json.dumps({"userProjects": [], "keepMe": 1}))
        env = mock.patch.dict(os.environ, {"HOARD_VCC_DIR": str(self.vcc), "HOARD_DATA_DIR": str(self.tmp / "Hoard")})
        env.start()
        self.addCleanup(env.stop)
        self.unity = self.tmp / "Unity"
        project(self.unity / "Rusk Avatar")
        project(self.unity / "Fox World", "2022.3.6f1")
        project(self.unity / "Avatars" / "Cat Avatar")            # (two down)
        project(self.unity / "Rusk Avatar" / "Assets" / "Inner")   # (inside a project: never looked in)
        project(self.unity / ".trash" / "Old")                     # (hidden: never looked in)
        project(self.unity / "A" / "B" / "Too Deep")               # (three down)
        (self.unity / "Notes").mkdir()

    def test_the_projects_in_a_folder_of_them(self):
        listing.add(str(self.unity / "Rusk Avatar"))
        got = listing.find_projects(self.unity)
        self.assertEqual([(p["name"], p["unity"], p["listed"]) for p in got["projects"]],
                         [("Cat Avatar", "2022.3.22f1", False), ("Fox World", "2022.3.6f1", False),
                          ("Rusk Avatar", "2022.3.22f1", True)])
        self.assertEqual(got["others"], 2, "Notes, and A (whose project is three down)")
        self.assertFalse(got["more"])
        self.assertEqual(listing.find_projects(self.unity / "Fox World")["projects"][0]["name"], "Fox World",
                         "a project chosen itself is the one found")
        for bad in (Path("relative"), self.tmp / "nowhere"):
            with self.assertRaises(ValueError):
                listing.find_projects(bad)

    def test_it_stops_after_so_many_folders(self):
        with mock.patch.object(listing, "FIND_MOST", 2):
            got = listing.find_projects(self.unity)
        self.assertTrue(got["more"])
        self.assertLessEqual(len(got["projects"]), 2)

    def test_added_at_once_kept_with_the_others(self):
        listing.add(str(self.unity / "Rusk Avatar"))
        listing.add_many([str(self.unity / "Fox World"), str(self.unity / "Avatars" / "Cat Avatar"), str(self.unity / "Fox World")])
        settings = json.loads((self.vcc / "settings.json").read_text())
        self.assertEqual(settings["userProjects"], [str(self.unity / "Fox World"), str(self.unity / "Avatars" / "Cat Avatar"),
                                                    str(self.unity / "Rusk Avatar")], "first, each once; the rest kept")
        self.assertEqual(settings["keepMe"], 1, "the Creator Companion's own settings are kept")


class TheServer(IsolatedTestCase):
    """POST /api/vpm/find-projects and /api/vpm/add-projects."""

    def setUp(self):
        Found.setUp(self)
        self.srv = server.AppServer(("127.0.0.1", 0), config.load_config(), lan=False)
        threading.Thread(target=self.srv.serve_forever, daemon=True).start()
        self.addCleanup(self.srv.server_close)
        self.addCleanup(self.srv.shutdown)

    def call(self, path, body):
        c = http.client.HTTPConnection("127.0.0.1", self.srv.server_port, timeout=30)
        c.request("POST", path, body=json.dumps(body), headers={"Content-Type": "application/json", ACCESS_HEADER: self.srv.key})
        r = c.getresponse()
        data = json.loads(r.read() or b"{}")
        c.close()
        return r.status, data

    def test_found_then_added_each_on_its_own(self):
        status, found = self.call("/api/vpm/find-projects", {"path": str(self.unity)})
        self.assertEqual(status, 200)
        self.assertEqual(len(found["projects"]), 3)
        self.assertEqual(self.call("/api/vpm/find-projects", {"path": str(self.tmp / "nowhere")})[0], 400)
        listing.add(str(self.unity / "Rusk Avatar"))
        paths = [str(self.unity / "Fox World"), str(self.unity / "Rusk Avatar"), str(self.unity / "Notes"),
                 str(self.tmp / "gone"), "relative", str(self.unity / "Avatars" / "Cat Avatar")]
        status, said = self.call("/api/vpm/add-projects", {"paths": paths})
        self.assertEqual(status, 200)
        self.assertEqual(said["added"], [paths[0], paths[5]])
        self.assertEqual(said["already"], [paths[1]])
        self.assertEqual([(f["path"], f["why"]) for f in said["failed"]],
                         [(paths[2], "That folder isn't a Unity project."), (paths[3], "That folder isn't there."),
                          ("relative", "That folder isn't there.")])
        listed = json.loads((self.vcc / "settings.json").read_text())["userProjects"]
        self.assertEqual(len(listed), 3)
        again = self.call("/api/vpm/add-projects", {"paths": [paths[0], paths[5]]})[1]
        self.assertEqual((again["added"], again["already"]), ([], [paths[0], paths[5]]), "never listed twice")
        self.assertEqual(len(json.loads((self.vcc / "settings.json").read_text())["userProjects"]), 3)
        for bad in ({"paths": []}, {"paths": "x"}, {}):
            self.assertEqual(self.call("/api/vpm/add-projects", bad)[0], 400)


if __name__ == "__main__":
    unittest.main()
