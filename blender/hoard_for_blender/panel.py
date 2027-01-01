"""The Hoard tab in the 3D View's sidebar: your library, the product you chose, and what this file uses."""
# (no "from __future__ import annotations" here: Blender reads the properties from the annotations themselves)
import os
import unicodedata
import webbrowser
from math import degrees
from urllib.parse import quote

import bpy
from bpy.props import BoolProperty, CollectionProperty, EnumProperty, FloatProperty, IntProperty, PointerProperty, StringProperty

from . import contents, credits, gripping, importing, keeping, library, lighting, loading, particles, picturing, pivoting, posing, preparing, progressing, riding, seeing, sending, session, sketching, snapping, sorting, strands, switching
from .words import OWN, say

NO_ROOM = 6                      # rows a list shows until you drag it taller
ICONS = {contents.AVATAR: "OUTLINER_OB_ARMATURE", contents.PREFAB: "OUTLINER_COLLECTION", contents.SCENE: "SCENE_DATA", contents.MODEL: "MESH_DATA", contents.BLEND: "FILE_BLEND", contents.MATERIAL: "MATERIAL",
         contents.IMAGE: "IMAGE_DATA"}
FOLDER_ICONS = {contents.PACKAGE: "PACKAGE", contents.ARCHIVE: "FILE_ARCHIVE", contents.ROOT: "DISK_DRIVE", None: "FILE_FOLDER"}   # (contents.sort_of)
_drawn = bpy.types.UILayout.bl_rna.functions["label"].parameters["icon"].enum_items
NO_PICTURE, TO_COME, KINDS = _drawn["PACKAGE"].value, _drawn["BLANK1"].value, {kind: _drawn[icon].value for kind, icon in ICONS.items()}
SMALLEST, AS_BIG_AS_IT_GOES = 3.0, 100.0   # sizes of pictures, in buttons (HoardPreferences.wide and wide_files)
UNITYS = 128                     # pixels across Unity's own picture of a file: drawn bigger, an image is read for a sharper one
BARELY = 0.01                    # buttons: how tall a material's picture says it is, so the button after it goes over it (_pressable)
EDGES = 0.5                      # buttons: the room a box leaves around what's in it, above and below it together
MOST_TOGGLES = 120               # of an avatar's, listed at once
IN_A_ROW = 8                     # buttons for strands of hair and clothes, side by side
FEW_TOGGLES = 14                 # as many as this, and all its menus are open to begin with
THROUGH = 32                     # see-through particles one behind another that Cycles should draw (Blender's own is 8)
MOST_PARTS = 60                  # of a prefab, listed
MOST_FOLDERS = 60                # in one, listed
REST = 27                        # how tall the tab is without the pictures, in buttons: the search, the product chosen, its files, Import
_sets: list = []                 # (Blender doesn't keep a menu's names for itself: they have to be held here)
_projects: list = []


# ----------------------------------------------------------------------------- what's asked for

def _filter(self, context) -> None:
    """A search word, a store, a set or the tick changed."""
    if not session.state.quiet:
        session.fill()


def _product(self, context) -> None:
    """A product was chosen."""
    s = session.state
    if not s.quiet and s.lib and 0 <= self.row < len(s.shown) and s.shown[self.row].key != s.product_key:
        session.look(s.shown[self.row])


def _kind(self, context) -> None:
    """Prefabs, models, .blend files, materials or pictures."""
    if not session.state.quiet:
        session.state.kind = self.kind
        session.fill_files()


def _find(self, context) -> None:
    """What's searched for in the chosen product changed."""
    if not session.state.quiet:
        session.fill_files()


def _file(self, context) -> None:
    """A file was chosen, by pressing its line."""
    if not session.state.quiet:
        _drag(self.file)


def _drag(at: int) -> None:
    """A material can be dragged from where it was pressed."""
    files = session.state.files
    if 0 <= at < len(files) and files[at].kind == contents.MATERIAL and not bpy.app.background:
        bpy.ops.hoard.drag_material("INVOKE_DEFAULT", at=at)


def _is_chosen(self) -> int:
    """Is the file on this row the one chosen? (1, or 0.)"""
    return int(int(self.path_from_id().rpartition("[")[2][:-1]) == bpy.context.window_manager.hoard.file)


def _choose(self, on: int) -> None:
    """Choose the file on this row, as its line in the list does; and no more than that yet (dragging.py)."""
    s = session.state
    s.quiet, was = True, s.quiet
    try:
        bpy.context.window_manager.hoard.file = int(self.path_from_id().rpartition("[")[2][:-1])
    finally:
        s.quiet = was


def _pressed(self, context) -> None:
    """The name under a material's picture was pressed, and Blender is done with that."""
    _drag(context.window_manager.hoard.file)


def _set_names(self, context) -> list:
    """The sets you've made in Hoard."""
    global _sets
    lib = session.state.lib
    _sets = [("ALL", say("All sets"), "")] + [("s:" + name, name, "") for name, _items in (lib.sets if lib else [])]
    return _sets


def _your_projects(self, context) -> list:
    """The Unity projects Hoard has, to send to."""
    global _projects
    _projects = [(p.key, p.name, p.location) for p in sending.projects()] or [("", "", "")]
    return _projects


def _file_at(row):
    """The file a row of the files' list shows, or None."""
    files, at = session.state.files, int(row.path_from_id().rpartition("[")[2][:-1])
    return files[at] if at < len(files) else None


def _is_ticked(self) -> bool:
    """Is the model on this row ticked?"""
    return _file_at(self) in session.state.ticked


def _tick(self, on: bool) -> None:
    """Tick the model on this row, or untick it."""
    f = _file_at(self)
    if f is not None:
        (session.state.ticked.add if on else session.state.ticked.discard)(f)


class HoardRow(bpy.types.PropertyGroup):
    """A place in a list. It holds nothing: what's shown there, and whether it's ticked, is in session.py, so it's never
    saved in your file."""
    ticked: BoolProperty(name="Import with the others", description="Tick several to import them together. Drag down the boxes to tick many",
                         options={"SKIP_SAVE"}, get=_is_ticked, set=_tick)
    # (one of two, not a tick, so it can be pressed when it's chosen already)
    chosen: EnumProperty(name="Choose", options={"SKIP_SAVE"}, get=_is_chosen, set=_choose, update=_pressed, items=[
        ("NO", "Another", ""), ("YES", "Choose", "Choose this material, or drag it onto a part of something in the 3D View")])


class HoardAsk(bpy.types.PropertyGroup):
    """What the panel is showing."""
    search: StringProperty(name="Search", description="Words in a product's name, creator, store or tags",
                           options={"TEXTEDIT_UPDATE", "SKIP_SAVE"}, update=_filter)
    where: EnumProperty(name="Import from", options={"SKIP_SAVE"}, update=_filter, items=[
        ("PRODUCTS", "Downloads", "What Hoard has downloaded, and your own files in Local"),
        ("PROJECTS", "Unity projects", "The Unity projects Hoard has. They're only read: nothing in them changes")])
    store: EnumProperty(translation_context=OWN, name="Which store", description="Show one store's products", options={"SKIP_SAVE"}, update=_filter,
                        items=[("ALL", "All stores", "")] + [(s, library.label(s), "") for s in library.STORES])
    in_set: EnumProperty(name="Your sets", description="Show the products in one of the sets you've made in Hoard",
                         options={"SKIP_SAVE"}, items=_set_names, update=_filter)
    only_blender: BoolProperty(name="Only what Blender may open", default=True, options={"SKIP_SAVE"}, update=_filter,
                               description="Hide products with no model, .blend file or archive in them")
    rows: CollectionProperty(type=HoardRow, options={"SKIP_SAVE"})
    row: IntProperty(default=-1, options={"SKIP_SAVE"}, update=_product)
    kind: EnumProperty(name="Files", options={"SKIP_SAVE"}, translation_context=OWN, update=_kind, items=[
        (contents.AVATAR, "Avatars", "Prefabs with VRChat's Avatar Descriptor, ready to use: with their materials, toggles and outfits"),
        (contents.PREFAB, "Prefabs", "What else is set up in Unity, ready to use: an outfit with its materials, or a prop"),
        (contents.SCENE, "Scenes", "Whole Unity scenes: their models and prefabs, where the scene has them, without lights, cameras or terrain"),
        (contents.MODEL, "Models", "Models Blender can import"), (contents.BLEND, "Blend files", "Blender's own files"),
        (contents.MATERIAL, "Materials", "Unity materials, made into Blender's"), (contents.IMAGE, "Images", "Textures and other pictures")])
    files: CollectionProperty(type=HoardRow, options={"SKIP_SAVE"})
    file: IntProperty(default=-1, options={"SKIP_SAVE"}, update=_file)
    find: StringProperty(name="Search", description="Words in the name of a file, or of a folder it's in",
                         options={"TEXTEDIT_UPDATE", "SKIP_SAVE"}, update=_find)
    toggle: StringProperty(name="Search", description="Words in a toggle's name, or a menu's", options={"TEXTEDIT_UPDATE", "SKIP_SAVE"})
    unseen: BoolProperty(name="Show what only works in VRChat", default=False, options={"SKIP_SAVE"},
                         description="List the toggles that change nothing Blender can show too, such as a sound or a setting of the game's, so you can see that none is missing")
    part: StringProperty(name="Search", description="Words in the name of a part, or of a material on it", options={"TEXTEDIT_UPDATE", "SKIP_SAVE"})
    send_to: EnumProperty(name="Project", description="The Unity project it's sent to", options={"SKIP_SAVE"}, translation_context=OWN, items=_your_projects)
    send_in: StringProperty(name="Folder", description="The folder in the project it goes in. It's made if it isn't there", default=sending.FOLDER)
    send_as: StringProperty(name="Name", description="What the file is called. Left empty, it's called what your model is", options={"SKIP_SAVE"})
    send_textures: BoolProperty(name="With its textures", default=False, options={"SKIP_SAVE"},
                                description="Put its pictures in the file too. Leave it off for a model that has its materials in Unity already")
    hands: EnumProperty(name="Which hands", description="The hands a pose is for", options={"SKIP_SAVE"}, default="BOTH", translation_context=OWN, items=[
        ("LEFT", "Left", "The avatar's left hand"), ("BOTH", "Both", "Both hands"), ("RIGHT", "Right", "The avatar's right hand")])
    every_frame: BoolProperty(name="On Every Frame", default=False, options={"SKIP_SAVE"},
                              description="Keyframe every frame, so that it also moves the same between your keyframes. Off, only the frames that have one")
    style: EnumProperty(name="Style", description="How the credits list is written", options={"SKIP_SAVE"}, items=[
        ("LIST", "List", "Name, creator, store and link"), ("MARKDOWN", "Markdown", "Names linked to their store pages"),
        ("CREATOR", "By creator", "One line for each creator")])


def _folder(self, context) -> None:
    """The library's folder was chosen. Its whole path is kept: Blender's folder button can give one that starts from the
    file that's open (//), which would be another folder in the next file."""
    if self.folder.startswith("//"):
        self.folder = os.path.normpath(bpy.path.abspath(self.folder))   # (which comes back here)
    else:
        session.load()


def _shown_anew(self, context) -> None:
    """The way products are shown was changed: in every window."""
    session.redraw()


def _drawn_or_not(self, context) -> None:
    """Whether a project's files get pictures was changed: each is looked for again."""
    s = session.state
    s.no_picture = {key for key in s.no_picture if not key.startswith("f:")}
    s.to_draw = {}
    if not self.draw_projects:
        sketching.stop()
    session.fill_files()
    session.redraw()


class HoardPreferences(bpy.types.AddonPreferences):
    """Where your library is, when it isn't where Hoard says; and how its products are shown, for every file you open."""
    bl_idname = __package__
    folder: StringProperty(name="Hoard's downloads folder", subtype="DIR_PATH", update=_folder,
                           description="Leave it empty to use the folder chosen in Hoard's Settings")
    view: EnumProperty(name="Show products as", default="PICTURES", translation_context=OWN, update=_shown_anew, items=[
        ("PICTURES", "Pictures", "Big pictures, a page at a time", "IMGDISPLAY", 0),
        ("LIST", "List", "A line for each product", "LONGDISPLAY", 1)])
    pictures: BoolProperty(name="Make a picture of your own files as you import them", default=True,
                           description="Something from Local with no picture gets one of what you imported, here and in Hoard")
    draw_projects: BoolProperty(name="Draw pictures of what's in your Unity projects", default=True, update=_drawn_or_not,
                                description="Prefabs, models and materials of a project get a picture as you scroll to them. Another Blender "
                                            "draws each once, in the background")
    wide: FloatProperty(default=6.0, min=SMALLEST, max=AS_BIG_AS_IT_GOES, options={"HIDDEN"}, update=_shown_anew)   # a picture's, in buttons
    view_files: EnumProperty(name="Show files as", default="PICTURES", translation_context=OWN, update=_shown_anew, items=[
        ("PICTURES", "Pictures", "Big pictures, a page at a time", "IMGDISPLAY", 0),
        ("LIST", "List", "A line for each file", "LONGDISPLAY", 1)])
    wide_files: FloatProperty(default=6.0, min=SMALLEST, max=AS_BIG_AS_IT_GOES, options={"HIDDEN"}, update=_shown_anew)
    folders: BoolProperty(name="In folders", default=True, update=_find,
                          description="Show a product's files in the folders they're in, when there are more than a few. Off, all of them together")
    ask_first: BoolProperty(name="Ask before each import", default=True,
                            description="Pressing Import shows its settings first. Off, it imports with the ones you chose last: the gear beside "
                                        "Import shows them, and Shift-click asks once")
    how: PointerProperty(type=preparing.HoardHow)   # the settings imports are made with (preparing.py)

    def draw(self, context):
        """Where the library is."""
        col = self.layout.column()
        col.prop(self, "folder")
        _wrapped(col, context, say("Leave it empty to use the folder chosen in Hoard's Settings."), width=90)
        col.prop(self, "pictures")
        col.prop(self, "draw_projects")
        col.prop(self, "ask_first")


