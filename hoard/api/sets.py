"""Sets endpoints and their domain helpers.

The server module is the service facade during this extraction: explicit app.*
references keep dependency overrides working while HTTP plumbing stays in server.
"""
from __future__ import annotations

from .. import server as app
from .routing import Route


def _sets_view(self) -> dict:
    """Every set, for the Sets tab: each product with what it is here: in your library (owned), downloaded (its
    download's id), or neither (where to buy it), with a picture to show for it. Hidden products are left out
    while the hidden library is locked."""
    srv = self.server
    marks, unlocked = app.MarkStore().view(), self._unlocked()
    hidden = set() if unlocked else set(marks["hidden"])
    lib, key_of = {}, app.key_resolver()
    for i in srv.lib.snapshot()[0]:
        lib.setdefault(key_of(i["store"], i["name"], i.get("id")), i)
    dl = {}
    for a in srv.index(stale_ok=True)["assets"]:
        dl.setdefault(a["tag_key"], a)
    from .. import adult
    mine = app.TagStore().load()["items"]
    out, left_out = [], False
    kept = app.sets.SetStore().view()   # (looked in, not changed)
    targets = kept.get("targets") or {}   # (the target prices you set on wishlists' products: issue #457)
    for s in kept["sets"]:
        known, rows = s.get("products") or {}, []
        for n, key in enumerate(s["items"]):
            if key in hidden:
                left_out = True
                continue
            i, a, p = lib.get(key), dl.get(key), known.get(key) or {}
            placeholder = (s.get("placeholders") or {}).get(key)
            if placeholder:
                i, a, p = None, None, {"store": "local", "name": placeholder}
            store = (i or {}).get("store") or p.get("store") or (str(a["store"]).lower() if a else "")
            if i and i.get("thumbnail"):
                pic = "/thumb/" + app.quote(i["key"], safe=":")
            elif a and a.get("thumb"):
                pic = "/files/" + app.quote(a["thumb"]) + (f"?v={a['thumb_v']}" if a.get("thumb_v") else "")
            elif p.get("own_picture") and (app.sets.pictures_dir() / f"{s['id']}-{p['own_picture']}").is_file():
                # (the picture you chose for one you filled in; not one a set brought from a file without it)
                pic = f"/setcover/{s['id']}/{p['own_picture']}"
            elif p.get("thumbnail"):   # (with the product it's for: a place in the list is another's once one goes)
                pic = f"/setpic/{s['id']}/{n}?p={app.pic_for(key)}"
            else:
                pic = None
            mark = ("removed" if key in marks["removed"] else "hidden" if key in marks["hidden"]
                    else "archived" if key in marks["archived"] else None)
            rows.append({"key": key, "store": store,
                         "name": (i or a or p).get("name") or key.split(":", 1)[-1],
                         "creator": (i or a or p).get("creator") or "",
                         "url": (i or {}).get("url") or p.get("url") or (a or {}).get("url"),
                         "pic": pic, "owned": bool(i), "lib": (i or {}).get("key"), "download": a["id"] if a else None,
                         "local": store == "local", "placeholder": bool(placeholder), "mark": mark,
                         # for adults (hoard/adult.py): as its store, tags or you say, or whoever shared the set
                         "adult": bool(adult.why(key, name=(i or a or p).get("name") or "", marks=marks,
                                                 tags=[*((i or {}).get("store_tags") or []), *mine.get(key, [])],
                                                 flagged=(i or {}).get("adult") is True or p.get("adult") is True)),
                         "tags": p.get("store_tags") or [],   # its creator's tags, remembered or shared (issue #469)
                         **({"bookmark": True} if p.get("bookmark") and not i else {}),   # (filled in by you)
                         **{k: p[k] for k in ("price", "was", "dropped", "elsewhere") if p.get(k)},   # on a wishlist: what
                         # it costs, and its page elsewhere; and the target price you set on it (issue #457)
                         **({"target": targets[key]} if s.get("kind") == "wishlist" and key in targets else {})})
        if s.get("kind") == "wishlist":   # suggested tags, from words its products' names share, to narrow it down
            block = {str(w).lower() for w in (srv.cfg.get("tags") or {}).get("blocklist", [])}
            for row, words in zip(rows, app.common_words([r["name"] for r in rows], 2, 0.5, block)):
                row["words"] = sorted(words)
        out.append({"id": s["id"], "name": s["name"], "note": s.get("note", ""), "dependencies": s.get("dependencies", []), "photos": s.get("photos", []),
                    # where its products are on its photos (issue #346), only those shown
                    "marks": {u: [m for m in ms if m[0] not in hidden] for u, ms in (s.get("marks") or {}).items()},
                    "photo_p": [app.pic_for(u) for u in s.get("photos", [])],   # (each photo's address mark: /setphoto)
                    "cover": f"/setcover/{s['id']}/{s['picture']}" if app.sets.picture_file(s) else None,
                    "short": (s.get("short") or {}).get("expires"), "short_ended": s.get("short_ended"),
                    "items": rows, "from_link": s.get("from_link") is True, "priced": s.get("priced"),
                    "adult": any(r["adult"] for r in rows),   # an Adult set, while any product in it is (issue #337)
                    **({"kind": "wishlist", "source": s.get("source"), "read": s.get("read")} if s.get("kind") == "wishlist" else {})})
    return {"sets": out, "hidden_left_out": left_out, "viewer": app.sets.VIEWER, "photo_hosts": list(app.sets.PHOTO_HOSTS),
            "booth_listed": booth_listed(srv)}


