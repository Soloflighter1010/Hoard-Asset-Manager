"""Releases: the app, its betas and Hoard for Unity share one Releases page, told apart by tag and title, with
Latest kept on the app (scripts/release_info.py), and older releases brought in line (scripts/tidy_releases.py)."""
from __future__ import annotations

import io
import os
import re
import sys
import unittest
from tests.isolation import IsolatedTestCase
from contextlib import redirect_stdout
from pathlib import Path
from unittest import mock
import xml.etree.ElementTree as ET

REPO = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(REPO / "scripts"))

import build_site_changelog as changelog  # noqa: E402
import flatpak_metainfo  # noqa: E402
import release_info  # noqa: E402
import tidy_releases  # noqa: E402


def rel(id_, tag, name=None, prerelease=False, draft=False):
    return {"id": id_, "tag_name": tag, "name": name, "prerelease": prerelease, "draft": draft}


class Kinds(IsolatedTestCase):

    def test_each_kind_of_tag(self):
        cases = {"v3.1.0": ("app", "Hoard 3.1.0", False, True),
                 "v3.1.0-beta.2": ("beta", "Hoard 3.1.0 beta 2", True, False),
                 "unity-v0.6.0": ("unity", "Hoard for Unity 0.6.0", False, False),
                 "unity-v0.6.0-beta.1": ("unity-beta", "Hoard for Unity 0.6.0 beta 1", True, False),
                 "blender-v0.1.0": ("blender", "Hoard for Blender 0.1.0", False, False)}
        for tag, (kind, title, pre, latest) in cases.items():
            got = release_info.info(tag)
            self.assertEqual((got["kind"], got["title"], got["prerelease"], got["latest"]), (kind, title, pre, latest), tag)
        for bad in ("3.1.0", "v3.1", "v3.1.0-rc.1", "v3.1.0-beta", "unity-3.0.0", "v3.1.0 ", ""):
            self.assertIsNone(release_info.info(bad), bad)
        self.assertLess(release_info.info("v3.1.0-beta.9")["version"], release_info.info("v3.1.0")["version"])
        self.assertLess(release_info.info("v3.0.9")["version"], release_info.info("v3.1.0-beta.1")["version"])

    def test_for_the_workflows(self):
        out = io.StringIO()
        with redirect_stdout(out):
            self.assertEqual(release_info.main(["--github-env", "v3.1.0-beta.2"]), 0)
        self.assertEqual(out.getvalue().split("\n")[:4],
                         ["KIND=beta", "TITLE=Hoard 3.1.0 beta 2", "PRERELEASE=true", "LATEST=false"])
        with redirect_stdout(io.StringIO()), mock.patch("sys.stderr", io.StringIO()):
            self.assertEqual(release_info.main(["--github-env", "v3.1"]), 1, "an odd tag stops the release")

    def test_the_workflows_use_it(self):
        app = (REPO / ".github/workflows/release.yml").read_text("utf-8")
        self.assertIn('scripts/release_info.py --github-env "$TAG" >> "$GITHUB_ENV"', app)
        self.assertIn('--title "$TITLE" --prerelease="$PRERELEASE"', app)
        self.assertIn('--draft=false --latest="$latest"', app)
        self.assertIn('numbers=$(python -c "import re;', app)
        self.assertIn('--config "{\\"version\\": \\"$NUMBERS\\"}"', app, "Windows' file version is numbers only")
        unity = (REPO / ".github/workflows/unity-release.yml").read_text("utf-8")
        self.assertIn("--latest=false", unity, "a Unity release never takes Latest from the app")
        blender = (REPO / ".github/workflows/blender-release.yml").read_text("utf-8")
        self.assertEqual(blender.count("--latest=false"), 2, "nor does a Blender one")
        tidy = (REPO / ".github/workflows/tidy-releases.yml").read_text("utf-8")
        self.assertIn("workflow_dispatch", tidy)
        self.assertIn("default: false", tidy, "it only lists the changes unless asked")
        self.assertIn("EARLY_BEFORE: ${{ inputs.early_before }}", tidy, "inputs reach the script through the environment")