# ----------------------------------------------------------------------------- drawing

def _search_box(layout, ask, name: str) -> None:
    """A box to type a search in. What it says while it's empty is Hoard's: Blender's own "Search" there isn't in every language it has."""
    says = {"placeholder": say("Search")} if bpy.app.version >= (4, 1, 0) else {}
    layout.prop(ask, name, text="", icon="VIEWZOOM", **says)


def _wrapped(layout, context, text: str, icon: str = "NONE", width: int | None = None, limit: int = 12) -> None:
    """Text over as many lines as it needs: Blender's labels don't wrap. A Japanese or Korean character is as wide as
    two others, and a line can end after one."""
    if width is None:
        scale = context.preferences.system.ui_scale or 1.0
        width = max(int((context.region.width / scale - 50) / 6.4), 12)
    col, lines = layout.column(align=True), []
    col.scale_y = 0.85
    for part in text.split("\n"):
        line, room = "", width
        for word in _words(part):
            size = _wide(word)
            if size > room and line:
                lines.append(line)
                line, room = "", width
                word = word.lstrip()
                size = _wide(word)
            line, room = line + word, room - size
        lines.append(line)
    for n, line in enumerate(lines[:limit]):
        col.label(text=line if n < limit - 1 or len(lines) <= limit else line + "...", translate=False,
                  icon=icon if n == 0 else ("BLANK1" if icon != "NONE" else "NONE"))


def _wide(text: str) -> int:
    """How wide text is, counting a Japanese or Korean character as two."""
    return sum(2 if unicodedata.east_asian_width(c) in "WF" else 1 for c in text)


def _words(text: str) -> list[str]:
    """Text in the pieces a line can end between."""
    out = [""]
    for c in text:
        if c == " " or unicodedata.east_asian_width(c) in "WF" and c not in "。、，．)」』!?":
            out.append(c)
        else:
            out[-1] += c
    return [w for w in out if w]


def _roomy(context) -> bool:
    """Is the sidebar wide enough for something beside a name?"""
    return context.region.width > 260 * (context.preferences.system.ui_scale or 1.0)


def _across(context) -> float:
    """How wide the sidebar's inside is, in Blender's own units: a button is one tall."""
    return max(context.region.width / (20 * (context.preferences.system.ui_scale or 1.0)) - 2.4, 4)


def _tall(context) -> float:
    """How tall the sidebar is, in the same."""
    return context.region.height / (20 * (context.preferences.system.ui_scale or 1.0))


def _beside(context, size: float) -> int:
    """How many pictures near this size fit side by side."""
    return max(round(_across(context) / size), 1)


def _resized(context, by: int, files: bool = False) -> tuple[float, int] | None:
    """What pictures (of your products, or of the files in one) with this many more side by side come to: their size, and one
    on the page to show (the one chosen, when it's in sight). None when there's no such size. One on its own stays as wide as
    the sidebar, however wide you drag that."""
    s, held, ask = session.state, session.preferences(), context.window_manager.hoard
    size, count, first, at = (held.wide_files, len(s.files), s.first_file, ask.file) if files else (held.wide, len(s.shown), s.first, ask.row)
    beside, _big, each, start = _page(context, size, count, first)
    if not 1 <= beside + by <= _beside(context, SMALLEST):
        return None
    return AS_BIG_AS_IT_GOES if beside + by == 1 else _across(context) / (beside + by), at if start <= at < start + each else start


def _page(context, size: float, count: int, first: int) -> tuple[int, float, int, int]:
    """How the pictures fit: how many across, how big each is (they fill the width, near the size asked for), how many a
    page has, and where the page with this product on it starts. A page has as many rows as leave room for the rest of the
    tab (REST), so Import is in sight once you've chosen a product; and two at least, or one where two are too tall."""
    across = _beside(context, size)
    big = _across(context) / across
    tall, row = _tall(context), big + 1.6
    each = across * min(max(int((tall - REST) / row), 2 if row * 2 < tall else 1), 8)
    return across, big, each, min(max(first, 0), max(count - 1, 0)) // each * each


def _pictures(layout, context, size: float, count: int, first: int, tile, files: bool = False) -> bool:
    """A page of pictures, of your products or the files in one: tile draws each. Are there more pages?"""
    across, big, each, start = _page(context, size, count, first)
    grid = layout.grid_flow(row_major=True, columns=across, even_columns=True, even_rows=True, align=False)
    for at in range(start, min(start + each, count)):
        tile(context, grid.column(align=True), at, max(big - 1, 2))
    for _ in range(max(across - count, 0)):   # (a row that isn't full leaves its room empty: its pictures stay the size they are)
        grid.column().label(text="")
    if count <= each:
        return False
    row = layout.row(align=True)
    _turn(row, "TRIA_LEFT", max(start - each, 0), start > 0, files)
    said = row.row()
    said.alignment = "CENTER"
    last = min(start + each, count)
    said.label(text=(say("{} of {}").format(f"{last:,}", f"{count:,}") if last == start + 1 else
                     say("{} to {} of {}").format(f"{start + 1:,}", f"{last:,}", f"{count:,}")), translate=False)
    _turn(row, "TRIA_RIGHT", start + each, start + each < count, files)
    return True


def _product_tile(context, tile, at: int, big: float) -> None:
    """A product's picture, with its name under it to choose it by."""
    s = session.state
    p = s.shown[at]
    icon = session.picture(p) or (NO_PICTURE if p.key in s.no_picture else TO_COME)
    tile.box().template_icon(icon_value=icon, scale=big)
    tile.operator("hoard.choose_product", text=p.name, translate=False, depress=p.key == s.product_key).at = at


def _file_tile(context, tile, at: int, big: float) -> None:
    """A file's picture, with its name under it to choose it by; its tick, when several can be imported together; and its
    button, where there's room for one."""
    s, ask = session.state, context.window_manager.hoard
    f = s.files[at]
    icon = seeing.picture(f, _sharp(context, big)) or (KINDS[f.kind] if seeing.has_none(f) or seeing.is_to_come(f) else TO_COME)
    if f.kind == contents.MATERIAL:
        _pressable(tile, ask.files[at], icon, big, s.dragging)
    else:
        tile.box().template_icon(icon_value=icon, scale=big)
    row = tile.row(align=True)
    if f.kind == contents.MODEL and len(s.files) > 1:
        box = row.row(align=True)
        box.enabled = bool(importing.importers(f.name))
        box.prop(ask.files[at], "ticked", text="")
    if f.kind == contents.MATERIAL and not s.dragging:   # (what a press on does something at once can be dragged from)
        row.prop_enum(ask.files[at], "chosen", "YES", text=f.name, translate=False)
    else:
        row.operator("hoard.choose_file", text=f.name, translate=False, depress=at == ask.file).at = at
    if big > 4:
        _import_button(row, f, at, text="", icon="IMPORT")


def _pressable(tile, row, icon: int, big: float, dragging: bool) -> None:
    """A material's picture that can be pressed, and dragged from, as its name can. Blender draws a picture this big only as a label,
    which a press goes through, and a button's own picture only as small as its words. So the picture takes no room (BARELY), and
    a button with nothing drawn on it, as big as the picture and its box (EDGES), is laid over it. While a drag is under way, an
    empty label is there in its place, as the name's button has another (dragging.py)."""
    under = tile.column(align=True)
    under.ui_units_y = BARELY
    under.box().template_icon(icon_value=icon, scale=big)
    over = tile.column()
    over.scale_y, over.emboss = big + EDGES, "NONE"
    if dragging:
        over.label(text="")
    else:
        over.prop_enum(row, "chosen", "YES", text="")


def _sharp(context, big: float) -> bool:
    """Is a picture this big drawn with more dots than Unity's own has?"""
    return big * 20 * (context.preferences.system.ui_scale or 1.0) > UNITYS


def _sizes(row, context, files: bool = False) -> None:
    """The buttons for bigger and smaller pictures. What they do is worked out here: a button that's pressed is told of the
    3D View's width, not the sidebar's."""
    for by, icon, what, why_not in (
            (1, "ZOOM_OUT", say("Smaller, with more side by side"), say("They're as small as they go")),
            (-1, "ZOOM_IN", say("Bigger, with fewer side by side"),
             say("A picture is as wide as the sidebar now. Drag the sidebar's edge to make both wider"))):
        to = _resized(context, by, files)
        sub = row.row(align=True)
        sub.enabled = to is not None
        button = sub.operator("hoard.resize", text="", icon=icon)
        button.wide, button.first = to or (0, 0)
        button.files, button.about = files, what if to else why_not


def _turn(row, icon: str, to: int, there: bool, files: bool) -> None:
    """The button to the page before or the next, when there is one."""
    sub = row.row(align=True)
    sub.enabled = there
    button = sub.operator("hoard.turn_to", text="", icon=icon)
    button.to, button.files = to, files


def _named(row, context, text: str, aside: str | None, **icon):
    """A name, and something said quietly at the end of its row: as wide as that is, but never over a third of the row,
    so a long creator's name leaves room for the product's."""
    if aside is None or not _roomy(context):
        row.label(text=text, translate=False, **icon)
        return
    room = max(context.region.width / (context.preferences.system.ui_scale or 1.0) - 60, 1)   # (less the list's edges)
    share = min((_wide(aside) * 6.4 + 24) / room, 0.34)
    both = row.split(factor=1 - share, align=True)
    both.label(text=text, translate=False, **icon)
    sub = both.row()
    sub.alignment, sub.active = "RIGHT", False
    sub.label(text=aside, translate=False)


def _size(n) -> str:
    """A file's size, in words."""
    if n is None:
        return ""
    for unit in ("B", "KB", "MB"):
        if n < 1024:
            return f"{n:.0f}\u00a0{unit}" if unit != "MB" else f"{n:.1f}\u00a0{unit}"
        n /= 1024
    return f"{n:.1f}\u00a0GB"


class HOARD_UL_products(bpy.types.UIList):
    """Your products: a picture, the name and its creator."""

    def draw_item(self, context, layout, data, item, icon, active, active_name, index=0, flt_flag=0):
        """One product."""
        shown = session.state.shown
        if index >= len(shown):
            return
        p = shown[index]
        picture = session.picture(p)
        row = layout.row(align=True)
        _named(row, context, p.name, p.creator, **({"icon_value": picture} if picture else {"icon": "PACKAGE"}))

    def filter_items(self, context, data, name):
        """Hoard's own search does this, above the list."""
        return [], []

    def draw_filter(self, context, layout):
        """Where Blender keeps a list's own search, say where Hoard's is."""
        layout.label(text="Search above the list")


class HOARD_UL_files(bpy.types.UIList):
    """The chosen product's files: what each is, and a button to bring it in."""

    def draw_item(self, context, layout, data, item, icon, active, active_name, index=0, flt_flag=0):
        """One file."""
        files = session.state.files
        if index >= len(files):
            return
        f = files[index]
        row = layout.row(align=True)
        if f.kind == contents.MODEL and len(files) > 1:
            box = row.row(align=True)
            box.enabled = bool(importing.importers(f.name))
            box.prop(item, "ticked", text="")
        picture = seeing.picture(f)
        _named(row, context, f.name, f.source if f.name in session.state.twins else None,   # (which is which)
               **({"icon_value": picture} if picture else {"icon": ICONS[f.kind]}))
        _import_button(row, f, index, text="", icon="IMPORT", emboss=False)

    def filter_items(self, context, data, name):
        """Nothing is left out."""
        return [], []

    def draw_filter(self, context, layout):
        """Nothing to choose here."""
        layout.label(text="Search above the list")


def _under_way(layout, context, bar) -> None:
    """The import that's under way: what it is, how far it's got, and Stop (while it's held, only Esc is heard)."""
    box = layout.box()
    _wrapped(box, context, say("Importing {}").format(bar.name), "IMPORT", limit=2)
    built = progressing.icon()
    if built:
        box.template_icon(icon_value=built, scale=min(_across(context), 7))
    row = box.row(align=True)
    if built:
        row.label(text=f"{bar.percent}%", translate=False)
    else:
        row.progress(factor=bar.part, text=f"{bar.percent}%")
    sub = row.row(align=True)
    sub.enabled = not bar.waits
    sub.operator("hoard.stop", text="", icon="X")
    sub = box.row()
    sub.active = False
    sub.label(text=bar.said, translate=False)
    sub.label(text=say("Esc to stop."), translate=False)


def _import_button(layout, item, at: int, **how):
    """The button that brings a file in."""
    name = {**dict.fromkeys(contents.PREFABS, "hoard.import_prefab"), contents.SCENE: "hoard.import_scene", contents.MODEL: "hoard.import_model", contents.BLEND: "hoard.import_blend",
            contents.MATERIAL: "hoard.import_material", contents.IMAGE: "hoard.import_picture"}[item.kind]
    layout.operator(name, **how).at = at


