"""Hoard for macOS (Hoard.app in a .pkg) and Linux (a Flatpak): their builds, locked dependencies, sandbox and
release workflow. The builds themselves run in .github/workflows/check.yml (app-macos, flatpak)."""
from __future__ import annotations

import json
import os
import re
import struct
import sys
import tempfile
import unittest
from tests.isolation import IsolatedTestCase
import xml.etree.ElementTree as ET
from pathlib import Path
from unittest import mock

REPO = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(REPO))
sys.path.insert(0, str(REPO / "scripts"))

import hoard  # noqa: E402

APP_ID = "io.github.soloflighter1010.Hoard"
FLATPAK = REPO / "packaging" / "flatpak"
MANIFEST = FLATPAK / f"{APP_ID}.yml"


def pins(text: str) -> dict[str, str]:
    return dict(re.findall(r"^([A-Za-z0-9_.-]+)==([^\s\\]+)", text, re.M))


def blocks(text: str) -> list[str]:
    return [b for b in re.split(r"\n(?=[A-Za-z0-9_.-]+==)", text) if re.match(r"[A-Za-z0-9_.-]+==", b)]


class LockedDependencies(IsolatedTestCase):

    def test_the_mac_app(self):
        lock = (REPO / "requirements-mac.txt").read_text("utf-8")
        self.assertTrue(all("--hash=sha256:" in b for b in blocks(lock)))
        mac, source, windows = pins(lock), pins((REPO / "requirements.txt").read_text("utf-8")), pins((REPO / "requirements-app.txt").read_text("utf-8"))
        for name in ("pywebview", "pyinstaller", "pyobjc-core", "pyobjc-framework-webkit", "pyobjc-framework-cocoa"):
            self.assertIn(name, mac)
        self.assertNotIn("pythonnet", mac, "Windows only")
        for name, version in source.items():
            self.assertEqual(mac.get(name), version, f"{name}: the Mac app and a source install use the same version")
        for name in ("pywebview", "pyinstaller"):
            self.assertEqual(mac[name], windows[name], f"{name}: the same on Windows and the Mac")

    def test_the_flatpak(self):
        lock = (REPO / "requirements-flatpak.txt").read_text("utf-8")
        self.assertTrue(all("--hash=sha256:" in b for b in blocks(lock)))
        flatpak, source = pins(lock), pins((REPO / "requirements.txt").read_text("utf-8"))
        self.assertIn("pywebview", flatpak)
        self.assertNotIn("pyinstaller", flatpak, "the Flatpak runs Hoard's code with the runtime's Python")
        for name, version in source.items():
            self.assertEqual(flatpak.get(name), version, f"{name}: the Flatpak and a source install use the same version")

    def test_the_flatpaks_files_are_the_locked_ones(self):
        """python3-deps.json (made by scripts/flatpak_deps.py) installs the locked packages, from files whose hash
        is in the lock, on PyPI's file host: one file each, or a wheel for each Python the runtime may have."""
        import flatpak_deps
        locked = flatpak_deps.locked((REPO / "requirements-flatpak.txt").read_text("utf-8"))
        module = json.loads((FLATPAK / "python3-deps.json").read_text("utf-8"))
        norm = lambda n: re.sub(r"[-_.]+", "-", n).lower()  # noqa: E731
        by_name: dict[str, list[dict]] = {}
        for src in module["sources"]:
            self.assertEqual(src["type"], "file")
            self.assertTrue(src["url"].startswith("https://files.pythonhosted.org/"), src["url"])
            filename = src["url"].rsplit("/", 1)[1]
            by_name.setdefault(norm(re.split(r"-\d", filename, maxsplit=1)[0]), []).append(src)
        self.assertEqual(set(by_name), {norm(n) for n in locked})
        for name, (version, hashes) in locked.items():
            for src in by_name[norm(name)]:
                self.assertIn(src["sha256"], hashes, name)
                self.assertIn(version, src["url"], name)
        greenlet = [s["url"].rsplit("/", 1)[1] for s in by_name["greenlet"]]
        self.assertEqual([flatpak_deps.python_of(f) for f in greenlet], list(flatpak_deps.PYTHONS),
                         "compiled: one for each Python the runtime may have")
        self.assertIn("--no-index", module["build-commands"][0], "installed from those files only")

    def test_choosing_a_packages_file(self):
        import flatpak_deps
        rank = flatpak_deps.rank
        self.assertEqual(rank("greenlet-3.5.6-cp312-cp312-manylinux_2_24_x86_64.manylinux_2_28_x86_64.whl"), 0)
        self.assertEqual(rank("requests-2.34.2-py3-none-any.whl"), 1)
        self.assertEqual(rank("proxy_tools-0.1.0.tar.gz"), 3)
        self.assertEqual(rank("playwright-1.63.0-py3-none-manylinux1_x86_64.whl"), 0)
        for usable in ("greenlet-3.5.6-cp313-cp313-manylinux_2_28_x86_64.whl",
                       "greenlet-3.5.6-cp314-cp314-manylinux_2_28_x86_64.whl",
                       "charset_normalizer-3.5.1-cp37-abi3-manylinux_2_28_x86_64.whl"):
            self.assertEqual(rank(usable), 0, usable)
        self.assertEqual(flatpak_deps.python_of("charset_normalizer-3.5.1-cp37-abi3-manylinux_2_28_x86_64.whl"), "abi3")
        for unusable in ("greenlet-3.5.6-cp311-cp311-manylinux_2_28_x86_64.whl",
                         "greenlet-3.5.6-cp314-cp314t-manylinux_2_28_x86_64.whl",
                         "greenlet-3.5.6-cp312-cp312-manylinux_2_28_aarch64.whl",
                         "greenlet-3.5.6-cp312-cp312-musllinux_1_2_x86_64.whl",
                         "greenlet-3.5.6-cp312-cp312-win_amd64.whl",
                         "greenlet-3.5.6-cp312-cp312-macosx_11_0_universal2.whl"):
            self.assertIsNone(rank(unusable), unusable)


