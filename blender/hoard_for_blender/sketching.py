"""Pictures of what's in your Unity projects. A package keeps Unity's own picture of each file, but a project has none that can be read,
so its prefabs, models and materials are drawn here, once each, as they come into sight.

Another Blender draws them, with no window, at a lower priority: it reads the project as this one does, brings each file in as Import
would, and draws it on its own (drawing.py). This file is both sides of it: asked by the panel, and run by that other Blender. The project is
only read. The pictures are kept in the add-on's own folder, so each is drawn again only when its file changes.
"""
from __future__ import annotations

import hashlib
import importlib.util
import json
import os
import shutil
import subprocess
import sys
import tempfile
import time
from pathlib import Path

import bpy

AT_ONCE = 8                      # files one Blender draws
LONGEST = 120                    # seconds one of them may take
WIDE = 256                       # pixels along each side
KEPT = 4_000                     # pictures kept
NAME = "hoard_for_blender_sketching"   # what the other Blender calls this add-on, where it isn't switched on

if __package__:                  # (in the add-on; the other Blender runs this file by itself: main, below)
    from . import contents, library, session


# ----------------------------------------------------------------------------- asked by the panel

def able(item) -> bool:
    """Can a picture of this file be drawn? One in a Unity project, that Unity's own importers would read."""
    return item.kind in (*contents.PREFABS, contents.MODEL, contents.MATERIAL) and not item.inside and isinstance(session.product(), library.Project) and \
        bool(bpy.app.binary_path) and not bpy.app.background and session.preferences().draw_projects


def kept(item) -> Path | None:
    """Where its picture is kept: a name made from its file, as it is now."""
    keep, path = session.keep_folder("drawn"), session.state.lib.path(session.product(), item.source)
    if keep is None or path is None:
        return None
    try:
        st = path.stat()
    except OSError:
        return None
    seen = json.dumps([1, str(path), st.st_size, st.st_mtime_ns])
    return keep / (hashlib.sha256(seen.encode("utf-8", "surrogatepass")).hexdigest()[:40] + ".png")


def ask(name: str, item) -> None:
    """Draw this one, among the next: those last asked for are what's in sight."""
    s = session.state
    s.to_draw.pop(name, None)
    s.to_draw[name] = item
    if s.sketching is None and not bpy.app.timers.is_registered(_look):
        bpy.app.timers.register(_look, first_interval=0.6, persistent=True)   # (when you've stopped scrolling)