def _settings_button(layout, kind: str) -> None:
    """The gear beside Import: the settings it's made with (preparing.py), without importing."""
    layout.operator("hoard.import_settings", text="", icon="PREFERENCES").kind = kind


class _Tab:
    """Where the panels are."""
    bl_space_type = "VIEW_3D"
    bl_region_type = "UI"
    bl_category = "Hoard"


class HOARD_PT_library(_Tab, bpy.types.Panel):
    """Your library: search it, and choose a product."""
    bl_label = "Hoard"

    def draw_header(self, context):
        """Hoard's logo."""
        icon = session.logo()
        if icon:
            self.layout.label(text="", icon_value=icon)

    def draw(self, context):
        """Search, and the products found."""
        s, ask, layout = session.state, context.window_manager.hoard, self.layout
        if s.lib is None and s.busy is None:
            session.load()
        if s.lib is None:
            layout.label(text="Reading your library...")
            return
        lib = s.lib
        if s.bar is not None:
            _under_way(layout, context, s.bar)
        layout.row(align=True).prop(ask, "where", expand=True)
        if ask.where == "PROJECTS":
            self.projects(context, layout, ask, lib)
            return
        if lib.problem:
            _wrapped(layout, context, say(lib.problem), "INFO")
            _wrapped(layout, context, str(lib.root or ""), "FILE_FOLDER")
            row = layout.row(align=True)
            row.operator("hoard.choose_folder")
            row.operator("hoard.reload", text="", icon="FILE_REFRESH")
            return
        if not lib.trusted:
            _wrapped(layout.box(), context, say("Something other than Hoard changed your catalog, so nothing is imported from it. "
                                                "Choose Sync in Hoard, then Reload."), "ERROR")
        row = layout.row(align=True)
        _search_box(row, ask, "search")
        row.operator("hoard.reload", text="", icon="FILE_REFRESH")
        row = layout.row(align=True)
        row.prop(ask, "store", text="")
        if lib.sets:
            row.prop(ask, "in_set", text="")
        pages = self.products(context, layout, ask)
        row = layout.row()
        row.prop(ask, "only_blender")
        if not pages:   # (which say how many there are)
            sub = row.row()
            sub.alignment = "RIGHT"
            sub.label(text=f"{len(s.shown):,}", translate=False)
        if not s.shown:
            _wrapped(layout, context, say("Nothing matches."), "INFO")

    @staticmethod
    def projects(context, layout, ask, lib):
        """Your Unity projects."""
        if not lib.projects:
            _wrapped(layout, context, say("Open Projects in the Hoard app once, and the Unity projects it has are listed here."), "INFO")
            layout.operator("hoard.reload", icon="FILE_REFRESH")
            return
        row = layout.row(align=True)
        _search_box(row, ask, "search")
        row.operator("hoard.reload", text="", icon="FILE_REFRESH")
        HOARD_PT_library.products(context, layout, ask)
        if not session.state.shown:
            _wrapped(layout, context, say("Nothing matches."), "INFO")

    @staticmethod
    def products(context, layout, ask) -> bool:
        """The products (or projects) found, as you like to see them. Are there more pages of them?"""
        shown, s = session.preferences(), session.state
        row = layout.row(align=True)
        row.prop(shown, "view", expand=True)
        if shown.view == "PICTURES":
            _sizes(row, context)
            return _pictures(layout, context, shown.wide, len(s.shown), s.first, _product_tile)
        layout.template_list("HOARD_UL_products", "", ask, "rows", ask, "row", rows=NO_ROOM)
        return False


class HOARD_PT_product(_Tab, bpy.types.Panel):
    """The product chosen, and what's in it."""
    bl_label = "Chosen Product"
    bl_parent_id = "HOARD_PT_library"

    @classmethod
    def poll(cls, context):
        """Only when there's a product to show."""
        return session.product() is not None

    def draw(self, context):
        """The product chosen, and its files."""
        s, ask, layout = session.state, context.window_manager.hoard, self.layout
        p = session.product()
        icon = session.picture(p)
        if icon and session.preferences().view == "LIST":   # (it's big enough already, among the pictures)
            layout.template_icon(icon_value=icon, scale=min(_across(context), 10))
        _wrapped(layout, context, p.name, limit=3)
        sub = layout.column()
        sub.active = False
        yours = isinstance(p, library.Project)   # (one of your Unity projects, not a product)
        _wrapped(sub, context, f"{p.creator} · {p.location}" if yours else f"{p.creator} · {library.label(p.store)}", limit=2)
        for note in filter(None, (p.note, p.your_note)):
            _wrapped(layout.box(), context, note, "TEXT", limit=6)
        if p.store == "Local":
            sub = layout.row()
            sub.enabled = not s.drawing
            under_way = s.drawing and s.drawing["of"] == p.key
            sub.operator("hoard.make_picture", icon="RENDER_STILL", text=say("Drawing its picture...") if under_way else say("Make Its Picture"), translate=False)
        row = layout.row(align=True)
        if p.url or p.page:
            row.operator("hoard.open_page", icon="URL")
        row.operator("hoard.open_folder", icon="FILE_FOLDER")
        if not yours:
            layout.operator("hoard.open_in_hoard", **({"icon_value": session.logo()} if session.logo() else {"icon": "WINDOW"}))
        if s.busy and s.busy != session.LOADING:
            layout.progress(factor=s.part, text=say("Looking inside... {}%").format(int(s.part * 100)))
            return
        held = s.contents
        if s.failed or held is None:
            if s.failed:
                _wrapped(layout, context, say(s.failed), "ERROR")
            return
        if held.items:
            if len(held.items) > session.FEW or ask.find:
                self.search(context, layout, ask)
            self.kinds(context, layout, ask, held)
            self.folders(context, layout)
            listed = self.files(context, layout, ask) if s.files else True
            if ask.find.strip() and not s.files:
                _wrapped(layout, context, say("Nothing matches."), "INFO")
            ticked = session.ticked() if ask.kind == contents.MODEL else []   # (in other folders too)
            if ask.kind == contents.MODEL and (len(s.files) > 1 or ticked):
                row = layout.row(align=True)
                row.operator("hoard.tick", text="Tick All").on = True
                sub = row.row(align=True)
                sub.enabled = bool(ticked)
                sub.operator("hoard.tick", text="Untick All").on = False
            if ticked:
                self.several(context, layout, ask, ticked)
            elif 0 <= ask.file < len(s.files):
                item = s.files[ask.file]
                self.file(context, layout, ask, item)
                if item.kind in (*contents.PREFABS, contents.SCENE):
                    self.parts(context, layout, ask.file, item)
                big = min(_across(context) - 1, max(_tall(context) / 2, 10))
                picture = listed and seeing.picture(item, _sharp(context, big))   # (it's big enough already, among the pictures)
                if picture:   # (below the button: that stays where it is as the picture comes)
                    layout.box().template_icon(icon_value=picture, scale=big)
        else:
            _wrapped(layout, context, say("There's nothing in it that Blender can open."), "INFO")
        if held.unread:
            box = layout.box()
            for name, why in held.unread[:3]:
                _wrapped(box, context, name, "ERROR", limit=2)
                _wrapped(box, context, say(why), limit=3)
            if len(held.unread) > 3:
                box.label(text=say("and {} more").format(len(held.unread) - 3), translate=False)

    @staticmethod
    def search(context, layout, ask):
        """What to search its files for, and whether they're shown in their folders."""
        row = layout.row(align=True)
        _search_box(row, ask, "find")
        row.prop(session.preferences(), "folders", text="", icon="FILE_FOLDER")

    @staticmethod
    def folders(context, layout):
        """The folder that's open: where it is, the way out of it, and those in it."""
        s = session.state
        if s.tree is None or not s.place and not s.folders:
            return
        out = s.tree.outward(s.place)
        col = layout.column(align=True)
        if out is not None:
            col.operator("hoard.open_in", text=" / ".join(s.place[len(out):]), translate=False, icon="FILE_PARENT", emboss=False).to = "/".join(out)
        elif s.place:   # (the outermost, in a box of its own: what it all came out of)
            _wrapped(col.box(), context, " / ".join(s.place), FOLDER_ICONS[contents.sort_of(s.place, 0)], limit=2)
        for name, to, count in s.folders[:MOST_FOLDERS]:
            row = col.row(align=True)
            both = row.split(factor=0.82, align=True)
            left = both.row(align=True)
            left.alignment = "LEFT"
            sort = contents.sort_of(to, len(s.place))   # (a package, a .zip or Assets: not like the folders in them)
            button = left.operator("hoard.open_in", text=name, translate=False, icon=FOLDER_ICONS[sort], emboss=False)
            button.to, button.sort = "/".join(to), sort or ""
            right = both.row(align=True)
            right.alignment, right.active = "RIGHT", False
            right.label(text=f"{count:,}", translate=False)
        if len(s.folders) > MOST_FOLDERS:
            col.label(text=say("and {} more").format(len(s.folders) - MOST_FOLDERS), translate=False)

    @staticmethod
    def files(context, layout, ask) -> bool:
        """Its files, as you like to see them. Are they a list? They are when there's no picture of any of them to be had."""
        shown, s = session.preferences(), session.state
        s.drawn = True
        if s.pictured:
            row = layout.row(align=True)
            row.prop(shown, "view_files", expand=True)
            if shown.view_files == "PICTURES":
                _sizes(row, context, files=True)
                _pictures(layout, context, shown.wide_files, len(s.files), s.first_file, _file_tile, files=True)
                return False
        layout.template_list("HOARD_UL_files", "", ask, "files", ask, "file", rows=min(max(len(s.files), 3), NO_ROOM))
        return True

    @staticmethod
    def kinds(context, layout, ask, held):
        """The kinds of file it has, to choose one: over as many lines as they need."""
        col, row, room = layout.column(align=True), None, 0
        for kind, name in ((contents.AVATAR, "Avatars"), (contents.PREFAB, "Prefabs"), (contents.SCENE, "Scenes"), (contents.MODEL, "Models"), (contents.BLEND, "Blend files"),
                           (contents.MATERIAL, "Materials"), (contents.IMAGE, "Images")):
            n = len(held.of(kind))
            if not n:
                continue
            n = session.state.matches.get(kind, n)
            text = f"{say(name)} {n:,}"
            if row is None or room < _wide(text) + 3:
                row, room = col.row(align=True), _across(context) * 2.9
            room -= _wide(text) + 3
            row.prop_enum(ask, "kind", kind, text=text)

    @staticmethod
    def several(context, layout, ask, ticked):
        """The models ticked: how many and how big, and the button for them all."""
        sub = layout.column()
        sub.active = False
        _wrapped(sub, context, say("{} of {} ticked").format(len(ticked), len(session.state.contents.of(contents.MODEL))) + f" ({_size(sum(f.size or 0 for f in ticked))})")
        col = layout.column(align=True)
        col.scale_y = 1.4
        row = col.row(align=True)
        row.operator("hoard.import_models", icon="IMPORT", translate=False,
                     text=say("Import {} Models").format(len(ticked)) if len(ticked) > 1 else say("Import 1 Model"))
        _settings_button(row, contents.MODEL)

    @staticmethod
    def file(context, layout, ask, item):
        """The file chosen: where it is, and the button for it."""
        sub = layout.column()
        sub.active = False
        _wrapped(sub, context, f"{item.where} ({_size(item.size)})", limit=3)
        col = layout.column(align=True)
        col.scale_y = 1.4
        if item.kind == contents.IMAGE:
            row = col.row(align=True)
            row.operator("hoard.import_picture", text="Add image", icon="IMAGE_DATA").at = ask.file
            op = row.operator("hoard.import_picture", text="As a material", icon="MATERIAL")
            op.at, op.material = ask.file, True
            return
        if item.kind == contents.SCENE:
            row = col.row(align=True)
            _import_button(row, item, ask.file, text="Import", icon="IMPORT")
            _settings_button(row, item.kind)
            sub = layout.column()
            sub.active = False
            _wrapped(sub, context, say("Its models and prefabs come in where the scene has them. Lights, cameras, terrain and scripts stay in Unity."), "INFO")
            return
        if item.kind in (*contents.PREFABS, contents.MATERIAL):
            row = col.row(align=True)
            _import_button(row, item, ask.file, text="Import", icon="IMPORT")
            _settings_button(row, item.kind)
            if item.kind == contents.MATERIAL:
                sub = layout.column()
                sub.active = False
                _wrapped(sub, context, say("Or drag its picture or its name onto a part of something in the 3D View."), "VIEW_PAN")
            return
        if item.kind == contents.BLEND:
            _import_button(col, item, ask.file, text="Choose what to import...", icon="IMPORT")
            return
        if not importing.importers(item.name):
            _wrapped(layout, context, say("This Blender can't open {} files.").format(os.path.splitext(item.name)[1].lower()), "INFO")
            return
        row = col.row(align=True)
        _import_button(row, item, ask.file, text="Import", icon="IMPORT")
        _settings_button(row, item.kind)
        if item.name.lower().endswith(".vrm") and not importing.operator("import_scene.vrm"):
            _wrapped(layout, context, say("With the VRM add-on, Blender also brings in its expressions, springs and materials."), "INFO")


    @staticmethod
    def parts(context, layout, at, item):
        """What a prefab is made of, once you ask."""
        open_ = session.state.open_parts == seeing.key(item)
        layout.operator("hoard.whats_in_it", icon="DISCLOSURE_TRI_DOWN" if open_ else "DISCLOSURE_TRI_RIGHT").at = at
        if not open_:
            return
        box, made = layout.box(), seeing.parts(item)
        if made is None:
            box.label(text="Reading it...")
            return
        if isinstance(made, str):
            _wrapped(box, context, say(made), "ERROR")
            return
        for text, icon in _said(made):
            _wrapped(box, context, text, icon)
        if not any(p["part"] for p in made["parts"]):
            return
        ask, parts = context.window_manager.hoard, made["parts"]
        if len(parts) > session.FEW:
            _search_box(box, ask, "part")
            words = ask.part.casefold().split()
            parts = [p for p in parts if all(any(w in t.casefold() for t in (p["name"], *(m["name"] for m in p["materials"]))) for w in words)]
            if not parts:
                _wrapped(box, context, say("Nothing matches."), "INFO")
        col = box.column(align=True)
        for p in parts[:MOST_PARTS]:
            row = col.row(align=True)
            row.active = not p["hidden"]
            if p["deep"]:
                row.separator(factor=min(p["deep"], 6) * 1.5)
            icon = "HIDE_ON" if p["hidden"] else "PARTICLES" if p["particles"] else "MESH_DATA" if p["part"] else "OUTLINER_OB_ARMATURE" if p["of"] else "EMPTY_AXIS"
            _named(row, context, p["name"], ", ".join(m["name"] for m in p["materials"]) or None, icon=icon)
        more = len(parts) - MOST_PARTS + (0 if ask.part.strip() else made["more"])
        if more > 0:
            box.label(text=say("and {} more").format(more), translate=False)


