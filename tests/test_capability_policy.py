"""Hoard's signed capability policy (docs/CAPABILITY-POLICY.md): Ed25519 as RFC 8032 has it, a policy checked as it
must be, obeyed only by a build with trusted keys, able only to restrict, and fetched with nothing but a plain
request to Hoard's own website."""
from __future__ import annotations

import base64
import io
import json
import tempfile
import time
from pathlib import Path
from unittest import mock

from tests.isolation import IsolatedTestCase
from hoard import capability_policy as cp, ed25519, jobs, library, config, safety, wishlists
from hoard.stores import adapters, policy
from hoard.stores.base import RetiredStore

SECRET = bytes(range(1, 33))
PUBLIC = ed25519.public_key(SECRET)
KID = cp.key_id(PUBLIC)
NOW = time.time()


def stamp(t: float) -> str:
    """A policy's UTC time."""
    return time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime(t))


def made(revision=2, stores=None, issued=NOW - 60, expires=NOW + 3 * 86400, minimum="5.2.1", secret=SECRET, **extra):
    """A policy's bytes and its signature file's, signed with secret."""
    body = json.dumps({"schema_version": 1, "policy_revision": revision, "issued_at": stamp(issued),
                       "expires_at": stamp(expires), "minimum_online_version": minimum,
                       "stores": stores if stores is not None else {}, **extra}).encode()
    pub = ed25519.public_key(secret)
    sig = json.dumps({"key_id": cp.key_id(pub), "signature": base64.b64encode(ed25519.sign(secret, body)).decode()})
    return body, sig.encode()


class Ed25519(IsolatedTestCase):
    def test_rfc_8032s_vectors(self):
        """RFC 8032 section 7.1, tests 1 to 3: the public key, the signature, and that it checks out (and nothing
        altered does, nor the signature's second form, S + L)."""
        for sk, pk, msg, sig in [
            ("9d61b19deffd5a60ba844af492ec2cc44449c5697b326919703bac031cae7f60",
             "d75a980182b10ab7d54bfed3c964073a0ee172f3daa62325af021a68f707511a", "",
             "e5564300c360ac729086e2cc806e828a84877f1eb8e5d974d873e065224901555fb8821590a33bacc61e39701cf9b46bd25bf5f0595bbe24655141438e7a100b"),
            ("4ccd089b28ff96da9db6c346ec114e0f5b8a319f35aba624da8cf6ed4fb8a6fb",
             "3d4017c3e843895a92b70aa74d1b7ebc9c982ccf2ec4968cc0cd55f12af4660c", "72",
             "92a009a9f0d4cab8720e820b5f642540a2b27b5416503f8fb3762223ebdb69da085ac1e43e15996e458f3613d0f11d8c387b2eaeb4302aeeb00d291612bb0c00"),
            ("c5aa8df43f9f837bedb7442f31dcb7b166d38535076f094b85ce3a2e0b4458f7",
             "fc51cd8e6218a1a38da47ed00230f0580816ed13ba3303ac5deb911548908025", "af82",
             "6291d657deec24024827e69c3abe01a30ce548a284743a445e3680d7db5ac3ac18ff9b538d16f290ae67f760984dc6594a7c15e9716ed28dc027beceea1ec40a")]:
            sk, pk, msg, sig = map(bytes.fromhex, (sk, pk, msg, sig))
            with self.subTest(msg=msg.hex()):
                self.assertEqual(ed25519.public_key(sk), pk)
                self.assertEqual(ed25519.sign(sk, msg), sig)
                self.assertTrue(ed25519.verify(pk, msg, sig))
                self.assertFalse(ed25519.verify(pk, msg + b"!", sig))
                flipped = bytearray(sig)
                flipped[40] ^= 1
                self.assertFalse(ed25519.verify(pk, msg, bytes(flipped)))
                s = int.from_bytes(sig[32:], "little") + ed25519.L
                self.assertFalse(ed25519.verify(pk, msg, sig[:32] + s.to_bytes(32, "little")), "S + L")

    def test_malformed_input_is_false_not_an_error(self):
        sig = ed25519.sign(SECRET, b"x")
        for pub, s in [(b"", sig), (PUBLIC[:31], sig), (PUBLIC, sig[:63]), (b"\xff" * 32, sig), (PUBLIC, b"\xff" * 64),
                       ("text", sig), (PUBLIC, None)]:
            self.assertFalse(ed25519.verify(pub, b"x", s))


