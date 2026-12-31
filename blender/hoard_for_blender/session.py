"""What the add-on knows while Blender runs: your library, what's inside the product you chose, and the pictures.

Reading a library or a big package takes a while, so it's done beside Blender, in a thread that never touches Blender's
own data; a timer notices when it's done and draws the panel again. None of this is kept in your .blend file: what's
saved there is only which row was chosen, as a number, so a file you share never carries your library's list.
"""
from __future__ import annotations

import threading
import time
import traceback
from collections import Counter
from pathlib import Path

import bpy
import numpy
import bpy.utils.previews

from . import contents, library, pictures

LOADING = "\0loading"          # (never a product's name)
FEW = 12                         # files that are shown together, whatever folders they're in


class Session:
    """The add-on's memory: one, for as long as it's switched on."""

    def __init__(self):
        self.lib: library.Library | None = None
        self.shown: list = []                     # the products the list shows, in order
        self.first = 0                            # the page of pictures shown is the one with this one of them on it
        self.files: list = []                     # and the files, of the kind chosen, in the product chosen
        self.first_file = 0                       # as first is, for the files
        self.pictured = False                     # there may be a picture of one of those files at least
        self.twins: set = set()                   # names more than one of those files has
        self.tree = None                          # those of the kind chosen in their folders (contents.Folder), when they're shown so,
        self.place: tuple = ()                    # the folder that's open,
        self.folders: list = []                   # those in it (contents.Folder.listed),
        self.matches: dict = {}                   # and, while you search, {a kind: how many files match}
        self.ticked: set = set()                  # the models ticked, to import together
        self.kind = contents.AVATAR               # the kind of file you last chose to see: shown first, for a product that has it
        self.product_key: str | None = None       # the product chosen
        self.contents: contents.Contents | None = None
        self.updates: dict = {}
        self.busy: str | None = None              # LOADING, or the download being looked in
        self.part = 0.0                           # how much of it has been read, 0 to 1
        self.failed: str | None = None            # why looking inside failed
        self.turn = 0                             # which look is the latest: one that's been overtaken gives nothing
        self.done: list = []                      # what the threads have finished, for the timer: (what, turn, result)
        self.asides = 0                           # smaller readings under way (beside), and
        self.back: list = []                      # what they've finished, for the timer
        self.steps: list = []                     # work for Blender's own thread, one at each turn of the timer
        self.pictures = None
        self.no_picture: set = set()
        self.wanted: dict = {}                    # images whose pictures have been asked for, by name (seeing.py), and
        self.coming: dict = {}                    # those being made now
        self.to_draw: dict = {}                   # files of a Unity project a picture is to be drawn of (sketching.py), and
        self.sketching: dict | None = None        # those another Blender is drawing now
        self.parts: dict = {}                     # what each prefab you've asked about is made of
        self.open_parts: str | None = None        # and the one that's shown
        self.menus_open: dict = {}                # an avatar's menus you've opened or closed, among its toggles
        self.spent = 0.0                          # seconds spent reading pictures, since the panel last waited for more
        self.quiet = False                        # rows and choices are being set here, not by you
        self.drawing: dict | None = None          # a picture of something of yours that's being drawn (picturing.py)
        self.importing = False                    # an import is under way (importing.Slow), and
        self.bringing = None                      # the product it's from (or the last one was),
        self.coming_in = ""                       # what it brings in, in words,
        self.bar = None                           # and how far it's got (progressing.Bar)
        self.alive = None                         # the last one's, while it's still seen
        self.dragging = False                     # a material's name is held down, or dragged (dragging.py)
        self.drawn = False                        # the files have been drawn since that began
        self.ended = False
        self.used_cache: tuple = (0.0, None, [])


state = Session()


def start() -> None:
    """The add-on was switched on."""
    global state
    state = Session()
    state.pictures = bpy.utils.previews.new()
    bpy.app.handlers.load_post.append(opened)
    logo = Path(__file__).parent / "logo.png"
    if logo.is_file():
        state.pictures.load("logo", str(logo), "IMAGE")


@bpy.app.handlers.persistent
def opened(*_args) -> None:
    """Another file was opened, or a new one begun: the panel's lists start empty there, so they're filled again."""
    state.used_cache, state.importing = (0.0, None, []), False
    state.menus_open.clear()
    _no_bar()
    if state.lib is not None:
        fill()
        fill_files(choose=True)