def _said(made: dict) -> list[tuple[str, str]]:
    """What a prefab is made of, in sentences: (one, its icon)."""
    seen = [p for p in made["parts"] if p["part"]]
    hidden = sum(p["hidden"] for p in seen)
    if seen:
        words = [say("It's a whole avatar.")] if made["avatar"] else []
        words.append(say("It has 1 part.") if len(seen) == 1 else say("It has {} parts.").format(f"{len(seen):,}"))
        if hidden:
            words.append(say("1 is hidden at first.") if hidden == 1 else say("{} are hidden at first.").format(f"{hidden:,}"))
        out = [(" ".join(words), "NONE")]
    else:
        out = [(say("There's nothing to see in it. Prefabs like this hold things such as settings, sounds or lights."), "INFO")]
    if made.get("left"):
        out.append((say("Not brought in: {}.").format(importing.not_brought(made["left"])), "INFO"))
    needs = sum(made["needs"].values())
    if needs:
        out.append((say("Files it uses that Hoard couldn't find: {}.").format(needs), "ERROR"))
    if made["odd"]:
        out.append((say("Couldn't read the parts of {}.").format(", ".join(made["odd"][:5])), "ERROR"))
    return out


class HOARD_PT_toggles(_Tab, bpy.types.Panel):
    """The toggles of the avatar you've selected."""
    bl_label = "Toggles"
    bl_parent_id = "HOARD_PT_library"

    @classmethod
    def poll(cls, context):
        """Only for an avatar, or a part of one, that has some."""
        return switching.holder_of(context.active_object) is not None

    def draw(self, context):
        """Its menus, with those in them, as they are in VRChat: each opens and closes."""
        holder, ask = switching.holder_of(context.active_object), context.window_manager.hoard
        layout, text = self.layout, str(holder.get(switching.HELD))
        col = layout.column(align=True)
        col.label(text=holder.name, icon="OUTLINER_OB_ARMATURE" if holder.type == "ARMATURE" else "OBJECT_DATA", translate=False)
        self.many, self.sliders, self.lows, self.begins = switching.listed(text), switching.sliders(text), switching.lows(text), switching.begins(text)
        self.holder, self.unseen, self.room, self.left = holder, ask.unseen, MOST_TOGGLES, 0
        self.wide = context.region.width / (context.preferences.system.ui_scale or 1.0) > 420
        beyond, words = switching.beyond(text), ask.toggle.casefold().split()
        row = layout.row(align=True)
        if len(self.many) > FEW_TOGGLES or words:
            _search_box(row, ask, "toggle")
        if any(self.begins.values()) or any(on for *_, on in self.many):
            row.operator("hoard.reset_toggles", text="" if len(self.many) > FEW_TOGGLES or words else None, icon="LOOP_BACK")
        if beyond:
            row.prop(ask, "unseen", text="", icon="GHOST_ENABLED")
        if any(self.begins.get(k) and k not in self.sliders for k in self.begins):
            aside = layout.row()
            aside.active = False
            aside.label(text=say("On by default"), icon="SOLO_ON", translate=False)
        if words:
            self.found(layout, words, switching.unseen(text) if ask.unseen else [])
        else:
            for menu in switching.menus(text):
                self.inside(layout.column(align=True), menu)
        if self.left:
            _wrapped(layout, context, say("And {} more. Search for one to see it.").format(self.left))
        elif words and self.room == MOST_TOGGLES:
            layout.label(text="Nothing found.")
        if beyond and not ask.unseen:
            _wrapped(layout, context, say("More in its VRChat menu that Hoard can't show in Blender: {}.").format(beyond), "INFO")

    def found(self, layout, words: list[str], unseen: list) -> None:
        """Those with all the words you search for in their names, or their menus', under the menus they're in."""
        menu = col = None
        those = [(n, i, name, on) for n, i, name, on in self.many] + [(n, -1, name, False) for n, name in unseen]
        for prefab, toggle, name, on in sorted(those, key=lambda t: (t[0], t[2].rpartition("/")[0].casefold())):
            if not all(w in name.casefold() for w in words):
                continue
            within, _, own = name.rpartition("/")
            if (prefab, within) != menu:
                menu, col = (prefab, within), layout.column(align=True)
                if within:
                    col.label(text=within.replace("/", " > "), translate=False)
            self.one(col, prefab, toggle, own, on)

    def inside(self, col, menu) -> None:
        """What's in a menu: its toggles, and the menus in it, each with how many of its toggles are on."""
        prefab, place = menu.place
        for toggle, name, on in menu.items:
            self.one(col, prefab, toggle, name, on)
        for name in menu.unseen if self.unseen else ():
            self.one(col, prefab, -1, name, False)
        for other in menu.menus.values():
            if not other.count and not self.unseen:
                continue
            is_open = opened_menu(self.holder, other, len(self.many))
            box = col.box().column(align=True)
            row = box.row(align=True)
            title = row.row(align=True)
            title.alignment = "LEFT"
            op = title.operator("hoard.open_menu", text=other.name, icon="TRIA_DOWN" if is_open else "TRIA_RIGHT", emboss=False, translate=False)
            op.prefab, op.place, op.open = other.place[0], other.place[1], not is_open
            count = row.row()
            count.alignment, count.active = "RIGHT", False
            count.label(text=f"{other.on} / {other.count}" if other.count else "", translate=False)
            if is_open:
                self.inside(box, other)

    def one(self, col, prefab: int, toggle: int, name: str, on: bool) -> None:
        """One toggle or slider (toggle: which; -1 for one that does nothing here)."""
        if self.room <= 0:
            self.left += 1
            return
        self.room -= 1
        row = col.row(align=True)
        if toggle < 0:
            row.enabled = False
            row.label(text=name, icon="GHOST_DISABLED", translate=False)
            return
        if (prefab, toggle) in self.sliders:   # (a slider: a button for each of a few places it can be)
            at, low = self.sliders[(prefab, toggle)], self.lows.get((prefab, toggle), 0.0)
            if self.wide:
                row = row.split(factor=0.4, align=True)
            else:   # (its name over them: beside them there'd be no room for it)
                row = col.column(align=True)
            row.label(text=name, icon="IPO_LINEAR", translate=False)
            row = row.row(align=True)
            for step in switching.STEPS:
                op = row.operator("hoard.toggle", text=f"{round((low + step * (1 - low)) * 100)}", depress=abs(at - step) < 0.01, translate=False)
                op.prefab, op.toggle, op.on, op.value = prefab, toggle, step > 0, step
            return
        op = row.operator("hoard.toggle", text=name, icon="CHECKBOX_HLT" if on else "CHECKBOX_DEHLT", depress=on, translate=False)
        op.prefab, op.toggle, op.on, op.first = prefab, toggle, not on, bool(self.begins.get((prefab, toggle)))
        if op.first:
            row.label(text="", icon="SOLO_ON")


def opened_menu(holder, menu, many: int) -> bool:
    """Is one of an avatar's menus open? As you left it, or when it has few toggles in all (many), to begin with."""
    return session.state.menus_open.get((holder.name, *menu.place), many <= FEW_TOGGLES)


class HOARD_PT_plain(_Tab, bpy.types.Panel):
    """The materials that were left plain (loading.py), and ways to load them."""
    bl_label = "Materials Left Plain"
    bl_parent_id = "HOARD_PT_library"

    @classmethod
    def poll(cls, context):
        """Only when there are some, and nothing's coming in."""
        return session.state.bar is None and any(loading.HELD in m for m in bpy.data.materials)

    def draw(self, context):
        """How many, why, and the two ways."""
        layout, those = self.layout, [m for m in bpy.data.materials if loading.HELD in m]
        _wrapped(layout, context, say("{} materials show one plain color, so that their textures don't fill your computer's memory.").format(len(those)), "MATERIAL")
        col = layout.column(align=True)
        for which, text, icon in (("CHOSEN", say("Load on What's Selected"), "RESTRICT_SELECT_OFF"), ("ALL", say("Load Them All"), "TEXTURE")):
            col.operator("hoard.load_materials", text=text, icon=icon, translate=False).which = which


class HOARD_PT_particles(_Tab, bpy.types.Panel):
    """The particle systems of the avatar you've selected, or of the whole scene."""
    bl_label = "Particles"
    bl_parent_id = "HOARD_PT_library"

    @classmethod
    def poll(cls, context):
        """Only when there are some."""
        return any(particles.MARK in ob for ob in context.view_layer.objects)

    def draw(self, context):
        """All of them at once, and each: whether it shows, and playing one that only plays once."""
        layout, those = self.layout, particles.of(context.active_object)
        shown = [not ob.hide_get() for ob in those]
        row = layout.row(align=True)
        for text, on in ((say("Show All"), True), (say("Hide All"), False)):
            part = row.row(align=True)
            part.enabled = any(s != on for s in shown)
            part.operator("hoard.show_particles", text=text, icon="HIDE_OFF" if on else "HIDE_ON", translate=False).on = on
        col = layout.column(align=True)
        for ob, on in zip(those[:MOST_TOGGLES], shown):
            row = col.row(align=True)
            op = row.operator("hoard.show_particles", text=ob.name, icon="HIDE_OFF" if on else "HIDE_ON", depress=on, translate=False)
            op.name, op.on = ob.name, not on
            if ob.get(particles.MARK) == "once":
                row.operator("hoard.play_particles", text="", icon="PLAY").name = ob.name
        if len(those) > MOST_TOGGLES:
            layout.label(text=say("and {} more").format(len(those) - MOST_TOGGLES), translate=False)
        if any(particles.outgrown(context.scene, ob) for ob in those):
            col = layout.column(align=True)
            _wrapped(col, context, say("The scene begins or ends elsewhere, or has another frame rate, than when these came in."), "INFO")
            col.operator("hoard.fit_particles", icon="FILE_REFRESH")
        if any(ob.particle_systems for ob in those):
            col = layout.column(align=True)
            _wrapped(col, context, say("To see any frame as it should be, play from the first one, or bake them:"))
            row = col.row(align=True)
            row.operator("ptcache.bake_all").bake = True
            row.operator("ptcache.free_bake_all", text="", icon="X")
        cycles = getattr(context.scene, "cycles", None) if context.scene.render.engine == "CYCLES" else None
        if cycles is not None and cycles.transparent_max_bounces < THROUGH:
            col = layout.column(align=True)
            _wrapped(col, context, say("Cycles draws black where there are more see-through particles, one behind another, than this:"), "INFO")
            col.prop(cycles, "transparent_max_bounces")


class HOARD_PT_lighting(_Tab, bpy.types.Panel):
    """A Unity scene's baked lighting: whether it's on, and how strong."""
    bl_label = "Baked Lighting"
    bl_parent_id = "HOARD_PT_library"

    @classmethod
    def poll(cls, context):
        """Only when something here has some."""
        return bool(lighting.groups())

    def draw(self, context):
        """One switch and one strength, for all that has it. (What came from another file keeps a strength of its own.)"""
        layout, on = self.layout, lighting.is_on()
        op = layout.operator("hoard.switch_lighting", text=say("Unity's baked light"), icon="OUTLINER_OB_LIGHT" if on else "LIGHT", depress=on, translate=False)
        op.on = not on
        col = layout.column(align=True)
        col.active = on
        for group in lighting.groups():
            col.prop(group.nodes[lighting.STRENGTH].outputs[0], "default_value", text=say("Strength"), translate=False)


def _limb_names(tails) -> dict[str, str]:
    """What each limb and tail is called, in Blender's language."""
    return {"Left arm": say("Left arm"), "Right arm": say("Right arm"), "Left leg": say("Left leg"), "Right leg": say("Right leg"),
            **{tail: say("Tail") if len(tails) < 2 else say("Tail {}").format(n) for n, tail in enumerate(tails, 1)}}


