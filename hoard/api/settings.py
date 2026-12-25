"""Settings endpoints and their domain helpers.

The server module is the service facade during this extraction: explicit app.*
references keep dependency overrides working while HTTP plumbing stays in server.
"""
from __future__ import annotations

from .. import server as app
from .routing import Route


def _places(self) -> list[dict]:
    """Every folder Hoard uses (places.py), Projects' too when the Creator Companion's settings can be read."""
    try:
        vpm_settings = self.server.vpm.settings()
    except app.vpm_api.ProjectsError:
        vpm_settings = None
    return app.places.places(self.server.cfg, vpm_settings)


def get_page(self, path, body, query):
    """GET /, /index.html, /downloads. the pages hold nothing private: everything they show is fetched with the access key"""
    srv = self.server
    u = app.urlparse(self.path)
    srv.last_seen = app.time.time()
    srv.accept_language = self.headers.get("Accept-Language")
    page = app.page_source(app.PAGES[path], srv.cfg, srv.accept_language)
    if self.client_address[0] in app.LOOPBACK or "gzip" not in (self.headers.get("Accept-Encoding") or "").lower():
        return self._send(200, page, "text/html; charset=utf-8", {"Cache-Control": "no-store"})
    # The page is 1.7 MB, its scripts and styles inline (the policy allows them by hash); compressed it's a third of
    # that, which matters when Hoard is opened from another device (on this computer, sending it takes no time, and
    # compressing it would). Each page as built is compressed once.
    return self._send(200, _compressed(page), "text/html; charset=utf-8",
                      {"Cache-Control": "no-store", "Content-Encoding": "gzip", "Vary": "Accept-Encoding"}, page=page)


_COMPRESSED: dict[bytes, bytes] = {}   # a page's SHA-256 -> it compressed (the few pages as built lately)
_COMPRESSED_LOCK = app.threading.Lock()


def _compressed(page: bytes) -> bytes:
    """A page gzipped, compressed once for each page as built (it changes with your settings, theme and language)."""
    key = app.hashlib.sha256(page).digest()
    with _COMPRESSED_LOCK:
        if key in _COMPRESSED:
            return _COMPRESSED[key]
    body = app.gzip.compress(page, compresslevel=6, mtime=0)
    with _COMPRESSED_LOCK:
        while len(_COMPRESSED) >= 4:   # (a few: one per language or theme tried lately)
            _COMPRESSED.pop(next(iter(_COMPRESSED)))
        _COMPRESSED[key] = body
    return body


def get_styleguide(self, path, body, query):
    """GET /styleguide. every part of the pages, for making and checking them (nothing of yours in it)"""
    srv = self.server
    u = app.urlparse(self.path)
    return self._send(200, app.guide_source(app.parse_qs(u.query)), "text/html; charset=utf-8", {"Cache-Control": "no-store"})


def get_fonts(self, path, body, query):
    """GET /fonts/*. Serve this endpoint through the shared HTTP boundary."""
    srv = self.server
    u = app.urlparse(self.path)
    font = app.font_path(app.unquote(path[len("/fonts/"):]))
    if not font:
        return self._send(404, b"Not found", "text/plain")
    return self._send(200, font.read_bytes(), "font/woff2", {"Cache-Control": "max-age=31536000, immutable"})


def get_api_credits(self, path, body, query):
    """GET /api/credits. issue #227: Acknowledgements (Settings): everything Hoard uses, with its license"""
    srv = self.server
    u = app.urlparse(self.path)
    return self._json(app.credits.view())


def get_api_credits_license(self, path, body, query):
    """GET /api/credits/license. one of them's license text, where Hoard has it"""
    srv = self.server
    u = app.urlparse(self.path)
    text = app.credits.license_text((app.parse_qs(u.query).get("name") or [""])[0][:300])
    return self._json({"text": text}) if text else self._json({"error": "Hoard has no copy of that license here: its link has it."}, 404)


def get_api_settings(self, path, body, query):
    """GET /api/settings. Serve this endpoint through the shared HTTP boundary."""
    srv = self.server
    u = app.urlparse(self.path)
    return self._json({**app.public_settings(srv.cfg), "libraries": srv.library_view()})


def get_api_folders(self, path, body, query):
    """GET /api/folders. Settings' Hoard's folders: every one it uses, where it is, and whether it's there"""
    srv = self.server
    u = app.urlparse(self.path)
    from .. import paths, relocate
    folders = self._places()
    for f in folders:   # (issue #385: which can be changed, and how)
        f["change"] = ("library" if f["id"] == "downloads" else "later" if f["id"] in relocate.MOVE_LATER
                       else "now" if f["id"] in relocate.MOVE_NOW else "point" if f["id"] == "vcc"
                       else "projects" if f["id"] in ("projects", "project-backups") else None)
    pending = failed = None
    try:
        pending = app.json.loads((paths.base_dir() / paths.PENDING).read_text("utf-8"))
    except (OSError, ValueError):
        pass
    try:
        failed = app.json.loads((paths.base_dir() / "move-failed.json").read_text("utf-8")).get("said")
    except (OSError, ValueError, AttributeError):
        pass
    return self._json({"folders": folders, "pending": pending, "failed": failed})


