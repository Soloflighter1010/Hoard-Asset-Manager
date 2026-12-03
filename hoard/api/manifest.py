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
    try:
        m = am.save(folder, body.get("manifest"), replace=body.get("replace") is True)
    except ManifestError as e:
        return self._json({"error": "It doesn't check out yet.", "problems": e.problems}, 400)
    except FileExistsError:
        return self._json({"error": f"There's already an {NAME} there that you or its creator wrote.", "exists": True}, 409)
    except (ValueError, OSError) as e:
        return self._json({"error": str(e) if isinstance(e, ValueError) else f"It couldn't be saved: {e.strerror or e}."}, 500)
    self.server.forget_index()
    return self._json({"ok": True, "path": str(folder / NAME), "manifest": m})


METHODS = {"_maker_folder": _maker_folder}

_REQUEST = (("folder", "string"), ("path", "string"), ("manifest", "any"), ("replace", "boolean"))
ROUTES = [
    Route('POST', '/api/manifest/open', post_api_manifest, changes=False, auth='key', image_key=False, max_body=1048576, request=_REQUEST, response='object'),
    Route('POST', '/api/manifest/check', post_api_manifest, changes=False, auth='key', image_key=False, max_body=1048576, request=_REQUEST, response='object'),
    Route('POST', '/api/manifest/save', post_api_manifest, changes=True, auth='key', image_key=False, max_body=1048576, request=_REQUEST, response='object'),
]