class TheFlatpak(IsolatedTestCase):

    def setUp(self):
        self.manifest = MANIFEST.read_text("utf-8")

    def finish_args(self):
        part = self.manifest.split("finish-args:", 1)[1].split("modules:", 1)[0]
        return re.findall(r"^\s*-\s*(--\S+)", part, re.M)

    def test_the_manifest(self):
        m = self.manifest
        self.assertIn(f"app-id: {APP_ID}", m)
        self.assertIn("runtime: org.gnome.Platform", m)
        version = re.search(r"runtime-version: '(\d+)'", m).group(1)
        for workflow in ("check.yml", "release.yml"):
            text = (REPO / ".github" / "workflows" / workflow).read_text("utf-8")
            self.assertEqual(re.findall(r"flatpak-github-actions:gnome-(\d+)@", text), [version],
                             f"{workflow} builds in the runtime's own container")
        self.assertIn("sdk: org.gnome.Sdk", m)
        self.assertIn("command: hoard", m)
        self.assertIn("- python3-deps.json", m)
        self.assertIn("hoard self-test", m, "the build runs Hoard's self-test in the sandbox")
        self.assertIn("gi.require_version('WebKit2', '4.1')", m, "and fails without the window's WebKitGTK")
        self.assertRegex(m, r"type: dir\s+path: \.\./\.\.")

    def test_the_sandbox(self):
        """Only what Hoard needs: the network, a window, the keyring for sign-ins, the notification service (what the
        routine check found), and your files for the downloads folder. Never the host system, or the whole session
        bus."""
        self.assertEqual(set(self.finish_args()), {
            "--share=network", "--share=ipc", "--socket=wayland", "--socket=fallback-x11", "--device=dri",
            "--talk-name=org.freedesktop.secrets", "--talk-name=org.kde.kwalletd5", "--talk-name=org.kde.kwalletd6",
            "--talk-name=org.freedesktop.Notifications",
            "--filesystem=home", "--filesystem=/media", "--filesystem=/run/media", "--filesystem=/mnt",
            "--env=PYWEBVIEW_GUI=gtk"})

    def test_what_software_centres_show(self):
        desktop = (FLATPAK / f"{APP_ID}.desktop").read_text("utf-8")
        for line in ("Type=Application", "Name=Hoard", "Exec=hoard %u", f"Icon={APP_ID}", "Terminal=false"):   # (%u: a hoard:// link, #396)
            self.assertIn(line, desktop.splitlines())
        info = ET.parse(FLATPAK / f"{APP_ID}.metainfo.xml").getroot()
        self.assertEqual(info.get("type"), "desktop-application")
        self.assertEqual(info.findtext("id"), APP_ID)
        self.assertEqual(info.findtext("launchable"), f"{APP_ID}.desktop")
        self.assertEqual(info.findtext("project_license"), "MIT")
        self.assertEqual(info.findtext("metadata_license"), "CC0-1.0")
        self.assertIsNotNone(info.find("content_rating"))
        sys.path.insert(0, str(REPO / "scripts"))
        import flatpak_metainfo
        built = ET.fromstring(flatpak_metainfo.with_release((FLATPAK / f"{APP_ID}.metainfo.xml").read_text("utf-8"),
                                                            hoard.__version__, "2026-10-03"))
        self.assertEqual(built.find("releases/release").get("version"), hoard.__version__,
                         "the build lists this version first (scripts/flatpak_metainfo.py)")
        self.assertIn("python3 scripts/flatpak_metainfo.py --out ${FLATPAK_DEST}/share/metainfo/", self.manifest)
        for size in (128, 256, 512):
            self.assertIn(f"hoard-{size}.png ${{FLATPAK_DEST}}/share/icons/hicolor/{size}x{size}/apps/{APP_ID}.png", self.manifest)

    def test_the_launcher(self):
        sh = FLATPAK / "hoard.sh"
        self.assertTrue(os.access(sh, os.X_OK) or os.name == "nt")
        text = sh.read_text("utf-8")
        self.assertIn('PYTHONPATH="/app/lib/hoard', text)
        self.assertIn('exec python3 -m hoard "$@"', text)

    def test_the_flatpak_keeps_a_log(self):
        """Started from the desktop, what it prints goes nowhere you'd look: it writes its log, like the other apps."""
        from hoard import app, paths
        with mock.patch.dict(os.environ, {"FLATPAK_ID": APP_ID}):
            self.assertTrue(paths.in_flatpak())
            self.assertFalse(app.has_console())

    def test_the_flatpak_keeps_hoards_usual_folder(self):
        """Not the Flatpak's own (~/.var/app/...): the one every Linux Hoard uses, so a library carries over from
        a source install, and Hoard for Unity (Packages/.../HoardLocation.cs) finds its catalog key."""
        from hoard import paths
        if sys.platform in ("win32", "darwin"):
            self.skipTest("Linux only")
        home = Path.home()
        sandboxed = {"HOARD_DATA_DIR": "", "FLATPAK_ID": APP_ID, "XDG_DATA_HOME": str(home / ".var/app" / APP_ID / "data")}
        with mock.patch.dict(os.environ, sandboxed):
            os.environ.pop("HOST_XDG_DATA_HOME", None)
            self.assertEqual(paths.data_dir(), home / ".local" / "share" / "Hoard")
            os.environ["HOST_XDG_DATA_HOME"] = "/data/sam"
            self.assertEqual(paths.data_dir(), Path("/data/sam/Hoard"), "your own XDG_DATA_HOME, as Flatpak passes it on")


