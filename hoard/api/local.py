"""Local endpoints and their domain helpers.

The server module is the service facade during this extraction: explicit app.*
references keep dependency overrides working while HTTP plumbing stays in server.
"""
from __future__ import annotations

from pathlib import Path

from .. import server as app
from .routing import Route


def _konoasset(self, path: str, body: dict):
    """A KonoAsset library: what bringing it in would do (changing nothing), then bringing it in, as a task."""
    from .. import konoasset
    srv = self.server
    try:
        folder = konoasset.check_folder(str(body.get("path") or "")[:1000])
        if path == "/api/konoasset/preview":
            return self._json(konoasset.summary(konoasset.plan(folder, srv.lib.snapshot()[0])))
    except ValueError as e:
        return self._json({"error": str(e)}, 400)
    if path != "/api/konoasset/bring-in" or body.get("confirm") is not True:
        return self._json({"error": "Unknown request."}, 404)
    started = srv.jobs.start("konoasset", [], local={"path": str(folder)})
    if not started:
        return self._json({"error": "That's already waiting its turn."}, 409)
    return self._json({"ok": True, "queued": started == "queued"})


def _bblm(self, path: str, body: dict):
    """A BB's Library Manager library (issue #416): what bringing it in would do (changing nothing), then bringing it
    in, as a task."""
    from .. import bblm
    srv = self.server
    try:
        folder = bblm.check_folder(str(body.get("path") or "")[:1000])
        if path == "/api/bblm/preview":
            return self._json(bblm.summary(bblm.plan(folder, srv.lib.snapshot()[0], app.root_dir(srv.cfg))))
    except ValueError as e:
        return self._json({"error": str(e)}, 400)
    if path != "/api/bblm/bring-in" or body.get("confirm") is not True:
        return self._json({"error": "Unknown request."}, 404)
    started = srv.jobs.start("bblm", [], local={"path": str(folder)})
    if not started:
        return self._json({"error": "That's already waiting its turn."}, 409)
    return self._json({"ok": True, "queued": started == "queued"})


FEW = 50                         # products taken out of Local while you wait: more is a task
MOST_AT_ONCE = 100_000

# Local's tasks that change its records: Edit... and Fill in wait for them (and for its records, local.WRITING).
LOCAL_TASKS = ("add-local", "rescan-local", "remove-local", "move", "konoasset", "bblm", "verify", "delete-files")


def _local_busy(srv) -> bool:
    """Whether one of Local's tasks is running, in either lane (Local's tasks can run in the side lane: issue #403)."""
    return any(j.state["running"] and j.state.get("task") in LOCAL_TASKS for j in (srv.jobs, srv.side_jobs))


def _edit(srv, path: str, found: tuple, body: dict) -> tuple[dict, int]:
    """Edit... (its name, creator, note and page on a store) and Fill in from its page, for a Local product (issue
    #416): each changes its record only while nothing else is changing Local's (local.WRITING), and says so when
    something is. Fill in reads its page first, as anyone sees it (nothing of yours is sent)."""
    from .. import local
    wait = ({"error": "Wait for Hoard to finish with Local, then try again."}, 409)
    if _local_busy(srv):
        return wait
    got = None
    if path == "/api/local/from-page":
        if not found[1].get("page"):
            return {"error": "Add its store page first, with Edit..."}, 400
        try:
            got = app.wishlists.from_product_page(found[1]["page"], app.read_store_page)
        except app.wishlists.PageRefused:   # (behind Cloudflare: read in Hoard's browser for its store, as a task, #387)
            job = srv.jobs.start("links", [app.wishlists.product_page_link(found[1]["page"])[0]],
                                 local={"fill": str(body.get("folder") or "")[:1000], "links": [found[1]["page"]]})
            if not job:
                return {"error": "Too much is waiting to be read in Hoard's browser right now. Try again later."}, 409
            return {"ok": True, "browser": True, "queued": job == "queued"}, 200
        except app.wishlists.LinkError as e:   # (its reason, as a sentence the translations have)
            return {"error": f"{str(e)[:1].upper()}{str(e)[1:]}."}, 400
        if not got:
            return {"error": "Its page doesn't say what it is."}, 400
    if _local_busy(srv) or not local.WRITING.acquire(timeout=2):   # (read again after the page: a task may have begun)
        return wait
    try:
        if got is not None:
            done = local.fill_from_page(srv.cfg, app.root_dir(srv.cfg), found[0], got)
        else:
            given = {k: str(body[k])[:2000] for k in ("name", "creator", "note", "link") if isinstance(body.get(k), str)}
            rec = local.edit(srv.cfg, app.root_dir(srv.cfg), found[0], **given)
            done = {"name": rec["name"], "creator": rec["creator"], "note": rec.get("note"), "link": rec.get("page")}
    except ValueError as e:
        return {"error": str(e)}, 400
    finally:
        local.WRITING.release()
    srv.forget_index({f"{local.LOCAL}/{found[1]['folder']}"})
    return {"ok": True, **done}, 200