class Checking(IsolatedTestCase):
    def check(self, body, sig, seen=None, now=NOW):
        """cp.check with this file's test key trusted."""
        return cp.check(body, sig, now, seen, keys={KID: PUBLIC})

    def test_a_good_one(self):
        body, sig = made(stores={"booth": {"downloads": False, "reason": "TEMPORARY"}})
        self.assertEqual(self.check(body, sig)["stores"]["booth"]["downloads"], False)

    def test_what_is_refused(self):
        body, sig = made()
        other_body, other_sig = made(secret=bytes(32))
        for name, args in [
            ("another key", (other_body, other_sig)),
            ("its bytes changed", (body.replace(b'"policy_revision": 2', b'"policy_revision": 3'), sig)),
            ("a signature file that isn't one", (body, b"not json")),
            ("expired", made(issued=NOW - 2 * 86400, expires=NOW - 60)),
            ("issued in the future", made(issued=NOW + 3600)),
            ("valid for too long", made(expires=NOW + 30 * 86400)),
            ("a field of its own", made(note="hi")),
            ("a capability Hoard doesn't know", made(stores={"booth": {"teleport": False}})),
            ("a store name that isn't one", made(stores={"Booth!": {"downloads": False}})),
            ("a version that isn't one", made(minimum="five")),
            ("a member twice", (b'{"schema_version": 1, "schema_version": 1}',
                                json.dumps({"key_id": KID, "signature": base64.b64encode(ed25519.sign(
                                    SECRET, b'{"schema_version": 1, "schema_version": 1}')).decode()}).encode())),
        ]:
            with self.subTest(name), self.assertRaises(cp.PolicyRefused):
                self.check(*args)

    def test_no_replaying_an_older_one(self):
        old_body, old_sig = made(revision=2)
        new_body, new_sig = made(revision=3)
        seen = {"revision": 3, "sha256": __import__("hashlib").sha256(new_body).hexdigest()}
        self.check(new_body, new_sig, seen)
        with self.assertRaises(cp.PolicyRefused):
            self.check(old_body, old_sig, seen)
        other, other_sig = made(revision=3, stores={"booth": {"downloads": False}})
        with self.assertRaises(cp.PolicyRefused):
            self.check(other, other_sig, seen)   # (the same revision, other bytes)


class Trusting(IsolatedTestCase):
    """A build that trusts this file's test key, with no policy kept yet."""

    def setUp(self):
        super().setUp()
        import shutil
        shutil.rmtree(cp._folder(), ignore_errors=True)   # (none from another test)
        cp.forget()
        self.addCleanup(cp.forget)
        p = mock.patch.dict(cp.TRUSTED_KEYS, {KID: base64.b64encode(PUBLIC).decode()}, clear=True)
        p.start()
        self.addCleanup(p.stop)

    def keep(self, **kw):
        """A policy in force, as if fetched."""
        body, sig = made(**kw)
        cp._keep(body, sig, cp.check(body, sig, keys={KID: PUBLIC}), time.time())