def _begin() -> bool:
    """Start another Blender on the files last asked for. Has it begun?"""
    s = session.state
    batch = dict(list(s.to_draw.items())[-AT_ONCE:][::-1])
    s.to_draw = {}
    product = session.product()
    batch = {name: (item, to) for name, item in batch.items() for to in [kept(item)] if to is not None and name not in s.no_picture}
    if not batch or product is None:
        return False
    work = Path(tempfile.mkdtemp(prefix="hoard-", dir=bpy.app.tempdir or None))
    try:
        (work / "asked.json").write_text(json.dumps({"root": str(s.lib.root or ""), "product": product.key, "keep": str(session.keep_folder() or ""),
                                                     "files": [item.source for item, _ in batch.values()]}), "utf-8", "surrogatepass")
        quiet = {"creationflags": subprocess.CREATE_NO_WINDOW | subprocess.BELOW_NORMAL_PRIORITY_CLASS} if os.name == "nt" else {"preexec_fn": lambda: os.nice(10)}
        run = subprocess.Popen([bpy.app.binary_path, "--background", "--factory-startup", "--disable-autoexec", "--threads", str(max((os.cpu_count() or 2) // 2, 1)),
                                "--python-exit-code", "3", "--python", str(Path(__file__)), "--", str(work)],
                               stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, **quiet)
    except (OSError, subprocess.SubprocessError):
        shutil.rmtree(work, ignore_errors=True)
        s.no_picture.update(batch)
        return False
    s.sketching = {"run": run, "work": work, "batch": list(batch.items()), "began": time.monotonic(), "turn": s.turn}
    return True


def _look():
    """What's been drawn since the last look, one after another; and the next few, when these are done."""
    from . import seeing
    s = session.state
    d = s.sketching
    if s.ended:
        return None
    if d is None:
        return 0.3 if s.to_draw and _begin() else None
    if d["turn"] != s.turn:   # (another product has been chosen)
        stop()
        return 0.3 if s.to_draw else None
    over = d["run"].poll() is not None
    while d["batch"]:
        at = len(d["batch"])   # (they're drawn in this order, and each is numbered from the end)
        drawn, none = d["work"] / f"{at}.png", d["work"] / f"{at}.none"
        name, (_item, to) = d["batch"][0]
        if drawn.is_file():
            _keep(drawn, to)
            if not to.is_file() or not seeing.read(name, to):
                s.no_picture.add(name)
        elif none.is_file() or over or time.monotonic() - d["began"] > LONGEST:   # (it can't be, or Blender fell over it)
            s.no_picture.add(name)
            if not none.is_file():
                rest = d["batch"][1:]
                stop()
                for other, (item, _) in rest:
                    ask(other, item)
                session.redraw()
                return 0.3
        else:
            return 0.3
        d["batch"].pop(0)
        d["began"] = time.monotonic()
        session.redraw()
    stop()
    return 0.3 if s.to_draw else None


def _keep(drawn: Path, to: Path) -> None:
    """Put a picture where they're kept, and let the oldest go."""
    try:
        to.parent.mkdir(parents=True, exist_ok=True)
        shutil.move(str(drawn), str(to))
        for old in sorted(to.parent.glob("*.png"), key=lambda f: f.stat().st_mtime, reverse=True)[KEPT:]:
            old.unlink(missing_ok=True)
    except OSError:
        pass


def stop() -> None:
    """End the other Blender: it's done, or what it draws isn't wanted now."""
    d, session.state.sketching = session.state.sketching, None
    if d:
        try:
            d["run"].kill()
            d["run"].wait(5)
        except (OSError, subprocess.SubprocessError):
            pass
        shutil.rmtree(d["work"], ignore_errors=True)


def end() -> None:
    """The add-on was switched off, or Blender is closing."""
    stop()
    if bpy.app.timers.is_registered(_look):
        bpy.app.timers.unregister(_look)


# ----------------------------------------------------------------------------- in the other Blender

def _done(work) -> None:
    """Do a generator's work, one thing after another (importing.Slow does it beside Blender)."""
    answer = wrong = None
    while True:
        try:
            todo = work.throw(wrong) if wrong else work.send(answer)
        except StopIteration:
            return
        answer = wrong = None
        try:
            answer = todo(lambda part: None, lambda: None)
        except Exception as e:
            wrong = e


def main(work: Path) -> None:
    """Draw each file that was asked for."""
    here = Path(__file__).parent
    spec = importlib.util.spec_from_file_location(NAME, here / "__init__.py", submodule_search_locations=[str(here)])
    sys.modules[NAME] = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(sys.modules[NAME])
    contents_, drawing, importing, library_ = (importlib.import_module(f"{NAME}.{m}") for m in ("contents", "drawing", "importing", "library"))
    how = importlib.import_module(f"{NAME}.preparing").Settings(particles=False)   # (they'd be drawn over what they're on, or a long way from it)
    asked = json.loads((work / "asked.json").read_text("utf-8", "surrogatepass"))
    lib = library_.load(Path(asked["root"]) if asked["root"] else None)
    product = lib.by_key[asked["product"]]
    held = contents_.look_in_project(lib, product, Path(asked["keep"]) if asked["keep"] else None)
    items = {i.source: i for i in held.items}
    for n, source in enumerate(asked["files"]):
        to = work / f"{len(asked['files']) - n}.png"
        try:
            bpy.ops.wm.read_factory_settings(use_empty=True)
            context, item = bpy.context, items[source]
            if item.kind in contents_.PREFABS:
                _done(importing.bring_prefab(context, lib, product, item, held, False, held_so=False, how=how))
            elif item.kind == contents_.MODEL:
                _done(importing.bring_models(context, lib, product, [item], held, True))
            else:
                bpy.ops.mesh.primitive_uv_sphere_add(segments=48, ring_count=24)
                bpy.ops.object.shade_smooth()
                _done(importing.bring_material(context, lib, product, item, held, context.active_object.name))
            shown = [ob for ob in context.scene.objects if ob.type in ("MESH", "CURVE", "SURFACE", "META", "FONT") and not ob.hide_render and not ob.hide_get()]
            for ob in context.scene.objects:
                ob.hide_render = ob not in shown
            drawn = drawing.draw(context.scene, shown, to.with_suffix(".part.png"), WIDE, 12)
        except Exception:   # (one that won't open doesn't stop the rest)
            drawn = False
        if drawn:
            os.replace(to.with_suffix(".part.png"), to)
        else:
            to.with_suffix(".none").write_text("", "utf-8")


if __name__ == "__main__":
    main(Path(sys.argv[sys.argv.index("--") + 1]))