def get_api_update(self, path, body, query):
    """GET /api/update. Serve this endpoint through the shared HTTP boundary."""
    srv = self.server
    u = app.urlparse(self.path)
    return self._json(srv.updates.view(srv.can_update()))


def get_api_usage(self, path, body, query):
    """GET /api/usage. Settings' Show what's sent: the anonymous counts' ping as it would go now (hoard/usage.py)."""
    srv = self.server
    try:
        assets = app.usage.assets_of(srv)
    except Exception:  # noqa: BLE001 - a library that can't be read is shown as none, as it would be sent
        assets = 0
    return self._json(app.usage.preview(srv.cfg, assets))


def get_api_changelog(self, path, body, query):
    """GET /api/changelog. What's new, in the app: betas too when asked for (?betas=1)"""
    srv = self.server
    u = app.urlparse(self.path)
    betas = app.parse_qs(u.query).get("betas", [""])[0] == "1"
    return self._json({"version": app.__version__, "releases": app.whats_new(betas)}, compress=True)


def get_api_setup(self, path, body, query):
    """GET /api/setup. Serve this endpoint through the shared HTTP boundary."""
    srv = self.server
    u = app.urlparse(self.path)
    return self._json({**app.setup_status(srv.cfg, srv.lib), "job": app.public_job(srv.jobs.state, self._hidden_names()),
                       "store_job": app.public_job(srv.store_jobs.state, self._hidden_names()),
                       "close_to_taskbar": bool(srv.cfg.get("close_to_taskbar", True)),
                       # issue #288: its notifications step (the addresses described, as Settings has them)
                       "apprise": {"available": app.alerts.available(), "addresses": app.alerts.described(srv.cfg),
                                   "events": sorted(app.alerts.chosen(srv.cfg))}})


def post_api_enter(self, path, body, query):
    """POST /api/enter. a page Hoard opened with a one-time link, trading it for the access key"""
    srv = self.server
    u = app.urlparse(self.path)
    if not srv.use_entry(body.get("token")):
        return self._json({"error": "That link to Hoard was already used or is too old. Open Hoard again."}, 403)
    return self._json({"ok": True, "key": srv.key})


def post_api_settings(self, path, body, query):
    """POST /api/settings. Serve this endpoint through the shared HTTP boundary."""
    srv = self.server
    u = app.urlparse(self.path)
    # (only one that a running task uses waits for it, issue #403: turning off a store a download isn't from, say)
    busy = [k for k in app.JOB_SETTINGS if k in body]
    if busy and srv.in_use(app.setting_uses(body)):
        return self._json({"error": "That setting can't change while Hoard is refreshing or downloading. It's "
                                    "been put back, so change it again once the current job has finished.",
                           "settings": app.public_settings(srv.cfg)}, 409)
    try:
        change = app.apply_settings(srv.cfg, body)
    except ValueError as e:
        return self._json({"error": str(e)}, 400)
    was_language = (srv.cfg.get("display") or {}).get("language")
    listed_by = lambda: app.json.dumps([srv.cfg.get(k) for k in ("root", "library_folders", "tags", "payhip")], sort_keys=True, default=str)  # noqa: E731
    # (what the downloads are read from, how their tags are suggested, and the Payhip shops whose links are Payhip's)
    was_listed = listed_by()
    app.deep_merge(srv.cfg, change)
    app.apply_store_sites(srv.cfg)   # added or removed Payhip shops count (or stop counting) straight away
    app.previous.set_keep(app.keep_previous(srv.cfg))
    srv.save_settings()
    if listed_by() != was_listed:   # (no other setting changes what's on disk)
        srv.forget_index()
    if (srv.cfg.get("display") or {}).get("language") != was_language:   # (issue #410: the right-click menu's words)
        app.threading.Thread(target=srv.apply_explorer, daemon=True, name="explorer-icon").start()
    return self._json({"ok": True, "settings": {**app.public_settings(srv.cfg), "libraries": srv.library_view()}})


def post_api_diagnostics_open_folder(self, path, body, query):
    """POST /api/diagnostics/open-folder. Serve this endpoint through the shared HTTP boundary."""
    srv = self.server
    u = app.urlparse(self.path)
    try:
        folder = app.diagnostics.support_report_dir()
        folder.mkdir(parents=True, exist_ok=True)
        return self._json({"ok": True, "opened_in": app.reveal(folder), "folder": str(folder)})
    except OSError as e:
        return self._json({"error": str(e)}, 500)