class Obeying(Trusting):
    def test_a_switched_off_capability_is_refused_where_every_operation_passes(self):
        self.keep(stores={"booth": {"downloads": False, "manual_management": True, "reason": "TEMPORARY"}})
        self.assertIn("paused this for Booth", cp.restriction("booth", "downloads"))
        self.assertEqual(cp.restriction("booth", "inventory_sync"), "", "only what it names")
        self.assertEqual(cp.restriction("gumroad", "downloads"), "")
        booth = adapters()["booth"]
        with self.assertRaises(RetiredStore):
            booth.transfer({}, Path(tempfile.mkdtemp()), mock.Mock(dry_run=False, listing=False), None)
        caps = booth.capabilities
        self.assertFalse(caps["download_file"])
        self.assertTrue(caps["library"])
        self.assertEqual(policy.stores_for("download", ["booth", "gumroad"]), ["gumroad"])
        self.assertEqual(policy.stores_for("refresh", ["booth", "gumroad"]), ["booth", "gumroad"])

    def test_it_can_only_take_away(self):
        self.keep(stores={"jinxxy": {c: True for c in cp.CAPABILITIES}})
        self.assertIn("Jinxxy doesn't allow apps", policy.why_not("jinxxy", "downloads"),
                      "what this build doesn't do, no policy can switch on")

    def test_without_one_no_store_is_reached_and_local_work_goes_on(self):
        self.assertEqual(cp.restriction("booth", "inventory_sync"), cp.NO_POLICY)
        self.assertEqual(policy.why_not("booth", None), "", "what doesn't reach a store needs none")
        self.assertEqual(cp.restriction("booth", cp.LOCAL), "")

    def test_an_old_hoard_is_told_to_update(self):
        self.keep(minimum="99.0.0")
        self.assertIn("Update to 99.0.0", cp.restriction("gumroad", "inventory_sync"))

    def test_pages_and_pictures_of_a_store_it_switches_off(self):
        self.keep(stores={"gumroad": {"metadata_fetch": False, "reason": "MARKETPLACE_POLICY"}})
        with mock.patch.object(safety, "fetch_public", lambda *a, **k: self.fail("fetched")):
            self.assertIsNone(wishlists.read_store_page("https://kitsu.gumroad.com/l/hat", ("gumroad.com",)))
            self.assertIsNone(library.fetch_picture("https://public-files.gumroad.com/a.png", "https://gumroad.com/"))
        asked = []
        with mock.patch.object(library, "_fetch_picture", lambda *a: asked.append(a[0]) or (b"x", "image/png")):
            library.fetch_picture("https://i.imgur.com/a.png", "https://imgur.com/")
        self.assertEqual(asked, ["https://i.imgur.com/a.png"], "a photo site isn't a store")

    def test_a_task_leaves_out_a_store_it_may_not_reach(self):
        self.keep(stores={"booth": {"inventory_sync": False}})
        runner = jobs.Jobs(config.load_config(), library.Library(Path(tempfile.mkdtemp()) / "library.json"))
        with mock.patch.object(cp, "refresh", lambda *a, **k: "fresh"), \
                mock.patch("sys.stdout", new_callable=io.StringIO) as out:
            self.assertEqual(runner._allowed_now("refresh", ["booth", "gumroad"]), ["gumroad"])
            self.assertIsNone(runner._allowed_now("refresh", ["booth"]))
        self.assertIn("Booth:", out.getvalue())
        self.assertIn("Booth", runner.state["error"])

    def test_it_is_fetched_with_a_plain_request_from_hoards_website_only(self):
        body, sig = made(revision=5, stores={"booth": {"downloads": False}})
        asked = []

        def fetch(url, headers, max_bytes, timeout=20, hosts=None):
            asked.append((url, dict(headers), hosts))
            return (sig if url.endswith(".sig") else body), "application/json"
        with mock.patch.object(safety, "fetch_public", fetch):
            self.assertEqual(cp.refresh(), "updated")
            self.assertEqual(cp.refresh(), "fresh", "not again within REFRESH")
        self.assertEqual([a[0] for a in asked], [cp.URL, cp.SIG_URL])
        for url, headers, hosts in asked:
            self.assertEqual(hosts, (cp.HOST,))
            self.assertEqual(set(headers), {"Accept", "Cache-Control"}, "no ID, no account, nothing about you")
        cp.forget()
        self.assertEqual(cp.current()["policy_revision"], 5, "kept, and checked again as it's read back")
        older, older_sig = made(revision=4)
        with mock.patch.object(safety, "fetch_public", lambda url, *a, **k: ((older_sig if url.endswith(".sig") else older), "")):
            self.assertIn("older", cp.refresh(force=True))
        with mock.patch.object(safety, "fetch_public", lambda *a, **k: None):
            self.assertIn("didn't answer", cp.refresh(force=True))
        self.assertEqual(cp.current()["policy_revision"], 5, "the one in force stays, until it expires")


