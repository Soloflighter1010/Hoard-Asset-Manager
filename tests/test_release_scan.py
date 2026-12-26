"""The release's VirusTotal gate (scripts/scan_release_virustotal.py, the virustotal job in release.yml), against a
stand-in VirusTotal: files it knows are only looked up (scanned again if they were flagged), new ones are uploaded
and waited for, the public API's rate is kept, a flagged file keeps the release a draft unless a person chose to
publish anyway (and then only with the flags they were shown), and the key stays out of everything but the scan."""
from __future__ import annotations

import contextlib
import io
import json
import os
import re
import subprocess
import sys
import tempfile
import unittest
from tests.isolation import IsolatedTestCase
import urllib.error
from pathlib import Path
from unittest import mock

REPO = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(REPO / "scripts"))

import scan_release_virustotal as vt  # noqa: E402
import wait_for_macs as macs  # noqa: E402

KEY = "test-key-not-real"


class FakeVirusTotal:
    """Answers as VirusTotal's API v3 does, and records every request and wait."""

    def __init__(self, known=None, verdicts=None, polls_before_done=1, rescans=None):
        self.known = dict(known or {})          # sha256 -> stats VirusTotal already has
        self.verdicts = dict(verdicts or {})    # file name -> stats a new scan finds
        self.rescans = dict(rescans or {})      # sha256 -> stats scanning a known file again finds (else as before)
        self.polls_before_done = polls_before_done
        self.requests, self.sleeps, self.now = [], [], 1000.0
        self.analyses = {}

    # time, as the scanner sees it
    def clock(self):
        return self.now

    def sleep(self, s):
        self.sleeps.append(s)
        self.now += s

    def opener(self, req, timeout=None):
        self.requests.append((req.get_method(), req.full_url, dict(req.header_items())))
        self.now += 0.5
        url = req.full_url
        if url.startswith(vt.BASE + "/files/") and req.get_method() == "GET" and not url.endswith("upload_url"):
            digest = url.rsplit("/", 1)[1]
            if digest not in self.known:
                raise urllib.error.HTTPError(url, 404, "Not Found", {}, io.BytesIO(b'{"error":{"code":"NotFoundError"}}'))
            return self.answer({"data": {"attributes": {"last_analysis_date": 1, "last_analysis_stats": self.known[digest]}}})
        if url.endswith("/files/upload_url"):
            return self.answer({"data": "https://bigfiles.virustotal.test/upload"})
        if req.get_method() == "POST" and url.endswith("/analyse"):   # a file it has, scanned again
            digest = url.rsplit("/", 2)[1]
            aid = f"a{len(self.analyses)}"
            self.analyses[aid] = [("again", digest), 0]
            return self.answer({"data": {"type": "analysis", "id": aid}})
        if req.get_method() == "POST":
            name = re.search(rb'filename="([^"]+)"', req.data).group(1).decode()
            aid = f"a{len(self.analyses)}"
            self.analyses[aid] = [name, 0]
            return self.answer({"data": {"type": "analysis", "id": aid}})
        if "/analyses/" in url:
            aid = url.rsplit("/", 1)[1]
            self.analyses[aid][1] += 1
            name, polls = self.analyses[aid]
            done = polls > self.polls_before_done
            if isinstance(name, tuple):
                stats = self.rescans.get(name[1], self.known[name[1]])
            else:
                stats = self.verdicts.get(name, {"malicious": 0, "suspicious": 0, "undetected": 70, "harmless": 0})
            return self.answer({"data": {"attributes": {"status": "completed" if done else "queued", "stats": stats}}})
        raise AssertionError(f"unexpected request {req.get_method()} {url}")

    @staticmethod
    def answer(obj):
        return io.BytesIO(json.dumps(obj).encode())


def release_folder(files: dict[str, bytes]) -> Path:
    d = Path(tempfile.mkdtemp(prefix="hoard-release-"))
    for name, data in files.items():
        (d / name).write_bytes(data)
    return d


def run(fake: FakeVirusTotal, folder: Path, allow: bool = False, checked: str | None = None) -> int:
    """The scan, as the workflow runs it; checked is the draft's notes when publishing anyway was chosen."""
    client = vt.VirusTotal(KEY, opener=fake.opener, sleep=fake.sleep, clock=fake.clock)
    env = {"VT_ALLOW_DETECTIONS": "true" if allow else "false"}
    if checked is not None:
        (folder / "CHECKED_NOTES.md").write_text(checked, "utf-8")
        env["VT_CHECKED_NOTES"] = str(folder / "CHECKED_NOTES.md")
    return vt.main(folder, client, env=env)