def booth_listed(srv) -> bool:
    """Whether Hoard knows what's in your Booth library, free downloads included: read whole from Booth in your sign-in
    (not only the start of it, by a quick refresh), and not left out in Settings. Only then is a product you have the files of, and it doesn't list, one to add to it."""
    info = srv.lib.snapshot()[1].get("booth") or {}
    return bool(info.get("updated")) and info.get("source") == "refresh" and not info.get("partial") and srv.cfg["booth"].get("include_free", True) is not False


def _save_set_json(cfg: dict, doc: dict) -> dict:
    """An exported set, written by Hoard itself (issue #405: Hoard's window turns away a page's downloads, so the page
    can't save it), as a file named after the set in Exported sets, in the folder for editable copies, beside Unity
    packages, never over another file; then shown there. Raises ValueError, in words for the page."""
    import json
    import os
    from ..downloader import EXPORTED_SETS, edits_root
    from ..safety import safe_name, write_file_safely
    out_dir = edits_root(cfg, app.root_dir(cfg)) / EXPORTED_SETS   # (ValueError: it's inside a library folder)
    base = safe_name(str((doc.get("set") or {}).get("name") or "Set"), 120)   # (CON, NUL and the like made safe too)
    try:
        out_dir.mkdir(parents=True, exist_ok=True)
        for n in range(1, 1000):   # a new name taken at once, so two exports at the same moment never share one
            out = out_dir / (f"{base}.json" if n == 1 else f"{base} ({n}).json")
            try:
                os.close(os.open(out, os.O_CREAT | os.O_EXCL | os.O_WRONLY, 0o644))
                break
            except FileExistsError:
                continue
        else:
            raise ValueError("There are too many exports of this set in Exported sets. Move some out and try again.")
        try:
            write_file_safely(out, json.dumps(doc, ensure_ascii=False, indent=2), root=out_dir)
        except OSError:
            out.unlink(missing_ok=True)   # (the empty file kept for it goes)
            raise
    except OSError as e:
        raise ValueError(f"The file couldn't be written: {e.strerror or e}.") from None
    try:
        app.reveal(out)
    except OSError:
        pass   # (it's written: the answer says where)
    return {"saved": out.name, "where": str(out_dir)}


def _add_links(self, sid: str, links, later: bool = False):
    """Products added to a wishlist by their store links (at most 30 a request: the page sends a long list in turns,
    saying how far it's got): each one's public page read (wishlists.from_product_page), at its store's pace
    (wishlists.pace_store), what was added and what wasn't, and why. One its store refused to Hoard's plain request is
    read in Hoard's browser instead, as a task; later: not yet, only said ({"refused": true}), for the page to ask
    for them all at the end (_read_in_browser). A set is made from what's in your library, so it isn't added to by
    link (issue #208)."""
    from .. import wishlists
    if not isinstance(links, list) or not links:
        return self._json({"error": "Paste a product's link."}, 400)
    found = next((x for x in app.sets.SetStore().load()["sets"] if x["id"] == sid), None)
    if not found:
        return self._json({"error": "That set isn't there anymore."}, 404)
    if found.get("kind") != "wishlist":
        return self._json({"error": "Products are added by link to wishlists. A set is made from what's in your library."}, 400)
    got, said, refused = [], [], []
    have = {p.get("url"): (k, p) for k, p in (found.get("products") or {}).items() if isinstance(p, dict)}   # (its own)
    delay = max(1.0, float(self.server.cfg.get("request_delay", 1.0) or 0))
    for link in [wishlists.pasted_link(str(x)[:2000]) for x in links[:30]]:   # (pasted without https://: #478)
        try:
            p = wishlists.bookmark_of(link)   # (a store whose pages Hoard doesn't read: kept as a link, for you
            if p:                             # to fill in from its page)
                if p["url"] in have:   # (on it already: what you filled in stays)
                    said.append({"link": link[:200], "added": have[p["url"]][1].get("name") or p["name"], "bookmark": True})
                    continue
                key = app.tag_key(p["store"], p["name"], p.get("id"))
                if key in found.get("items", []) or any(app.tag_key(x["store"], x["name"], x.get("id")) == key for x in got):
                    p["name"] = f"{p['name']} by {p['creator']}" if p.get("creator") else p["name"]   # (another's of that
                    # name: a key leaves out what's in brackets, so it's said in words)
                have[p["url"]] = (None, p)
                got.append(p)
                said.append({"link": link[:200], "added": p["name"], "bookmark": True})
                continue
            wishlists.pace_store(link, delay)
            p = wishlists.from_product_page(link, app.read_store_page)
        except wishlists.PageRefused:   # (issue #387: read in Hoard's browser for the store instead, as a task)
            refused.append(link)
            continue
        except wishlists.LinkError as e:
            said.append({"link": link[:200], "error": str(e)})
            continue
        got.append(p)
        said.append({"link": link[:200], "added": p["name"]})
    try:
        if got:
            app.sets.SetStore().add_products(sid, got)
            self.server.keep_set_pictures([sid])   # (issue #471: kept for offline use)
    except ValueError as e:
        return self._json({"error": str(e)}, 400)
    if later:
        said += [{"link": x, "refused": True} for x in refused]   # (whole: the page sends them back to be read)
        job = None
    else:
        browser, job = self._browser_reads(sid, refused)
        said += browser
    if got:   # (a turn that added nothing changes nothing for Unity: a long list is many turns)
        self.server.catalog_soon()
    return self._json({"ok": True, "links": said, **({"job": job} if job else {})})