def _both_ways(rig, seen: tuple | None = None) -> dict[str, str]:
    """{what can go from IK to FK and back: what it's called}: the back, the head, each limb and each tail."""
    seen = seen or posing.added(rig)
    body, tails = posing.body(rig, seen), posing.tails(rig, seen)
    names = _limb_names(tails)
    return {**({posing.SPINE: say("Back")} if body and body["reach"] and posing.IK in rig.pose.bones[body["reach"]] else {}), **({posing.HEAD: say("Head")} if posing.head(rig, seen) else {}),
            **{limb: names[limb] for limb, k in {**posing.kept(rig, seen), **tails}.items() if k["fk"]}}


class HOARD_PT_posing(_Tab, bpy.types.Panel):
    """Controls to pose the avatar you've selected."""
    bl_label = "Pose Controls"
    bl_parent_id = "HOARD_PT_library"

    @classmethod
    def poll(cls, context):
        """Only for an avatar, or a part of one, whose body, arms, legs or tail Hoard knows."""
        rig = posing.rig_of(context.active_object)
        return rig is not None and bool(posing.KEPT in rig or posing.limbs_of(rig) or posing.body_of(rig) or strands.of(rig))   # (a tail is on a body)

    def draw(self, context):
        """Adding them; or each limb, how far it follows its control, and taking them away."""
        layout, rig = self.layout, posing.rig_of(context.active_object)
        layout.label(text=rig.name, icon="OUTLINER_OB_ARMATURE", translate=False)
        if posing.KEPT not in rig:
            layout.operator("hoard.add_controls", icon="CON_KINEMATIC")
            _wrapped(layout, context, say("Move the hips, a hand, a foot, the chest, the head or the tip of a tail, and the rest of it follows. Or turn bones that join up. The avatar's own bones stay as they are."))
            return
        seen = posing.added(rig)   # (looked up once: this is drawn all the while something's moved)
        col, body, tails = layout.column(align=True), posing.body(rig, seen), posing.tails(rig, seen)
        names = _limb_names(tails)
        if body:
            row, following = col.split(factor=0.42, align=True), posing.follows(rig, body) > 0.5
            row.label(text=say("Body"), translate=False)
            row = row.row(align=True)
            for way, on in ((say("On"), True), (say("Off"), False)):
                row.operator("hoard.turn_body", text=way, depress=following == on, translate=False).on = on
            if body["reach"] and posing.IK in rig.pose.bones[body["reach"]]:
                self._ways(col, rig, posing.SPINE, say("Back"), body["reach"], "IK" if posing.bends(rig, body) > 0.5 else "FK", following)
            top = posing.head(rig, seen)
            if top:
                self._ways(col, rig, posing.HEAD, say("Head"), top["hold"], "IK" if posing.follows(rig, top) > 0.5 else "FK", following or posing.alone(top))
        for limb, k in [*posing.kept(rig, seen).items(), *tails.items()]:
            self._ways(col, rig, limb, names[limb], k["hold"], posing.way_of(rig, k), off=bool(k["fk"]))
        self._selected(layout, context, rig, seen)
        if body and top and posing.too_far(rig, top):
            _wrapped(layout, context, say("The neck or the head is bent more than {}° here. It looks more natural when the chest turns too.").format(round(degrees(posing.TOO_FAR))), icon="INFO")
        if posing.lacks(rig, seen):
            layout.operator("hoard.add_controls", text=say("Add the Rest of Its Controls"), icon="CON_KINEMATIC", translate=False)
        layout.prop(rig.pose, "use_auto_ik")   # (Blender's own, by its own name)
        layout.operator("hoard.remove_controls", icon="X")

    @staticmethod
    def _selected(layout, context, rig, seen: tuple) -> None:
        """The control that's selected: what it goes with, and its numbers: how much of it its forearm, its shoulder, its neck or the chest takes."""
        bone = context.active_pose_bone
        if bone is None or bone.id_data != rig:
            return
        names, places = posing.shares_of(bone), riding.controls(rig, seen).get(bone.name, {})
        if not names and not places and pivoting.ROUND not in bone:
            return
        called = {posing.TWIST: say("Forearm Twist") if "arm|" in bone.bone[posing.PART] else say("Shin Twist"),
                  posing.NECK: say("Neck Share"), posing.LEAN: say("Chest Lean"), posing.AHEAD: say("Turn with the Body"),
                  posing.SHRUG: say("Shoulder Share"), posing.ALONG: say("Turn with the Body"), posing.SEES: say("Eyes Look Here"), posing.GLANCES: say("Head Turns Here")}
        box = layout.box()
        box.label(text=bone.name, icon="BONE_DATA", translate=False)
        if places:
            col = box.column(align=True)
            col.label(text=say("Goes With"), translate=False)
            grid = col.grid_flow(row_major=True, columns=2, even_columns=True, align=True)
            kinds = {riding.NOTHING: say("Nothing"), riding.FLOOR: say("Floor Circle"), riding.HIPS: say("Hips"), riding.CHEST: say("Chest"), riding.FACE: say("Head"),
                     riding.END: say("Hand") if "arm|" in bone.bone[posing.PART] else say("Foot")}
            for to in places:
                grid.operator("hoard.go_with", text=kinds[to], depress=bone[riding.WITH] == to, translate=False).to = to
        if pivoting.ROUND in bone:
            col = box.column(align=True)
            col.label(text=say("Turns Round"), translate=False)
            row = col.row(align=True)
            for to, name in ((pivoting.AT_HIPS, say("Hips")), (pivoting.AT_MIDDLE, say("Body's Middle"))):
                row.operator("hoard.turn_round", text=name, depress=bone[pivoting.ROUND] == to, translate=False).to = to
        col = box.column(align=True)
        for name in names:
            col.prop(bone, f'["{name}"]', text=called[name], slider=True, translate=False)

    @staticmethod
    def _ways(col, rig, limb: str, name: str, hold: str, now: str, enabled: bool = True, off: bool = False) -> None:
        """A row for a limb, a tail, the back or the head: how far it follows its control, and its ways, the one it's on pressed."""
        row = col.split(factor=0.27, align=True)
        row.enabled = enabled
        row.label(text=name, translate=False)
        wide = len(say("Off")) > 4   # (it needs more room in some languages)
        row = row.split(factor=0.26 if wide else 0.34, align=True)
        row.prop(rig.pose.bones[hold], f'["{posing.IK}"]', text="", slider=True)
        row = row.row(align=True)
        for way in ("IK", "FK", "OFF"):
            part = row.row(align=True)
            part.ui_units_x = 2 if not wide else 4 if way == "OFF" else 1.4   # (the same in every row, so that they stand in line)
            if way == "OFF" and not off:
                part.label(text="")
                continue
            op = part.operator("hoard.turn_limb", text=say("Off") if way == "OFF" else way, depress=way == now, translate=False)
            op.limb, op.ik, op.off = limb, way == "IK", way == "OFF"


class HOARD_PT_picker(_Tab, bpy.types.Panel):
    """A small figure to pick an avatar's controls from."""
    bl_label = "Pick a Control"
    bl_parent_id = "HOARD_PT_posing"
    bl_options = {"DEFAULT_CLOSED"}

    @classmethod
    def poll(cls, context):
        """Only for an avatar with controls."""
        rig = posing.rig_of(context.active_object)
        return rig is not None and posing.KEPT in rig

    def draw(self, context):
        """Which parts show; and each control that does, where it is on an avatar that faces you."""
        layout, rig = self.layout, posing.rig_of(context.active_object)
        called = {"Body": say("Body"), "Arms": say("Arms"), "Legs": say("Legs"), "Fingers": say("Fingers"), "Tails": say("Tail")}
        row = layout.row(align=True)
        for part, there in sorting.parts(rig).items():
            if part in called:   # (the strands' are in a part of their own below)
                row.prop(there, "is_visible", text=called[part], toggle=True, translate=False)
        col = layout.column(align=True)
        for places in sorting.figure(rig):
            row = col.row(align=True)
            row.alignment = "CENTER"
            for bone in places:
                if not bone:
                    row.label(text="", icon="BLANK1")
                    continue
                on = context.mode == "POSE" and sorting.chosen(rig, bone)
                row.operator("hoard.pick", text="", icon="MESH_CIRCLE" if sorting.moves(rig, bone) else "BONE_DATA", depress=on).bone = bone


class HOARD_PT_hands(_Tab, bpy.types.Panel):
    """What closes an avatar's hands."""
    bl_label = "Hands"
    bl_translation_context = OWN
    bl_parent_id = "HOARD_PT_posing"

    @classmethod
    def poll(cls, context):
        """Only for an avatar whose fingers have controls."""
        rig = posing.rig_of(context.active_object)
        return rig is not None and posing.KEPT in rig and bool(gripping.hands(rig))

    def draw(self, context):
        """For each hand, whether its fingers follow their controls, and its sliders; then Hoard's own poses."""
        layout, rig = self.layout, posing.rig_of(context.active_object)
        hands = gripping.hands(rig)
        col = layout.column(align=True)
        row = self._row(col, "")
        for limb in hands:
            row.label(text=say("Left") if limb.startswith("Left") else say("Right"), translate=False)
        row = self._row(col, say("Fingers"))
        for limb, k in hands.items():
            on = gripping.follows(rig, k)
            op = row.operator("hoard.turn_fingers", text=say("On") if on else say("Off"), depress=on, translate=False)
            op.limb, op.on = limb, not on
        for name, called in ((gripping.FIST, say("Fist")), (gripping.THUMB, say("Thumb")), (gripping.SPREAD, say("Spread"))):
            row = self._row(col, called)
            for k in hands.values():
                part = row.row(align=True)
                part.enabled = gripping.follows(rig, k)
                part.prop(rig.pose.bones[k["hold"]], f'["{name}"]', text="", slider=True)
        ask = context.window_manager.hoard
        col = layout.column(align=True)
        if len(hands) > 1:
            col.row(align=True).prop(ask, "hands", expand=True)
        grid = col.grid_flow(row_major=True, columns=3, even_columns=True, align=True)
        called = {"OPEN": say("Open Hand"), "RELAXED": say("Relaxed"), "FIST": say("Fist"), "POINT": say("Point"), "PEACE": say("Peace"), "THUMBS_UP": say("Thumbs Up")}
        for pose in gripping.POSES:
            grid.operator("hoard.strike_pose", text=called[pose], translate=False).pose = pose
        col.operator("hoard.keep_poses", icon="ASSET_MANAGER")

    @staticmethod
    def _row(col, name: str):
        """A row with its name, and room for a number for each hand."""
        row = col.split(factor=0.27, align=True)
        row.label(text=name, translate=False)
        return row.row(align=True)


class HOARD_PT_keyframes(_Tab, bpy.types.Panel):
    """Keyframes on all of an avatar's controls, and a limb from one way to the other over many frames."""
    bl_label = "Keyframes and IK/FK"
    bl_parent_id = "HOARD_PT_posing"
    bl_options = {"DEFAULT_CLOSED"}

    @classmethod
    def poll(cls, context):
        """Only for an avatar with controls."""
        rig = posing.rig_of(context.active_object)
        return rig is not None and posing.KEPT in rig

    def draw(self, context):
        """One button for a pose; then a row for each limb."""
        layout, rig = self.layout, posing.rig_of(context.active_object)
        layout.operator("hoard.key_controls", icon="KEYINGSET")
        first, last = _range(context.scene)
        layout.label(text=say("Frames {} to {}: change to").format(first, last), icon="PREVIEW_RANGE" if context.scene.use_preview_range else "TIME", translate=False)
        col = layout.column(align=True)
        for limb, name in _both_ways(rig).items():
            row = col.split(factor=0.5, align=True)
            row.label(text=name, translate=False)
            for way in ("IK", "FK"):
                op = row.operator("hoard.snap_limb", text=way, translate=False)
                op.limb, op.ik = limb, way == "IK"
        layout.prop(context.window_manager.hoard, "every_frame")
        if not context.scene.use_preview_range:
            _wrapped(layout, context, say("For fewer frames, set a preview range in the Timeline first: press P there and drag."))


def _range(scene) -> tuple[int, int]:
    """The first frame and the last: the preview range's, or else the scene's."""
    return (scene.frame_preview_start, scene.frame_preview_end) if scene.use_preview_range else (scene.frame_start, scene.frame_end)


class HOARD_PT_strands(_Tab, bpy.types.Panel):
    """What curls an avatar's hair, its ears, and what it wears."""
    bl_label = "Hair, Ears and Clothes"
    bl_parent_id = "HOARD_PT_posing"
    bl_options = {"DEFAULT_CLOSED"}

    @classmethod
    def poll(cls, context):
        """Wherever pose controls are."""
        return posing.rig_of(context.active_object) is not None

    def draw(self, context):
        """Giving them controls; then a button for each, by what they're on."""
        layout, rig = self.layout, posing.rig_of(context.active_object)
        seen = posing.added(rig)
        there, lack = strands.controls(rig, seen), strands.lacking(rig, seen)
        if lack:
            layout.operator("hoard.add_strands", text=say("Add Controls: {}").format(len(lack)), icon="FORCE_CURVE", translate=False).chosen = False
        elif not there:
            _wrapped(layout, context, say("Hoard finds these by what makes them swing in VRChat, when you import an avatar. For others, select their bones in Pose Mode."))
        if context.mode == "POSE" and any(posing.PART not in bone.bone for bone in context.selected_pose_bones_from_active_object or ()):
            layout.operator("hoard.add_strands", text=say("Add Controls to the Selected Bones"), icon="BONE_DATA", translate=False).chosen = True
        if not there:
            return
        part = sorting.parts(rig).get(sorting.STRANDS)
        if part is not None:
            layout.prop(part, "is_visible", text=say("Show"), toggle=True, translate=False)
        col = layout.column(align=True)
        for on, its in strands.sorted_by(rig, there).items():
            row = col.row(align=True)
            row.label(text=on or rig.name, translate=False)
            op = row.operator("hoard.pick_strands", text=str(len(its)), icon="RESTRICT_SELECT_OFF", translate=False)
            op.on = on
            for n in range(0, len(its), IN_A_ROW):
                row = col.row(align=True)
                for strand in its[n:n + IN_A_ROW]:
                    curl = there[strand]["curl"]
                    row.operator("hoard.pick", text="", icon="FORCE_CURVE", depress=context.mode == "POSE" and sorting.chosen(rig, curl)).bone = curl
                for _ in range(len(its), n + IN_A_ROW):
                    row.label(text="", icon="BLANK1")
        active = strands.strand_of(context.active_pose_bone, rig)
        if active in there and len(there[active]["bones"]) > 1:
            on = bool(there[active]["tip"])
            layout.operator("hoard.tip_strand", text=say("Move It by Its Tip"), icon="CON_KINEMATIC", depress=on, translate=False).on = not on
        layout.operator("hoard.remove_strands", icon="X")