def get_api_diagnostics_problems(self, path, body, query):
    """GET /api/diagnostics/problems. The problems Hoard recorded since it opened, sanitized (the bar's mascot lists them)."""
    return self._json({"problems": app.diagnostics.problems_this_run(self.server.cfg), "started": app.diagnostics.STARTED})


def post_api_diagnostics_report(self, path, body, query):
    """POST /api/diagnostics/report. Serve this endpoint through the shared HTTP boundary."""
    srv = self.server
    u = app.urlparse(self.path)
    try:
        # the task that went wrong last, whichever lane it ran in (a store read beside a download has one of its own), and
        # what the others did. Never Projects': what its tasks say names your projects, which the report can't know to hide
        at = lambda lane: float((lane.state.get("diagnostic") or {}).get("time") or 0)  # noqa: E731
        lanes = sorted(srv.own_lanes(), key=at, reverse=True)   # (the main lane's when nothing has: it's the first)
        result = app.diagnostics.create_support_report(srv.cfg, srv.lib, lanes[0].state, str(body.get("notes") or "")[:6000],
                                                       body.get("context"), others=[lane.state for lane in lanes[1:]])
    except Exception as e:
        app.diagnostics.record_exception(e, area="support-report", task="create-report")
        return self._json({"error": "Hoard couldn't save the support report. Make sure your Documents folder is writable, then try again."}, 500)
    try:
        result["opened_in"] = app.reveal(app.Path(result["path"]))
    except OSError:
        # The ZIP is already safely written; failure to open Explorer must not make the report look failed.
        result["opened_in"] = None
    return self._json(result)


def post_api_backup_make(self, path, body, query):
    """POST /api/backup/make. Settings, Backup (hoard/backup.py)"""
    srv = self.server
    u = app.urlparse(self.path)
    with srv.cfg_lock:
        doc = app.backup.make(srv.cfg, app.public_settings(srv.cfg), srv.lib, self._unlocked())
    try:
        where = app.backup.save(doc)
    except OSError as e:
        return self._json({"error": f"The backup couldn't be saved ({e.strerror or e})."}, 500)
    return self._json({"ok": True, "path": str(where), "hidden": "hidden" in doc["marks"],
                       "pin_set": bool(app.MarkStore().view()["pin"])})


def post_api_backup_show(self, path, body, query):
    """POST /api/backup/show. Serve this endpoint through the shared HTTP boundary."""
    srv = self.server
    u = app.urlparse(self.path)
    app.backup.backups_dir().mkdir(parents=True, exist_ok=True)
    try:
        return self._json({"ok": True, "opened_in": app.reveal(app.backup.backups_dir())})
    except OSError as e:
        return self._json({"error": str(e)}, 500)


def post_api_backup_check(self, path, body, query):
    """POST /api/backup/check, /api/backup/restore, /api/backup/bring-back. Serve this endpoint through the shared HTTP
    boundary."""
    srv = self.server
    u = app.urlparse(self.path)
    try:
        doc = app.backup.read(str(body.get("content") or ""))
    except app.backup.BackupError as e:
        return self._json({"error": str(e)}, 400)
    store = str(body.get("store") or "")
    if path == "/api/backup/check":
        return self._json({"ok": True, **app.backup.summary(doc),
                           **({"store_items": app.backup.store_items(doc, store)} if store in app.RETIRED else {})})
    if srv.task_running(waiting=True):
        return self._json({"error": "Wait for Hoard to finish what it's doing, then try again."}, 409)
    if path == "/api/backup/bring-back":   # one store's products alone, for one Hoard no longer reads (5.2.2: Jinxxy's,
        if store not in app.RETIRED:       # removed when 5.2.1 started again); a store Hoard reads lists them itself
            return self._json({"error": "Only a store Hoard no longer reads has its products brought back this way."}, 400)
        root = app.root_dir(srv.cfg)
        folders = [root, *(f for f in app.libraries.other_folders(srv.cfg) if app.libraries.available(f))]
        done = app.backup.bring_back(doc, srv.lib, store, folders)
        srv.forget_index()
        return self._json({"ok": True, **done})
    replaces_hidden = isinstance((doc.get("marks") or {}).get("pin"), dict) if isinstance(doc.get("marks"), dict) else False
    if replaces_hidden and app.MarkStore().view()["pin"] and not self._unlocked():
        return self._json({"error": "This backup has hidden products, which would replace yours. Unlock your "
                                    "hidden library first, then restore it."}, 409)
    try:   # how things are now, kept first, so a restore can be undone
        with srv.cfg_lock:
            before = app.backup.save(app.backup.make(srv.cfg, app.public_settings(srv.cfg), srv.lib, self._unlocked()),
                                 label=" (before restoring)")
    except OSError as e:
        return self._json({"error": f"A backup of how things are now couldn't be saved first ({e.strerror or e}), "
                                    "so nothing was restored."}, 500)

    def add_folder(value: str) -> None:
        """Add a library folder from the backup, checked as one added in Settings is."""
        folder = str(app.libraries.check_new_folder(srv.cfg, value))
        srv.cfg["library_folders"] = [str(f) for f in app.libraries.other_folders(srv.cfg)] + [folder]
    dropped = []
    with srv.cfg_lock:
        done = app.backup.restore(doc, srv.cfg, srv.lib, app.apply_settings, add_folder, dropped.append)
        app.apply_store_sites(srv.cfg)
        app.previous.set_keep(app.keep_previous(srv.cfg))
    if dropped:   # sets the backup doesn't have: their short links go too (else they'd run out by themselves)
        srv.start_worker("Forgetting old share links", app.forget_short_links, dropped)
    srv.save_settings()
    srv.forget_index()
    srv.start_worker("Updating Unity catalog", app.rebuild_catalog_quietly, srv)
    return self._json({"ok": True, **done, "before": str(before)})