def end() -> None:
    """The add-on was switched off, or Blender is closing: whatever is being read stops."""
    state.ended = True
    state.turn += 1
    _no_bar()
    if opened in bpy.app.handlers.load_post:
        bpy.app.handlers.load_post.remove(opened)
    for timer in (_timer, _more):
        if bpy.app.timers.is_registered(timer):
            bpy.app.timers.unregister(timer)
    if state.pictures is not None:
        bpy.utils.previews.remove(state.pictures)
        state.pictures = None


def _no_bar() -> None:
    """How far an import has got isn't shown any more, whatever became of the import."""
    if state.bar is not None:
        state.bar.over()
        state.bar = None
    if state.alive is not None:
        state.alive.gone()
        state.alive = None


def preferences():
    """The add-on's own preferences (preferences.py)."""
    return bpy.context.preferences.addons[__package__].preferences


def keep_folder(what: str = "inside") -> Path | None:
    """The add-on's own folder, for what it found in each archive ("inside"), or animated pictures' first frames ("pictures")."""
    try:
        if __package__.startswith("bl_ext."):
            return Path(bpy.utils.extension_path_user(__package__, path=what, create=True))
        return Path(bpy.utils.user_resource("DATAFILES", path="hoard_for_blender/" + what, create=True))
    except (OSError, ValueError):
        return None


def redraw() -> None:
    """Draw every 3D View's sidebar again."""
    for window in bpy.context.window_manager.windows:
        for area in window.screen.areas:
            if area.type == "VIEW_3D":
                area.tag_redraw()


# ----------------------------------------------------------------------------- reading, beside Blender

def _timer():
    """While something is being read: take what's finished, and draw how far the rest has got."""
    if state.ended:
        return None
    try:
        take()
        take_asides()
        if state.steps:
            state.steps.pop(0)()
        redraw()
    except Exception:   # (a timer that raises is dropped by Blender: the next look starts another)
        traceback.print_exc()
        state.busy = None
    return 0.02 if state.steps else 0.2 if state.busy or state.asides else None


def beside(work, then, after) -> None:
    """Do work(stop) beside Blender: something small, while you go on with the product you chose. then(its answer, or the exception it
    ended with), in Blender's own thread, unless you've chosen another product since; and after() whatever happened. In a
    Blender with no window, do it all now."""
    turn = state.turn

    def stop():
        """Has another product been chosen, or the add-on switched off?"""
        if turn != state.turn or state.ended:
            raise contents.Stopped

    def run():
        """The thread: work, or why it couldn't."""
        try:
            got = work(stop)
        except (contents.Stopped, contents.CantOpen) as e:
            got = e
        except Exception as e:
            traceback.print_exc()
            got = e
        state.back.append((turn, got, then, after))
    state.asides += 1
    if bpy.app.background:
        run()
        take_asides()
        while state.steps:
            state.steps.pop(0)()
        return
    threading.Thread(target=run, name="hoard", daemon=True).start()
    if not bpy.app.timers.is_registered(_timer):
        bpy.app.timers.register(_timer, first_interval=0.1, persistent=True)


def take_asides() -> None:
    """What the smaller readings have finished, put where it's looked for."""
    while state.back:
        turn, got, then, after = state.back.pop(0)
        state.asides -= 1
        try:
            if turn == state.turn and not isinstance(got, contents.Stopped):
                then(got)
        finally:
            after()


def _begin(what: str, work) -> None:
    """Do work() beside Blender; the timer takes its answer. In a Blender with no window, do it now."""
    state.turn += 1
    turn = state.turn
    state.busy, state.part = what, 0.0

    def run():
        """The thread: work, or why it couldn't."""
        try:
            got = work(turn)
        except contents.Stopped:
            return
        except Exception as e:   # (said in the panel, and in Blender's own log)
            traceback.print_exc()
            got = e
        state.done.append((what, turn, got))
    if bpy.app.background:
        run()
        take()
        return
    threading.Thread(target=run, name="hoard", daemon=True).start()
    if not bpy.app.timers.is_registered(_timer):
        bpy.app.timers.register(_timer, first_interval=0.1, persistent=True)   # (Blender drops others when a file is opened)


def take() -> None:
    """Whatever has been read since the last time, put where the panel looks for it (only ever in Blender's own thread)."""
    while state.done:
        what, turn, got = state.done.pop(0)
        if turn != state.turn:
            continue
        state.busy = None
        if what == LOADING:
            if isinstance(got, Exception):
                state.lib = library.Library()
                state.lib.problem = "Hoard's catalog couldn't be read. Choose Sync in Hoard to write it again."
            else:
                state.lib, state.updates = got
            state.no_picture = {key for key in state.no_picture if state.pictures and "p:" + key in state.pictures}   # (still unreadable)
            state.used_cache = (0.0, None, [])
            fill()
            if product():   # (still in the library: what's in it is looked at again)
                look(product())
        elif isinstance(got, Exception):
            state.failed, state.contents = str(got) if isinstance(got, contents.CantOpen) else "It couldn't be read. It may be damaged.", None
            fill_files()
        else:
            state.contents = got
            fill_files(choose=True)