class Updating(IsolatedTestCase):
    """The Mac app and the Flatpak can't install an update themselves: they say which file to get."""

    def test_the_flatpak(self):
        from hoard import updater
        with mock.patch.dict(os.environ, {"FLATPAK_ID": APP_ID}):
            self.assertIn("Hoard-2.11.0-linux-x86_64.flatpak", updater.how_to_update("2.11.0"))

    def test_the_mac_app(self):
        from hoard import updater
        with mock.patch.dict(os.environ, {"FLATPAK_ID": ""}), mock.patch.object(updater.sys, "platform", "darwin"), \
                mock.patch.object(updater.sys, "frozen", True, create=True), \
                mock.patch("hoard.paths.Path.exists", return_value=False):
            for machine, chip in (("arm64", "apple-silicon"), ("x86_64", "intel")):
                with mock.patch("platform.machine", return_value=machine):
                    self.assertIn(f"Hoard-2.11.0-macos-{chip}.pkg", updater.how_to_update("2.11.0"))

    def test_a_copy_from_the_portable_zip(self):
        """The portable zip isn't published from 4.3.6 (antivirus engines kept flagging it), so a copy from it is
        pointed at the installer, which updates itself from then on."""
        from hoard import updater
        with mock.patch.dict(os.environ, {"FLATPAK_ID": ""}), mock.patch.object(updater.sys, "platform", "win32"), \
                mock.patch.object(updater.sys, "frozen", True, create=True), \
                mock.patch("hoard.paths.Path.exists", return_value=False):
            said = updater.how_to_update("4.3.6")
        self.assertIn("Hoard-Setup-4.3.6.exe", said)
        self.assertIn("carry over", said)
        workflow = (REPO / ".github" / "workflows" / "release.yml").read_text("utf-8")
        self.assertNotIn("windows.zip", workflow)
        self.assertNotIn("Compress-Archive", workflow)

    def test_the_view_says_it(self):
        from hoard import updater
        u = updater.Updates({})
        u.state["latest"] = {"version": "99.0.0", "url": "https://github.com/x", "has_installer": True}
        with mock.patch.dict(os.environ, {"FLATPAK_ID": APP_ID}):
            view = u.view(False)
        self.assertTrue(view["available"])
        self.assertIn("Hoard-99.0.0-linux-x86_64.flatpak", view["how"])
        self.assertIn("u.how", (REPO / "hoard" / "web" / "view-common.js").read_text("utf-8"), "Settings shows it")