def post_api_folders_change(self, path, body, query):
    """POST /api/folders/change {id, path (none: back where it started), confirm, move, move_extras}. Issue #385: one of Hoard's
    folders somewhere else; without confirm, what that would do (relocate.plan), nothing changed."""
    from .. import paths, relocate
    srv = self.server
    pid = str(body.get("id") or "")
    value = None if body.get("default") is True else str(body.get("path") or "").strip()[:1000]
    try:
        if body.get("confirm") is not True:
            return self._json({"ok": True, "plan": relocate.plan(srv, pid, value)})
        done = relocate.change(srv, pid, value, move=body.get("move") is True,
                               move_extras=body.get("move_extras") is True)
    except ValueError as e:
        return self._json({"error": str(e)}, 400)
    except OSError as e:
        return self._json({"error": f"That folder can't be used ({e.strerror or e})."}, 400)
    try:
        (paths.base_dir() / "move-failed.json").unlink()   # (a failed move said once is enough, once you try again)
    except OSError:
        pass
    return self._json({"ok": True, **done})


def post_api_folders_open(self, path, body, query):
    """POST /api/folders/open. one of Settings' Hoard's folders, by its name: never a path the page sends"""
    srv = self.server
    u = app.urlparse(self.path)
    found = app.places.find(self._places(), body.get("id"))
    if found is None:
        return self._json({"error": "That isn't one of Hoard's folders."}, 400)
    folder = app.Path(found["path"])
    try:
        if found["id"] in app.places.OWN:
            folder.mkdir(parents=True, exist_ok=True)
        elif not folder.is_dir():
            return self._json({"error": "That folder isn't there yet."}, 404)
        return self._json({"ok": True, "opened_in": app.reveal(folder)})
    except OSError as e:
        return self._json({"error": f"It didn't open ({e.strerror or e})."}, 500)


def post_api_update_check(self, path, body, query):
    """POST /api/update/check. Serve this endpoint through the shared HTTP boundary."""
    srv = self.server
    u = app.urlparse(self.path)
    try:
        srv.updates.check()
    except Exception as e:
        if app.blocked_here(e):
            return self._json({"error": "Couldn't check for updates. " + app.blocked_message("GitHub")}, 502)
        why = "you're offline, or GitHub can't be reached" if app.is_network_error(e) else str(e)[:200]
        return self._json({"error": f"Couldn't check for updates: {why}."}, 502)
    return self._json({"ok": True, **srv.updates.view(srv.can_update())})


def post_api_update_install(self, path, body, query):
    """POST /api/update/install. Serve this endpoint through the shared HTTP boundary."""
    srv = self.server
    u = app.urlparse(self.path)
    if not srv.can_update():
        return self._json({"error": "This copy of Hoard can't update itself. Download the new version from "
                                    "the releases page."}, 409)
    if srv.task_running():
        return self._json({"error": "Wait for the current job to finish (or stop it), then update."}, 409)
    why = srv.updates.start_install(srv.quit_app)
    return self._json({"error": why}, 409) if why else self._json({"ok": True}, 202)