class Tidying(IsolatedTestCase):

    LISTED = [rel(1, "v2.11.1", "Hoard v2.11.1"), rel(2, "unity-v0.3.0", "Hoard for Unity 0.3.0"),
              rel(3, "v2.4.1", None, prerelease=True), rel(4, "unity-v0.1.0", "Hoard for Unity 0.1.0", prerelease=True),
              rel(5, "v3.0.0-beta.1", "Hoard v3.0.0-beta.1"), rel(6, "v3.0.0", "Hoard 3.0.0", draft=True),
              rel(7, "nightly", "Nightly"), rel(8, "v1.0.0", "Hoard 1.0.0")]

    def test_the_plan(self):
        changes, latest, skipped = tidy_releases.plan(self.LISTED)
        by_tag = {c["tag"]: c["to"] for c in changes}
        self.assertEqual(by_tag, {"v2.11.1": {"name": "Hoard 2.11.1"},
                                  "v2.4.1": {"name": "Hoard 2.4.1", "prerelease": False},
                                  "unity-v0.1.0": {"prerelease": False},
                                  "v3.0.0-beta.1": {"name": "Hoard 3.0.0 beta 1", "prerelease": True}})
        self.assertEqual(latest["tag_name"], "v2.11.1", "the newest app release; not a beta, Unity or a draft")
        self.assertEqual(len(skipped), 2)
        self.assertTrue(any("v3.0.0: a draft" in s for s in skipped))
        self.assertTrue(any("nightly" in s for s in skipped))

    def test_early_releases(self):
        changes, _, _ = tidy_releases.plan(self.LISTED, tidy_releases.early_version("2.5.0"))
        names = {c["tag"]: c["to"].get("name") for c in changes}
        self.assertEqual(names["v2.4.1"], "Hoard 2.4.1 (early)")
        self.assertEqual(names["v1.0.0"], "Hoard 1.0.0 (early)")
        self.assertEqual(names["v2.11.1"], "Hoard 2.11.1")
        with self.assertRaises(SystemExit):
            tidy_releases.early_version("soon")

    def test_it_only_looks_unless_asked(self):
        class Fake:
            calls = []

            def __init__(self, repo, token):
                self.token = token

            def releases(self):
                return Tidying.LISTED

            def latest_id(self):
                return 2   # a Unity release took Latest

            def call(self, method, path, body=None):
                Fake.calls.append((method, path, body))
        with mock.patch.object(tidy_releases, "GitHub", Fake), mock.patch.dict(os.environ, {}, clear=True), \
                redirect_stdout(io.StringIO()) as out:
            self.assertEqual(tidy_releases.main([]), 0)
        self.assertEqual(Fake.calls, [], "nothing changed")
        self.assertIn("v2.11.1: make it Latest", out.getvalue())
        with mock.patch.object(tidy_releases, "GitHub", Fake), mock.patch.dict(os.environ, {}, clear=True), \
                mock.patch("sys.stderr", io.StringIO()):
            self.assertEqual(tidy_releases.main(["--apply"]), 2, "changing needs a token, from the environment")
        with mock.patch.object(tidy_releases, "GitHub", Fake), mock.patch.dict(os.environ, {"GH_TOKEN": "t"}, clear=True), \
                redirect_stdout(io.StringIO()):
            self.assertEqual(tidy_releases.main(["--apply"]), 0)
        self.assertEqual(len(Fake.calls), 5)
        self.assertEqual(Fake.calls[-1], ("PATCH", "/releases/1", {"make_latest": "true"}), "Latest goes back to the app, last")
        self.assertTrue(all(c[2].get("make_latest") == "false" for c in Fake.calls[:-1]))