class TheMacApp(IsolatedTestCase):

    def test_the_bundle(self):
        spec = (REPO / "packaging" / "hoard.spec").read_text("utf-8")
        self.assertIn(f'APP_ID = "{APP_ID}"', spec)
        self.assertIn('BUNDLE(coll, name="Hoard.app"', spec)
        self.assertIn('"LSMinimumSystemVersion": "11.0"', spec)
        self.assertIn('"hoard.icns" if MAC else "hoard.ico"', spec)

    def test_the_package(self):
        script = (REPO / "scripts" / "build_macos_pkg.sh").read_text("utf-8")
        self.assertIn(f"--identifier {APP_ID}", script)
        self.assertIn('plutil -replace "$i.BundleIsRelocatable" -bool NO', script,
                      "every bundle in it (Hoard.app, its Python.framework) installed where it says, never moved "
                      "onto another copy such as python.org's Python")
        self.assertIn('while plutil -extract "$i" xml1', script, "each of them")
        self.assertIn('mkdir -p "$root/Applications"', script)
        self.assertIn("Hoard-$version-macos-$chip.pkg", script)
        self.assertTrue(os.access(REPO / "scripts" / "build_macos_pkg.sh", os.X_OK) or os.name == "nt")


class Icons(IsolatedTestCase):

    def test_sizes(self):
        for size in (128, 256, 512):
            data = (REPO / "packaging" / "icons" / f"hoard-{size}.png").read_bytes()
            self.assertEqual(data[:8], b"\x89PNG\r\n\x1a\n")
            self.assertEqual(struct.unpack(">II", data[16:24]), (size, size))
        icns = (REPO / "packaging" / "hoard.icns").read_bytes()
        self.assertEqual(icns[:4], b"icns")
        self.assertEqual(struct.unpack(">I", icns[4:8])[0], len(icns))