def post_api_pick(self, path, body, query):
    """POST /api/pick. Browse: the system's own picker, in Hoard's window (never in a web browser)"""
    srv = self.server
    u = app.urlparse(self.path)
    if not srv.pick_path:
        return self._json({"error": "Choosing a folder needs Hoard's own window. Type the path instead."}, 409)
    kind = "file" if body.get("kind") == "file" else "folder"
    if not srv.picking.acquire(blocking=False):   # one picker at a time, over the window
        return self._json({"error": "A picker is already open."}, 409)
    # It opens in the downloads folder, or Projects' projects or backups folder: Hoard's own settings, never a
    # path the request names
    start = app.root_dir(srv.cfg)
    try:
        if body.get("start") == "projects":
            start = app.Path(srv.vpm.settings().default_project_path() or start)
        elif body.get("start") == "backups":
            start = srv.vpm.backups_folder()
    except app.vpm_api.ProjectsError:
        pass
    try:
        chosen = srv.pick_path(kind, str(start) if start.is_dir() else str(app.Path.home()))
    except Exception as e:   # the window went away, or the system has no picker
        return self._json({"error": f"The picker couldn't open ({type(e).__name__}). Type the path instead."}, 500)
    finally:
        srv.picking.release()
    return self._json({"ok": True, "path": chosen})


def post_api_apprise(self, path, body, query):
    """POST /api/apprise. issues #230, #287: Apprise's addresses, kept as API keys are, one at a time"""
    srv = self.server
    u = app.urlparse(self.path)
    try:   # (add, replace or remove one; forget forgets them all; the page only ever sees them described)
        if body.get("forget") is True:
            app.alerts.save_urls(srv.cfg, [])
        elif body.get("action") in ("add", "replace", "remove"):
            app.alerts.change(srv.cfg, body["action"], str(body.get("id") or ""), body.get("urls"))
        else:
            addresses = app.alerts.clean_urls(body.get("urls"))
            if not addresses:
                raise ValueError("Type an address first, one a line.")
            app.alerts.save_urls(srv.cfg, addresses)
    except (ValueError, app.SigninsUnprotected) as e:
        return self._json({"error": str(e)}, 400)
    except OSError as e:
        return self._json({"error": f"They couldn't be kept: {e}"}, 500)
    shown = app.alerts.described(srv.cfg)
    return self._json({"ok": True, "kept": len(shown), "addresses": shown})


def post_api_apprise_test(self, path, body, query):
    """POST /api/apprise/test. a test notification, now: to one address (its id), or to every one kept; sample: what
    it's a test of (issue #457): "prices" (a product on a wishlist that got cheaper), "partial" (a download partly
    done), or the plain test"""
    srv = self.server
    if not app.alerts.available():
        return self._json({"error": app.alerts.NOT_INSTALLED}, 400)
    addresses = app.alerts.by_id(srv.cfg, str(body.get("id"))) if body.get("id") else app.alerts.urls(srv.cfg)
    if not addresses:
        return self._json({"error": "Add an Apprise address first." if not body.get("id") else "That address isn't kept any more."}, 400)
    sample = app.alerts.sample(body.get("sample"), app.alerts.counts_only(srv.cfg))
    if sample:
        problem = app.alerts.deliver(addresses, sample["body"], title=sample["title"], event="test", link=sample.get("link"),
                                     discord=sample.get("discord"), fields={**sample["fields"], "test": "yes"})
    else:
        problem = app.alerts.deliver(addresses, "This is a test from **Hoard**: notifications through Apprise work.",
                                     title="A test from Hoard", link=app.alerts.HOARD_URL)
    return self._json({"ok": problem is None, "error": problem})


NOTIFICATIONS_OFF = ("Notifications are off in Windows, so none of these can show. Turn on Notifications in Windows' Settings, "
                     "under System, then show a sample.")


def post_api_notify_test(self, path, body, query):
    """POST /api/notify/test. issue #457: a sample of this device's notifications, shown now by the system (a price
    drop, a download partly done, or a plain test), in the pages' language, as Counts only says"""
    srv = self.server
    if not srv.can_notify:
        return self._json({"error": "This device's notifications come from Hoard's app. Open Hoard's window to see them."}, 400)
    from .. import notify
    if notify.blocked():   # (it would be sent, and nothing would show)
        return self._json({"ok": False, "blocked": True, "error": NOTIFICATIONS_OFF})
    lang = app.i18n.language(srv.cfg, srv.accept_language)
    sample = app.alerts.sample(body.get("sample"), app.alerts.counts_only(srv.cfg), lang)
    title, text = sample["device"] if sample else (app.i18n.say(lang, "A test from Hoard"),
                                                     app.i18n.say(lang, "Notifications on this device work."))
    shown = notify.show(text, title, answer=True)
    return self._json({"ok": shown, "error": None if shown else "Your system didn't take the notification, so nothing showed."})


def post_api_notify_system(self, path, body, query):
    """POST /api/notify/system. Windows' own Settings, open at Notifications, where they're turned on (Settings says
    when they're off: notify.blocked)"""
    from .. import notify
    return self._json({"ok": True}) if notify.open_system() else self._json({"error": "That can't be done."}, 400)