def _keep_choice(srv, copy: bool, path: str) -> None:
    """Whether the folder you added was copied into Hoard or listed where it is, offered first next time. (A single file
    is always copied: that says nothing about the next folder.)"""
    if srv.cfg.get("local_copy") is not copy and not (copy and Path(path.strip().strip('"')).is_file()):
        srv.cfg["local_copy"] = copy
        srv.save_settings()


def _local(self, path: str, body: dict):
    """Local: add a folder or file of your own (a task, since copying can take a while), rescan one listed where
    it is, or take one out."""
    from .. import local
    srv = self.server
    if path == "/api/local/preview":   # issue #109: the packages a folder of folders would add; or the one a folder is
        where, copy = str(body.get("path") or "")[:1000], body.get("copy") is not False
        try:
            if body.get("depth") == 0 and not isinstance(body.get("depth"), bool):   # (added whole: what its manifest names it)
                source = local.check_source(app.root_dir(srv.cfg), where, copy)
                plan = {"packages": [{"rel": "", **local.package(source), "added": False}], "loose": 0}
            else:
                plan = local.split(app.root_dir(srv.cfg), where, body.get("depth"), copy, name=200)
        except ValueError as e:
            return self._json({"error": str(e)}, 400)
        keep = ("rel", "name", "creator", "added", "ready", "note")
        # (the first of them, with how many there are: a folder can have thousands)
        return self._json({"packages": [{k: p[k] for k in keep if k in p} for p in plan["packages"]],
                           "count": plan.get("count", len(plan["packages"])), "loose": plan["loose"]})
    if path == "/api/local/add":
        copy = body.get("copy") is not False
        depth = body.get("depth") if body.get("depth") in local.DEPTHS and not isinstance(body.get("depth"), bool) else 0
        what = {"path": str(body.get("path") or "")[:1000], "name": str(body.get("name") or "")[:300],
                "creator": str(body.get("creator") or "")[:200], "note": str(body.get("note") or "")[:300], "copy": copy,
                "depth": depth, "group": local.group_name(body.get("group"))}
        try:   # said straight away, not in Tasks
            if depth:
                local.check_split(app.root_dir(srv.cfg), what["path"], depth, copy)
            else:
                local.check_source(app.root_dir(srv.cfg), what["path"], copy)
        except ValueError as e:
            return self._json({"error": str(e)}, 400)
        _keep_choice(srv, copy, what["path"])
        started = srv.jobs.start("add-local", [], local=what)
        if not started:
            return self._json({"error": "That's already waiting its turn."}, 409)
        return self._json({"ok": True, "queued": started == "queued"})
    if path == "/api/local/remove" and body.get("folders") is not None:
        return self._json(*_remove_some(srv, body))
    found = local.by_folder(app.root_dir(srv.cfg), str(body.get("folder") or "")[:1000])
    if not found:
        return self._json({"error": "That isn't in Local any more."}, 404)
    if path == "/api/local/picture":   # a picture of your choosing for its tile, or back to one of its own
        if any(j.state["running"] and j.state.get("task") in ("add-local", "rescan-local", "remove-local", "move")
               for j in (srv.jobs, srv.side_jobs)):   # (Local's tasks can run in the side lane: issue #403)
            return self._json({"error": "Wait for Hoard to finish with Local, then try again."}, 409)
        try:
            local.choose_picture(srv.cfg, app.root_dir(srv.cfg), found[0], body.get("image"))
        except ValueError as e:
            return self._json({"error": str(e)}, 400)
        except OSError as e:
            return self._json({"error": f"Couldn't save the picture: {e.strerror or e}."}, 500)
        srv.forget_index({f"{local.LOCAL}/{found[1]['folder']}"})
        return self._json({"ok": True})
    if path in ("/api/local/edit", "/api/local/from-page"):   # its name, creator, note and store page (issue #416)
        return self._json(*_edit(srv, path, found, body))
    if path == "/api/local/unitypackage":   # a Unity package of it, made without Unity (issue #382)
        return self._json(*_unitypackage(srv, found[1]))
    if path == "/api/local/remove" and body.get("confirm") is not True:
        return self._json({"error": "Confirm first."}, 400)
    done = None
    try:
        with srv.side_jobs.held(frozenset({"local"})) as free:
            if free and path == "/api/local/rescan":
                rec = local.rescan(srv.cfg, app.root_dir(srv.cfg), found[0])
                done = {"files": len(rec["files"])}
            elif free:
                done = local.remove(srv.cfg, app.root_dir(srv.cfg), found[0])
    except ValueError as e:
        return self._json({"error": str(e)}, 400)
    if done is None:   # a job that uses Local is running: this waits its turn after it
        task = "rescan-local" if path == "/api/local/rescan" else "remove-local"
        return self._queued(srv.jobs.start(task, [], files={"folder": str(body.get("folder"))[:1000],
                                                            "name": found[1].get("name")}))
    srv.forget_index({f"{local.LOCAL}/{found[1]['folder']}"})
    return self._json({"ok": True, **done})