class Scanning(IsolatedTestCase):

    def test_new_files_are_uploaded_and_waited_for(self):
        folder = release_folder({"Hoard-Setup-2.11.0.exe": b"MZ installer", "Hoard-2.11.0.zip": b"PK zip",
                                 "SHA256SUMS.txt": b"sums", "RELEASE_NOTES.md": b"notes"})
        fake = FakeVirusTotal(polls_before_done=2)
        self.assertEqual(run(fake, folder), 0)
        uploads = [r for r in fake.requests if r[0] == "POST"]
        self.assertEqual(len(uploads), 2, "only what people download: not the checksums or notes")
        self.assertTrue(all(r[2].get("X-apikey") == KEY for r in fake.requests), "the key goes in its header")
        self.assertTrue(all(KEY not in r[1] for r in fake.requests), "never in an address")
        text = (folder / "VT_REPORT.md").read_text("utf-8")
        self.assertIn("## VirusTotal scan results", text)
        self.assertIn("[Hoard-Setup-2.11.0.exe](https://www.virustotal.com/gui/file/", text)
        self.assertIn("0 malicious, 0 suspicious (of 70 engines)", text)

    def test_a_file_virustotal_knows_is_only_looked_up(self):
        import hashlib
        data = b"PK same zip as last time"
        folder = release_folder({"Hoard-2.11.0.zip": data})
        known = {hashlib.sha256(data).hexdigest(): {"malicious": 0, "suspicious": 0, "undetected": 66}}
        fake = FakeVirusTotal(known=known)
        self.assertEqual(run(fake, folder), 0)
        self.assertEqual([r[0] for r in fake.requests], ["GET"], "one lookup, no upload: the daily quota is kept")

    def test_a_flagged_file_virustotal_knows_is_scanned_again(self):
        """Its last results are a snapshot: running the job again has it scanned again, with today's engines."""
        import hashlib
        data = b"AppImage flagged by one engine last time"
        folder = release_folder({"Hoard-5.3.1-linux-x86_64.AppImage": data, "Hoard-5.3.1.zip": b"PK clean"})
        digest = hashlib.sha256(data).hexdigest()
        clean = {"malicious": 0, "suspicious": 0, "undetected": 66}
        fake = FakeVirusTotal(known={digest: {"malicious": 1, "suspicious": 0, "undetected": 65},
                                     hashlib.sha256(b"PK clean").hexdigest(): clean}, rescans={digest: clean})
        out = io.StringIO()
        with contextlib.redirect_stdout(out):
            self.assertEqual(run(fake, folder), 0)
        posts = [r[1] for r in fake.requests if r[0] == "POST"]
        self.assertEqual(posts, [f"{vt.BASE}/files/{digest}/analyse"], "the flagged one again, not uploaded; the clean one only looked up")
        self.assertIn("Hoard-5.3.1-linux-x86_64.AppImage: 0 malicious, 0 suspicious (scanned again)", out.getvalue())
        self.assertIn("0 malicious, 0 suspicious (of 66 engines)", (folder / "VT_REPORT.md").read_text("utf-8"))

    def test_a_file_still_flagged_when_scanned_again_keeps_the_draft(self):
        import hashlib
        data = b"Intel dmg"
        folder = release_folder({"Hoard-5.3.1-macos-intel.dmg": data})
        digest = hashlib.sha256(data).hexdigest()
        fake = FakeVirusTotal(known={digest: {"malicious": 1, "suspicious": 0, "undetected": 65}})
        self.assertEqual(run(fake, folder), 1)
        self.assertEqual((folder / "VT_FLAGGED.txt").read_text("utf-8"), "Hoard-5.3.1-macos-intel.dmg\n")

    def test_a_file_virustotal_wont_scan_again_keeps_its_last_results(self):
        import hashlib
        data = b"Intel dmg"
        folder = release_folder({"Hoard-5.3.1-macos-intel.dmg": data})
        digest = hashlib.sha256(data).hexdigest()
        fake = FakeVirusTotal(known={digest: {"malicious": 1, "suspicious": 0, "undetected": 65}})

        def over_quota(req, timeout=None):
            if req.full_url.endswith("/analyse"):
                raise urllib.error.HTTPError(req.full_url, 429, "Too Many Requests", {}, io.BytesIO(b"QuotaExceededError"))
            return fake.opener(req, timeout)
        client = vt.VirusTotal(KEY, opener=over_quota, sleep=fake.sleep, clock=fake.clock)
        out = io.StringIO()
        with contextlib.redirect_stdout(out):
            self.assertEqual(vt.main(folder, client, env={}), 1, "still flagged, as it was")
        self.assertIn("couldn't have it scanned again, so its last results stand", out.getvalue())
        self.assertIn("1 malicious, 0 suspicious", (folder / "VT_REPORT.md").read_text("utf-8"))

    def test_a_scan_again_that_doesnt_finish_leaves_the_last_results(self):
        """The new files' scans are what's waited for: a file scanned again that isn't done by then keeps its last
        results, in the report and the flagged list, rather than failing the job with neither."""
        import hashlib
        data = b"Intel dmg"
        folder = release_folder({"Hoard-5.3.1-macos-intel.dmg": data, "Hoard-5.3.1.zip": b"PK new"})
        digest = hashlib.sha256(data).hexdigest()
        fake = FakeVirusTotal(known={digest: {"malicious": 1, "suspicious": 0, "undetected": 65}})
        real = fake.opener

        def never_again(req, timeout=None):   # the scan again stays queued; the new zip's finishes
            got = real(req, timeout)
            if "/analyses/" in req.full_url and isinstance(fake.analyses[req.full_url.rsplit("/", 1)[1]][0], tuple):
                return FakeVirusTotal.answer({"data": {"attributes": {"status": "queued"}}})
            return got
        client = vt.VirusTotal(KEY, opener=never_again, sleep=fake.sleep, clock=fake.clock)
        out = io.StringIO()
        with contextlib.redirect_stdout(out):
            self.assertEqual(vt.main(folder, client, env={"VT_WAIT_MINUTES": "1"}), 1, "flagged, as it last was")
        self.assertIn("again after", out.getvalue())
        self.assertIn("Hoard-5.3.1-macos-intel.dmg: 1 malicious, 0 suspicious (already known to VirusTotal)", out.getvalue())
        self.assertIn("1 malicious, 0 suspicious", (folder / "VT_REPORT.md").read_text("utf-8"))
        self.assertEqual((folder / "VT_FLAGGED.txt").read_text("utf-8"), "Hoard-5.3.1-macos-intel.dmg\n")
        late = release_folder({"Hoard-5.3.1.zip": b"PK new"})
        slow = FakeVirusTotal(polls_before_done=10 ** 6)
        with self.assertRaises(RuntimeError, msg="a new file's scan is still waited for, as before"):
            run(slow, late)

    def test_the_public_apis_rate_is_kept(self):
        """At most 4 requests a minute: each at least SPACING seconds after the one before."""
        fake, times = FakeVirusTotal(), []
        answer = fake.opener

        def timed(req, timeout=None):
            times.append(fake.now)
            return answer(req, timeout)
        fake.opener = timed
        run(fake, release_folder({f"Hoard-{n}.zip": bytes([n]) for n in range(3)}))
        gaps = [b - a for a, b in zip(times, times[1:])]
        self.assertGreater(len(gaps), 6)
        self.assertGreaterEqual(min(gaps), vt.SPACING - 0.01, gaps)

    def test_big_files_go_to_the_upload_address(self):
        folder = release_folder({"Hoard-2.11.0-linux-x86_64.flatpak": b"x" * (vt.DIRECT_UPLOAD + 1)})
        fake = FakeVirusTotal()
        self.assertEqual(run(fake, folder), 0)
        posts = [r[1] for r in fake.requests if r[0] == "POST"]
        self.assertEqual(posts, ["https://bigfiles.virustotal.test/upload"])

    def test_a_scan_that_never_finishes(self):
        folder = release_folder({"Hoard-2.11.0.zip": b"PK"})
        fake = FakeVirusTotal(polls_before_done=10 ** 6)
        with contextlib.redirect_stdout(io.StringIO()), \
                self.assertRaisesRegex(RuntimeError, "hadn't finished scanning Hoard-2.11.0.zip after 40 minutes.*again later"):
            run(fake, folder)
        self.assertLess(fake.now - 1000, 42 * 60, "it gives up after VT_WAIT_MINUTES, not hours later")

    def test_the_scans_are_waited_for_together(self):
        """Each file used to be waited for before the next was sent, silently: with a few new files that ran for most
        of an hour saying nothing, and looked stuck. Now every file is sent first, then all are waited for at once,
        and it says how they're getting on."""
        folder = release_folder({f"Hoard-{n}.zip": bytes([n]) for n in range(3)})
        fake = FakeVirusTotal(polls_before_done=3)
        out = io.StringIO()
        with contextlib.redirect_stdout(out):
            self.assertEqual(run(fake, folder), 0)
        kinds = ["upload" if r[0] == "POST" else "check" if "/analyses/" in r[1] else "lookup" for r in fake.requests]
        self.assertEqual(kinds[:6], ["lookup", "upload"] * 3, "every file is sent before any scan is waited for")
        self.assertEqual(set(kinds[6:]), {"check"})
        self.assertEqual(kinds.count("check"), 3 * 4, "each scan checked once a round, and no more once it's done")
        text = out.getvalue()
        self.assertIn("Hoard-0.zip: sending it to be scanned", text)
        self.assertIn("Waiting for VirusTotal (", text)
        self.assertIn("Hoard-2.zip queued", text)
        self.assertIn("Hoard-1.zip: scanned", text)

    def test_a_scan_virustotal_hasnt_listed_yet_is_waited_for(self):
        """Release v3.0.3's scan stopped on VirusTotal answering 404 for an analysis it had just handed out: for a
        moment after a file is sent, its scan may not be listed yet. That's waited out like a queued scan."""
        folder = release_folder({"Hoard-2.11.0.zip": b"PK"})
        fake = FakeVirusTotal()
        answer, missing = fake.opener, [2]

        def not_listed_at_first(req, timeout=None):
            if "/analyses/" in req.full_url and missing[0]:
                missing[0] -= 1
                fake.requests.append((req.get_method(), req.full_url, dict(req.header_items())))
                raise urllib.error.HTTPError(req.full_url, 404, "Not Found", {}, io.BytesIO(b'{"error":{"code":"NotFoundError"}}'))
            return answer(req, timeout)
        fake.opener = not_listed_at_first
        out = io.StringIO()
        with contextlib.redirect_stdout(out):
            self.assertEqual(run(fake, folder), 0)
        self.assertIn("Hoard-2.11.0.zip not listed yet", out.getvalue())
        self.assertIn("0 malicious, 0 suspicious", (folder / "VT_REPORT.md").read_text("utf-8"))

    def test_virustotal_errors_are_said_plainly(self):
        folder = release_folder({"Hoard-2.11.0.zip": b"PK"})
        fake = FakeVirusTotal()

        def refuses(req, timeout=None):
            raise urllib.error.HTTPError(req.full_url, 401, "Unauthorized", {}, io.BytesIO(b'{"error":{"code":"WrongCredentialsError"}}'))
        fake.opener = refuses
        with self.assertRaisesRegex(RuntimeError, "HTTP 401"):
            run(fake, folder)

    def test_nothing_to_scan_is_never_published(self):
        with self.assertRaisesRegex(RuntimeError, "No release files"):
            run(FakeVirusTotal(), release_folder({"SHA256SUMS.txt": b"sums"}))

    def test_no_key(self):
        with self.assertRaisesRegex(RuntimeError, "VT_API_KEY isn't set"):
            vt.main(release_folder({"a.zip": b"PK"}), None, env={})