def post_api_notify_digest(self, path, body, query):
    """POST /api/notify/digest. issue #457: the daily digest, sent now, whatever its time: what's waiting goes to each
    place that has it once a day"""
    srv = self.server
    if not app.digest_waiting():
        return self._json({"error": "Nothing is waiting for the digest."}, 400)
    return self._json({"ok": srv.send_digest(force=True), "waiting": app.digest_waiting()})


def post_api_show(self, path, body, query):
    """POST /api/show. a second copy of Hoard, asking this one to come to the front; open: a hoard:// link it was
    started with (issue #396), for this one's page; actions: what File Explorer's right-click menu started it for
    (issue #410), done here"""
    from .. import explorer
    srv = self.server
    u = app.urlparse(self.path)
    if not app.token_matches(body.get("token"), srv.show_token) or not srv.show_window:
        return self._json({"error": "No."}, 403)
    link, actions = body.get("open"), explorer.actions(body.get("actions"))
    if actions:   # (done in the background: this answers at once, so the second start never asks again)
        srv.explorer_do(actions)
    elif isinstance(link, str) and link:
        srv.ask_open(link)
    else:
        srv.show_window()
    return self._json({"ok": True})


def post_api_quit(self, path, body, query):
    """POST /api/quit. Serve this endpoint through the shared HTTP boundary."""
    srv = self.server
    u = app.urlparse(self.path)
    if not srv.quit_app:
        return self._json({"error": "Hoard is running as a server. Stop it where you started it."}, 409)
    if srv.working() and not body.get("anyway"):
        return self._json({"busy": True, "error": "Hoard is still working."}, 409)   # the page asks what to do
    app.threading.Timer(0.3, srv.quit_app).start()   # after this answer is on its way
    return self._json({"ok": True})


def post_api_app_close(self, path, body, query):
    """POST /api/app/close. what to do about closing while something runs (the page asked you)"""
    srv = self.server
    u = app.urlparse(self.path)
    from ..app import quit_now, quit_when_done
    how = body.get("how")
    if not srv.quit_app:
        return self._json({"error": "Hoard is running as a server. Stop it where you started it."}, 409)
    if how == "background":
        if not srv.hide_window:
            return self._json({"error": "Hoard can only keep working in the background when it runs in its own window."}, 409)
        app.threading.Timer(0.3, srv.hide_window).start()
    elif how == "wait":
        app.threading.Thread(target=quit_when_done, args=(srv,), daemon=True).start()
    elif how == "now":
        app.threading.Timer(0.3, quit_now, args=(srv,)).start()
    else:
        return self._json({"error": "Unknown choice."}, 400)
    return self._json({"ok": True})


def post_api_setup_done(self, path, body, query):
    """POST /api/setup/done. Serve this endpoint through the shared HTTP boundary."""
    srv = self.server
    u = app.urlparse(self.path)
    srv.cfg["setup_done"] = bool(body.get("done", True))
    srv.save_settings()
    return self._json({"ok": True})


def post_api_setup_migrate(self, path, body, query):
    """POST /api/setup/migrate. Serve this endpoint through the shared HTTP boundary."""
    srv = self.server
    u = app.urlparse(self.path)
    if srv.task_running():   # it can change the downloads folder, which a running job is writing to
        return self._json({"error": "Wait for Hoard to finish what it's doing (or stop it), then bring your "
                                    "library over."}, 409)
    folder = str(body.get("folder") or "").strip().strip('"')[:1000]
    if not folder or not app.Path(folder).expanduser().is_absolute():
        return self._json({"error": "Enter the full path of the folder you ran Hoard 1.x from."}, 400)
    said = app.migrate_from(srv.cfg, app.Path(folder), srv.config_path, srv.lib)
    srv.forget_index()
    return self._json({"ok": True, "message": said})



# ---- Settings, Appearance: your own themes (hoard/themes.py), imported from a theme file, removed, and saved as one
def _display_dict(srv) -> dict:
    """The settings' display part, made a dict if it wasn't one, to change in place."""
    if not isinstance(srv.cfg.get("display"), dict):
        srv.cfg["display"] = {}
    return srv.cfg["display"]


def _settings_now(srv) -> dict:
    """The settings as Settings is filled with them, after a change."""
    return {**app.public_settings(srv.cfg), "libraries": srv.library_view()}