def load() -> None:
    """Read the library (again)."""
    chosen = preferences().folder.strip()
    root = Path(bpy.path.abspath(chosen)) if chosen else None
    state.contents = state.failed = None
    _begin(LOADING, lambda turn: (library.load(root), library.waiting_updates()))


def look(product) -> None:
    """Look inside the chosen product's downloads."""
    lib, keep = state.lib, keep_folder()
    state.product_key, state.contents, state.failed = product.key, None, None
    state.to_draw = {}
    state.wanted, state.coming, state.parts, state.open_parts, state.place = {}, {}, {}, None, ()
    quietly(bpy.context.window_manager.hoard, find="", part="")
    fill_files()
    if state.busy == LOADING:
        return   # (take looks inside it once the library has been read)

    def work(turn):
        """Look, giving up when something else has been chosen since."""
        def stop():
            """Has another product been chosen, or the add-on switched off?"""
            if turn != state.turn:
                raise contents.Stopped

        def tell(name, part):
            """How far this download has been read, for the panel."""
            if turn == state.turn:
                state.busy, state.part = name, part
        return (contents.look_in_project if isinstance(product, library.Project) else contents.look)(lib, product, keep, tell, stop)
    _begin(product.name, work)


# ----------------------------------------------------------------------------- the lists

def product():
    """The product chosen, or None."""
    return state.lib.by_key.get(state.product_key) if state.lib and state.product_key else None


def quietly(ask, **values) -> None:
    """Set some of the panel's choices without acting on them as if you'd made them."""
    state.quiet = True
    try:
        for name, value in values.items():
            setattr(ask, name, value)
    finally:
        state.quiet = False


def _length(rows, n: int) -> None:
    """Give a list n rows. They hold nothing: a row shows what's at its place in state.shown or state.files."""
    while len(rows) > n:
        rows.remove(len(rows) - 1)
    while len(rows) < n:
        rows.add()


def fill() -> None:
    """The products that match what's asked for, into the list; the chosen one stays chosen while it's among them."""
    ask = bpy.context.window_manager.hoard
    if state.lib is None:
        return
    keep = (lambda p: any(contents.might_hold(f) for f in p.files)) if ask.only_blender else None
    state.shown = library.matching_projects(state.lib, ask.search) if ask.where == "PROJECTS" else library.matching(
        state.lib, ask.search, "" if ask.store == "ALL" else ask.store, "" if ask.in_set == "ALL" else ask.in_set[2:], keep)
    _length(ask.rows, len(state.shown))
    at = next((i for i, p in enumerate(state.shown) if p.key == state.product_key), -1)
    if at < 0:
        if state.busy != LOADING:
            state.turn += 1   # (what was being looked in isn't wanted now)
            state.busy = None
        state.product_key = state.contents = state.failed = None
        fill_files()
    state.first = max(at, 0)
    quietly(ask, row=at)   # (nothing new has been chosen)


def _in_folders(every: list) -> list:
    """What's in the folder that's open, of these files; the nearest to it that has any of them, when it hasn't."""
    state.tree = tree = contents.folders(every)
    place = state.place
    while tree.at(place) is None:
        place = place[:-1]
    state.place = tree.inward(place)
    state.folders = tree.listed(state.place)
    return tree.at(state.place).files


def ticked() -> list:
    """The models that are ticked, whichever folder they're in, in the product's order."""
    return [f for f in state.contents.items if f in state.ticked] if state.ticked and state.contents else []


def open_folder(place: tuple) -> None:
    """Show another of the chosen product's folders."""
    state.place = place
    fill_files()


def fill_files(choose: bool = False) -> None:
    """The chosen product's files of the chosen kind, into their list: those that match what you search for, or those in the folder that's
    open when there are more than a few. choose: open on a kind it has."""
    ask = bpy.context.window_manager.hoard
    held = state.contents
    if choose and held:
        kinds = [k for k in (state.kind, *contents.ORDER) if held.of(k)]
        if kinds:
            quietly(ask, kind=kinds[0])
    every = held.of(ask.kind) if held else []
    state.tree, state.folders, state.matches = None, [], {}
    if ask.find.strip() and held:
        state.matches = {kind: len(contents.matching(held.of(kind), ask.find)) for kind in contents.ORDER}
        state.files = contents.matching(every, ask.find)
    else:
        state.files = _in_folders(every) if preferences().folders and len(every) > FEW else every
    state.first_file = 0
    drawn = isinstance(product(), library.Project) and preferences().draw_projects and ask.kind not in (contents.BLEND, contents.SCENE)   # (sketching.py)
    state.pictured = drawn or any(f.picture or f.kind == contents.IMAGE for f in state.files)
    state.ticked.intersection_update(held.items if held else ())   # (those of another product, or an older look at this one)
    names = [f.name for f in state.files] if state.tree is None else []
    state.twins = {n for n, count in Counter(names).items() if count > 1}
    _length(ask.files, len(state.files))
    quietly(ask, file=0 if state.files else -1)


