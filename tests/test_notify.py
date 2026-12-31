"""A notification from the system when the routine check finds something (hoard/notify.py)."""
import os
import tempfile
import time
import unittest
from tests.isolation import IsolatedTestCase
from pathlib import Path
from unittest import mock


from hoard import notify


class Notify(IsolatedTestCase):
    def test_what_it_says(self):
        self.assertEqual(notify.found_text({"new": 1, "updates": 0}),
                         "Found 1 new product. Open Hoard to choose what to download.")
        self.assertEqual(notify.found_text({"new": 1200, "updates": 3}),
                         "Found 1,200 new products and 3 updates. Open Hoard to choose what to download.")
        self.assertEqual(notify.found_text({"new": 0, "updates": 1}), "Found 1 update. Open Hoard to choose what to download.")

    def test_in_hoards_language(self):
        self.assertEqual(notify.found_text({"new": 2, "updates": 1}, "ja"),
                         "新しい商品2件とアップデート1件が見つかりました。Hoardを開いて、ダウンロードするものを選んでください。")
        self.assertEqual(notify.found_text({"new": 0, "updates": 3}, "ko"),
                         "업데이트 3개를 찾았어요. Hoard를 열어 다운로드할 것을 고르세요.")
        self.assertEqual(notify.found_text({"new": 1, "updates": 1}, "pt-BR"),
                         "1 produto novo e 1 atualização encontrados. Abra o Hoard para escolher o que baixar.")
        self.assertEqual(notify.found_text({"new": 1, "updates": 0}, "fr"), "Found 1 new product. Open Hoard to choose what to download.")

    def sent(self, platform, which=lambda name: "/usr/bin/" + name, text="Found 'it'; $(rm -rf ~)"):
        """The command each system is sent, run straight away rather than in the background."""
        runs = []
        with mock.patch.object(notify.sys, "platform", platform), mock.patch.object(notify.shutil, "which", which), \
                mock.patch.object(notify.subprocess, "run", lambda args, **k: runs.append((args, k)) or mock.Mock(returncode=0)), \
                mock.patch.object(notify.threading, "Thread", lambda target, args, **k: mock.Mock(start=lambda: target(*args))):
            shown = notify.show(text, "Hoard")
        return shown, runs

    def test_a_name_is_never_markup_on_linux(self):
        """Issue #457: a store's product's name can be in the text, and a Linux notification service may read it as
        markup (a link): <, > and & are shown as look-alikes."""
        name = 'Fox <a href="https://evil.example">Ears</a> & Tail dropped to $5.'
        for which in (lambda name: "/usr/bin/" + name, lambda name: "/usr/bin/gdbus" if name == "gdbus" else None):
            shown, [(args, k)] = self.sent("linux", which, name)
            said = " ".join(args)
            self.assertNotIn("<", said)
            self.assertNotIn("&", said)
            self.assertIn("Fox ‹a href=", said)
        shown, [(args, k)] = self.sent("darwin", text=name)
        self.assertEqual(args[-1], name, "elsewhere it's text as it is")

    def test_the_text_is_an_argument_never_a_script(self):
        shown, [(args, k)] = self.sent("darwin")
        self.assertTrue(shown)
        self.assertEqual(args[0], "osascript")
        self.assertEqual(args[-2:], ["Hoard", "Found 'it'; $(rm -rf ~)"], "as argv, not inside the AppleScript")
        self.assertNotIn("shell", k)
        shown, [(args, k)] = self.sent("linux")
        self.assertEqual(args[0], "notify-send")
        self.assertEqual(args[-3:], ["--", "Hoard", "Found 'it'; $(rm -rf ~)"])

    def test_linux_without_notify_send(self):
        shown, [(args, k)] = self.sent("linux", lambda name: "/usr/bin/gdbus" if name == "gdbus" else None)
        self.assertEqual(args[:2], ["gdbus", "call"])
        self.assertIn("'Found \\'it\\'; $(rm -rf ~)'", args, "quoted as a GVariant string")
        self.assertEqual(self.sent("linux", lambda name: None), (False, []), "no way to show one: none shown")

    def test_whether_windows_has_them_off(self):
        """Windows' own Notifications, or a policy, turned off: from this account's registry. Neither there, or another
        system: not off."""
        kept = {}

        class Registry:
            """winreg, with what's in kept: {(key, value's name): value}."""
            HKEY_CURRENT_USER = "HKCU"

            @staticmethod
            def OpenKey(root, path):  # noqa: N802 - winreg's name
                """That key, if anything is kept in it."""
                if not any(p == path for p, _ in kept):
                    raise FileNotFoundError(path)
                return mock.MagicMock(__enter__=lambda _: path)

            @staticmethod
            def QueryValueEx(key, name):  # noqa: N802
                """That value and its type."""
                if (key, name) not in kept:
                    raise FileNotFoundError(name)
                return kept[key, name], 4
        push = r"Software\Microsoft\Windows\CurrentVersion\PushNotifications"
        policy = r"Software\Policies\Microsoft\Windows\CurrentVersion\PushNotifications"
        with mock.patch.dict("sys.modules", {"winreg": Registry}):
            for values, off in (({}, False), ({(push, "ToastEnabled"): 1}, False), ({(push, "ToastEnabled"): 0}, True),
                                ({(push, "LockScreenToastEnabled"): 0}, False),
                                ({(policy, "NoToastApplicationNotification"): 1}, True),
                                ({(push, "ToastEnabled"): 1, (policy, "NoToastApplicationNotification"): 1}, True)):
                kept.clear()
                kept.update(values)
                with self.subTest(values), mock.patch.object(notify.sys, "platform", "win32"):
                    self.assertIs(notify.blocked(), off)
            kept.update({(push, "ToastEnabled"): 0})
            with mock.patch.object(notify.sys, "platform", "linux"):
                self.assertFalse(notify.blocked())

    def test_opening_windows_settings(self):
        """Windows' Settings, at Notifications; nowhere else, and no is said when it won't open."""
        opened = []
        with mock.patch.object(notify.os, "startfile", opened.append, create=True):
            with mock.patch.object(notify.sys, "platform", "win32"):
                self.assertTrue(notify.open_system())
            with mock.patch.object(notify.sys, "platform", "linux"):
                self.assertFalse(notify.open_system())
        self.assertEqual(opened, ["ms-settings:notifications"])
        with mock.patch.object(notify.sys, "platform", "win32"), \
                mock.patch.object(notify.os, "startfile", side_effect=OSError("no Settings"), create=True):
            self.assertFalse(notify.open_system())

    @unittest.skipUnless(os.name == "nt", "Windows' registry")
    def test_windows_is_asked(self):
        """On Windows itself, it answers."""
        self.assertIn(notify.blocked(), (True, False))

    def test_a_sample_says_when_its_refused(self):
        """With answer (Settings' samples), show says no when the system refused it; without, it never waits."""
        ended = lambda code: lambda args, **k: mock.Mock(returncode=code)  # noqa: E731
        with mock.patch.object(notify.sys, "platform", "linux"), mock.patch.object(notify.shutil, "which", lambda n: "/usr/bin/" + n):
            for code, shown in ((0, True), (1, False)):
                with self.subTest(code=code), mock.patch.object(notify.subprocess, "run", ended(code)):
                    self.assertIs(notify.show("x", answer=True), shown)
            with mock.patch.object(notify.subprocess, "run", ended(1)):
                self.assertTrue(notify.show("x"), "in the background: only noted")

    def test_a_sample_refused_late(self):
        """A notification service that takes its time to refuse (or never answers, until _run gives up) has still
        refused: a sample waits for that, where it once took 2 seconds without a word for a yes."""
        waited = []

        def late(args, timeout, **k):
            """A command that only fails once show has begun to wait for it."""
            for _ in range(500):
                if waited:
                    break
                time.sleep(0.01)
            raise notify.subprocess.TimeoutExpired(args, timeout)
        join = notify.threading.Thread.join

        def joined(thread, timeout=None):
            """Note how long show is ready to wait, then wait."""
            waited.append(timeout)
            return join(thread, timeout)
        with mock.patch.object(notify.sys, "platform", "linux"), mock.patch.object(notify.shutil, "which", lambda n: "/usr/bin/" + n), \
                mock.patch.object(notify.subprocess, "run", late), mock.patch.object(notify.threading.Thread, "join", joined):
            self.assertFalse(notify.show("x", answer=True))
        self.assertEqual(waited, [None], "for as long as the command takes")

    def test_a_failure_is_only_noted(self):
        with mock.patch.object(notify.sys, "platform", "darwin"), \
                mock.patch.object(notify.subprocess, "run", side_effect=OSError("no osascript")), \
                mock.patch.object(notify.threading, "Thread", lambda target, args, **k: mock.Mock(start=lambda: target(*args))):
            self.assertTrue(notify.show("x"))


if __name__ == "__main__":
    unittest.main()