class FlatpakMetainfo(IsolatedTestCase):
    """Each Flatpak build lists its own version in the metainfo, so a release needs no edit there by hand; a broken
    file stops the release before anything is built (v3.0.0-beta.1's run failed at the Flatpak, on a stray <releases>)."""

    GOOD = ('<?xml version="1.0"?>\n<component type="desktop-application">\n  <id>x</id>\n  <releases>\n'
            '    <release version="2.11.1" date="2026-10-02">\n      <description><p>Old.</p></description>\n'
            '    </release>\n  </releases>\n</component>\n')

    def test_this_version_is_listed_first(self):
        out = flatpak_metainfo.with_release(self.GOOD, "3.0.0-beta.1", "2026-10-03")
        first = ET.fromstring(out).find("releases/release")
        self.assertEqual((first.get("version"), first.get("date"), first.get("type")),
                         ("3.0.0-beta.1", "2026-10-03", "development"), "a beta is a development release")
        self.assertIn("2.11.1", out)
        self.assertEqual(flatpak_metainfo.with_release(out, "3.0.0-beta.1", "2026-10-04"), out, "listed once")
        final = ET.fromstring(flatpak_metainfo.with_release(self.GOOD, "3.0.0", "2026-10-04")).find("releases/release")
        self.assertIsNone(final.get("type"))

    def test_a_broken_file_is_named(self):
        stray = self.GOOD.replace("  <releases>\n", "  <releases>\n    <release version=\"3.0.0\" date=\"2026-10-02\">"
                                  "<description><p>x</p></description></release>\n  <releases>\n", 1)
        for bad in (stray, self.GOOD.replace("</releases>", "</releases>\n  <releases></releases>"),
                    self.GOOD.replace('date="2026-10-02"', 'date="soon"')):
            with self.assertRaises(flatpak_metainfo.Broken):
                flatpak_metainfo.with_release(bad, "3.0.0", "2026-10-03")

    def test_the_summary_is_the_changelogs_first_sentence(self):
        text = flatpak_metainfo.summary(release_info_version())
        self.assertTrue(text and "**" not in text and len(text) <= 300, text)

    def test_the_release_checks_it_first_and_cleans_up_a_failed_build(self):
        wf = (REPO / ".github/workflows/release.yml").read_text("utf-8")
        self.assertLess(wf.index("scripts/flatpak_metainfo.py --check"), wf.index("scripts/build_release.py"))
        job = wf[wf.index("  clean-up:"):wf.index("  virustotal:")]
        self.assertIn("needs: [release, build, build-linux, build-windows, sign-windows-programs, bundle-windows, sign-windows, "
                      "sign-linux, sign, macs-in-time, sign-macs-beta, flatpak, flatpak-release, "
                      "update-manifest]", job, "not VirusTotal's draft")
        self.assertIn("failure() && !inputs.keep_draft", job)
        self.assertIn('if [ "$draft" = "false" ]', job, "a published release is never touched")
        self.assertIn('if [ "$MADE_TAG" = "true" ]', job, "only a tag this run made is deleted")


def release_info_version():
    import re
    return re.search(r'__version__ = "([^"]+)"', (REPO / "hoard" / "__init__.py").read_text("utf-8")).group(1)