class HOARD_PT_send(_Tab, bpy.types.Panel):
    """Send what's selected to one of your Unity projects."""
    bl_label = "Send to Unity"
    bl_parent_id = "HOARD_PT_library"
    bl_options = {"DEFAULT_CLOSED"}

    @classmethod
    def poll(cls, context):
        """Only when Hoard has a project to send to."""
        return bool(sending.projects())

    def draw(self, context):
        """The project, the folder in it, the name, and the button."""
        layout, ask = self.layout, context.window_manager.hoard
        objects = sending.chosen(context)
        layout.prop(ask, "send_to", text="", icon="FILE_FOLDER")
        col = layout.column(align=True)
        col.prop(ask, "send_in", text="", icon="NEWFOLDER")
        col.prop(ask, "send_as", text="", icon="OUTLINER_OB_ARMATURE", **({"placeholder": sending.name_for(context)} if bpy.app.version >= (4, 1, 0) else {}))
        layout.prop(ask, "send_textures")
        col = layout.column(align=True)
        col.scale_y, col.enabled = 1.4, bool(objects)
        col.operator("hoard.send", icon="EXPORT", translate=False,
                     text=say("Select what to send") if not objects else say("Send 1 Object") if len(objects) == 1 else say("Send {} Objects").format(len(objects)))


class HOARD_PT_used(_Tab, bpy.types.Panel):
    """What this file uses, and its credits list."""
    bl_label = "In This File"
    bl_parent_id = "HOARD_PT_library"
    bl_options = {"DEFAULT_CLOSED"}

    def draw(self, context):
        """The products this file uses, and its credits list."""
        layout, used = self.layout, importing.used_here()
        if not used:
            _wrapped(layout, context, say("What you import with Hoard is listed here, to credit its creators."), "INFO")
            return
        for u in used[:30]:
            col = layout.column(align=True)
            row = col.row(align=True)
            row.label(text=u["name"], translate=False)
            if u["objects"]:
                row.operator("hoard.select_product", text="", icon="RESTRICT_SELECT_OFF").folder = u["folder"]
                row.operator("hoard.keep_asset", text="", icon="ASSET_MANAGER", depress=keeping.is_kept(u["folder"], u["name"])).folder = u["folder"]
            sub = col.column(align=True)
            sub.active, sub.scale_y = False, 0.8
            sub.label(text=u["creator"], translate=False)
            if u["newer"]:
                _wrapped(col, context, say("Hoard has downloaded a newer version since you imported it."), "FILE_REFRESH")
            elif u["waiting"]:
                _wrapped(col, context, say("There's an update for it to download in Hoard."), "IMPORT")
        if len(used) > 30:
            layout.label(text=say("and {} more").format(len(used) - 30), translate=False)
        row = layout.row(align=True)
        row.prop(context.window_manager.hoard, "style", text="")
        row.operator("hoard.copy_credits", icon="COPYDOWN")


# ----------------------------------------------------------------------------- the buttons

class HOARD_OT_reload(bpy.types.Operator):
    """Read the library again."""
    bl_idname = "hoard.reload"
    bl_label = "Reload"
    bl_description = "Read your Hoard library again"
    bl_options = {"INTERNAL"}

    def execute(self, context):
        """Read it again, and what's in the product chosen when it's back."""
        session.load()
        return {"FINISHED"}


class HOARD_OT_choose_product(bpy.types.Operator):
    """Choose a product, from its picture."""
    bl_idname = "hoard.choose_product"
    bl_label = "Choose"
    bl_options = {"INTERNAL"}
    at: IntProperty(default=-1, options={"HIDDEN", "SKIP_SAVE"})

    @classmethod
    def description(cls, context, properties):
        """Its whole name, which a small picture has no room for, and its creator."""
        shown = session.state.shown
        return f"{shown[properties.at].name}\n{shown[properties.at].creator}" if 0 <= properties.at < len(shown) else ""

    def execute(self, context):
        """As a click on its line in the list does."""
        if not 0 <= self.at < len(session.state.shown):
            return {"CANCELLED"}
        context.window_manager.hoard.row = self.at
        return {"FINISHED"}


class HOARD_OT_open_in(bpy.types.Operator):
    """Open a folder of the chosen product."""
    bl_idname = "hoard.open_in"
    bl_label = "Open"
    bl_description = "Show what's in this folder"
    bl_options = {"INTERNAL"}
    to: StringProperty(options={"HIDDEN", "SKIP_SAVE"})
    sort: StringProperty(options={"HIDDEN", "SKIP_SAVE"})   # what kind of folder it is (contents.sort_of), if it isn't like any other

    @classmethod
    def description(cls, context, properties):
        """What it is, when it's a package, a .zip or where a project keeps its files."""
        return {contents.PACKAGE: say("A Unity package. Show what's in it"), contents.ARCHIVE: say("A .zip. Show what's in it"),
                contents.ROOT: say("Where a Unity project or package keeps its files. Show what's in it")}.get(properties.sort, say(cls.bl_description))

    def execute(self, context):
        """Show it."""
        session.open_folder(tuple(part for part in self.to.split("/") if part))
        return {"FINISHED"}


class HOARD_OT_choose_file(bpy.types.Operator):
    """Choose a file, from its picture."""
    bl_idname = "hoard.choose_file"
    bl_label = "Choose"
    bl_options = {"INTERNAL"}
    at: IntProperty(default=-1, options={"HIDDEN", "SKIP_SAVE"})

    @classmethod
    def description(cls, context, properties):
        """Its whole name, which a small picture has no room for, and where it is."""
        files = session.state.files
        return "\n".join((files[properties.at].name, files[properties.at].where)) if 0 <= properties.at < len(files) else ""

    def execute(self, context):
        """As a click on its line in the list does."""
        if not 0 <= self.at < len(session.state.files):
            return {"CANCELLED"}
        context.window_manager.hoard.file = self.at
        return {"FINISHED"}


class HOARD_OT_resize(bpy.types.Operator):
    """Bigger or smaller pictures."""
    bl_idname = "hoard.resize"
    bl_label = "Picture Size"
    bl_options = {"INTERNAL"}
    wide: FloatProperty(options={"HIDDEN", "SKIP_SAVE"})
    first: IntProperty(options={"HIDDEN", "SKIP_SAVE"})
    files: BoolProperty(options={"HIDDEN", "SKIP_SAVE"})   # those of the files in a product
    about: StringProperty(options={"HIDDEN", "SKIP_SAVE"})

    @classmethod
    def description(cls, context, properties):
        """What pressing it does, or why it does nothing."""
        return properties.about

    def execute(self, context):
        """The size the panel worked out, at the page it was on."""
        if self.wide <= 0:
            return {"CANCELLED"}
        if self.files:
            session.preferences().wide_files, session.state.first_file = self.wide, self.first
        else:
            session.preferences().wide, session.state.first = self.wide, self.first
        return {"FINISHED"}


class HOARD_OT_tick(bpy.types.Operator):
    """Tick every model in the list with those that are ticked, or untick them all."""
    bl_idname = "hoard.tick"
    bl_label = "Tick All"
    bl_options = {"INTERNAL"}
    on: BoolProperty(default=True, options={"HIDDEN", "SKIP_SAVE"})

    @classmethod
    def description(cls, context, properties):
        """What each of its two buttons does."""
        return say("Tick every model shown here, to import them together") if properties.on else say("Untick them all")

    def execute(self, context):
        """Those this Blender can open."""
        s = session.state
        ending = lambda f: os.path.splitext(f.name)[1].lower()   # noqa: E731
        opens = {ending(f): bool(importing.importers(f.name)) for f in {ending(f): f for f in s.files}.values()}
        s.ticked = {*s.ticked, *(f for f in s.files if f.kind == contents.MODEL and opens[ending(f)])} if self.on else set()
        return {"FINISHED"}


class HOARD_OT_whats_in_it(bpy.types.Operator):
    """What a prefab is made of."""
    bl_idname = "hoard.whats_in_it"
    bl_label = "What's in It"
    bl_description = "List this prefab's or scene's parts, their materials, and what's hidden at first, without importing it"
    bl_options = {"INTERNAL"}
    at: IntProperty(default=-1, options={"HIDDEN", "SKIP_SAVE"})

    def execute(self, context):
        """Read it, and show it; or put it away again."""
        s = session.state
        if not 0 <= self.at < len(s.files) or s.files[self.at].kind not in (*contents.PREFABS, contents.SCENE):
            return {"CANCELLED"}
        item = s.files[self.at]
        if s.open_parts == seeing.key(item):
            s.open_parts = None
            return {"FINISHED"}
        s.open_parts = seeing.key(item)
        seeing.ask(item)
        return {"FINISHED"}


class HOARD_OT_make_picture(bpy.types.Operator):
    """A picture of something of yours."""
    bl_idname = "hoard.make_picture"
    bl_label = "Make Its Picture"
    bl_description = "Draw what's in this file from it, for its tile here and in Hoard. A picture you chose in Hoard is never replaced"
    bl_options = {"INTERNAL"}

    def execute(self, context):
        """Another Blender draws it."""
        p = session.product()
        if p is None or p.store != "Local":
            return {"CANCELLED"}
        try:
            picturing.start(p)
        except picturing.Cant as e:
            self.report({"INFO"}, say(str(e)))
            return {"CANCELLED"}
        return {"FINISHED"}


class HOARD_OT_turn_to(bpy.types.Operator):
    """Another page of pictures."""
    bl_idname = "hoard.turn_to"
    bl_label = "Turn the Page"
    bl_options = {"INTERNAL"}
    to: IntProperty(min=0, options={"HIDDEN", "SKIP_SAVE"})
    files: BoolProperty(options={"HIDDEN", "SKIP_SAVE"})

    @classmethod
    def description(cls, context, properties):
        """What there's more of."""
        return say("Show more of its files") if properties.files else say("Show more of your products")

    def execute(self, context):
        """The page with this product, or file, on it."""
        setattr(session.state, "first_file" if self.files else "first", self.to)
        return {"FINISHED"}


class HOARD_OT_choose_folder(bpy.types.Operator):
    """Say where the library is."""
    bl_idname = "hoard.choose_folder"
    bl_label = "Choose Folder..."
    bl_description = "Choose your Hoard downloads folder: the one with catalog.json in it"
    bl_options = {"INTERNAL"}
    directory: StringProperty(subtype="DIR_PATH", options={"SKIP_SAVE"})

    def invoke(self, context, event):
        """Ask where it is."""
        context.window_manager.fileselect_add(self)
        return {"RUNNING_MODAL"}

    def execute(self, context):
        """Remember it (which reads it: HoardPreferences.folder)."""
        session.preferences().folder = self.directory
        context.preferences.is_dirty = True
        return {"FINISHED"}


class HOARD_OT_open_page(bpy.types.Operator):
    """The product's page on its store."""
    bl_idname = "hoard.open_page"
    bl_label = "Store Page"
    bl_description = "Open this product's page on its store, in your browser"
    bl_options = {"INTERNAL"}

    def execute(self, context):
        """The page Hoard opens for you, checked as the catalog was read."""
        p = session.product()
        if p is None or not (p.url or p.page):
            return {"CANCELLED"}
        return bpy.ops.wm.url_open(url=p.url or p.page)


class HOARD_OT_open_in_hoard(bpy.types.Operator):
    """The product, in the Hoard app."""
    bl_idname = "hoard.open_in_hoard"
    bl_label = "Open in Hoard"
    bl_description = "Show this product in the Hoard app (6.0 or newer): its details, updates, tags and note"
    bl_options = {"INTERNAL"}

    def execute(self, context):
        """By a hoard:// link, which your system hands to Hoard (hoard/links.py), with the product's folder in it."""
        p = session.product()
        if p is None:
            return {"CANCELLED"}
        webbrowser.open("hoard://downloaded/" + quote(p.folder))
        return {"FINISHED"}


class HOARD_OT_open_folder(bpy.types.Operator):
    """The product's folder."""
    bl_idname = "hoard.open_folder"
    bl_label = "Folder"
    bl_description = "Show its folder"
    bl_options = {"INTERNAL"}

    def execute(self, context):
        """Only a real folder, inside the library."""
        p = session.product()
        path = session.state.lib.folder(p) if p else None
        if path is None:
            self.report({"ERROR"}, say("That folder isn't there any more."))
            return {"CANCELLED"}
        return bpy.ops.wm.path_open(filepath=str(path))