def _remove_some(srv, body: dict) -> tuple[dict, int]:
    """Several taken out of Local at once ({folders, confirm}): now, when they're few and nothing is using Local; else a task,
    which can be stopped between two. (the answer, its status)"""
    from .. import local
    from ..jobs import plural
    if body.get("confirm") is not True:
        return {"error": "Confirm first."}, 400
    root = app.root_dir(srv.cfg)
    given = body["folders"] if isinstance(body["folders"], list) else []
    found = local.by_folders(root, [f[:1000] for f in given if isinstance(f, str)][:MOST_AT_ONCE])
    if not found:
        return {"error": "None of those are in Local any more."}, 404
    if len(found) <= FEW:
        try:
            with srv.side_jobs.held(frozenset({"local"})) as free:
                done = local.remove_some(srv.cfg, root, [key for key, _ in found.values()]) if free else None
        except OSError:   # (a drive that went away: what was out before it is out)
            return {"error": "Some of them couldn't be taken out of Local. Try again."}, 500
        finally:
            srv.forget_index(set(found))
        if done is not None:
            return {"ok": True, **done}, 200
    started = srv.jobs.start("remove-local", [], files={"folders": list(found), "name": plural(len(found), "product")})
    if not started:
        return {"error": "That's already waiting its turn."}, 409
    return {"ok": True, "queued": started == "queued", "job": True}, 200


def post_api_local_where(self, path, body, query):
    """POST /api/local/where {names} or {path}: a folder dropped on Hoard's window, to link into Local where it is
    (hoard/linkdrop.py). names: the dropped folders' names, as the page saw them, found where Hoard's window said
    they are (only its own window can: not a web browser); path: one you chose or typed. Each as linkdrop.describe:
    {"folders": [...], "unknown": [names the window didn't say], "errors": [{"name", "error"}], "can_pick"}."""
    from .. import linkdrop
    srv = self.server
    root = app.root_dir(srv.cfg)
    if not app.feature_on(srv.cfg, "local"):
        return self._json({"error": "Local is turned off in Settings, under Features."}, 409)
    if isinstance(body.get("path"), str) and body["path"].strip():
        wanted = {"": body["path"][:1000]}
    else:
        names = body.get("names")
        if not isinstance(names, list) or not names:
            return self._json({"error": "Drop a folder, or choose one."}, 400)
        wanted = srv.window_drops.find([str(n)[:300] for n in names[:linkdrop.MAX_NAMES] if isinstance(n, str)])
    out = {"folders": [], "errors": [], "unknown": [], "can_pick": srv.pick_path is not None}
    if "" not in wanted:
        out["unknown"] = [n for n in body.get("names") or [] if isinstance(n, str) and n not in wanted][:linkdrop.MAX_NAMES]
    for name, where in wanted.items():
        try:
            out["folders"].append(linkdrop.describe(root, where))
        except ValueError as e:
            out["errors"].append({"name": name or where, "error": str(e)})
    return self._json(out)