class TheGate(IsolatedTestCase):

    def flagged(self):
        folder = release_folder({"Hoard-Setup-2.11.0.exe": b"MZ", "Hoard-2.11.0.zip": b"PK"})
        return folder, FakeVirusTotal(verdicts={"Hoard-Setup-2.11.0.exe": {"malicious": 1, "suspicious": 2, "undetected": 67}})

    def test_a_flagged_file_keeps_the_release_a_draft(self):
        folder, fake = self.flagged()
        self.assertEqual(run(fake, folder), 1)
        self.assertIn("Hoard-Setup-2.11.0.exe](https://www.virustotal.com/gui/file/", (folder / "VT_REPORT.md").read_text("utf-8"))
        self.assertIn("1 malicious, 2 suspicious", (folder / "VT_REPORT.md").read_text("utf-8"),
                      "the report is still written, for the person who checks it")

    def test_flagged_files_are_named_for_the_false_positive_report(self):
        folder, fake = self.flagged()
        run(fake, folder)
        self.assertEqual((folder / "VT_FLAGGED.txt").read_text("utf-8"), "Hoard-Setup-2.11.0.exe\n")
        clean = release_folder({"Hoard-2.11.0.zip": b"PK"})
        run(FakeVirusTotal(), clean)
        self.assertFalse((clean / "VT_FLAGGED.txt").exists(), "nothing flagged, nothing kept")

    def shown(self):
        """A flagged draft, and its notes as the person who chose to publish anyway saw them."""
        folder, fake = self.flagged()
        self.assertEqual(run(fake, folder), 1)
        notes = vt.with_results("## What's new\n\n- Things.\n", (folder / "VT_REPORT.md").read_text("utf-8"))
        (folder / "VT_REPORT.md").unlink()
        return folder, notes

    def again(self, folder, stats):
        """The draft's files as VirusTotal knows them now."""
        return FakeVirusTotal(known={vt.VirusTotal(KEY).digest(p): stats.get(p.name, {"malicious": 0, "suspicious": 0})
                                     for p in vt.files_to_scan(folder)})

    def test_publishing_anyway_is_a_persons_choice(self):
        folder, notes = self.shown()
        fake = self.again(folder, {"Hoard-Setup-2.11.0.exe": {"malicious": 1, "suspicious": 2, "undetected": 67}})
        self.assertEqual(run(fake, folder, allow=True, checked=notes), 0)
        self.assertIn("checked by hand and published anyway", (folder / "VT_REPORT.md").read_text("utf-8"))
        self.assertFalse(any(m == "POST" for m, *_ in fake.requests), "the checked files, only looked up again")

    def test_publishing_anyway_covers_only_the_flags_shown(self):
        """A file built again is a file nobody checked, and more engines' flags are flags nobody saw."""
        folder, notes = self.shown()
        more = self.again(folder, {"Hoard-Setup-2.11.0.exe": {"malicious": 2, "suspicious": 2, "undetected": 66}})
        self.assertEqual(run(more, folder, allow=True, checked=notes), 1)
        self.assertNotIn("checked by hand", (folder / "VT_REPORT.md").read_text("utf-8"))
        newly = self.again(folder, {"Hoard-2.11.0.zip": {"malicious": 1, "suspicious": 0, "undetected": 69}})
        self.assertEqual(run(newly, folder, allow=True, checked=notes), 1, "a file that was clean when checked")
        (folder / "Hoard-Setup-2.11.0.exe").write_bytes(b"MZ built again")
        out = io.StringIO()
        with contextlib.redirect_stdout(out):
            rebuilt = run(FakeVirusTotal(verdicts={"Hoard-Setup-2.11.0.exe": {"malicious": 1, "suspicious": 2}}),
                          folder, allow=True, checked=notes)
        self.assertEqual(rebuilt, 1)
        self.assertIn("::error::VirusTotal flagged Hoard-Setup-2.11.0.exe, and not as the draft's notes showed", out.getvalue())
        folder, fake = self.flagged()
        self.assertEqual(run(fake, folder, allow=True), 1, "no notes: nothing was shown")
        folder, fake = self.flagged()
        self.assertEqual(run(fake, folder, allow=True, checked="## What's new\n"), 1, "notes without results")

    def test_the_flags_a_draft_showed(self):
        digest = "ab" * 32
        notes = (f"## What's new\n\n- [x](https://www.virustotal.com/gui/file/{'cd' * 32}): 9 malicious, 0 suspicious\n\n"
                 f"{vt.HEADING}\n\n- [Hoard.exe](https://www.virustotal.com/gui/file/{digest}): 1 malicious, 2 suspicious"
                 f" (of 70 engines)\n- [Hoard.zip](https://www.virustotal.com/gui/file/{'ef' * 32}): 0 malicious, 0 suspicious\n")
        self.assertEqual(vt.flags_shown(notes), {digest: 3, "ef" * 32: 0}, "only the scan results' section counts")
        self.assertEqual(vt.flags_shown("## What's new\n"), {})

    def test_results_replace_an_earlier_runs_in_the_notes(self):
        first = vt.with_results("## What's new\n\n- Things.\n", "## VirusTotal scan results\n\n- old\n")
        again = vt.with_results(first, "## VirusTotal scan results\n\n- new\n")
        self.assertEqual(again, "## What's new\n\n- Things.\n\n## VirusTotal scan results\n\n- new\n")