def _browser_reads(self, sid: str, links: list[str]):
    """Links whose store refused them to Hoard's plain request, each store's read in Hoard's browser for that store,
    a task each (jobs.py's "links": a check in its window waits for you). (What's said of each, the task started.)"""
    from .. import wishlists
    by_store: dict[str, list[str]] = {}
    for link in links:
        try:
            store = wishlists.product_page_link(link)[0]
        except wishlists.LinkError:
            continue
        if store in wishlists.BROWSER_READ:
            by_store.setdefault(store, []).append(link)
    said, job = [], None
    for store, theirs in by_store.items():
        started = self.server.jobs.start("links", [store], local={"set": sid, "links": theirs[:200]})
        job = job or started
        said += [{"link": x[:200], **({"browser": True} if started and n < 200 else
                                      {"error": "Too much is waiting to be read in Hoard's browser right now. Try again later"})}
                 for n, x in enumerate(theirs)]
    return said, job


def _read_in_browser(self, sid: str, links):
    """POST /api/sets {"action": "read-in-browser"}: the links Add products by link's turns were refused (later), read
    in Hoard's browser now, a task for each store."""
    from .. import wishlists
    if not isinstance(links, list) or not links:
        return self._json({"error": "Paste a product's link."}, 400)
    found = next((x for x in app.sets.SetStore().load()["sets"] if x["id"] == sid), None)
    if not found or found.get("kind") != "wishlist":
        return self._json({"error": "That wishlist isn't there anymore."}, 404)
    said, job = self._browser_reads(sid, [wishlists.pasted_link(str(x)[:2000]) for x in links[:400]])
    return self._json({"ok": True, "links": said, **({"job": job} if job else {})})


def _set_code(self, sid: str):
    """A set and its share code: (set, code, how many products are in it), or a Response saying why not. Hidden
    products and your own (Local) are never in one."""
    s = next((x for x in app.sets.SetStore().load()["sets"] if x["id"] == sid), None)
    if s is None:
        return self._json({"error": "That set isn't there anymore."}, 400)
    hidden = app.MarkStore().keys("hidden")
    code, count = app.sets.share_code({**s, "items": [k for k in s["items"] if k not in hidden]}, self._product_details())
    if not count:
        return self._json({"error": "There's nothing in this set to share, because your own products (Local) and "
                                    "hidden ones stay on this computer."}, 400)
    return s, code, count


@staticmethod
def _short_view(rec: dict | None, code: str) -> dict | None:
    """What the share dialog shows of a set's short link: its link and code, when it runs out, and whether the set
    has changed since."""
    if not rec:
        return None
    short = app.shortlinks.code(rec["id"], rec["key"])
    return {"link": app.sets.share_link(short), "code": short, "expires": rec["expires"],
            "changed": rec["made"] != app.sets.code_mark(code), "days": app.shortlinks.LIFETIME_DAYS}