def post_api_local_look(self, path, body, query):
    """POST /api/local/look {path}: the folder or file you chose to add to Local (localadd.look): what's in it, how it could
    be added and which way it looks like. Nothing is added."""
    from .. import localadd
    srv = self.server
    if not app.feature_on(srv.cfg, "local"):
        return self._json({"error": "Local is turned off in Settings, under Features."}, 409)
    try:
        return self._json({**localadd.look(app.root_dir(srv.cfg), str(body.get("path") or "")[:1000]),
                           "copy": srv.cfg.get("local_copy") is True})   # (copied into Hoard, or left: your last choice)
    except ValueError as e:
        return self._json({"error": str(e)}, 400)


def post_api_local_link(self, path, body, query):
    """POST /api/local/link {path, depth, group, creator, name, note, chosen}: a folder linked into Local where it is
    (local.link, a task): one product (depth 0, called name if you gave it one) or each folder depth levels down, kept
    together in one of Local's folders (group, "" for none). Linked already, it's read again now. chosen: you chose this
    over copying it into Hoard, so it's offered first next time. What's wrong with the folder is said at once, not in
    Tasks."""
    from .. import local
    srv = self.server
    if not app.feature_on(srv.cfg, "local"):
        return self._json({"error": "Local is turned off in Settings, under Features."}, 409)
    depth = body.get("depth") if body.get("depth") in local.DEPTHS and not isinstance(body.get("depth"), bool) else 0
    what = {"link": True, "path": str(body.get("path") or "")[:1000], "depth": depth,
            "group": local.group_name(body.get("group")), "creator": str(body.get("creator") or "")[:200],
            "name": "" if depth else str(body.get("name") or "")[:300], "note": str(body.get("note") or "")[:300]}
    root = app.root_dir(srv.cfg)
    try:
        if depth:
            local.check_split(root, what["path"], depth, False)
        else:
            local.check_source(root, what["path"], False)
    except ValueError as e:
        return self._json({"error": str(e)}, 400)
    if body.get("chosen") is True:
        _keep_choice(srv, False, what["path"])
    started = srv.jobs.start("add-local", [], local=what)
    if not started:
        return self._json({"error": "That's already waiting its turn."}, 409)
    return self._json({"ok": True, "queued": started == "queued"})


def post_api_local_sync(self, path, body, query):
    """POST /api/local/sync {folder ("" turns it off), make, look, explorer, consider}. Issue #388: the Local sync folder, checked
    (on this computer, answering, not inside a library folder), and made if it isn't there and make says to; look: look at
    it now; consider: a folder's path, only to say what it would be as one (place: localsync.consider), changing nothing;
    explorer: show it in File Explorer (issue #410: its icon, and Hoard in the right-click menu; #411: Finder's,
    Linux's file managers'). What it holds and skipped, as view(); suggest: with none, a folder that could be one
    (localsync.suggest); found, once it's been looked at: what that look did (added, waiting, tasks: how many big files are
    being copied in); and explorer: whether that's on, which file manager is here (kind: explorer, finder, files), and what's
    in place."""
    from .. import explorer, localsync
    srv = self.server
    if isinstance(body.get("consider"), str):
        return self._json({"ok": True, "place": localsync.consider(srv.cfg, body["consider"][:1000])})
    was = str(srv.cfg.get("local_sync") or "")
    if "folder" in body:
        value = str(body.get("folder") or "").strip()[:1000]
        try:
            srv.cfg["local_sync"] = str(localsync.check_folder(srv.cfg, value, make=body.get("make") is True)) if value else ""
        except ValueError as e:
            return self._json({"error": str(e)}, 400)
        srv.save_settings()
    if isinstance(body.get("explorer"), bool):
        srv.cfg["explorer"] = body["explorer"]
        srv.save_settings()
    if "folder" in body or "explorer" in body:
        srv.apply_explorer(was)
    kind = explorer.where()
    shown = {"explorer": {"here": kind is not None, "kind": kind, "on": explorer.on(srv.cfg), **srv.explorer_state}}
    if body.get("look") is True and not app.feature_on(srv.cfg, "local"):   # (turned off in Settings, Features: #422)
        return self._json({"error": "Local is turned off in Settings, under Features."}, 409)
    if srv.cfg.get("local_sync") and (body.get("look") is True or "folder" in body):
        done = localsync.tick(srv)
        if done is None:
            return self._json({"ok": True, "busy": True, **localsync.view(srv.cfg), **shown})
        shown["found"] = {"added": done["added"][:50], "count": len(done["added"]), "waiting": done["waiting"][:50],
                          "tasks": len(done["tasks"])}
    elif not srv.cfg.get("local_sync"):
        shown["suggest"] = localsync.suggest(srv.cfg)
    return self._json({"ok": True, **localsync.view(srv.cfg), **shown})