class WhenThingsGoWrong(Trusting):
    """What the review of this found: each a way a build with a trusted key could stop reaching stores, or reach
    one it shouldn't."""

    def test_the_command_line_fetches_it_before_a_store_command(self):
        from hoard import cli
        asked = []
        with mock.patch.object(cp, "refresh", lambda *a, **k: asked.append("refresh") or "fresh"), \
                mock.patch.object(cli, "cmd_refresh", lambda cfg, stores: asked.append(("cmd_refresh", stores))):
            cli.main(["refresh", "--store", "booth"])
        self.assertEqual(asked, ["refresh", ("cmd_refresh", ["booth"])], "fetched first, as the app does")

    def test_a_stores_own_sites_are_its_too(self):
        self.keep(stores={"payhip": {"metadata_fetch": False}})
        with mock.patch.dict(safety._EXTRA_SITES, {"payhip": ["shop.example.com"]}):
            self.assertEqual(policy.store_of_url("https://shop.example.com/b/AbC12"), "payhip")
            with mock.patch.object(safety, "fetch_public", lambda *a, **k: self.fail("fetched")):
                self.assertIsNone(wishlists.read_store_page("https://shop.example.com/b/AbC12", ("shop.example.com",)))

    def test_a_task_of_several_steps_leaves_out_only_the_step_thats_off(self):
        self.keep(stores={"booth": {"downloads": False}})
        self.assertEqual(policy.stores_for("routine", ["booth"]), ["booth"], "its library is still read")
        self.assertEqual(policy.stores_for("sync", ["booth"]), ["booth"])
        self.assertEqual(policy.stores_for("download", ["booth"]), [])
        runner = jobs.Jobs(config.load_config(), library.Library(Path(tempfile.mkdtemp()) / "library.json"))
        checked = []
        with mock.patch.object(runner, "_refresh", lambda *a, **k: []), mock.patch.object(runner, "_verify", lambda *a, **k: ""), \
                mock.patch.object(runner, "_download", lambda stores, *a, **k: checked.append(stores)):
            runner._routine(["booth", "gumroad"])
            runner._sync(["booth", "gumroad"])
        self.assertEqual(checked, [["gumroad"], ["gumroad"]], "Booth's updates aren't checked, nor its files downloaded")
        self.assertFalse(runner.state.get("error"), "and that's no failure")
        cp.forget()
        self.keep(revision=3, stores={"booth": {"downloads": False, "inventory_sync": False}})
        self.assertEqual(policy.stores_for("routine", ["booth"]), [])
        self.assertIn("Booth", policy.task_why_not("routine", "booth"))

    def test_a_read_it_refuses_opens_no_browser_and_is_no_page_fault(self):
        self.keep(stores={"booth": {"inventory_sync": False, "reason": "TEMPORARY"}})
        runner = jobs.Jobs(config.load_config(), library.Library(Path(tempfile.mkdtemp()) / "library.json"))
        with mock.patch.object(jobs, "reachable", lambda *a, **k: True), \
                mock.patch.object(jobs, "_playwright", lambda: self.fail("a browser was started")), \
                mock.patch.object(runner, "_keep_store_page", lambda *a, **k: self.fail("its page was kept as a fault")):
            self.assertEqual(runner._refresh(["booth"]), ["booth"])
        self.assertIn("paused this for Booth", runner.lib.data["stores"]["booth"]["error"])
        self.assertIn("paused this for Booth", runner.state["error"])

    def test_one_it_cant_save_is_in_force_all_the_same(self):
        body, sig = made(revision=7, stores={"booth": {"downloads": False}})
        with mock.patch.object(safety, "fetch_public", lambda url, *a, **k: ((sig if url.endswith(".sig") else body), "")), \
                mock.patch.object(safety, "write_file_safely", mock.Mock(side_effect=OSError(28, "No space left on device"))), \
                mock.patch("sys.stdout", new_callable=io.StringIO):
            self.assertEqual(cp.refresh(), "updated")
        self.assertEqual(cp.current()["policy_revision"], 7)
        self.assertIn("Booth", cp.restriction("booth", "downloads"))
        self.assertEqual(cp.restriction("gumroad", "downloads"), "")

    def test_one_on_disk_that_doesnt_check_out_isnt_checked_again_until_it_changes(self):
        folder = cp._folder()
        folder.mkdir(parents=True, exist_ok=True)
        body, sig = made(issued=NOW - 4 * 86400, expires=NOW - 3600)   # (expired an hour ago)
        (folder / "policy.json").write_bytes(body)
        (folder / "policy.json.sig").write_bytes(sig)
        cp.forget()
        verified = []
        real = ed25519.verify
        with mock.patch.object(ed25519, "verify", lambda *a: verified.append(1) or real(*a)):
            for _ in range(5):
                self.assertEqual(cp.restriction("booth", "inventory_sync"), cp.NO_POLICY)
            self.assertEqual(len(verified), 1, "its signature is checked once")
            good, good_sig = made(revision=3)
            (folder / "policy.json").write_bytes(good)
            (folder / "policy.json.sig").write_bytes(good_sig)
            self.assertEqual(cp.restriction("booth", "inventory_sync"), "", "read afresh once it changes")

    def test_no_answer_isnt_waited_on_again_at_once(self):
        asked = []
        with mock.patch.object(cp, "_fetch", lambda url, n: asked.append(url)):
            self.assertIn("didn't answer", cp.refresh(now=NOW))
            self.assertIn("a few minutes ago", cp.refresh(now=NOW + 60), "a task doesn't wait again")
            self.assertIn("didn't answer", cp.refresh(now=NOW + cp.RETRY + 1))
            cp.refresh(force=True, now=NOW + cp.RETRY + 2)
        self.assertEqual(asked, [cp.URL] * 3)

    def test_through_the_computers_proxy_when_theres_no_way_straight_there(self):
        import urllib.request
        body, sig = made(revision=9)
        opened = []

        class Answer(io.BytesIO):
            status = 200

            def __enter__(self):
                return self

            def __exit__(self, *a):
                return False

        def open_(opener, req, timeout=None):
            opened.append((req.full_url, [type(h).__name__ for h in opener.handlers], req.headers))
            return Answer(sig if req.full_url.endswith(".sig") else body)
        with mock.patch.object(safety, "fetch_public", lambda *a, **k: None), \
                mock.patch.object(urllib.request, "getproxies", lambda: {"https": "http://proxy.example:3128", "ftp": "x"}), \
                mock.patch.object(urllib.request, "proxy_bypass", lambda host: False), \
                mock.patch.object(urllib.request.OpenerDirector, "open", open_):
            self.assertEqual(cp.refresh(), "updated")
        self.assertEqual([o[0] for o in opened], [cp.URL, cp.SIG_URL])
        for _, handlers, headers in opened:
            self.assertIn("ProxyHandler", handlers)
            self.assertNotIn("HTTPRedirectHandler", handlers, "the one address, never redirected")
            self.assertEqual(set(headers), {"Accept", "Cache-control"}, "nothing about you")
        with mock.patch.object(safety, "fetch_public", lambda *a, **k: None), \
                mock.patch.object(urllib.request, "getproxies", lambda: {}):
            self.assertIsNone(cp._fetch(cp.URL, cp.MAX_POLICY), "no proxy: no answer")

    def test_a_downloads_picture_as_it_allows(self):
        from hoard import downloader
        self.keep(stores={"gumroad": {"metadata_fetch": False}})
        folder = Path(tempfile.mkdtemp())
        with mock.patch.object(downloader, "fetch_public", lambda *a, **k: self.fail("fetched")), \
                mock.patch.object(downloader, "log", lambda *a: None):
            downloader.save_thumbnail("https://public-files.gumroad.com/a.png", folder)
        self.assertEqual(list(folder.iterdir()), [])