def _share_set(self, sid: str):
    """A set's share code (hoard/sets.py), for the page to lock for its short link, and that link, if it has one.
    The code's own long link isn't offered: a set is shared only by a short link (issue #162)."""
    got = self._set_code(sid)
    if not isinstance(got, tuple):
        return got
    s, code, count = got
    fits, more = app.shortlinks.fits(code), {}
    if not fits:
        try:
            more = {"parts": len(self._share_parts(s))}
        except ValueError as e:   # a product too big on its own: no split makes it fit, so say so (issue #178)
            more = {"parts": 0, "why": str(e)}
    return self._json({"ok": True, "code": code, "count": count,
                       "left_out": len(s["items"]) - count, "short": self._short_view(s.get("short"), code),
                       "short_days": app.shortlinks.LIFETIME_DAYS, "fits": fits, **more})


def _share_parts(self, s: dict) -> list[list[str]]:
    """A set's products in parts that each fit a short link (sets.share_parts), hidden ones left out of the
    sizes, as they're left out of what's shared."""
    return app.sets.share_parts(s, self._product_details(), leave_out=app.MarkStore().keys("hidden"))


def _split_set(self, sid: str):
    """Split into...: a set too big for one short link, as new sets that each fit (sets.SetStore.split). The set
    stays as it is."""
    try:   # (its parts worked out under the sets' lock, from what it holds then: issue #179)
        data = app.sets.SetStore().split(sid, self._share_parts)
    except ValueError as e:
        return self._json({"error": str(e)}, 400)
    self.server.catalog_soon()   # (Unity's Import set)
    names = {x["id"]: x["name"] for x in data["sets"]}
    return self._json({"ok": True, "made": data["made"], "names": [names[i] for i in data["made"]]})


def _shorten_set(self, body: dict):
    """Make a set's short link, or update the set behind the one it has (hoard/shortlinks.py): {"id", "code" (the
    code the page locked: it has to be the set's code now), "key" (what it locked it with), "data" (the locked
    set)}. A set with a short link keeps it, with its key: the page locks the set with that key again."""
    sid = str(body.get("id", ""))
    got = self._set_code(sid)
    if not isinstance(got, tuple):
        return got
    s, code, _ = got
    if body.get("code") != code:
        return self._json({"error": "The set changed while it was being shared. Try again."}, 409)
    key, data, old = body.get("key"), body.get("data"), s.get("short")
    if not isinstance(key, str) or not app.shortlinks.KEY.fullmatch(key):
        return self._json({"error": "That short link can't be kept."}, 400)
    rec = None
    try:
        if old and old["key"] == key:
            try:
                rec = {**old, "expires": app.shortlinks.replace(old["id"], old["token"], data)}
            except app.shortlinks.Gone:
                pass   # (it ran out on the server first: a new one, with the same key)
        if rec is None:
            made = app.shortlinks.make(data)
            rec = {"id": made["id"], "key": key, "token": made["token"], "expires": made["expires"]}
    except app.shortlinks.ShortLinkError as e:
        return self._json({"error": str(e)}, 502)
    rec["made"] = app.sets.code_mark(code)
    try:
        app.sets.SetStore().set_short(sid, rec)
    except ValueError as e:   # (the set was deleted meanwhile: its new link goes too)
        try:
            app.shortlinks.delete(rec["id"], rec["token"])
        except app.shortlinks.ShortLinkError:
            pass
        return self._json({"error": str(e)}, 400)
    if old and old["id"] != rec["id"]:   # (a key that wasn't its link's: the old link goes)
        try:
            app.shortlinks.delete(old["id"], old["token"])
        except app.shortlinks.ShortLinkError:
            pass
    return self._json({"ok": True, "short": self._short_view(rec, code)})


def _unshorten_set(self, sid: str):
    """Delete a set's short link now: from the server, then from the set."""
    s = next((x for x in app.sets.SetStore().load()["sets"] if x["id"] == sid), None)
    if s is None:
        return self._json({"error": "That set isn't there anymore."}, 400)
    if s.get("short"):
        try:
            app.shortlinks.delete(s["short"]["id"], s["short"]["token"])
        except app.shortlinks.ShortLinkError as e:
            return self._json({"error": str(e)}, 502)
        try:
            app.sets.SetStore().set_short(sid, None)
        except ValueError:   # (the set was deleted meanwhile: its link is gone either way)
            pass
    return self._json({"ok": True})


def get_api_sets(self, path, body, query):
    """GET /api/sets. the Sets tab: every set, each product as it is here (hoard/sets.py)"""
    srv = self.server
    u = app.urlparse(self.path)
    srv.keep_set_pictures_once()   # (issue #471: every list's pictures kept for offline use, once a run)
    return self._json(self._sets_view(), compress=True)