MAX_PACKAGE_BYTES = 2 << 30   # a Local item bigger than this isn't packed by Hoard: export it from Unity (issue #382)


def _unitypackage(srv, rec: dict) -> tuple[dict, int]:
    """Issue #382: a .unitypackage of a Local item, made without Unity, in "Unity packages" in the folder for editable
    copies (named after it, "Name (2)" beside one already there), then shown in its folder. (answer, status)."""
    from .. import local, makepackage, reach
    from ..downloader import UNITY_PACKAGES, edits_root, record_folder
    from ..safety import UnsafePath
    root = app.root_dir(srv.cfg)
    if rec.get("location") and reach.is_away(rec["location"]):
        return {"error": f"Its folder is on a drive that isn't connected now: {rec['location']}"}, 409
    try:
        folder = record_folder(local.local_dir(root), rec)
    except UnsafePath:
        return {"error": "Its folder can't be used any more."}, 400
    files = [f["path"] for f in (rec.get("files") or {}).values() if isinstance(f, dict) and isinstance(f.get("path"), str)]
    if sum(int(f.get("size") or 0) for f in (rec.get("files") or {}).values() if isinstance(f, dict)) > MAX_PACKAGE_BYTES:
        return {"error": "It's over 2 GB, too big for a package Hoard makes: export it from Unity instead."}, 400
    if not folder.is_dir() or not files:
        return {"error": "There's nothing in it to put in a package."}, 400
    try:
        out_dir = edits_root(srv.cfg, root) / UNITY_PACKAGES
    except ValueError as e:   # (the folder for editable copies is inside a library: Settings says so)
        return {"error": str(e)}, 400
    base = makepackage.folder_name(rec.get("name") or folder.name)
    out = out_dir / f"{base}.unitypackage"
    for n in range(2, 1000):
        if not out.exists():
            break
        out = out_dir / f"{base} ({n}).unitypackage"
    try:
        done = makepackage.make(folder, files, rec.get("name") or folder.name, out)
    except ValueError as e:
        return {"error": str(e)}, 400
    except OSError as e:
        return {"error": f"The package couldn't be written: {e.strerror or e}."}, 500
    try:
        app.reveal(out)
    except OSError:
        pass   # (it's made: the answer says where)
    return {"ok": True, **done, "new_ids": len(done["new_ids"]),
            "left_out": [{"path": p, "why": why} for p, why in done["left_out"][:50]]}, 200


def post_api_local_add(self, path, body, query):
    """POST /api/local/add, /api/local/rescan, /api/local/remove, /api/local/preview, /api/local/unitypackage, /api/local/picture. your own packages (issue #80)"""
    srv = self.server
    u = app.urlparse(self.path)
    return self._local(path, body)


def post_api_local_group(self, path, body, query):
    """POST /api/local/group {folders, group}: Local products put in one of Local's folders, or out of theirs ("");
    /api/local/group-rename {from, to}: a folder renamed, or removed ("": what's in it stays, in no folder). Issue
    #479. Only while nothing else is changing Local's (local.WRITING)."""
    from .. import local
    srv = self.server
    if _local_busy(srv) or not local.WRITING.acquire(timeout=2):
        return self._json({"error": "Wait for Hoard to finish with Local, then try again."}, 409)
    try:
        root = app.root_dir(srv.cfg)
        if path == "/api/local/group":
            folders = body.get("folders")
            if not isinstance(folders, list) or not folders:   # (as many as fit in what a request may be: max_body)
                return self._json({"error": "Choose what to put in the folder."}, 400)
            changed = local.set_group(root, folders, str(body.get("group") or ""))
        else:
            if not local.group_name(body.get("from")):
                return self._json({"error": "Choose a folder."}, 400)
            changed = local.rename_group(root, body.get("from"), str(body.get("to") or ""))
    finally:
        local.WRITING.release()
    srv.forget_index(())   # (its records alone: nothing on disk moved)
    return self._json({"ok": True, "changed": changed})