class HOARD_OT_select_product(bpy.types.Operator):
    """Select what came from a product."""
    bl_idname = "hoard.select_product"
    bl_label = "Select"
    bl_description = "Select everything from this product"
    bl_options = {"UNDO", "INTERNAL"}
    folder: StringProperty(options={"HIDDEN", "SKIP_SAVE"})

    def execute(self, context):
        """The objects marked with it."""
        importing._object_mode(context)
        first = None
        for ob in context.view_layer.objects:
            held = importing.marked(ob)
            mine = bool(held) and held["folder"] == self.folder
            ob.select_set(mine)
            if mine and ob.select_get():
                first = first or ob
        if first:
            context.view_layer.objects.active = first
        return {"FINISHED"}


class HOARD_OT_keep_asset(bpy.types.Operator):
    """Keep a product in the Asset Browser."""
    bl_idname = "hoard.keep_asset"
    bl_label = "Keep in the Asset Browser"
    bl_description = "Keep a copy of this in Blender's Asset Browser, in the library called Hoard, to drag into any file"
    bl_options = {"INTERNAL"}
    folder: StringProperty(options={"HIDDEN", "SKIP_SAVE"})

    def execute(self, context):
        """Its collection, as it is in this file now."""
        importing._object_mode(context)
        context.window_manager.progress_begin(0, 1)
        try:
            name = keeping.keep(context, self.folder)
        except keeping.Cant as e:
            self.report({"ERROR"}, say(e.args[0]).format(*e.args[1:]))
            return {"CANCELLED"}
        finally:
            context.window_manager.progress_end()
        self.report({"INFO"}, say("Kept {} in the Asset Browser, in the library called Hoard.").format(name))
        return {"FINISHED"}


class HOARD_OT_toggle(bpy.types.Operator):
    """Turn one of an avatar's toggles on or off."""
    bl_idname = "hoard.toggle"
    bl_label = "Toggle"
    bl_description = "Show or hide what this toggle does in VRChat, with the shape keys it sets"
    bl_options = {"UNDO", "INTERNAL"}
    prefab: IntProperty(options={"HIDDEN", "SKIP_SAVE"})
    toggle: IntProperty(options={"HIDDEN", "SKIP_SAVE"})
    on: BoolProperty(options={"HIDDEN", "SKIP_SAVE"})
    value: FloatProperty(default=-1.0, options={"HIDDEN", "SKIP_SAVE"})   # (for a slider: where to put it, 0 to 1)
    first: BoolProperty(options={"HIDDEN", "SKIP_SAVE"})   # (it's on by default)

    @classmethod
    def description(cls, context, properties):
        """What the tooltip says."""
        return say(cls.bl_description) + (".\n" + say("On by default") if properties.first else "")

    def execute(self, context):
        """On the avatar you've selected."""
        holder = switching.holder_of(context.active_object)
        if holder is None or not any((n, i) == (self.prefab, self.toggle) for n, i, _, _ in switching.listed(str(holder.get(switching.HELD)))):
            return {"CANCELLED"}
        importing._object_mode(context)
        switching.switch(holder, self.prefab, self.toggle, self.on, self.value if self.value >= 0 else None)
        return {"FINISHED"}


class HOARD_OT_open_menu(bpy.types.Operator):
    """Open or close one of an avatar's menus in the panel."""
    bl_idname = "hoard.open_menu"
    bl_label = "Open or Close"
    bl_description = "Show or hide what's in this menu. Shift-click to do the same with the menus in it"
    bl_options = {"INTERNAL"}
    prefab: IntProperty(options={"HIDDEN", "SKIP_SAVE"})
    place: StringProperty(options={"HIDDEN", "SKIP_SAVE"})
    open: BoolProperty(options={"HIDDEN", "SKIP_SAVE"})
    all: BoolProperty(options={"HIDDEN", "SKIP_SAVE"})

    def invoke(self, context, event):
        """With those in it, when Shift is held."""
        self.all = event.shift
        return self.execute(context)

    def execute(self, context):
        """Of the avatar you've selected."""
        holder = switching.holder_of(context.active_object)
        if holder is None:
            return {"CANCELLED"}
        top = next((m for m in switching.menus(str(holder.get(switching.HELD))) if m.place[0] == self.prefab), None)
        waiting = [top] if top is not None else []
        while waiting:
            menu = waiting.pop()
            waiting += menu.menus.values()
            if menu.place[1] == self.place or self.all and menu.place[1].startswith(self.place + "/"):
                session.state.menus_open[(holder.name, *menu.place)] = self.open
        return {"FINISHED"}


class HOARD_OT_reset_toggles(bpy.types.Operator):
    """Put an avatar's toggles back as they begin."""
    bl_idname = "hoard.reset_toggles"
    bl_label = "Reset Toggles"
    bl_description = "Put every toggle and slider back to how the avatar has it by default"
    bl_options = {"UNDO", "INTERNAL"}

    @classmethod
    def poll(cls, context):
        """For an avatar whose toggles' beginnings were kept with it."""
        holder = switching.holder_of(context.active_object)
        return holder is not None and bool(switching.begins(str(holder.get(switching.HELD))))

    def execute(self, context):
        """On the avatar you've selected."""
        importing._object_mode(context)
        switching.reset(switching.holder_of(context.active_object))
        return {"FINISHED"}


class HOARD_OT_show_particles(bpy.types.Operator):
    """Show or hide particle systems."""
    bl_idname = "hoard.show_particles"
    bl_label = "Show or Hide Particles"
    bl_description = "Show or hide these particles, in the viewport and in renders"
    bl_options = {"UNDO", "INTERNAL"}
    name: StringProperty(options={"HIDDEN", "SKIP_SAVE"})   # which: none, for all that are listed
    on: BoolProperty(options={"HIDDEN", "SKIP_SAVE"})

    def execute(self, context):
        """The one, or all of them."""
        those = [ob for ob in particles.of(context.active_object) if self.name in ("", ob.name)]
        particles.show(those, self.on)
        return {"FINISHED"} if those else {"CANCELLED"}


class HOARD_OT_play_particles(bpy.types.Operator):
    """Play a particle system that only plays once."""
    bl_idname = "hoard.play_particles"
    bl_label = "Play From Here"
    bl_description = "These particles play once: begin them at the frame you're on"
    bl_options = {"UNDO", "INTERNAL"}
    name: StringProperty(options={"HIDDEN", "SKIP_SAVE"})

    def execute(self, context):
        """Shown, from this frame."""
        ob = context.view_layer.objects.get(self.name)
        if ob is None or particles.MARK not in ob:
            return {"CANCELLED"}
        particles.play(context, ob)
        particles.show([ob], True)
        return {"FINISHED"}


class HOARD_OT_fit_particles(bpy.types.Operator):
    """Work the particle systems out again, for the scene as it is now."""
    bl_idname = "hoard.fit_particles"
    bl_label = "Fit Them to the Scene"
    bl_description = "Work these particles out again, as they are in Unity, for the scene's length and frame rate now. What you've changed in their settings goes"
    bl_options = {"UNDO", "INTERNAL"}

    def execute(self, context):
        """Those that no longer fit."""
        those = [ob for ob in particles.of(context.active_object) if particles.outgrown(context.scene, ob)]
        particles.fill(context, those)
        return {"FINISHED"} if those else {"CANCELLED"}


class HOARD_OT_switch_lighting(bpy.types.Operator):
    """Turn a Unity scene's baked lighting on or off."""
    bl_idname = "hoard.switch_lighting"
    bl_label = "Baked Lighting On or Off"
    bl_description = "Light Unity's scenes as they were baked there, or by Blender's own lights only"
    bl_options = {"UNDO", "INTERNAL"}
    on: BoolProperty(options={"HIDDEN", "SKIP_SAVE"})

    def execute(self, context):
        """Everywhere in this file."""
        lighting.switch(self.on)
        return {"FINISHED"}


class _Posing:
    """What's done with the controls of the avatar you've selected."""
    bl_options = {"UNDO", "INTERNAL"}
    modes = ("OBJECT",)              # those it can be done in

    @classmethod
    def poll(cls, context):
        """Only with one selected."""
        return posing.rig_of(context.active_object) is not None

    def execute(self, context):
        """Do it, and be left in Pose Mode when there's something to pose, or you were in it."""
        rig, posed = posing.rig_of(context.active_object), context.mode == "POSE"
        if not posing.reachable(rig):   # (before anything's changed)
            self.report({"ERROR"}, say("Blender can't change its armature while it's hidden. Show its collection, then try again."))
            return {"CANCELLED"}
        if context.mode not in self.modes:
            importing._object_mode(context)
        done = self.do(context, rig)
        if (posed or done and posing.KEPT in rig) and context.mode != "POSE":
            rig.hide_set(False)
            rig.select_set(True)
            context.view_layer.objects.active = rig
            bpy.ops.object.mode_set(mode="POSE")
        return {"FINISHED"} if done else {"CANCELLED"}


class HOARD_OT_add_controls(_Posing, bpy.types.Operator):
    """Give an avatar's body, arms, legs and tail controls."""
    bl_idname = "hoard.add_controls"
    bl_label = "Add IK and FK Controls"
    bl_description = ("Give this avatar controls you can move: its hips, chest, head, hands, fingers, feet and tail (IK). And bones that join up, that you can turn, "
                      "or pull with Blender's Auto IK (FK). Each part can go back to being turned by the avatar's own bones")

    def do(self, context, rig) -> bool:
        """All it hasn't got."""
        if posing.add(context, rig):
            return True
        self.report({"WARNING"}, say("Hoard couldn't find a body, arms or legs to give controls to."))
        return False


class HOARD_OT_turn_limb(_Posing, bpy.types.Operator):
    """One arm, leg or tail, the back or the head, from one to the other."""
    bl_idname = "hoard.turn_limb"
    bl_label = "IK or FK"
    bl_description = ("IK: it follows the control you move. FK: you turn each of its joined bones, or pull them with Blender's Auto IK. "
                      "Off: you turn the avatar's own bones. It keeps the pose it's in")
    modes = ("OBJECT", "POSE")
    limb: StringProperty(options={"HIDDEN", "SKIP_SAVE"})
    ik: BoolProperty(options={"HIDDEN", "SKIP_SAVE"})
    off: BoolProperty(options={"HIDDEN", "SKIP_SAVE"})

    def do(self, context, rig) -> bool:
        """In the pose it's in."""
        body = posing.body(rig)
        if self.limb not in {**posing.kept(rig), **posing.tails(rig), **({posing.SPINE: 1} if body and body["reach"] else {}), **({posing.HEAD: 1} if posing.head(rig) else {})}:
            return False
        posing.turn(context, rig, self.limb, None if self.off else self.ik)
        return True


class HOARD_OT_snap_limb(_Posing, bpy.types.Operator):
    """A limb from one to the other, over the frames of the Timeline."""
    bl_idname = "hoard.snap_limb"
    bl_label = "IK or FK over Many Frames"
    bl_description = ("Change this to IK or FK on all these frames, and keyframe it there in the pose it's in on each. "
                      "What comes before them and after them stays as it is")
    modes = ("OBJECT", "POSE")
    limb: StringProperty(options={"HIDDEN", "SKIP_SAVE"})
    ik: BoolProperty(options={"HIDDEN", "SKIP_SAVE"})

    def do(self, context, rig) -> bool:
        """On each frame with a keyframe, or on all of them."""
        names = _both_ways(rig)
        if self.limb not in names:
            return False
        every, (first, last), manager = context.window_manager.hoard.every_frame, _range(context.scene), context.window_manager
        many = len(snapping.frames_in(rig, first, last, every))
        if many > snapping.MOST:
            self.report({"ERROR"}, say("That's {} frames. Choose {} or fewer, with a preview range in the Timeline.").format(many, snapping.MOST))
            return False
        manager.progress_begin(0, 1)
        try:
            many = snapping.snap(context, rig, self.limb, self.ik, first, last, every, manager.progress_update)
        finally:
            manager.progress_end()
        self.report({"INFO"}, say("{} is on {} from frame {} to {}. Keyframes: {}").format(names[self.limb], "IK" if self.ik else "FK", first, last, many))
        return True


class HOARD_OT_key_controls(_Posing, bpy.types.Operator):
    """A keyframe on everything that poses an avatar."""
    bl_idname = "hoard.key_controls"
    bl_label = "Keyframe All Controls"
    bl_description = ("Keyframe every one of this avatar's pose controls on this frame: where it is, how it's turned, what it follows and what it goes with. "
                      "For the I key and Auto Keying, choose Hoard Pose Controls as the keying set in the Timeline")
    modes = ("OBJECT", "POSE")

    def do(self, context, rig) -> bool:
        """Here."""
        many = snapping.key_all(rig)
        self.report({"INFO"}, say("Keyframed {} controls on frame {}.").format(many, context.scene.frame_current))
        return many > 0


class HOARD_OT_turn_body(_Posing, bpy.types.Operator):
    """The body by its controls, or by its own bones."""
    bl_idname = "hoard.turn_body"
    bl_label = "Body Controls"
    bl_description = ("On: the body follows the controls from its hips to its head, and its own bones there are hidden. "
                      "Off: you turn each of its own bones. It keeps the pose it's in")
    modes = ("OBJECT", "POSE")
    on: BoolProperty(options={"HIDDEN", "SKIP_SAVE"})

    def do(self, context, rig) -> bool:
        """In the pose it's in."""
        if not posing.body(rig):
            return False
        posing.turn_body(context, rig, self.on)
        return True