def get_setpic(self, path, body, query):
    """GET /setpic/*. a set's product's picture, from its store, when it isn't in your library"""
    srv = self.server
    u = app.urlparse(self.path)
    sid, _, n = path[len("/setpic/"):].partition("/")
    s = next((x for x in app.sets.SetStore().view()["sets"] if x["id"] == sid), None)
    key = s["items"][int(n)] if s and n.isdigit() and int(n) < len(s["items"]) else None
    if key and app.parse_qs(u.query).get("p", [""])[0] != app.pic_for(key):
        key = None   # an address from before a product was taken out: that place is another product's now
    p = (s.get("products") or {}).get(key) if key else None
    hidden = key in app.MarkStore().keys("hidden") and not self._unlocked()
    url = app.sets.product_picture(p["store"], p.get("thumbnail")) if p and not hidden else None
    got = app.fetch_picture(url, app.STORES[p["store"]]["referer"]) if url and p["store"] in app.STORES else None
    if not got:
        return self._send(404, b"Not found", "text/plain")
    return self._send(200, got[0], got[1], {"Cache-Control": "max-age=86400"})


def get_setphoto(self, path, body, query):
    """GET /setphoto/*. one of a set's photos (/setphoto/<set id>/<n>?p=<its address' mark>), fetched from its photo
    site once and kept, for its page to show it with what's marked on it (issue #346): Hoard's pages load pictures only
    from Hoard. Only a set's own photos, on the photo sites a set allows (sets.photo_url), are fetched."""
    srv = self.server
    u = app.urlparse(self.path)
    sid, _, n = path[len("/setphoto/"):].partition("/")
    s = next((x for x in app.sets.SetStore().view()["sets"] if x["id"] == sid), None)
    photos = (s or {}).get("photos") or []
    url = app.sets.photo_url(photos[int(n)]) if n.isdigit() and int(n) < len(photos) else None
    if url and app.parse_qs(u.query).get("p", [""])[0] != app.pic_for(url):
        url = None   # an address from before the photos changed: that place is another photo's now
    # (only from the photo sites a set may use, a redirect too: never wherever a site sends it)
    got = app.fetch_picture(url, f"https://{app.urlparse(url).hostname}/", hosts=app.sets.PHOTO_HOSTS) if url else None
    if not got:
        return self._send(404, b"Not found", "text/plain")
    return self._send(200, got[0], got[1], {"Cache-Control": "max-age=86400"})


def get_setcover(self, path, body, query):
    """GET /setcover/*. the picture you chose for a set's tile, or for one of a wishlist's products (Fill in)"""
    srv = self.server
    u = app.urlparse(self.path)
    sid, _, name = path[len("/setcover/"):].partition("/")
    s = next((x for x in app.sets.SetStore().view()["sets"] if x["id"] == sid), None)
    f = app.sets.picture_file(s) if s and s.get("picture") == name else app.sets.own_picture_file(s, name) if s else None
    try:
        data = f.read_bytes() if f else None
    except OSError:
        data = None
    if not data:
        return self._send(404, b"Not found", "text/plain")
    return self._send(200, data, app.SERVED_IMAGE_TYPES["." + name.rsplit(".", 1)[1]],
                      {"Cache-Control": "max-age=86400"})