class Workflows(IsolatedTestCase):

    def setUp(self):
        self.release = (REPO / ".github" / "workflows" / "release.yml").read_text("utf-8")
        self.check = (REPO / ".github" / "workflows" / "check.yml").read_text("utf-8")

    def test_every_action_and_container_is_pinned(self):
        for text in (self.release, self.check):
            for use in re.findall(r"uses:\s*(\S+)", text):
                self.assertRegex(use, r"@[0-9a-f]{40}$", use)
            for image in re.findall(r"image:\s*(\S+)", text):
                self.assertRegex(image, r"@sha256:[0-9a-f]{64}$", image)

    def test_the_release_builds_every_package(self):
        """From 5.2.0 beta 6: Windows' installer, a .dmg for each kind of Mac, and an AppImage, a .deb and a Flatpak,
        each from the server Nuitka compiled (checked with its self-test) and the window Tauri built."""
        r = self.release
        for system in ("windows-x86_64, bundles: nsis", "macos-apple-silicon, bundles: \"app,dmg\"",
                       "macos-intel, bundles: \"app,dmg\"", "linux-x86_64, bundles: \"appimage,deb\""):
            self.assertIn(system, r)
        self.assertIn("--require-hashes -r requirements.txt -r requirements-nuitka.txt", r)
        self.assertIn("build/nuitka/server/hoard-server self-test", r)
        self.assertIn("npx tauri bundle", r)
        self.assertIn("manifest-path: shell/flatpak/io.github.soloflighter1010.Hoard.yml", r)
        self.assertIn("Hoard-${TAG#v}-linux-x86_64.flatpak", r)
        self.assertIn("scripts/update_manifest.py update", r, "Hoard-update.json")
        self.assertIn("needs: [release, build, build-linux, build-windows, sign-windows-programs, bundle-windows, sign-windows, sign-linux, sign, flatpak-release, update-manifest]", r,
                      "scanned once every file is on it")

    def test_windows_programs_are_signed_where_signing_is_set_up(self):
        """The server's programs and libraries are signed before the window's installer is made around them (issue
        #327), Hoard.exe too, the installer before its checksum, the updates' signature and provenance, all only where
        Azure signing is set up (a fork builds unsigned), with no key or password stored: Azure is signed in to with
        GitHub's OIDC token, in the release-signing environment, by Windows' signing jobs only."""
        import yaml
        jobs = yaml.safe_load(self.release)["jobs"]
        programs, sign = jobs["sign-windows-programs"], jobs["sign-windows"]
        self.assertEqual(programs["environment"], "release-signing")
        self.assertEqual(sign["environment"], "release-signing")
        self.assertEqual([n for n, job in jobs.items() if "environment" in job], ["sign-windows-programs", "sign-windows"],
                         "only Windows' signing can ask Azure to sign")
        self.assertEqual(programs["env"]["SIGN_WINDOWS"], "${{ vars.AZURE_SIGNING_ACCOUNT != '' }}")
        self.assertEqual(sign["env"]["SIGN_WINDOWS"], "${{ matrix.name == 'windows-x86_64' && vars.AZURE_SIGNING_ACCOUNT != '' }}")
        self.assertEqual(programs["needs"], "build-windows")
        self.assertEqual(jobs["bundle-windows"]["needs"], "sign-windows-programs", "the installer made from signed programs")
        self.assertEqual(sign["needs"], "bundle-windows")
        names = lambda job: [s.get("name") for s in job["steps"] if s.get("name")]
        self.assertEqual([n for n in names(programs) if n.startswith(("Sign", "List"))],
                         ["Sign in to Azure, to sign the programs", "List the server's programs and libraries that aren't signed yet",
                          "Sign hoard-server.exe and its libraries", "Sign Hoard.exe"])
        self.assertIn("Make the installer", names(jobs["bundle-windows"]))
        order = ["Sign in to Azure, to sign the installer", "Sign the installer",
                 "Check every signature, as Windows sees it, and the setup's checksum after signing", "Sign the updates",
                 "Sign build provenance", "Add them to the release"]
        self.assertEqual([n for n in names(sign) if n in order], order)
        for job in (programs, sign):
            for step in job["steps"]:
                if "azure" in str(step.get("uses", "")) or str(step.get("name", "")).startswith("Check every signature"):
                    self.assertEqual(step.get("if"), "env.SIGN_WINDOWS == 'true'", step.get("name") or step["uses"])
        text = self.release.split("\n  sign-windows-programs:\n", 1)[1].split("\n  # The Flatpak", 1)[0]
        self.assertNotRegex(text, r"client-secret|AZURE_CLIENT_SECRET|password:", "OIDC only, no stored secret")
        self.assertEqual(text.count("exclude-azure-cli-credential: false"), 3, "every signing uses the Azure sign-in")
        self.assertIn('if ($sig.Status -ne "Valid")', text)
        self.assertIn('if ($sig.Status -eq "NotSigned")', text, "none of the server's libraries left unsigned")

    def test_the_builds_have_no_way_to_sign(self):
        """The jobs that run every build tool, crate and package (Nuitka, npm, Rust, Tauri's bundler) can't ask
        for an OIDC token, sign in to Azure, see the updates' key or change the release; the jobs that can run no
        build. Their files go between them as artifacts."""
        import yaml
        jobs = yaml.safe_load(self.release)["jobs"]
        for name in ("build", "build-linux", "build-windows", "bundle-windows"):
            with self.subTest(name):
                job = jobs[name]
                self.assertEqual(job["permissions"], {"contents": "read"})
                self.assertNotIn("environment", job)
                self.assertNotRegex(str(job), r"secrets\.|azure|AZURE|TAURI_SIGNING|attest|gh release")
        for name in ("sign-windows-programs", "sign-windows", "sign-linux", "sign"):
            with self.subTest(name):
                runs = " ".join(str(s.get("run", "")) for s in jobs[name]["steps"])
                for tool in ("pip ", "build_nuitka", "tauri build", "tauri bundle", "rustup", "cargo"):
                    self.assertNotIn(tool, runs)
                for step in jobs[name]["steps"]:
                    if "uses" in step:
                        self.assertRegex(step["uses"], r"^(actions/(checkout|download-artifact|upload-artifact|"
                                                       r"attest-build-provenance)|azure/(login|artifact-signing-action))@")
        self.assertIn("npm ci --ignore-scripts", " ".join(str(s.get("run", "")) for s in jobs["sign"]["steps"]),
                      "only the Tauri CLI, from its lockfile, for its signer")

    def test_every_pull_request_builds_them(self):
        """Every push and pull request builds Hoard for each system as the release does, unsigned (nothing in it can
        ask Azure, or sign an update), and the Flatpak from its .deb."""
        c = self.check
        for job in ("\n  app:\n", "\n  flatpak:\n"):
            self.assertIn(job, c)
        for system in ("windows-x86_64", "macos-apple-silicon", "macos-intel", "linux-x86_64"):
            self.assertIn(f"name: {system}, bundles:", c)
        self.assertIn("build/nuitka/server/hoard-server self-test", c)
        self.assertIn("npx tauri bundle", c)
        self.assertIn("manifest-path: shell/flatpak/io.github.soloflighter1010.Hoard.yml", c)
        self.assertNotRegex(c, r"azure|AZURE|TAURI_SIGNING|secrets\.", "nothing signed, no secret")

    def test_the_flatpak_is_built_the_same_way_for_a_release(self):
        """Check copied the container's runtimes into its own layer before building, as updating one fails on some of
        GitHub's machines. The release didn't, so beta 9's Flatpak failed where Check's had passed."""
        import yaml
        said = {}
        for name, text in (("check", self.check), ("release", self.release)):
            job = yaml.safe_load(text)["jobs"]["flatpak"]
            steps = [(s.get("name"), s.get("run")) for s in job["steps"] if "run" in s]
            said[name] = (job["container"], steps, [s["uses"] for s in job["steps"] if "uses" in s])
        self.assertEqual(said["check"], said["release"])
        self.assertTrue(any("cp -a /var/lib/flatpak " in run for _, run in said["release"][1]))

    def test_the_flatpak_waits_only_for_linux(self):
        """The Flatpak is made from Linux's .deb alone, so it starts once Linux's build is done, not after Windows' and
        the Macs' (which take longer): Linux's build is a job of its own, with the very same steps (by their anchor)."""
        import yaml
        for text, matrix_job, linux_job in ((self.check, "app", "app-linux"), (self.release, "build", "build-linux")):
            jobs = yaml.safe_load(text)["jobs"]
            with self.subTest(linux_job):
                self.assertEqual(jobs["flatpak"]["needs"], linux_job)
                self.assertEqual(jobs[linux_job]["steps"], jobs[matrix_job]["steps"], "the same steps")
                self.assertEqual([leg["name"] for leg in jobs[linux_job]["strategy"]["matrix"]["include"]], ["linux-x86_64"])
                self.assertNotIn("linux-x86_64", [leg["name"] for leg in jobs[matrix_job]["strategy"]["matrix"]["include"]])
                self.assertEqual(jobs[linux_job]["name"], matrix_job + " (${{ matrix.os }}, ${{ matrix.name }}, ${{ matrix.bundles }})",
                                 "named as the others are")
        release = yaml.safe_load(self.release)["jobs"]
        for job in ("update-manifest", "clean-up", "virustotal", "publish"):
            self.assertIn("build-linux", release[job]["needs"], job)
        self.assertEqual(release["build-linux"]["env"], release["build"]["env"])
        self.assertEqual(release["build-linux"]["permissions"], release["build"]["permissions"])

    def test_no_system_waits_for_anothers_machine(self):
        """GitHub is often short of Apple silicon Macs: a build it finds none for is cancelled, and every job that needs
        it is skipped. 6.0.0 betas 5 and 6 left Windows' finished build unsigned that way. So Windows and Linux are each
        built, signed and added to the draft with nothing of the Macs' before them, by the very same steps; only what
        needs every file (the update file, the scan, publishing) waits for all of them."""
        import yaml
        jobs = yaml.safe_load(self.release)["jobs"]
        legs = lambda name: [leg["name"] for leg in jobs[name]["strategy"]["matrix"]["include"]]

        def before(name):
            """Every job that has to finish before this one, and before those."""
            needs = jobs[name].get("needs", [])
            needs = [needs] if isinstance(needs, str) else needs
            return set(needs).union(*map(before, needs))
        macs = ["macos-apple-silicon", "macos-intel"]
        self.assertEqual((legs("build"), legs("sign")), (macs, macs))
        self.assertEqual(before("sign"), {"release", "build"})
        for system, last, own in (("windows-x86_64", "sign-windows", {"build-windows", "sign-windows-programs", "bundle-windows"}),
                                  ("linux-x86_64", "sign-linux", {"build-linux"})):
            with self.subTest(system):
                self.assertEqual(before(last), {"release"} | own)
                built = "build-" + last.removeprefix("sign-")
                self.assertEqual((legs(built), legs(last)), ([system], [system]))
                for one, macs_own in ((built, "build"), (last, "sign")):
                    for part in ("steps", "env", "permissions", "defaults"):
                        self.assertEqual(jobs[one][part], jobs[macs_own][part], (one, part))
        for name in ("update-manifest", "clean-up", "virustotal", "publish"):
            self.assertLessEqual({"build", "sign", "sign-windows", "sign-linux"}, set(jobs[name]["needs"]), name)
        passed_on = [step["with"]["retention-days"] for job in jobs.values() for step in job["steps"]
                     if "upload-artifact@" in step.get("uses", "")]
        self.assertTrue(passed_on)
        self.assertGreaterEqual(min(passed_on), 14, "still there when the last machine comes days later")

    def test_only_checks_keep_nuitkas_compiler_cache(self):
        """Check's builds keep Nuitka's compiler cache (ccache, clcache) from the last on each system, so only what
        changed is compiled again; a release compiles everything from scratch, from nothing an earlier run left."""
        self.assertIn("uses: actions/cache@", self.check)
        self.assertIn("NUITKA_CACHE_DIR: ${{ runner.temp }}/nuitka-cache", self.check)
        self.assertIn("path: ${{ runner.temp }}/nuitka-cache", self.check)
        self.assertIn("patchelf ccache", self.check, "Linux's ccache (macOS and Windows have theirs through Nuitka)")
        self.assertNotIn("actions/cache", self.release)
        self.assertNotIn("NUITKA_CACHE_DIR", self.release)