def post_api_themes_import(self, path, body, query):
    """POST /api/themes/import. A theme file's text (Import a theme...): checked (themes.read), kept with your own
    themes and chosen. One with the name of one of yours takes its place, as a theme made again in the website's theme
    builder; what may be hard to read in it is said, not refused."""
    srv = self.server
    text = body.get("text")
    if not isinstance(text, str):
        return self._json({"error": "Choose a theme file to import."}, 400)
    try:
        theme, unknown = app.themes.read(text)
    except app.themes.ThemeError as e:
        return self._json({"error": str(e)}, 400)
    with srv.cfg_lock:
        d = _display_dict(srv)
        kept = app.themes.mine(d.get("my_themes"))
        key = app.themes.mine_id(theme["name"], kept)
        replaced = key in kept
        if not replaced and len(kept) >= app.themes.MAX_MINE:
            return self._json({"error": f"Hoard keeps up to {app.themes.MAX_MINE} of your own themes. Remove one first."}, 409)
        kept[key] = theme
        d["my_themes"], d["theme"] = kept, key
        srv.save_settings()
    return self._json({"ok": True, "id": key, "name": theme["name"], "replaced": replaced, "unknown": unknown,
                       "problems": app.themes.problems(theme), "settings": _settings_now(srv)})


def post_api_themes_remove(self, path, body, query):
    """POST /api/themes/remove. One of your own themes, taken out of Settings (Hoard's theme in its place, if it was
    the one chosen). Hoard's own can't be."""
    srv = self.server
    with srv.cfg_lock:
        d = _display_dict(srv)
        kept = app.themes.mine(d.get("my_themes"))
        key = body.get("id")
        if not isinstance(key, str) or key not in kept:
            return self._json({"error": "That isn't one of your own themes."}, 404)
        del kept[key]
        d["my_themes"] = kept
        if d.get("theme") == key:
            d["theme"] = app.themes.DEFAULT
        srv.save_settings()
    return self._json({"ok": True, "settings": _settings_now(srv)})


def post_api_themes_export(self, path, body, query):
    """POST /api/themes/export. A theme (yours, or one of Hoard's, to start your own from) saved as a theme file in
    Documents > Hoard themes, and shown there: to share, or to open in the website's theme builder."""
    srv = self.server
    d = srv.cfg.get("display") if isinstance(srv.cfg.get("display"), dict) else {}
    try:
        theme = app.themes.as_file(str(body.get("id") or ""), app.themes.mine(d.get("my_themes")))
    except KeyError:
        return self._json({"error": "Choose a theme from the list."}, 404)
    try:
        where = app.themes.save_file(theme)
    except OSError as e:
        return self._json({"error": f"The theme couldn't be saved ({e.strerror or e})."}, 500)
    try:
        shown = app.reveal(where)
    except OSError:
        shown = None   # (it's saved: not being able to show the folder doesn't make that fail)
    return self._json({"ok": True, "path": str(where), "opened_in": shown})


METHODS = {'_places': _places}