def post_api_sets(self, path, body, query):
    """POST /api/sets. the Sets tab, Library and Downloads: your sets (hoard/sets.py)"""
    srv = self.server
    u = app.urlparse(self.path)
    if body.get("action") in ("add", "remove", "create") and not self._unlocked():
        hidden = app.MarkStore().keys("hidden")   # a hidden product isn't added or taken out while it's locked
        body = {**body, "items": [k for k in body.get("items") or [] if k not in hidden]}
    if body.get("action") == "photos" and isinstance(body.get("photos"), list):   # a photo site's page: its picture
        try:
            body = {**body, "photos": [app.sets.photo_from_page(u, app.read_photo_page) if app.sets.photo_page(u) else u
                                       for u in body["photos"][:app.sets.MAX_PHOTOS + 1]]}
        except ValueError as e:
            return self._json({"error": str(e)}, 400)
    if body.get("action") == "price-target":   # issue #457: a wishlist product's target price, or none (no amount)
        amount, key = body.get("amount"), str(body.get("key") or "")
        if amount is not None and (isinstance(amount, bool) or not isinstance(amount, (int, float))):
            return self._json({"error": "Type a price above 0."}, 400)
        if not self._unlocked() and key in app.MarkStore().keys("hidden"):   # (the page never had it while locked)
            return self._json({"error": "That product isn't on a wishlist any more."}, 400)
        try:
            app.sets.SetStore().set_target(key, amount)
        except ValueError as e:
            return self._json({"error": str(e)}, 400)
        return self._json({"ok": True})
    if body.get("action") == "add-links":   # Add products by link: each product's public page, read
        return self._add_links(str(body.get("id", "")), body.get("links"), later=body.get("later") is True)
    if body.get("action") == "read-in-browser":   # the links Add products by link's batches were refused, all at once
        return self._read_in_browser(str(body.get("id", "")), body.get("links"))
    if body.get("action") == "share":
        return self._share_set(str(body.get("id", "")))
    if body.get("action") == "split":   # too big for one short link: sets of it that each fit
        return self._split_set(str(body.get("id", "")))
    if body.get("action") == "short":   # Make a short link, or update the one it has
        return self._shorten_set(body)
    if body.get("action") == "unshort":
        return self._unshorten_set(str(body.get("id", "")))
    if body.get("action") == "open-short":   # Add a shared set, from a short link: the page unlocks it
        try:
            return self._json({"ok": True, **app.shortlinks.fetch(body.get("short"))})
        except app.shortlinks.ShortLinkError as e:
            return self._json({"error": str(e)}, 404 if isinstance(e, app.shortlinks.Gone) else 502)
    if body.get("action") in ("export-json", "import-json"):
        try:
            store = app.sets.SetStore()
            if body["action"] == "export-json":
                hidden = app.MarkStore().keys("hidden") if not self._unlocked() else frozenset()
                doc = store.export_json(str(body.get("id", "")), hidden)
                return self._json({"ok": True, "file": doc, **_save_set_json(srv.cfg, doc)})
            data = store.import_json(body.get("file"))
        except ValueError as e:
            return self._json({"error": str(e)}, 400)
        srv.catalog_soon()
        srv.keep_set_pictures([data["made"]])   # (issue #471: its products' pictures, kept for offline use)
        made = next(x for x in data["sets"] if x["id"] == data["made"])   # (what came in, for the page: issue #470)
        return self._json({"ok": True, "made": data["made"],
                           "imported": {"name": made["name"], "items": len(made["items"]), "left_out": 0}})
    gone = None
    if body.get("action") == "delete":   # its short link goes with it, once the set has
        gone = next((x for x in app.sets.SetStore().load()["sets"] if x["id"] == body.get("id")), None)
    try:
        # a hidden product's mark on a photo stays while the hidden library is locked: the page never had it (#346)
        kept = app.MarkStore().keys("hidden") if body.get("action") == "marks" and not self._unlocked() else frozenset()
        data = app.sets.SetStore().change(body, self._product_details(), kept=set(kept))
    except ValueError as e:
        return self._json({"error": str(e)}, 400)
    except OSError as e:   # (a set's picture that couldn't be saved)
        return self._json({"error": f"Couldn't save that: {e.strerror or e}."}, 500)
    kept_short = None
    if gone and gone.get("short"):   # (if the share server can be reached)
        try:
            app.shortlinks.delete(gone["short"]["id"], gone["short"]["token"])
        except app.shortlinks.ShortLinkError:
            kept_short = gone["short"]["expires"]   # (it runs out by itself)
    if data.get("renamed"):   # (Fill in gave a product a new name: your tags and marks of it go with it)
        for kept in (app.TagStore(), app.MarkStore()):
            kept.rekey(*data["renamed"])
    srv.catalog_soon()   # (Unity's Import set)
    if body.get("action") == "import" and data.get("made"):   # (issue #471: its products' pictures, kept for offline use)
        srv.keep_set_pictures([data["made"]])
    return self._json({"ok": True, "made": data.get("made"), **({"kept_short": kept_short} if kept_short else {}),
                       **({"imported": data["imported"]} if data.get("imported") else {})})


def post_api_wishlists_read(self, path, body, query):
    """POST /api/wishlists/read. Read wishlists: each chosen store's, in its signed-in window (wishlists.py)"""
    srv = self.server
    u = app.urlparse(self.path)
    if not app.feature_on(srv.cfg, "wishlists"):   # (turned off in Settings, Features: issue #422)
        return self._json({"error": "Wishlists are turned off in Settings, under Features."}, 409)
    stores = [x for x in body.get("stores") or [] if x in app.wishlists.READERS] if isinstance(body.get("stores"), list) else []
    if not stores:
        return self._json({"error": "Choose the stores to read your wishlists from."}, 400)
    one = body.get("list")   # a quick refresh of one wishlist (issue #331): its store and its list's name on it
    if one is not None:
        if not isinstance(one, str) or not one.strip() or len(one) > 60 or len(stores) != 1:
            return self._json({"error": "Choose one wishlist to refresh."}, 400)
        started = srv.jobs.start("quick-wishlist", stores, only=app.wishlists.clean_text(one, 60))
        return self._json({"ok": bool(started), "started": started}, 202 if started else 409)
    started = srv.jobs.start("wishlists", stores)
    return self._json({"ok": bool(started), "started": started}, 202 if started else 409)


def post_api_wishlists_import(self, path, body, query):
    """POST /api/wishlists/import. wishlist pages saved from your own browser, read offline"""
    srv = self.server
    u = app.urlparse(self.path)
    return self._import_wishlists(body)