def post_api_local_drop(self, path, body, query):
    """POST /api/local/drop: files dropped on Hoard's window (issue #456), each sent in a part at a time (start, then
    part after part), then added to Local together (add: each its name, creator, note and store page), or not (cancel:
    deleted). What's said about one that can't be is a sentence for the page."""
    from .. import dropped
    from ..wishlists import LinkError, product_page_link
    srv, action = self.server, body.get("action")
    root = app.root_dir(srv.cfg)
    try:
        if action == "start":
            return self._json({"token": dropped.start(root, body.get("name"), body.get("size"))})
        if action == "part":
            return self._json({"got": dropped.part(body.get("token"), body.get("at"), body.get("data"))})
        if action == "cancel":
            return self._json({"ok": True, "gone": dropped.cancel(body.get("tokens"))})
        if action != "add":
            return self._json({"error": "Bad request."}, 400)
        files = body.get("files")
        if not isinstance(files, list) or not files or len(files) > dropped.MAX_FILES or not all(isinstance(f, dict) for f in files):
            return self._json({"error": "Bad request."}, 400)
        pages = []
        for f in files:   # (each link checked before anything is added: one that isn't a store's page is said)
            link = str(f.get("link") or "").strip()[:2000]
            try:
                pages.append(list(product_page_link(app.wishlists.pasted_link(link))) if link else None)
            except LinkError:
                return self._json({"error": "That isn't a product's page on Booth, Gumroad, Jinxxy, Payhip or itch.io: "
                                            f"{link[:200]}", "link": link[:200]}, 400)
        got = dropped.taken([f.get("token") for f in files])
    except ValueError as e:
        return self._json({"error": str(e)}, 400)
    what = {"dropped": [{"path": str(g["path"]), "file": g["name"], "name": str(f.get("name") or "")[:300],
                         "creator": str(f.get("creator") or "")[:200], "note": str(f.get("note") or "")[:300], "page": page}
                        for f, g, page in zip(files, got, pages)]}
    started = srv.jobs.start("add-local", [], local=what)
    if not started:
        for g in got:
            Path(g["path"]).unlink(missing_ok=True)
        return self._json({"error": "Hoard has too much waiting to add them now. Drop them again in a while."}, 409)
    return self._json({"ok": True, "queued": started == "queued"})


def post_api_bblm_preview(self, path, body, query):
    """POST /api/bblm/preview, /api/bblm/bring-in. a BB's Library Manager library, brought in (issue #416)"""
    return self._bblm(path, body)


def post_api_konoasset_preview(self, path, body, query):
    """POST /api/konoasset/preview, /api/konoasset/bring-in. a KonoAsset library, brought in (issue #305)"""
    srv = self.server
    u = app.urlparse(self.path)
    return self._konoasset(path, body)



METHODS = {'_bblm': _bblm, '_konoasset': _konoasset, '_local': _local}