ROUTES = [
    Route('GET', '/', get_page, changes=False, auth='public', image_key=False, max_body=1048576, request=(), response='text/html'),
    Route('GET', '/index.html', get_page, changes=False, auth='public', image_key=False, max_body=1048576, request=(), response='text/html'),
    Route('GET', '/downloads', get_page, changes=False, auth='public', image_key=False, max_body=1048576, request=(), response='text/html'),
    Route('GET', '/styleguide', get_styleguide, changes=False, auth='public', image_key=False, max_body=1048576, request=(), response='text/html'),
    Route('GET', '/fonts/*', get_fonts, changes=False, auth='public', image_key=False, max_body=1048576, request=(), response='font/woff2'),
    Route('GET', '/api/credits', get_api_credits, changes=False, auth='key', image_key=False, max_body=1048576, request=(), response='object'),
    Route('GET', '/api/credits/license', get_api_credits_license, changes=False, auth='key', image_key=False, max_body=1048576, request=(), response='object'),
    Route('GET', '/api/settings', get_api_settings, changes=False, auth='key', image_key=False, max_body=1048576, request=(), response='object'),
    Route('GET', '/api/folders', get_api_folders, changes=False, auth='key', image_key=False, max_body=1048576, request=(), response='object'),
    Route('GET', '/api/usage', get_api_usage, changes=False, auth='key', image_key=False, max_body=1048576, request=(), response='object'),
    Route('GET', '/api/update', get_api_update, changes=False, auth='key', image_key=False, max_body=1048576, request=(), response='object'),
    Route('GET', '/api/changelog', get_api_changelog, changes=False, auth='key', image_key=False, max_body=1048576, request=(), response='object'),
    Route('GET', '/api/setup', get_api_setup, changes=False, auth='key', image_key=False, max_body=1048576, request=(), response='object'),
    Route('POST', '/api/enter', post_api_enter, changes=False, auth='entry', image_key=False, max_body=1048576, request=(('token', 'string'),), response='object'),
    Route('POST', '/api/settings', post_api_settings, changes=True, auth='key', image_key=False, max_body=1048576, request=(), response='object'),
    Route('GET', '/api/diagnostics/problems', get_api_diagnostics_problems, changes=False, auth='key', image_key=False, max_body=1048576, request=(), response='object'),
    Route('POST', '/api/diagnostics/open-folder', post_api_diagnostics_open_folder, changes=True, auth='key', image_key=False, max_body=1048576, request=(), response='object'),
    Route('POST', '/api/diagnostics/report', post_api_diagnostics_report, changes=True, auth='key', image_key=False, max_body=1048576, request=(('context', 'string'), ('notes', 'string')), response='object'),
    Route('POST', '/api/backup/make', post_api_backup_make, changes=True, auth='key', image_key=False, max_body=1048576, request=(), response='object'),
    Route('POST', '/api/backup/show', post_api_backup_show, changes=True, auth='key', image_key=False, max_body=1048576, request=(), response='object'),
    Route('POST', '/api/backup/check', post_api_backup_check, changes=False, auth='key', image_key=False, max_body=83886080, request=(('content', 'string'), ('store', 'string')), response='object'),
    Route('POST', '/api/backup/restore', post_api_backup_check, changes=True, auth='key', image_key=False, max_body=83886080, request=(('content', 'string'), ('store', 'string')), response='object'),
    Route('POST', '/api/backup/bring-back', post_api_backup_check, changes=True, auth='key', image_key=False, max_body=83886080, request=(('content', 'string'), ('store', 'string')), response='object'),
    Route('POST', '/api/folders/change', post_api_folders_change, changes=True, auth='key', image_key=False, max_body=1048576, request=(('id', 'string'), ('path', 'string'), ('default', 'boolean'), ('confirm', 'boolean'), ('move', 'boolean'), ('move_extras', 'boolean')), response='object'),
    Route('POST', '/api/folders/open', post_api_folders_open, changes=True, auth='key', image_key=False, max_body=1048576, request=(('id', 'string'),), response='object'),
    Route('POST', '/api/update/check', post_api_update_check, changes=True, auth='key', image_key=False, max_body=1048576, request=(), response='object'),
    Route('POST', '/api/update/install', post_api_update_install, changes=True, auth='key', image_key=False, max_body=1048576, request=(), response='object'),
    Route('POST', '/api/pick', post_api_pick, changes=True, auth='key', image_key=False, max_body=1048576, request=(('kind', 'any'), ('start', 'any')), response='object'),
    Route('POST', '/api/apprise', post_api_apprise, changes=True, auth='key', image_key=False, max_body=1048576, request=(('action', 'string'), ('forget', 'boolean'), ('id', 'string'), ('urls', 'any')), response='object'),
    Route('POST', '/api/apprise/test', post_api_apprise_test, changes=True, auth='key', image_key=False, max_body=1048576, request=(('id', 'string'), ('sample', 'string')), response='object'),
    Route('POST', '/api/notify/digest', post_api_notify_digest, changes=True, auth='key', image_key=False, max_body=1024, request=(), response='object'),
    Route('POST', '/api/notify/system', post_api_notify_system, changes=True, auth='key', image_key=False, max_body=1024, request=(), response='object'),
    Route('POST', '/api/notify/test', post_api_notify_test, changes=True, auth='key', image_key=False, max_body=1048576, request=(('sample', 'string'),), response='object'),
    Route('POST', '/api/show', post_api_show, changes=False, auth='instance', image_key=False, max_body=4194304, request=(('actions', 'array'), ('open', 'string'), ('token', 'string')), response='object'),
    Route('POST', '/api/quit', post_api_quit, changes=True, auth='key', image_key=False, max_body=1048576, request=(('anyway', 'boolean'),), response='object'),
    Route('POST', '/api/app/close', post_api_app_close, changes=True, auth='key', image_key=False, max_body=1048576, request=(('how', 'string'),), response='object'),
    Route('POST', '/api/setup/done', post_api_setup_done, changes=True, auth='key', image_key=False, max_body=1048576, request=(('done', 'boolean'),), response='object'),
    Route('POST', '/api/themes/import', post_api_themes_import, changes=True, auth='key', image_key=False, max_body=262144, request=(('text', 'string'),), response='object'),
    Route('POST', '/api/themes/remove', post_api_themes_remove, changes=True, auth='key', image_key=False, max_body=4096, request=(('id', 'string'),), response='object'),
    Route('POST', '/api/themes/export', post_api_themes_export, changes=True, auth='key', image_key=False, max_body=4096, request=(('id', 'string'),), response='object'),
    Route('POST', '/api/setup/migrate', post_api_setup_migrate, changes=True, auth='key', image_key=False, max_body=1048576, request=(('folder', 'string'),), response='object'),
]