def get_api_wishlists_rates(self, path, body, query):
    """Serve public reference rates for optional wishlist price estimates."""
    from .. import exchange
    try:
        return self._json(exchange.latest())
    except ValueError as e:
        return self._json({"error": str(e)}, 503)


PRICE_PAGES = 30          # a set's products priced from their pages at most, each time (issue #384)
PRICE_EVERY = 24 * 3600   # a set's prices are read again at most once a day
_pricing: set = set()     # the sets being priced now (one reader each)


def _read_prices(sid: str, todo: list, keep: bool = False) -> None:
    """Issue #384: each (product key, public page) of a set read for its price, as Add products by link reads a page
    (wishlists.from_product_page: public, no sign-in, only the store's own site), a second apart, then kept."""
    import time as _time
    from .. import wishlists
    from ..common import pause
    prices, details = {}, {}
    try:
        for n, (key, page) in enumerate(todo):
            if n:
                pause(1.0)
            try:
                got = wishlists.from_product_page(page, app.read_store_page)
            except Exception as e:   # (one page that can't be read is left without a price)
                print(f"Couldn't read the price of a product in a set: {type(e).__name__}", flush=True)
                continue
            prices[key] = got.get("price")
            details[key] = {"thumbnail": got.get("thumbnail"), "creator": got.get("creator")}   # (what it lacks: #379)
        app.sets.SetStore().put_prices(sid, prices, _time.strftime("%Y-%m-%dT%H:%M:%SZ", _time.gmtime()), details)
        if keep:   # (a picture its page gave a product that lacked one, kept for offline use: issue #471)
            app.sets.cache_pictures([sid])
    finally:
        _pricing.discard(sid)


def post_api_sets_prices(self, path, body, query):
    """POST /api/sets/prices {id}: issue #384. The prices of a set's products you don't own, read from their public
    pages in the background (PRICE_PAGES at most), at most once a PRICE_EVERY. A product on a store Hoard no longer
    reaches (Jinxxy: stores/policy.py) keeps its link, as a bookmark, but its price is never read. {"started": bool}."""
    import calendar
    import time as _time
    from ..stores.policy import online
    sid = body.get("id")
    s = next((x for x in app.sets.SetStore().load()["sets"] if x["id"] == sid), None) if isinstance(sid, str) else None
    if s is None or s.get("kind") == "wishlist" or sid in _pricing:
        return self._json({"started": False})
    try:
        when = calendar.timegm(_time.strptime(s["priced"], "%Y-%m-%dT%H:%M:%SZ")) if s.get("priced") else 0
    except ValueError:   # (a date that isn't one: read again)
        when = 0
    if _time.time() - when < PRICE_EVERY:
        return self._json({"started": False})
    key_of = app.key_resolver()
    owned = {key_of(i["store"], i["name"], i.get("id")) for i in self.server.lib.snapshot()[0]}
    known = s.get("products") or {}
    todo = [(k, known[k]["url"]) for k in s["items"]
            if k not in owned and known.get(k, {}).get("url") and known[k]["store"] in app.STORES
            and online(known[k]["store"])][:PRICE_PAGES]
    if not todo:
        return self._json({"started": False})
    _pricing.add(sid)
    try:   # (beside whatever runs, not maintenance that waits for it to end: issue #403)
        self.server.start_beside("Reading prices", _read_prices, sid, todo, bool(self.server.cfg.get("offline_images", True)))
    except Exception:
        _pricing.discard(sid)
        raise
    return self._json({"started": True})


def free_to_get(row: dict, adult_shown: bool, listed: bool = False) -> bool:
    """Whether a wishlist's product is one Get the free ones takes (row: _sets_view's): on Booth, costing nothing (or
    from nothing: a free variation beside paid ones, whose free files alone are on its page), not in your library, not
    a placeholder or a bookmark, not one you removed or hid, and for adults only while those are shown (Features). One
    downloaded already is taken only when Hoard knows your Booth library hasn't got it (listed: booth_listed), to be
    added there, its files not downloaded again. shared.js's freeToGet says the same, for the page's buttons."""
    price = row.get("price") if isinstance(row.get("price"), dict) else None
    amount = price.get("amount") if price else None
    return (row.get("store") == "booth" and not row.get("owned") and (listed or row.get("download") is None)
            and not row.get("placeholder") and not row.get("bookmark") and row.get("mark") not in ("removed", "hidden")
            and isinstance(amount, (int, float)) and not isinstance(amount, bool) and amount == 0
            and (adult_shown or not row.get("adult")))


