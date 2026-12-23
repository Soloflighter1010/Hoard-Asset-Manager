"""Issue #227: Acknowledgements, in the app (Settings) and on the website: everything Hoard uses or ships is credited
with its license, and the license texts Hoard ships with its parts can be shown."""
from __future__ import annotations

import re
import subprocess
import sys
import unittest
from tests.isolation import IsolatedTestCase
from pathlib import Path

REPO = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(REPO))

from hoard import credits  # noqa: E402

LOCKS = ("requirements.txt", "requirements-app.txt", "requirements-mac.txt", "requirements-nuitka.txt")
norm = lambda name: re.sub(r"[-_.]+", "-", name).lower()  # noqa: E731


class Acknowledgements(IsolatedTestCase):

    def test_every_locked_package_is_credited(self):
        """Every package any of Hoard's lock files pins (what Setup installs, and what each app ships or is built
        with) is in the list, by its package name."""
        pinned = {norm(n) for lock in LOCKS for n in re.findall(r"^([A-Za-z0-9_.-]+)==", (REPO / lock).read_text("utf-8"), re.M)}
        credited = {norm(i["package"]) for i in credits.items() if i.get("package")}
        self.assertEqual(pinned - credited, set(), "add these to hoard/credits.json")
        self.assertEqual(credited - pinned, set(), "credited but no longer used")

    def test_every_npm_package_is_credited(self):
        """Issue #343: the npm packages package-lock.json pins (the tools that build the Look inside component, and
        what of them is bundled into it) are credited too, by their npm name; esbuild's per-platform builds
        (@esbuild/linux-x64 and the like) are esbuild's."""
        import json
        lock = json.loads((REPO / "package-lock.json").read_text("utf-8"))
        pinned = {k.rsplit("node_modules/", 1)[1] for k in lock["packages"] if k.startswith("node_modules/")}
        pinned = {"esbuild" if n.startswith("@esbuild/") else n for n in pinned} - {"svelte/acorn"}   # (svelte's own acorn)
        credited = {i["npm"] for i in credits.items() if i.get("npm")}
        self.assertEqual(pinned - credited, set(), "add these to hoard/credits.json, with \"npm\"")
        self.assertEqual(credited - pinned, set(), "credited but no longer used")
        shipped = (REPO / "hoard" / "web" / "ui.LICENSE.txt").read_text("utf-8")
        for i in credits.items():
            if i.get("npm"):
                version = lock["packages"][f"node_modules/{i['npm']}"]
                if version.get("license"):
                    self.assertEqual(i["license"], version.get("license"), i["name"])
                else:   # (svelte-toolbelt's package.json names none: its license file, shipped beside the bundle, does)
                    self.assertEqual(i["text"], "hoard/web/ui.LICENSE.txt", i["name"])
                    text = shipped.split(f"\n{i['npm']}\n", 1)[1]
                    self.assertTrue(text.startswith(f"{i['license']} License"), i["name"])

    def test_every_crate_and_tool_of_the_window_and_the_videos_is_credited(self):
        """The Rust crates shell/Cargo.toml names (Hoard's Tauri window, in each app, and what builds it), the Tauri CLI
        shell/package.json pins, and the Python packages promo/requirements.txt pins (what makes the videos, their
        thumbnails and the posters) are credited too: by "crate", "shell_npm" and "pypi"."""
        import json
        # each crate named in Cargo.toml's [dependencies], [build-dependencies] and [target.'cfg(...)'.dependencies]
        # (read line by line: tomllib is Python 3.11's, and Hoard's tests run on 3.10)
        crates, section = set(), ""
        for line in (REPO / "shell" / "Cargo.toml").read_text("utf-8").splitlines():
            line = line.split("#", 1)[0].strip()
            if line.startswith("["):
                section = line
            elif section.endswith("dependencies]") and (m := re.match(r"([A-Za-z0-9_-]+)\s*=", line)):
                crates.add(m.group(1))
        self.assertIn("tauri", crates)
        self.assertEqual(crates, {i["crate"] for i in credits.items() if i.get("crate")})
        shell = json.loads((REPO / "shell" / "package.json").read_text("utf-8"))
        self.assertEqual(set(shell.get("dependencies", {})) | set(shell.get("devDependencies", {})),
                         {i["shell_npm"] for i in credits.items() if i.get("shell_npm")})
        promo = {norm(n) for n in re.findall(r"^([A-Za-z0-9_.-]+)==", (REPO / "promo" / "requirements.txt").read_text("utf-8"), re.M)}
        self.assertEqual(promo, {norm(i["pypi"]) for i in credits.items() if i.get("pypi")})
        for i in credits.items():
            if i.get("crate") == "tauri-build" or i.get("shell_npm"):
                self.assertEqual(i["in"], "build", i["name"])
            elif i.get("crate"):
                self.assertTrue(set(i["in"].split()) <= {"windows", "mac", "linux"}, i["name"])   # (in the apps' window)
            if i.get("pypi"):
                self.assertEqual(i["in"], "media", i["name"])

    def test_what_the_svelte_bundle_holds_is_credited_as_shipped(self):
        """The npm packages built into hoard/web/ui.generated.js ship with every copy of Hoard: each is credited
        as "all", with the license text scripts/build_ui.mjs writes beside it."""
        bundled = set(re.findall(r"['\"]?([\w@/.-]+)['\"]?: '[^']+'", re.search(r"const licenses = \{([^}]*)\}",
                                                                              (REPO / "scripts" / "build_ui.mjs").read_text("utf-8")).group(1)))
        shipped = {i["npm"]: i for i in credits.items() if i.get("text") == "hoard/web/ui.LICENSE.txt"}
        self.assertEqual(set(shipped), bundled)
        text = (REPO / "hoard" / "web" / "ui.LICENSE.txt").read_text("utf-8")
        for name, i in shipped.items():
            self.assertEqual(i["in"], "all", name)
            self.assertIn(f"{name}\n", text, name)

    def test_each_has_a_license_a_link_and_a_place(self):
        names = [i["name"] for i in credits.items()]
        self.assertEqual(len(names), len(set(names)), "each once")
        for i in credits.items():
            self.assertTrue(bool(i.get("license")) != bool(i.get("about")), i["name"])   # (a license, or what Hoard does with it)
            self.assertTrue(i["url"].startswith("https://"), i["name"])
            self.assertTrue(set(i["in"].split()) <= {"all", "windows", "mac", "linux", "build", "media", "with"}, i["name"])
        # issue #438: the tools Hoard brings libraries in from, works alongside, or is made and listed as
        for name in ("KonoAsset", "BB's Library Manager (BBLM)", "VRChat Creator Companion", "ALCOM",
                     "VRChat's template-package", "VRChat's package-list-action"):
            self.assertIn(name, names)
        for name in ("Python", "Chromium (Playwright's build)", "Microsoft Edge WebView2", "Dela Gothic One",
                     "Zen Maru Gothic", "OpenDyslexic", "vrc-get's VRChat project templates (Projects)"):
            self.assertIn(name, names, "not a package, but shipped or used all the same")

    def test_the_license_texts_hoard_ships(self):
        for i in credits.items():
            if i.get("text"):
                self.assertTrue((REPO / i["text"]).is_file(), i["text"])
                self.assertIn("License", credits.license_text(i["name"]) or "", i["name"])
        self.assertIn("Apache License", credits.license_text("Requests") or "", "a package's own, from its details")
        self.assertIsNone(credits.license_text("Not a thing Hoard uses"))
        view = credits.view()
        self.assertEqual(sum(len(g["items"]) for g in view["groups"]), len(credits.items()))

    def test_the_website_says_the_same(self):
        r = subprocess.run([sys.executable, str(REPO / "scripts" / "build_acknowledgements.py")], capture_output=True, text=True)
        self.assertEqual(r.returncode, 0, r.stdout)
        page = (REPO / "site" / "acknowledgements.html").read_text("utf-8")
        for i in credits.items():
            self.assertIn(i["name"].replace("'", "&#x27;"), page)


if __name__ == "__main__":
    unittest.main()