class FromSource(IsolatedTestCase):
    """A build without trusted keys (from source, until the official key is added) neither fetches nor obeys one."""

    def test_nothing_changes(self):
        cp.forget()
        self.assertEqual(cp.TRUSTED_KEYS, {}, "no key in the source until the maintainer adds the official one")
        with mock.patch.object(safety, "fetch_public", lambda *a, **k: self.fail("fetched")):
            self.assertEqual(cp.refresh(), "off")
        self.assertEqual(cp.restriction("booth", "downloads"), "")
        self.assertEqual(cp.status(), {"enforced": False})

    def test_a_malformed_key_is_never_trusted(self):
        with mock.patch.dict(cp.TRUSTED_KEYS, {"0000000000000000": base64.b64encode(PUBLIC).decode(),
                                              KID: "not base64!"}, clear=True):
            self.assertEqual(cp.trusted(), {})


class TheMaintainersTool(IsolatedTestCase):
    def test_keygen_never_overwrites_and_sign_checks_first(self):
        import scripts.capability_policy as tool
        d = Path(tempfile.mkdtemp())
        with mock.patch("sys.stdout", new_callable=io.StringIO) as out:
            tool.main(["keygen", "--out", str(d / "k")])
        secret = base64.b64decode((d / "k").read_text())
        self.assertNotIn(base64.b64encode(secret).decode(), out.getvalue(), "the secret is never printed")
        with self.assertRaises(FileExistsError):
            tool.main(["keygen", "--out", str(d / "k")])
        (d / "p.json").write_bytes(made(expires=NOW + 30 * 86400)[0])
        with self.assertRaises(SystemExit), mock.patch("sys.stderr", new_callable=io.StringIO):
            tool.main(["sign", str(d / "p.json"), "--key", str(d / "k")])
        self.assertFalse((d / "p.json.sig").exists(), "nothing signed that Hoard would refuse")