class HOARD_OT_go_with(_Posing, bpy.types.Operator):
    """What the selected controls go with."""
    bl_idname = "hoard.go_with"
    bl_label = "Goes With"
    bl_description = ("Have the selected controls go along with this from now on. They stay where they are. "
                      "If they're animated, or Blender's Auto Keying is on, it's keyframed here, and what comes before stays as it was")
    modes = ("POSE",)
    to: IntProperty(options={"HIDDEN", "SKIP_SAVE"})

    def do(self, context, rig) -> bool:
        """All of those selected that can, and the active one."""
        those = {bone.name for bone in (*(context.selected_pose_bones or ()), context.active_pose_bone) if bone is not None and bone.id_data == rig}
        return riding.go(context, rig, those, self.to) > 0


class HOARD_OT_turn_round(_Posing, bpy.types.Operator):
    """What the hips' control turns the body round."""
    bl_idname = "hoard.turn_round"
    bl_label = "Turns Round"
    bl_description = ("Have this turn the body round its hips, or round its middle, as for a flip. The body stays where it is. "
                      "If it's animated, or Blender's Auto Keying is on, it's keyframed here, and what comes before stays as it was")
    modes = ("POSE",)
    to: IntProperty(options={"HIDDEN", "SKIP_SAVE"})

    def do(self, context, rig) -> bool:
        """One or the other."""
        return self.to in (pivoting.AT_HIPS, pivoting.AT_MIDDLE) and pivoting.go(context, rig, self.to)


class HOARD_OT_pick(_Posing, bpy.types.Operator):
    """Select a control, from where it is on the figure."""
    bl_idname = "hoard.pick"
    bl_label = "Pick"
    modes = ("OBJECT", "POSE")
    bone: StringProperty(options={"HIDDEN", "SKIP_SAVE"})
    too: BoolProperty(options={"HIDDEN", "SKIP_SAVE"})

    @classmethod
    def description(cls, context, properties):
        """Which it is."""
        return f"{properties.bone}\n{say('Select this control. Hold Shift to select it as well')}"

    def invoke(self, context, event):
        """With Shift, what's selected stays so."""
        self.too = event.shift
        return self.execute(context)

    def do(self, context, rig) -> bool:
        """That one."""
        if self.bone not in rig.data.bones or posing.PART not in rig.data.bones[self.bone]:
            return False
        sorting.pick(rig, self.bone, self.too)
        return True


class HOARD_OT_turn_fingers(_Posing, bpy.types.Operator):
    """A hand's fingers by their controls, or by their own bones."""
    bl_idname = "hoard.turn_fingers"
    bl_label = "Finger Controls"
    bl_description = ("On: the fingers follow their controls and the sliders, and their own bones are hidden. "
                      "Off: you turn each of their own bones. They keep the pose they're in")
    modes = ("OBJECT", "POSE")
    limb: StringProperty(options={"HIDDEN", "SKIP_SAVE"})
    on: BoolProperty(options={"HIDDEN", "SKIP_SAVE"})

    def do(self, context, rig) -> bool:
        """In the pose they're in."""
        if self.limb not in gripping.hands(rig):
            return False
        gripping.turn(context, rig, self.limb, self.on)
        return True


class HOARD_OT_strike_pose(_Posing, bpy.types.Operator):
    """One of Hoard's own hand poses."""
    bl_idname = "hoard.strike_pose"
    bl_label = "Hand Pose"
    bl_description = "Put the hands chosen above in this pose. With Blender's Auto Keying on, it's keyframed"
    modes = ("OBJECT", "POSE")
    pose: StringProperty(options={"HIDDEN", "SKIP_SAVE"})

    def do(self, context, rig) -> bool:
        """For the hands that are chosen, or the one there is."""
        hands, ask = gripping.hands(rig), context.window_manager.hoard.hands
        chosen = [limb for limb, k in hands.items() if gripping.follows(rig, k) and (len(hands) < 2 or ask in ("BOTH", limb.split()[0].upper()))]
        if self.pose not in gripping.POSES or not chosen:
            if not chosen:
                self.report({"WARNING"}, say("Turn the finger controls on first."))
            return False
        for limb in chosen:
            gripping.strike(context, rig, limb, self.pose)
        return True


class HOARD_OT_keep_poses(_Posing, bpy.types.Operator):
    """Hoard's hand poses in Blender's own pose library."""
    bl_idname = "hoard.keep_poses"
    bl_label = "Add to the Pose Library"
    bl_description = "Save these poses as pose assets in this file, to put part of the way on or mix with your own in Blender's Asset Browser"
    modes = ("OBJECT", "POSE")

    def do(self, context, rig) -> bool:
        """Those that aren't there yet."""
        gripping.keep(rig, {"OPEN": say("Hand: Open"), "RELAXED": say("Hand: Relaxed"), "FIST": say("Hand: Fist"), "POINT": say("Hand: Point"),
                            "PEACE": say("Hand: Peace"), "THUMBS_UP": say("Hand: Thumbs Up")})
        self.report({"INFO"}, say("They're in the Asset Browser, under Current File."))
        return True


class HOARD_OT_add_strands(_Posing, bpy.types.Operator):
    """Give hair, ears and clothes controls."""
    bl_idname = "hoard.add_strands"
    bl_label = "Add Controls to Hair, Ears and Clothes"
    bl_description = ("Give each strand a control at its base that curls all of it, and a circle round each of its bones to turn that one. "
                      "They join up, so Blender's Auto IK can pull a strand by its tip")
    chosen: BoolProperty(options={"HIDDEN", "SKIP_SAVE"})

    def do(self, context, rig) -> bool:
        """Those that have none, or those you've selected."""
        these = strands.choose(rig) if self.chosen else None
        many, alone = strands.add(context, rig, these)
        if alone:
            self.report({"WARNING"}, say("Left as they are, as they're animated already: {}.").format(alone))
        elif not many:
            self.report({"WARNING"}, say("Hoard couldn't give these controls. Select the bones of hair, an ear or a skirt, that nothing else turns."))
        return bool(many)


class HOARD_OT_pick_strands(_Posing, bpy.types.Operator):
    """Select the curls of all that's on one bone."""
    bl_idname = "hoard.pick_strands"
    bl_label = "Select All of These"
    bl_description = "Select the controls at the base of all of these, to curl them at once. Hold Shift to keep what's selected"
    modes = ("OBJECT", "POSE")
    on: StringProperty(options={"HIDDEN", "SKIP_SAVE"})
    too: BoolProperty(options={"HIDDEN", "SKIP_SAVE"})

    def invoke(self, context, event):
        """With Shift, what's selected stays so."""
        self.too = event.shift
        return self.execute(context)

    def do(self, context, rig) -> bool:
        """Those on that bone."""
        there = strands.controls(rig)
        for n, strand in enumerate(strands.sorted_by(rig, there).get(self.on, ())):
            sorting.pick(rig, there[strand]["curl"], self.too or n > 0)
        return bool(there)


class HOARD_OT_tip_strand(_Posing, bpy.types.Operator):
    """A ball at a strand's tip."""
    bl_idname = "hoard.tip_strand"
    bl_label = "Move It by Its Tip"
    bl_description = "A ball at the tip of this strand, that the rest of it bends to. It goes along with what the strand is on, and stays where you put it otherwise"
    on: BoolProperty(options={"HIDDEN", "SKIP_SAVE"})

    def do(self, context, rig) -> bool:
        """For the strand of the control that's selected."""
        active = rig.data.bones.active
        strand = strands.strand_of(rig.pose.bones.get(active.name) if active else None, rig)
        if strand not in strands.controls(rig):
            return False
        strands.tip(context, rig, strand, self.on)
        one = strands.controls(rig)[strand]
        sorting.pick(rig, one["tip"] or one["curl"])
        return True


class HOARD_OT_remove_strands(_Posing, bpy.types.Operator):
    """Take the controls of hair, ears and clothes away."""
    bl_idname = "hoard.remove_strands"
    bl_label = "Remove These Controls"
    bl_description = "Take the controls of hair, ears and clothes away, and no others. They keep the pose they're in"

    def do(self, context, rig) -> bool:
        """All of them."""
        if not strands.controls(rig):
            return False
        strands.remove(context, rig)
        return True


class HOARD_OT_remove_controls(_Posing, bpy.types.Operator):
    """Take an avatar's controls away."""
    bl_idname = "hoard.remove_controls"
    bl_label = "Remove Controls"
    bl_description = "Take these controls away. The avatar keeps the pose it's in"

    def do(self, context, rig) -> bool:
        """All of them."""
        if posing.KEPT not in rig:
            return False
        posing.remove(context, rig)
        return True


class HOARD_OT_send(bpy.types.Operator):
    """Send the selected objects to a Unity project."""
    bl_idname = "hoard.send"
    bl_label = "Send to Unity"
    bl_description = "Write the selected objects in the project, as an .fbx. Unity takes it in when you go back to it"
    bl_options = {"INTERNAL"}
    replace: BoolProperty(options={"HIDDEN", "SKIP_SAVE"}, default=False)

    def _file(self, context):
        """The project chosen, and where in it this goes."""
        ask = context.window_manager.hoard
        project = next((p for p in sending.projects() if p.key == ask.send_to), None)
        if project is None:
            raise sending.Cant("The project isn't there any more. Choose Reload.")
        if not sending.chosen(context):
            raise sending.Cant("Select what to send first.")
        return project, sending.place(project, ask.send_in, ask.send_as or sending.name_for(context))

    def invoke(self, context, event):
        """Ask first, when there's one of that name."""
        try:
            _project, file = self._file(context)
        except sending.Cant as e:
            self.report({"ERROR"}, say(e.args[0]).format(*e.args[1:]))
            return {"CANCELLED"}
        if not file.exists():
            return self.execute(context)
        self.replace = True
        return context.window_manager.invoke_props_dialog(self, width=380)

    def draw(self, context):
        """What's asked."""
        project, file = self._file(context)
        _wrapped(self.layout, context, say("{} has {} already. Replace it?").format(project.name, file.name), "QUESTION", width=60)
        _wrapped(self.layout, context, say("Whatever uses it there gets this one. The old one can't be brought back."), width=60)

    def execute(self, context):
        """Write it."""
        ask = context.window_manager.hoard
        try:
            project, _place = self._file(context)
            file = sending.send(context, project, ask.send_in, ask.send_as or sending.name_for(context), ask.send_textures, self.replace)
        except sending.Cant as e:
            self.report({"ERROR"}, say(e.args[0]).format(*e.args[1:]))
            return {"CANCELLED"}
        inside = os.path.relpath(file.parent, project.location).replace(os.sep, "/")
        self.report({"INFO"}, say("Sent {} to {}, in {}. Unity takes it in when you go back to it.").format(file.name, project.name, inside))
        return {"FINISHED"}


class HOARD_OT_copy_credits(bpy.types.Operator):
    """Copy the credits list."""
    bl_idname = "hoard.copy_credits"
    bl_label = "Copy Credits"
    bl_description = "Copy a list of the products this file uses and who made them, to paste where you share it"
    bl_options = {"INTERNAL"}

    def execute(self, context):
        """The list, in the style chosen."""
        used = importing.used_here()
        context.window_manager.clipboard = credits.write(used, context.window_manager.hoard.style, say("Assets used"),
                                                         say("Unknown creator"), say("None yet."))
        self.report({"INFO"}, say("Copied the credits for {} products.").format(len(used)))
        return {"FINISHED"}


classes = (HoardRow, HoardAsk, HoardPreferences, HOARD_UL_products, HOARD_UL_files, HOARD_OT_reload,
           HOARD_OT_choose_product, HOARD_OT_choose_file, HOARD_OT_open_in, HOARD_OT_resize, HOARD_OT_tick, HOARD_OT_whats_in_it, HOARD_OT_make_picture, HOARD_OT_turn_to, HOARD_OT_choose_folder,
           HOARD_OT_open_page, HOARD_OT_open_in_hoard, HOARD_OT_open_folder, HOARD_OT_select_product, HOARD_OT_keep_asset, HOARD_OT_send, HOARD_OT_toggle, HOARD_OT_open_menu, HOARD_OT_reset_toggles, HOARD_OT_show_particles, HOARD_OT_play_particles, HOARD_OT_fit_particles, HOARD_OT_switch_lighting, HOARD_OT_add_controls, HOARD_OT_turn_limb, HOARD_OT_snap_limb, HOARD_OT_key_controls, HOARD_OT_turn_body, HOARD_OT_go_with, HOARD_OT_turn_round, HOARD_OT_pick, HOARD_OT_turn_fingers, HOARD_OT_strike_pose, HOARD_OT_keep_poses, HOARD_OT_add_strands, HOARD_OT_pick_strands, HOARD_OT_tip_strand, HOARD_OT_remove_strands, HOARD_OT_remove_controls,
           HOARD_OT_copy_credits,
           HOARD_PT_library, HOARD_PT_product, HOARD_PT_plain, HOARD_PT_toggles, HOARD_PT_particles, HOARD_PT_lighting, HOARD_PT_posing, HOARD_PT_picker, HOARD_PT_hands, HOARD_PT_strands, HOARD_PT_keyframes, HOARD_PT_send, HOARD_PT_used)