class UnityNotes(IsolatedTestCase):
    """Hoard for Unity 0.5.0 followed 0.3.0: 0.3.1 and 0.4.0 were never released on their own, and 0.5.0's notes
    left out what they brought (your own packages, Projects, the credits fix)."""

    def test_the_notes_cover_every_version_since_the_last_release(self):
        import build_vpm
        notes = build_vpm.release_notes("0.5.0", "0.3.0")
        self.assertEqual([line for line in notes.splitlines() if line.startswith("### ")], ["### 0.5.0", "### 0.4.0", "### 0.3.1"])
        self.assertNotIn("### 0.3.0", notes)
        single = build_vpm.release_notes("0.5.0", "0.4.0")
        self.assertNotIn("### ", single, "one version's notes need no headings")
        self.assertNotIn("0.4.0", build_vpm.release_notes("0.5.0"), "no version that was never released is named")
        self.assertLess(build_vpm._order("0.6.0-beta.1"), build_vpm._order("0.6.0"))

    def test_the_workflow_passes_what_was_released_and_only_updates_a_published_release_notes(self):
        wf = (REPO / ".github/workflows/unity-release.yml").read_text("utf-8")
        self.assertIn('python3 scripts/build_vpm.py --tag "$TAG" --released "$released"', wf)
        make = wf[wf.index("- name: Make the release, as a draft"):wf.index("\n  virustotal:")]
        published = make.split('elif [ "$draft" = "true" ]')[0]
        self.assertIn('if [ "$draft" = "false" ]', make)
        self.assertIn("gh release edit", published, "a published release: notes only")
        self.assertNotIn("upload", published)
        self.assertIn("## VirusTotal scan results", published, "and its scan results stay in them")
        self.assertIn("--draft", make.split("gh release create", 1)[1], "made as a draft, to be scanned first")

    def test_a_unity_release_is_scanned_before_its_published(self):
        """Like the app's, Hoard for Unity's .zip and .unitypackage go through VirusTotal before the release is
        published (releases here are immutable once published, so it's a draft until then)."""
        import scan_release_virustotal as vt
        self.assertIn(".unitypackage", vt.SCANNED)
        self.assertIn(".zip", vt.SCANNED)
        self.assertNotIn(".json", vt.SCANNED)
        wf = (REPO / ".github/workflows/unity-release.yml").read_text("utf-8")
        jobs = {m.group(1): m.group(2) for m in re.finditer(r"^  ([a-z-]+):\n(.*?)(?=^  [a-z-]+:\n|\Z)", wf, re.M | re.S)}
        self.assertIn("needs: build", jobs["virustotal"])
        self.assertIn("python3 scripts/scan_release_virustotal.py", jobs["virustotal"])
        self.assertIn("needs: [build, virustotal]", jobs["publish"], "published only after the scan")
        self.assertIn('--draft=false --latest=false', jobs["publish"])
        self.assertEqual(wf.count("secrets.VT_API_KEY"), 1)
        step = jobs["virustotal"].split("- name: Scan them with VirusTotal", 1)[1].split("- name:", 1)[0]
        self.assertIn("VT_API_KEY: ${{ secrets.VT_API_KEY }}", step, "only the scan step sees the key")
        self.assertRegex(wf, r"allow_detections:\n\s+description: .+\n\s+type: boolean\n\s+default: false")
        self.assertIn("VT_ALLOW_DETECTIONS: ${{ inputs.allow_detections && 'true' || 'false' }}", step)
        self.assertNotIn("ref:", jobs["virustotal"].split("uses: actions/checkout@", 1)[1].split("- name:", 1)[0])
        self.assertIn("timeout-minutes: 60", jobs["virustotal"])
        self.assertNotIn("${{ env.", wf.split("steps:", 1)[0], "a job's outputs can't read env")

    def test_publishing_a_unity_release_anyway_builds_nothing(self):
        """As for the app: it publishes the draft whose reports were checked, not a new build of it. The version
        step still runs (the scan and publish jobs take the tag from it)."""
        wf = (REPO / ".github/workflows/unity-release.yml").read_text("utf-8")
        steps = {m.group(1): m.group(2) for m in re.finditer(r"- name: ([^\n]+)\n(.*?)(?=\n      - |\n  [a-z-]+:\n|\Z)", wf, re.S)}
        for name in ("Test the package's core (C#, against Hoard's own sealed files)", "Build the .zip and .unitypackage",
                     "Sign build provenance", "Make the release, as a draft"):
            self.assertIn("!inputs.allow_detections", steps[name].split("run:", 1)[0].split("with:", 1)[0], name)
        self.assertNotIn("allow_detections", steps["The version, from package.json"])
        get = steps["Get the draft's files"]
        self.assertIn('if [ "$draft" != "true" ]; then', get, "only a draft, never a published release")
        self.assertIn("> dist/CHECKED_NOTES.md", get)
        self.assertIn("VT_CHECKED_NOTES: dist/CHECKED_NOTES.md", steps["Scan them with VirusTotal"])


class Notes(IsolatedTestCase):

    def test_whats_new_leaves_betas_out(self):
        page = changelog.page("## 3.1.0-beta.1\n\n- Testing.\n\n## 3.0.0\n\n- Released.\n", {})
        self.assertIn("3.0.0", page)
        self.assertNotIn("beta", page)

    def test_the_unity_package_can_have_betas(self):
        import build_vpm
        for version, ok in (("0.6.0", True), ("0.6.0-beta.1", True), ("0.6.0-rc.1", False), ("0.6", False)):
            self.assertEqual(bool(build_vpm.PACKAGE_VERSION.fullmatch(version)), ok, version)


if __name__ == "__main__":
    unittest.main()
