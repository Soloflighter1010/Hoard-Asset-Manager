"""The asset manifest maker in Hoard's window (ui/ManifestMaker.svelte; hoard/asset_manifest.py, docs/ASSET-MANIFEST.md):
a folder's files and the manifest already there, a draft checked as any manifest is, and saving it at the folder's
top. For a product (its place in the catalog, as Open folder takes it) or a folder you choose."""
from __future__ import annotations

import os

from .. import server as app
from ..asset_manifest import NAME, ManifestError
from .routing import Route


def _maker_folder(self, body: dict):
    """The folder the maker is for: a product's, by its place in the catalog ("folder"), or one you chose ("path",
    a full path). (the folder, None), or (None, (what's wrong, its status)). Never a link, never Hoard's own folder,
    and a hidden product's only while the hidden library is unlocked."""
    srv = self.server
    if body.get("folder"):
        if str(body["folder"]).replace("\\", "/").startswith("Local/_linked/"):   # (Hoard's promise for a folder of
            return None, ("That folder is listed where it is, and Hoard never changes anything in it. To save a "  # yours)
                          "manifest there yourself, choose Make an asset manifest… and that folder.", 400)
        target = app.open_target(srv.cfg, str(body["folder"])[:1000])
        if not target or not target.is_dir():
            return None, ("That product's folder isn't on disk anymore.", 404)
    else:
        text = str(body.get("path") or "").strip().strip('"')[:1000]
        if not text:
            return None, ("Choose the folder your asset is in.", 400)
        target = app.Path(os.path.expandvars(text)).expanduser()
        if not target.is_absolute():
            return None, ("Enter the folder's full path, such as D:\\Assets\\Cyberpunk Jacket.", 400)
        target = app.Path(os.path.normpath(target))
        if os.path.islink(target):
            return None, ("That's a shortcut (a link). Choose the folder it leads to.", 400)
        if not target.is_dir():
            return None, ("That isn't a folder on this computer.", 400)
        from ..paths import data_dir
        try:
            own = data_dir().resolve()
            if own == target.resolve() or own in target.resolve().parents:
                return None, ("That's Hoard's own folder.", 400)
        except OSError:
            return None, ("That folder can't be read.", 400)
    if self._hidden_file(target / NAME):   # (a hidden product's folder says what it is: issue #171)
        return None, ("Unlock your hidden library first.", 403)
    return target, None


def post_api_manifest(self, path, body, query):
    """POST /api/manifest/open, /api/manifest/check, /api/manifest/save: the asset manifest maker."""
    from .. import asset_manifest as am
    folder, wrong = self._maker_folder(body)
    if wrong:
        return self._json({"error": wrong[0]}, wrong[1])
    if path == "/api/manifest/open":
        try:
            listed = am.listing(folder)
        except (ValueError, OSError) as e:
            return self._json({"error": str(e) if isinstance(e, ValueError) else "That folder can't be read."}, 400)
        return self._json({"ok": True, "path": str(folder), "name": folder.name, **listed, "existing": am.already(folder)})
    if path == "/api/manifest/check":
        try:
            m, problems = am.draft(body.get("manifest"), folder)
        except (ValueError, OSError) as e:
            return self._json({"error": str(e) if isinstance(e, ValueError) else "That folder can't be read."}, 400)
        return self._json({"ok": True, "problems": problems, **({"manifest": m} if m else {})})
    rel = str(body.get("folder") or "").replace("\\", "/")
    found = self._record_of(rel) if rel else None
    from .. import local
    # (a Local product's: yours, so one that came with what you added is yours to change too)
    local_one = found is not None and found[0].path.parent == local.local_dir(app.root_dir(self.server.cfg))
    if found and not local_one and (folder / NAME).exists() and any(str(f.get("path") or "").casefold() == NAME
                                                    for f in (found[2].get("files") or {}).values()):
        return self._json({"error": f"That {NAME} came with the product: it's one of its files, so Hoard leaves it "
                                    "as it is (a check of your downloads would call it changed)."}, 409)
    try:
        m = am.save(folder, body.get("manifest"), replace=body.get("replace") is True)
    except ManifestError as e:
        return self._json({"error": "It doesn't check out yet.", "problems": e.problems}, 400)
    except FileExistsError:
        return self._json({"error": f"There's already an {NAME} there that you or its creator wrote.", "exists": True}, 409)
    except (ValueError, OSError) as e:
        return self._json({"error": str(e) if isinstance(e, ValueError) else f"It couldn't be saved: {e.strerror or e}."}, 500)
    if local_one:   # (a Local product: Hoard ready, as it's noted, and the size of its manifest)
        local.note_manifest(app.root_dir(self.server.cfg), found[1], m)
    self.server.forget_index(self.server.folders_of(lambda a: a.get("abs_folder") == str(folder)) or None)
    return self._json({"ok": True, "path": str(folder / NAME), "manifest": m})


def _record_of(self, rel: str):
    """The record a product's place in the catalog names, as (its store's records, key, record), or None: a Local
    product's, or a download's in the downloads folder or another library folder ("@1/Booth/..."). Its parts are
    taken as safe_join takes them (empty, "." and ".." ones left out), so it's the record of the folder that's saved
    in, and never one outside it."""
    from .. import libraries
    from ..downloader import Manifest
    rel = rel.replace("\\", "/")
    if rel.startswith("@"):
        found = libraries.resolve(self.server.cfg, rel)
        if not found:
            return None
        base, rest = found
    else:
        base, rest = app.root_dir(self.server.cfg), rel
    parts = "/".join(s for s in rest.split("/") if s not in ("", ".", "..")).split("/", 1)
    if len(parts) != 2 or not (base / parts[0] / "_manifest.json").is_file():
        return None
    records = Manifest(base / parts[0])
    for key, rec in records.assets.items():
        if rec.get("folder") == parts[1]:
            return records, key, rec
    return None


METHODS = {"_maker_folder": _maker_folder, "_record_of": _record_of}

_REQUEST = (("folder", "string"), ("path", "string"), ("manifest", "any"), ("replace", "boolean"))
ROUTES = [
    Route('POST', '/api/manifest/open', post_api_manifest, changes=False, auth='key', image_key=False, max_body=1048576, request=_REQUEST, response='object'),
    Route('POST', '/api/manifest/check', post_api_manifest, changes=False, auth='key', image_key=False, max_body=1048576, request=_REQUEST, response='object'),
    Route('POST', '/api/manifest/save', post_api_manifest, changes=True, auth='key', image_key=False, max_body=1048576, request=_REQUEST, response='object'),
]