ROUTES = [
    Route('POST', '/api/local/add', post_api_local_add, changes=True, auth='key', image_key=False, max_body=1048576, request=(('confirm', 'boolean'), ('copy', 'any'), ('creator', 'any'), ('depth', 'any'), ('folder', 'string'), ('group', 'any'), ('image', 'any'), ('name', 'string'), ('note', 'any'), ('path', 'string')), response='object'),
    Route('POST', '/api/local/rescan', post_api_local_add, changes=True, auth='key', image_key=False, max_body=1048576, request=(('confirm', 'boolean'), ('copy', 'any'), ('creator', 'any'), ('depth', 'any'), ('folder', 'string'), ('image', 'any'), ('name', 'string'), ('note', 'any'), ('path', 'string')), response='object'),
    Route('POST', '/api/local/remove', post_api_local_add, changes=True, auth='key', image_key=False, max_body=8388608, request=(('confirm', 'boolean'), ('copy', 'any'), ('creator', 'any'), ('depth', 'any'), ('folder', 'string'), ('folders', 'array'), ('image', 'any'), ('name', 'string'), ('note', 'any'), ('path', 'string')), response='object'),
    Route('POST', '/api/local/preview', post_api_local_add, changes=False, auth='key', image_key=False, max_body=1048576, request=(('confirm', 'boolean'), ('copy', 'any'), ('creator', 'any'), ('depth', 'any'), ('folder', 'string'), ('image', 'any'), ('name', 'string'), ('note', 'any'), ('path', 'string')), response='object'),
    Route('POST', '/api/local/where', post_api_local_where, changes=False, auth='key', image_key=False, max_body=65536, request=(('names', 'array'), ('path', 'string')), response='object'),
    Route('POST', '/api/local/look', post_api_local_look, changes=False, auth='key', image_key=False, max_body=65536, request=(('path', 'string'),), response='object'),
    Route('POST', '/api/local/link', post_api_local_link, changes=True, auth='key', image_key=False, max_body=65536, request=(('chosen', 'boolean'), ('creator', 'any'), ('depth', 'any'), ('group', 'any'), ('name', 'any'), ('note', 'any'), ('path', 'string')), response='object'),
    Route('POST', '/api/local/sync', post_api_local_sync, changes=True, auth='key', image_key=False, max_body=1048576, request=(('consider', 'string'), ('explorer', 'boolean'), ('folder', 'string'), ('look', 'boolean'), ('make', 'boolean')), response='object'),
    Route('POST', '/api/local/unitypackage', post_api_local_add, changes=False, auth='key', image_key=False, max_body=1048576, request=(('folder', 'string'),), response='object'),
    Route('POST', '/api/local/edit', post_api_local_add, changes=True, auth='key', image_key=False, max_body=65536, request=(('creator', 'any'), ('folder', 'string'), ('link', 'any'), ('name', 'any'), ('note', 'any')), response='object'),
    Route('POST', '/api/local/group', post_api_local_group, changes=True, auth='key', image_key=False, max_body=33554432, request=(('folders', 'array'), ('from', 'string'), ('group', 'string'), ('to', 'string')), response='object'),
    Route('POST', '/api/local/group-rename', post_api_local_group, changes=True, auth='key', image_key=False, max_body=1048576, request=(('folders', 'array'), ('from', 'string'), ('group', 'string'), ('to', 'string')), response='object'),
    Route('POST', '/api/local/drop', post_api_local_drop, changes=True, auth='key', image_key=False, max_body=6291456, request=(('action', 'string'), ('at', 'integer'), ('data', 'string'), ('files', 'array'), ('name', 'string'), ('size', 'integer'), ('token', 'string'), ('tokens', 'array')), response='object'),
    Route('POST', '/api/local/from-page', post_api_local_add, changes=True, auth='key', image_key=False, max_body=65536, request=(('folder', 'string'),), response='object'),
    Route('POST', '/api/local/picture', post_api_local_add, changes=True, auth='key', image_key=False, max_body=1048576, request=(('confirm', 'boolean'), ('copy', 'any'), ('creator', 'any'), ('depth', 'any'), ('folder', 'string'), ('image', 'any'), ('name', 'string'), ('note', 'any'), ('path', 'string')), response='object'),
    Route('POST', '/api/bblm/preview', post_api_bblm_preview, changes=False, auth='key', image_key=False, max_body=1048576, request=(('confirm', 'boolean'), ('path', 'string')), response='object'),
    Route('POST', '/api/bblm/bring-in', post_api_bblm_preview, changes=True, auth='key', image_key=False, max_body=1048576, request=(('confirm', 'boolean'), ('path', 'string')), response='object'),
    Route('POST', '/api/konoasset/preview', post_api_konoasset_preview, changes=False, auth='key', image_key=False, max_body=1048576, request=(('confirm', 'boolean'), ('path', 'string')), response='object'),
    Route('POST', '/api/konoasset/bring-in', post_api_konoasset_preview, changes=True, auth='key', image_key=False, max_body=1048576, request=(('confirm', 'boolean'), ('path', 'string')), response='object'),
]