if __name__ == "__main__":
    unittest.main()


class EveryBuildHasHoardsFiles(IsolatedTestCase):
    """Each build carries every file Hoard reads, not only its code (3.3.0's portable zip had no translations)."""

    def files(self) -> set[str]:
        import subprocess
        tracked = subprocess.run(["git", "ls-files", "hoard"], cwd=REPO, capture_output=True, text=True).stdout.split()
        return {f for f in tracked if not f.endswith(".py") and "/__pycache__/" not in f} or {
            p.relative_to(REPO).as_posix() for p in (REPO / "hoard").rglob("*") if p.is_file() and p.suffix != ".py"
            and "__pycache__" not in p.parts}

    def test_the_portable_zip(self):
        import build_release
        packed = {p.relative_to(REPO).as_posix() for pattern in build_release.PACKAGE_PATTERNS for p in REPO.glob(pattern)}
        self.assertEqual(sorted(self.files() - packed), [])

    def test_apprise_finds_its_services(self):
        """Issue #237: Apprise finds its services by listing the files in its plugins folder, so the apps ship them as
        files, not only inside the app's archive (where it found none, and sent nothing)."""
        spec = (REPO / "packaging" / "hoard.spec").read_text("utf-8")
        self.assertIn('collect_data_files("apprise", include_py_files=True)', spec)
        self.assertIn('collect_submodules("apprise")', spec)

    def test_the_windows_and_mac_apps(self):
        spec = (REPO / "packaging" / "hoard.spec").read_text("utf-8")
        # each (str(REPO / "hoard" / ...), ...) in its datas: a file, or a folder with everything in it
        given = {"/".join(re.findall(r'"([^"]+)"', parts)) for parts in re.findall(r'\(str\(REPO((?: / "[^"]+")+)\),', spec)}
        for f in self.files():
            with self.subTest(f=f):
                self.assertTrue(any(f == g or f.startswith(g + "/") for g in given), f"{f} isn't in packaging/hoard.spec")