def post_api_wishlists_free(self, path, body, query):
    """POST /api/wishlists/free {id, keys}: Get the free ones. A wishlist's free products on Booth (free_to_get; keys:
    some of them, else every one), each one's free files downloaded from its own page in Hoard's browser for Booth,
    which is what puts a free item in your Booth library; then Booth is read again (jobs.py's "free"). Only Booth's own
    item pages, at most FREE_MOST at once. {"ok", "started": "started"/"queued", "count"} or {"error"}."""
    import re
    from .. import wishlists
    from ..config import feature_on
    from ..jobs import FREE_MOST
    sid = body.get("id")
    shows = self._sets_view()
    view = next((v for v in shows["sets"] if v.get("id") == sid), None) if isinstance(sid, str) else None
    if view is None or view.get("kind") != "wishlist":
        return self._json({"error": "That wishlist isn't here any more."}, 404)
    asked = body.get("keys")
    asked = {k for k in asked[:FREE_MOST * 5] if isinstance(k, str)} if isinstance(asked, list) else None
    shown = feature_on(self.server.cfg, "adult")
    kept = next((x for x in app.sets.SetStore().load()["sets"] if x["id"] == sid), {}).get("products") or {}
    products = []
    for row in view["items"]:
        if (asked is not None and row["key"] not in asked) or not free_to_get(row, shown, shows["booth_listed"]):
            continue
        try:
            store, page = wishlists.product_page_link(row.get("url") or "")
        except wishlists.LinkError:
            continue
        m = re.fullmatch(r"(?:/[a-z]{2}(?:-[a-z]{2,4})?)?/items/(\d{1,12})/?", wishlists.urlparse(page).path)
        if store != "booth" or not m:   # (a Booth item's own page, nothing else: booth.pm or a shop's on it)
            continue
        thumb = (kept.get(row["key"]) or {}).get("thumbnail")
        products.append({"id": m.group(1), "name": str(row.get("name") or "")[:300], "creator": str(row.get("creator") or "")[:200],
                         "url": page, "thumbnail": thumb if isinstance(thumb, str) else ""})
    if not products:
        return self._json({"error": "Nothing on this wishlist is free to get from Booth now: each free one is in "
                                    "your library or downloaded already."}, 400)
    started = self.server.jobs.start("free", ["booth"], local={"set": sid, "products": products[:FREE_MOST]})
    if not started:
        return self._json({"error": "That's already waiting its turn in Tasks (or the queue is full)."}, 409)
    return self._json({"ok": True, "started": started, "count": min(len(products), FREE_MOST)})


METHODS = {'_sets_view': _sets_view, '_add_links': _add_links, '_browser_reads': _browser_reads, '_read_in_browser': _read_in_browser, '_set_code': _set_code, '_short_view': _short_view, '_share_set': _share_set, '_share_parts': _share_parts, '_split_set': _split_set, '_shorten_set': _shorten_set, '_unshorten_set': _unshorten_set}

ROUTES = [
    Route('GET', '/api/wishlists/rates', get_api_wishlists_rates, changes=False, auth='key', image_key=False, max_body=1048576, request=(), response='object'),
    Route('GET', '/api/sets', get_api_sets, changes=False, auth='key', image_key=False, max_body=1048576, request=(), response='object'),
    Route('GET', '/setpic/*', get_setpic, changes=False, auth='key', image_key=True, max_body=1048576, request=(), response='application/octet-stream'),
    Route('GET', '/setphoto/*', get_setphoto, changes=False, auth='key', image_key=True, max_body=1048576, request=(), response='application/octet-stream'),
    Route('GET', '/setcover/*', get_setcover, changes=False, auth='key', image_key=True, max_body=1048576, request=(), response='application/octet-stream'),
    Route('POST', '/api/sets', post_api_sets, changes=True, auth='key', image_key=False, max_body=16777216, request=(('target', 'string'), ('dependencies', 'array'), ('file', 'object'), ('action', 'string'), ('amount', 'number'), ('code', 'string'), ('data', 'string'), ('id', 'string'), ('items', 'array'), ('key', 'string'), ('later', 'boolean'), ('links', 'array'), ('marks', 'array'), ('photo', 'string'), ('photos', 'array'), ('short', 'string')), response='object'),
    Route('POST', '/api/sets/prices', post_api_sets_prices, changes=True, auth='key', image_key=False, max_body=1048576, request=(('id', 'string'),), response='object'),
    Route('POST', '/api/wishlists/free', post_api_wishlists_free, changes=True, auth='key', image_key=False, max_body=1048576, request=(('id', 'string'), ('keys', 'array')), response='object'),
    Route('POST', '/api/wishlists/read', post_api_wishlists_read, changes=True, auth='key', image_key=False, max_body=1048576, request=(('stores', 'array'), ('list', 'string')), response='object'),
    Route('POST', '/api/wishlists/import', post_api_wishlists_import, changes=True, auth='key', image_key=False, max_body=83886080, request=(('files', 'array'),), response='object'),
]