def wait_for_more() -> None:
    """Enough pictures have been read for one drawing of the panel: the next few go in the next."""
    if not bpy.app.timers.is_registered(_more):
        bpy.app.timers.register(_more, first_interval=0.01)


def _more():
    """Draw again, with the next few pictures."""
    state.spent = 0.0
    if not state.ended:
        redraw()


def read_picture(name: str, path: Path) -> bool:
    """Read a picture into state.pictures, big and small. Can it be drawn?"""
    def ask(file: Path, kind: str):
        """Blender's own copy of it; asking its size is what reads it."""
        held = state.pictures.load(name, str(file), kind)
        return held if all(held.image_size) and all(held.icon_size) else None
    kind = None
    try:
        kind = pictures.kind_of(path)
        if kind not in ("GIF", "WEBP"):
            held = ask(path, kind)
            if held and path.suffix.lower() in (".jpg", ".jpeg"):
                _mend(held)
            return held is not None
        keep = keep_folder("pictures")
        if keep:
            held = ask(pictures.kept_frame(path, kind, keep), "MOVIE" if kind == "GIF" else "IMAGE")
            if held and (kind == "WEBP" or not _all_one_colour(held)):
                return True
            del state.pictures[name]
    except (OSError, pictures.NotOne):
        pass   # (it's gone, or damaged; or there's nowhere to keep its first frame)
    return kind == "GIF" and ask(path, "MOVIE") is not None   # (Blender looks further into it: some begin with nothing in them)


def _all_one_colour(held) -> bool:
    """Is there nothing to see in it?"""
    flat = numpy.empty(held.image_size[0] * held.image_size[1], numpy.int32)
    held.image_pixels.foreach_get(flat)
    return int(numpy.ptp(flat.view(numpy.uint8).reshape(-1, 4), axis=0).max()) < 8


def _mend(held) -> None:
    """Blender's own small copy of some JPEGs, most of Booth's among them, ends in a line of wrong colours: at its right, and
    sometimes at its bottom. Where the last line is nothing like the one before it, the last few are made like the one
    those begin after."""
    wide, tall = held.image_size
    if min(wide, tall) < 16:
        return
    flat = numpy.empty(wide * tall, numpy.int32)
    held.image_pixels.foreach_get(flat)
    seen = flat.view(numpy.uint8).reshape(tall, wide, 4)   # (its first row is the picture's lowest)
    wrong = 0
    for lines in (seen[:, ::-1], seen.swapaxes(0, 1)):   # from its right, and from its bottom
        if numpy.abs(lines[:, 0].astype(int) - lines[:, 1]).mean() > 0.1 * 255:
            lines[:, :4] = lines[:, 4:5]
            wrong += 1
    if wrong:
        held.image_pixels.foreach_set(flat)


def picture(p) -> int:
    """The icon of a product's picture, read when it's first drawn; 0 when it has none (state.no_picture), or it's still to
    come. Blender would read them by and by, but Blender 4.2 leaves most of them blank: so each is read here, and only a
    few at a time, so the panel never waits long for them."""
    if state.pictures is None or p.key in state.no_picture:
        return 0
    held = state.pictures.get("p:" + p.key)
    if held is None:
        path = state.lib.picture(p)
        if path is None:
            state.no_picture.add(p.key)
            return 0
        if state.spent > 0.05:
            wait_for_more()
            return 0
        began = time.monotonic()
        if not read_picture("p:" + p.key, path):
            state.no_picture.add(p.key)
        state.spent += time.monotonic() - began
        held = state.pictures.get("p:" + p.key)
    return held.icon_id if held and p.key not in state.no_picture else 0


def logo() -> int:
    """Hoard's logo, as an icon."""
    held = state.pictures.get("logo") if state.pictures is not None else None
    return held.icon_id if held else 0


def recent(seconds: float) -> bool:
    """Was state.used_cache made within these seconds?"""
    return time.monotonic() - state.used_cache[0] < seconds