class TheWorkflow(IsolatedTestCase):

    def setUp(self):
        self.text = (REPO / ".github" / "workflows" / "release.yml").read_text("utf-8")
        self.jobs = {m.group(1): m.group(2) for m in re.finditer(r"^  ([a-z-]+):\n(.*?)(?=^  [a-z-]+:\n|\Z)", self.text, re.M | re.S)}

    def test_the_scan_has_a_time_limit(self):
        limit = int(re.search(r"timeout-minutes: (\d+)", self.jobs["virustotal"]).group(1))
        self.assertGreater(limit, vt.WAIT_MINUTES, "room to wait for the scans, and to report on them")
        self.assertLessEqual(limit, 90)

    def test_publishing_waits_for_the_scan(self):
        self.assertIn("needs: [release, build, build-linux, build-windows, sign-windows-programs, bundle-windows, sign-windows, sign-linux, sign, macs-in-time, sign-macs-beta, flatpak-release, update-manifest]", self.jobs["virustotal"],
                      "every file is attached first")
        self.assertIn("virustotal", re.search(r"needs: \[([^\]]*)\]", self.jobs["publish"]).group(1))

    def released(self, macs=True, allow=False, have=True, **lost):
        """What becomes of each job, as GitHub works it out, when those in lost end that way instead of well: each after
        the ones it needs, by its if:. Without a status check of its own (failure(), cancelled()), a job runs only when
        every job before it, however far back, succeeded; failure() is any of them failing, which one that was
        cancelled or skipped isn't. macs: a release that waits for its Macs (a beta doesn't); have: whether a beta's
        were built in time."""
        import yaml
        jobs = yaml.safe_load(self.text)["jobs"]
        lost = {n.replace("_", "-"): how for n, how in lost.items()}
        self.assertEqual(set(lost) - set(jobs), set(), "jobs the workflow has")
        done, before = {}, {}

        def job(name):
            """This job's result, once those it needs have theirs."""
            if name in done:
                return done[name]
            needs = jobs[name].get("needs", [])
            needs = [needs] if isinstance(needs, str) else needs
            results = {n: job(n) for n in needs}
            before[name] = set(needs).union(*(before[n] for n in needs))
            asked = re.sub(r"^\$\{\{ | \}\}$", "", jobs[name].get("if", "")).strip()
            rule = re.sub(r"needs\.([a-z-]+)\.result", r"results['\1']", asked)
            rule = rule.replace("needs.release.outputs.macs", "macs").replace("inputs.allow_detections", "allow")
            rule = rule.replace("needs.macs-in-time.outputs.have", "have")
            rule = rule.replace("inputs.keep_draft", "False").replace("&&", " and ").replace("||", " or ").replace("!", " not ")
            goes = bool(eval(rule or "True", {"__builtins__": {}}, {   # (the workflow's own text, from this repository)
                "results": results, "allow": allow, "macs": ("true" if macs else "false") if done.get("release") == "success" else "",
                "have": ("true" if have else "false") if done.get("macs-in-time") == "success" else "",
                "failure": lambda: any(done[n] == "failure" for n in before[name]), "cancelled": lambda: False}))
            if not re.search(r"\b(failure|cancelled|success|always)\(\)", asked):
                goes = goes and all(done[n] == "success" for n in before[name])
            done[name] = lost.get(name, "success") if goes else "skipped"
            return done[name]
        for name in jobs:
            job(name)
        return done

    def test_a_release_missing_a_build_is_never_published(self):
        """6.0.0 beta 5's Apple Silicon build got no machine from GitHub, which cancels it. That isn't a failure, so
        the jobs after it were skipped, and the draft was scanned and published for good without most of its files."""
        whole = self.released()
        for_betas = {"build-macs-beta", "macs-in-time", "sign-macs-beta", "let-macs-go"}
        self.assertEqual({n for n, how in whole.items() if how != "success"}, {"clean-up"} | for_betas, "a finished release: everything")
        everything = [n for n in whole if n not in {"clean-up", "publish"} | for_betas]
        self.assertIn("build", everything)
        for one in everything:
            for how in ("cancelled", "failure"):
                with self.subTest(one=one, how=how):
                    self.assertEqual(self.released(**{one.replace("-", "_"): how})["publish"], "skipped")
        self.assertEqual(self.released(build="cancelled")["virustotal"], "skipped")
        self.assertEqual(self.released(build="cancelled")["clean-up"], "skipped", "its draft waits for a Mac")
        # Publish even if VirusTotal flags a file builds nothing: only the scan runs before it's published
        anyway = self.released(allow=True)
        self.assertEqual({n for n, how in anyway.items() if how == "success"}, {"virustotal", "publish"})
        self.assertEqual(self.released(allow=True, virustotal="cancelled")["publish"], "skipped")

    def test_a_beta_never_waits_long_for_its_macs(self):
        """Issue #750: a beta has its Macs when they're built in time, and goes out for Windows and Linux when they aren't;
        and still never with a file missing that it says it has."""
        beta = self.released(macs=False)
        self.assertEqual({n for n, how in beta.items() if how != "success"}, {"build", "sign", "let-macs-go", "clean-up"}, "with its Macs")
        without = self.released(macs=False, have=False)
        self.assertEqual({n for n, how in without.items() if how != "success"}, {"build", "sign", "sign-macs-beta", "clean-up"}, "without")
        for have in (True, False):
            for one in (n for n, how in self.released(macs=False, have=have).items() if how == "success"):
                if one in ("publish", "let-macs-go", "build-macs-beta"):   # (nothing after them, or nothing waits for it)
                    continue
                for how in ("cancelled", "failure"):
                    with self.subTest(have=have, one=one, how=how):
                        self.assertEqual(self.released(macs=False, have=have, **{one.replace("-", "_"): how})["publish"], "skipped")
        for how in ("cancelled", "failure"):
            self.assertEqual(self.released(macs=False, have=False, build_macs_beta=how)["publish"], "success", "a Mac that never came")
        self.assertIn("WITHOUT_MACS: ${{ needs.macs-in-time.outputs.have == 'false' && '--without-macs' || '' }}", self.jobs["update-manifest"])
        self.assertIn('update_manifest.py update "$TAG" $WITHOUT_MACS >', self.jobs["update-manifest"])
        # its Macs are built and signed by the very steps a finished release's are
        import yaml
        jobs = yaml.safe_load(self.text)["jobs"]
        for one, other in (("build", "build-macs-beta"), ("sign", "sign-macs-beta")):
            for part in ("steps", "strategy", "env", "permissions", "runs-on"):
                self.assertEqual(jobs[one][part], jobs[other][part], f"{one}'s {part}")
        # and one still waiting for a machine is ended by the job in its group
        self.assertEqual(jobs["build-macs-beta"]["concurrency"], jobs["let-macs-go"]["concurrency"])
        self.assertEqual({m["name"] for m in jobs["build-macs-beta"]["strategy"]["matrix"]["include"]}, set(jobs["let-macs-go"]["strategy"]["matrix"]["name"]))

    def test_whether_a_betas_macs_came_in_time(self):
        """scripts/wait_for_macs.py: a build that's begun is waited for; one with no machine only a little."""
        job = lambda mac: f"build (macos-15, {mac}, app,dmg)"   # noqa: E731
        one, other = macs.MACS
        both = {"built-" + mac for mac in macs.MACS}
        look = lambda a, b, waited, files=(): macs.look({job(one): a, job(other): b, "sign (ubuntu-latest, macos-intel)": "completed"}, set(files), waited)   # noqa: E731
        self.assertTrue(look("completed", "completed", 0, both))
        self.assertIsNone(look("in_progress", "completed", macs.FOR_A_MACHINE + 1, {"built-" + other}), "it has a machine: worth waiting for")
        self.assertIs(look("in_progress", "in_progress", macs.FOR_A_BUILD), False, "but not for ever")
        self.assertIsNone(look("queued", "in_progress", macs.FOR_A_MACHINE - 1))
        self.assertIs(look("queued", "in_progress", macs.FOR_A_MACHINE), False, "no machine came for one of them")
        self.assertIs(look("completed", "in_progress", 0), False, "it ended with nothing kept: it failed, or got no machine")
        self.assertIsNone(macs.look({}, set(), 0), "not listed yet")
        self.assertIs(macs.look({}, set(), macs.FOR_A_MACHINE), False)
        self.assertGreater(90 * 60, macs.FOR_A_BUILD + 5 * 60, "within its job's own limit")
        self.assertIn("timeout-minutes: 90", self.jobs["macs-in-time"])
        with tempfile.TemporaryDirectory() as folder:
            out = Path(folder) / "output"
            told = {"jobs": [{"name": job(m), "status": "completed"} for m in macs.MACS], "artifacts": [{"name": n} for n in both]}
            with mock.patch.dict(os.environ, {"GITHUB_OUTPUT": str(out)}), mock.patch.object(macs, "listed", lambda run, what: told[what]), \
                    contextlib.redirect_stdout(io.StringIO()):
                self.assertEqual((macs.main(["12"]), macs.main(["12; x"])), (0, 2))
            self.assertEqual(out.read_text("utf-8"), "have=true\n")

    def test_no_answer_isnt_a_mac_that_failed(self):
        """GitHub not answering once, as a Mac's build ends, doesn't send the beta out without it: it's asked again, until
        the time a build has is over."""
        jobs = [{"name": f"build (macos-15, {m}, app,dmg)", "status": "completed"} for m in macs.MACS]
        there = [{"name": "built-" + m} for m in macs.MACS]
        for said, after, have in (([jobs, None, None, there, jobs, there], 0, "true"), ([None, None], macs.FOR_A_BUILD, "false")):
            with self.subTest(have=have), tempfile.TemporaryDirectory() as folder:
                out, left, now = Path(folder) / "output", list(said), iter([0.0] + [float(after)] * 9)
                with mock.patch.dict(os.environ, {"GITHUB_OUTPUT": str(out)}), mock.patch.object(macs, "listed", lambda run, what: left.pop(0)), \
                        mock.patch.object(macs.time, "monotonic", lambda: next(now)), mock.patch.object(macs.time, "sleep"), \
                        contextlib.redirect_stdout(io.StringIO()):
                    self.assertEqual(macs.main(["12"]), 0)
                self.assertEqual((out.read_text("utf-8"), left), (f"have={have}\n", []))
        with mock.patch.dict(os.environ, {"GITHUB_REPOSITORY": "x/y"}), contextlib.redirect_stdout(io.StringIO()):
            for answer in (mock.Mock(stdout=""), mock.Mock(stdout='{"message": "Bad gateway"}')):
                with mock.patch.object(macs.subprocess, "run", return_value=answer):
                    self.assertIsNone(macs.listed("12", "jobs"))

    @unittest.skipIf(os.name == "nt", "the step runs in bash, on Linux")
    def test_which_releases_have_macs(self):
        """The one switch: a finished release waits for its Macs, a beta doesn't."""
        import yaml
        step = next(s for s in yaml.safe_load(self.text)["jobs"]["release"]["steps"] if s.get("id") == "macs")
        for tag, wait in (("v6.0.0-beta.8", "false"), ("v6.1.0-beta.12", "false"), ("v6.0.0", "true"), ("v5.3.5", "true")):
            with self.subTest(tag), tempfile.TemporaryDirectory() as folder:
                out = Path(folder) / "output"
                subprocess.run(["bash", "-e", "-c", step["run"]], check=True, capture_output=True, timeout=30,
                               env={**os.environ, "TAG": tag, "GITHUB_OUTPUT": str(out)})
                self.assertEqual(out.read_text("utf-8"), f"wait={wait}\n")

    def test_only_the_scan_sees_the_key(self):
        self.assertEqual(self.text.count("secrets.VT_API_KEY"), 1)
        step = self.jobs["virustotal"].split("- name: Scan them with VirusTotal", 1)[1].split("- name:", 1)[0]
        self.assertIn("VT_API_KEY: ${{ secrets.VT_API_KEY }}", step)
        self.assertNotIn("VT_API_KEY", self.jobs["virustotal"].split("steps:", 1)[0], "not the whole job's")

    def test_flagged_files_are_kept_where_they_can_be_downloaded(self):
        """Defender stops a browser downloading a file it flags, so the release's own copy can't be sent to Microsoft
        as a false positive. The run keeps flagged files in a zip encrypted with "infected", as antivirus makers ask."""
        job = self.jobs["virustotal"]
        step = job.split("- name: Keep any flagged files, for a false-positive report", 1)[1].split("- name:", 1)[0]
        self.assertIn("always() && hashFiles('dist/VT_FLAGGED.txt') != ''", step, "kept even when the scan step fails")
        self.assertIn('zip -j -P infected "../flagged-$TAG.zip" "${flagged[@]}"', step)
        self.assertRegex(step, r"uses: actions/upload-artifact@[0-9a-f]{40} # v")
        self.assertNotIn("VT_API_KEY", step)
        self.assertLess(job.index("Scan them with VirusTotal"), job.index("Keep any flagged files"))

    def test_the_scanner_is_this_workflows_own(self):
        """A run for an earlier tag uses the current scanner, not the one the tag was made with."""
        checkout = self.jobs["virustotal"].split("uses: actions/checkout@", 1)[1].split("- name:", 1)[0]
        self.assertNotIn("ref:", checkout)

    def test_publish_anyway_is_only_by_hand(self):
        self.assertRegex(self.text, r"allow_detections:\n\s+description: .+\n\s+type: boolean\n\s+default: false")
        self.assertIn("VT_ALLOW_DETECTIONS: ${{ inputs.allow_detections && 'true' || 'false' }}", self.text)

    def test_publish_anyway_publishes_the_draft_that_was_checked(self):
        """No build runs (a build is never the same file twice), the scan and publish still do, and the scan is given
        the draft's notes from before it, with the results the person was shown."""
        self.assertIn("if: ${{ !inputs.allow_detections }}", self.jobs["release"].split("steps:", 1)[0])
        for job in ("build", "build-linux", "build-windows"):
            self.assertIn("needs: release", self.jobs[job], "the builds are skipped with the release job")
        self.assertIn("needs: build-windows", self.jobs["sign-windows-programs"], "and the signing after them")
        self.assertIn("needs: sign-windows-programs", self.jobs["bundle-windows"])
        self.assertIn("needs: bundle-windows", self.jobs["sign-windows"])
        self.assertIn("needs: build-linux", self.jobs["sign-linux"])
        self.assertIn("needs: build", self.jobs["sign"])
        self.assertIn("needs: build-linux", self.jobs["flatpak"], "the Flatpak is skipped with Linux's build")
        self.assertIn("needs: [release, build, build-linux, build-windows, sign-windows, sign-linux, sign, macs-in-time, sign-macs-beta]", self.jobs["update-manifest"], "skipped with the builds")
        self.assertIn("needs: flatpak", self.jobs["flatpak-release"])
        anyway = self.released(allow=True)
        self.assertEqual((anyway["release"], anyway["virustotal"], anyway["publish"]), ("skipped", "success", "success"))
        get = self.jobs["virustotal"].split("- name: Get the draft's files", 1)[1].split("- name:", 1)[0]
        self.assertIn('if [ "$draft" != "true" ]; then', get, "only a draft, never a build or a published release")
        self.assertIn("> dist/CHECKED_NOTES.md", get)
        scan = self.jobs["virustotal"].split("- name: Scan them with VirusTotal", 1)[1].split("- name:", 1)[0]
        self.assertIn("VT_CHECKED_NOTES: dist/CHECKED_NOTES.md", scan)
        self.assertNotIn(".md", "".join(vt.SCANNED), "the saved notes aren't scanned as a release file")

    def test_the_results_reach_the_notes_even_when_flagged(self):
        step = self.jobs["virustotal"].split("- name: Add the results to the release notes", 1)[1]
        self.assertIn("always()", step)
        self.assertIn("--notes dist/NOTES.md dist/VT_REPORT.md", step)


if __name__ == "__main__":
    unittest.main()
