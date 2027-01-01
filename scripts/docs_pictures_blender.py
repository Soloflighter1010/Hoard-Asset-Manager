"""The docs' pictures of Hoard for Blender (issue #824), taken in Blender itself, with numbered marks on what to press, in English,
Japanese, Korean and Brazilian Portuguese (Linux, with Xvfb and ImageMagick).

    python scripts/docs_pictures_blender.py [OUT_FOLDER] [--lang=en,ja,ko,pt-BR] [--only=toggles,pose] [--blenders=dist/blenders]

They go in site/img/docs/ (unless OUT_FOLDER is given) as blender-<name>-<language>.webp, for the wiki's pages to show, as
docs_pictures.py's do. What's imported in them is Hoard's own mascot, made into an avatar with things to put on, sparkles and a room
to stand in (promo/blender/avatar.py): a Unity package as a creator's would be, that the add-on brings in as it does any. The other
products are those the website credits, by name, creator and picture; nothing of theirs is opened.

promo/blender/docs.py, run in Blender's window, goes through what's shown and photographs it: once plain, and once for each thing
that's marked, with only that turned red, as Blender itself draws it. Where the two differ is where the thing is, so the numbers find
their own places in every language. When the tab changes, run this again; a mark whose thing isn't there any more is said."""
from __future__ import annotations

import argparse
import io
import json
import os
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

REPO = Path(__file__).resolve().parent.parent
sys.path[:0] = [str(REPO), str(REPO / "scripts"), str(REPO / "promo")]

import blender_screenshot  # noqa: E402
import build_blender  # noqa: E402
import docs_pictures  # noqa: E402
import try_blender  # noqa: E402
from tests.blender import sample_library, sample_lighting, sample_prefabs  # noqa: E402
from tests.blender.sample_prefabs import DESCRIPTOR, cube, does, fury, here, ref, rgba, stand_in, text, thing, used, ways  # noqa: E402

SIZE = (1600, 1640)   # of Blender's window
AVATAR, ROOM, TAIL, PROJECT = "Hoard Mascot", "Cosy Room", "Fluffy Tail", "My Avatar"
COLOURS = {"Rim": (.13, .11, .094), "Limb": (.957, .93, .89), "Berry": (.8, .23, .47), "Mint": (.3, .94, .78), "Wire": (.16, .15, .17),
           "Wood": (.68, .52, .38), "Plaster": (.81, .77, .74), "Crate": (.87, .65, .27), "Teal": (.25, .67, .64), "Shade": (1, .92, .74)}
WORN = {"Party hat": ("Clothes/Party hat", 1), "Glasses": ("Clothes/Glasses", 1), "Bow": ("Clothes/Bow", 0)}   # {a mesh: (its toggle, is it on at first)}
STATUS = 50   # how high Blender's own line at the bottom is, which says other things while a dialog is open
RING, INK = (77, 240, 200), (27, 21, 18)   # docs_pictures.py's marks


# ----------------------------------------------------------------------------- what's imported

def star(to: Path) -> Path:
    """The sparkles' picture: the mascot's own four-pointed star, white."""
    from PIL import Image, ImageDraw
    one, middle = Image.new("RGBA", (512, 512), (255, 255, 255, 0)), 256
    points = [(middle + d * r, middle + e * r) for d, e, r in ((0, -1, 240), (.7071, -.7071, 70), (1, 0, 240), (.7071, .7071, 70), (0, 1, 240), (-.7071, .7071, 70), (-1, 0, 240), (-.7071, -.7071, 70))]
    ImageDraw.Draw(one).polygon(points, fill=(255, 255, 255, 255))
    one.resize((128, 128), Image.LANCZOS).save(to)
    return to


def effects(hand: int) -> list:
    """The avatar's particles: sparkles round its hand, and confetti over its hat, that's thrown once. hand: the number of that hand's Transform."""
    fades = {"SizeModule": {"enabled": 1, "curve": ways([(0, .2), (.3, 1), (1, 0)])}}
    bits = {"startLifetime": ways(3), "startSpeed": ways(.5, 1.3), "startSize": ways(.02, .045), "gravityModifier": ways(.12), "startColor": {"minMaxState": 0, "maxColor": rgba(.95, .35, .6, 1)}}
    return [*thing(500, "Sparkles", hand, (0, .02, 0), sample_prefabs.particles(502, 500, "Sparkle.mat", rate=14, shape={"type": 0, "radius": {"value": .16}}, more=fades,
                                                                               first={"startLifetime": ways(1.2, 2), "startSpeed": ways(.02, .1), "startSize": ways(.05, .13)})),
            *thing(520, "Confetti", 102, (0, 1.75, 0), sample_prefabs.particles(522, 520, "Berry.mat", drawn={"m_RenderMode": 4, "m_Mesh": sample_prefabs.CUBE}, first=bits, bursts=[(0, 60)],
                                                                               shape={"type": 0, "radius": {"value": .1}}, looping=0, lengthInSec=3))]


def package(made: Path, face: Path, sparkle: Path) -> tuple[dict, dict]:
    """The mascot's Unity package, as sample_library.package() takes one: the avatar's prefab, the room's scene with its light, and what they're made of."""
    from hoard import fbxparts
    names = [f"{n}.mat" for n in ("Gold", "Sparkle", *COLOURS)] + ["avatar.fbx", "room.fbx", "tail.fbx", "room.blend", f"{TAIL}.prefab", "face.png", "star.png", f"{AVATAR}.prefab", f"{ROOM}.unity", "LightingData.asset", "Room light.hdr"]
    sample_prefabs.GUID.update({n: f"{k:032x}" for k, n in enumerate(names, 0xD0C500)})
    guid = {n: sample_prefabs.GUID[n] for n in names}
    model, of = (made / "avatar.fbx").read_bytes(), {}
    for number, (kind, place) in fbxparts.numbers(fbxparts.read(model), "").items():
        of[kind, place.rsplit("/", 1)[-1]] = number
    mine, parts = 1 << 40, {name: 200 + n for n, name in enumerate(WORN)}
    prefab = text(
        used(mine, "avatar.fbx", [(of["GameObject", ""], "m_Name", AVATAR), *((of["GameObject", name], "m_IsActive", on) for name, (_, on) in WORN.items())]),
        stand_in(101, 1, "GameObject", "avatar.fbx", of["GameObject", ""], mine), stand_in(102, 4, "Transform", "avatar.fbx", of["Transform", ""], mine),
        stand_in(103, 4, "Transform", "avatar.fbx", of["Transform", "Hand_L"], mine), *(stand_in(number, 1, "GameObject", "avatar.fbx", of["GameObject", name], mine) for name, number in parts.items()),
        (114, 110, "MonoBehaviour", {"m_GameObject": here(101), "m_Enabled": 1, "m_Script": DESCRIPTOR, "m_Name": ""}), *effects(103),
        *(fury(300 + n, 101, ("Toggle", {"name": menu, "state": does(1), "defaultOn": on, "slider": 0}), ("ObjectToggleAction", {"obj": here(what), "mode": 0}))
          for n, (menu, on, what) in enumerate([*((menu, on, parts[name]) for name, (menu, on) in WORN.items()), ("Effects/Sparkles", 1, 500)])))
    lit = [n for n, (kind, place) in fbxparts.numbers(fbxparts.read((made / "room.fbx").read_bytes())).items()
           if kind == "MeshRenderer" and place not in ("", "Lamp")]
    scene = text(*[s if s[0] != 157 else (*s[:3], {**s[3], "m_LightingDataAsset": ref("LightingData.asset", 112000000, 2)}) for s in sample_prefabs.SETTINGS],
                 used(1 << 50, "room.fbx"), used(1 << 51, f"{AVATAR}.prefab", [(102, "m_LocalPosition.x", .1), (102, "m_LocalPosition.z", -.25)]))
    paint = lambda colour: "{" + ", ".join(f"{k}: {v}" for k, v in zip("rgba", (*colour, 1))) + "}"   # noqa: E731
    plain = lambda name, picture, colour="{r: 1, g: 1, b: 1, a: 1}": sample_library.material(name, {"_MainTex": picture}, colour).replace(   # noqa: E731
        b"{x: 2, y: 1}", b"{x: 1, y: 1}").replace(b"{x: 0.5, y: 0}", b"{x: 0, y: 0}")
    at = "Assets/Hoard Mascot"
    files = {
        f"{AVATAR}.prefab": (f"{at}/{AVATAR}.prefab", prefab), f"{ROOM}.unity": (f"{at}/{ROOM}.unity", scene),
        "avatar.fbx": (f"{at}/Models/{AVATAR}.fbx", model), "room.fbx": (f"{at}/Models/{ROOM}.fbx", (made / "room.fbx").read_bytes()),
        "tail.fbx": (f"{at}/Models/{TAIL}.fbx", (made / "tail.fbx").read_bytes()), "room.blend": (f"{at}/Models/{ROOM}.blend", (made / "room.blend").read_bytes()),
        f"{TAIL}.prefab": (f"{at}/{TAIL}.prefab", text(used(1 << 52, "tail.fbx"))),
        "face.png": (f"{at}/Textures/Mascot.png", face.read_bytes()), "star.png": (f"{at}/Textures/Sparkle.png", sparkle.read_bytes()),
        "LightingData.asset": (f"{at}/{ROOM}/LightingData.asset", sample_lighting.lighting([guid["Room light.hdr"]], [(n, 1 << 50, 0, (1.0, 1.0, 0.0, 0.0)) for n in lit])),
        "Room light.hdr": (f"{at}/{ROOM}/Lightmap-0_comp_light.hdr", (made / "room.hdr").read_bytes()),
        "Gold.mat": (f"{at}/Materials/Gold.mat", plain("Gold", guid["face.png"])),
        "Sparkle.mat": (f"{at}/Materials/Sparkle.mat", sample_prefabs.material("Sparkle", "star.png", number=200, colours={"_TintColor": (.5, .46, .3, .5)})),
        **{f"{n}.mat": (f"{at}/Materials/{n}.mat", plain(n, None, paint(c))) for n, c in COLOURS.items()}}
    own = {n: f"{n}.mat" for n in ("Gold", *COLOURS)}
    return {guid[n]: what for n, what in files.items()}, {guid[n]: sample_prefabs.meta(n, own) for n in ("avatar.fbx", "room.fbx", "tail.fbx")}


def library(home: Path, pictures: Path, mascot: Path, files: dict, metas: dict) -> None:
    """Hoard's library, and a Unity project of yours with the mascot in it."""
    from PIL import Image
    from hoard import safety
    small = io.BytesIO()
    Image.open(mascot).convert("RGB").resize((128, 128), Image.LANCZOS).save(small, "PNG")   # (as Unity keeps a prefab's)
    items = json.loads((pictures / "products.json").read_text("utf-8"))
    blender_screenshot.library(items, pictures, home, (mascot, sample_library.package(files, metas, {sample_prefabs.GUID[f"{AVATAR}.prefab"]: small.getvalue()})))
    folder = home.parent / "Unity" / PROJECT   # (~/Unity, there)
    for guid, (path, data) in files.items():
        (folder / path).parent.mkdir(parents=True, exist_ok=True)
        (folder / path).write_bytes(data)
        (folder / f"{path}.meta").write_bytes(metas.get(guid) or f"fileFormatVersion: 2\nguid: {guid}\n".encode())
    (folder / "ProjectSettings").mkdir()
    chosen = f"{'c' * 16}.png"   # (named as Hoard names one you chose)
    (folder / "ProjectSettings" / "ProjectVersion.txt").write_text("m_EditorVersion: 2022.3.22f1\n", "utf-8")
    doc = safety.seal({"format": "hoard-unity-projects", "version": 1, "projects": [
        {"name": PROJECT, "path": str(folder), "unity": "2022.3.22f1", "picture": chosen, "opened": 2}]})
    (home / "data" / "project-pictures").mkdir()
    shutil.copyfile(mascot, home / "data" / "project-pictures" / chosen)
    (home / "data" / "unity-projects.json").write_text(json.dumps(doc), "utf-8")


# ----------------------------------------------------------------------------- the pictures

def photograph(program: Path, home: Path, shots: Path, langs: list, only: str) -> dict:
    """Blender's own window, on a screen nobody sees, going through promo/blender/docs.py. What it says of each picture."""
    env = {k: v for k, v in os.environ.items() if not k.startswith(("BLENDER_", "XDG_"))}
    env.update(HOME=str(home), BLENDER_USER_RESOURCES=str(home / "blender"), LIBGL_ALWAYS_SOFTWARE="1", XDG_RUNTIME_DIR=str(home), HOARD_DATA_DIR=str(home / "hoard" / "data"))
    w, h = map(str, SIZE)
    log = shots / "blender.txt"
    with open(log, "wb") as said:
        done = subprocess.run(["xvfb-run", "-a", "-s", f"-screen 0 {w}x{h}x24", str(program), "--gpu-backend", "opengl", "--enable-event-simulate", "--window-geometry", "0", "0", w, h,
                               "--python", str(REPO / "promo/blender/docs.py"), "--", str(shots), ",".join(langs), only],
                              env=env, stdout=said, stderr=subprocess.STDOUT, timeout=1500)
    text = log.read_text("utf-8", "replace")
    if done.returncode or not (shots / "said.json").is_file() or "Traceback" in text:
        raise SystemExit(f"Blender ended with {done.returncode}:\n{text[-6000:]}")
    return json.loads((shots / "said.json").read_text("utf-8"))


def changed(plain, red, within: tuple) -> tuple | None:
    """Where two photographs differ, in this part of them: the box round it."""
    from PIL import ImageChops
    box = ImageChops.difference(plain.crop(within), red.crop(within)).convert("L").point(lambda v: 255 if v > 6 else 0).getbbox()
    return box and (box[0] + within[0], box[1] + within[1], box[2] + within[0], box[3] + within[1])


def around(boxes: list, w: int, h: int, pad: tuple = (11, 6)) -> list[tuple]:
    """Where a ring goes round each of these boxes: a little outside it, and halfway to the one beside it where two would cross."""
    rings = [[max(3, a - pad[0]), max(3, b - pad[1]), min(w - 3, c + pad[0]), min(h - 3, d + pad[1])] for a, b, c, d in boxes]
    for n, one in enumerate(rings):
        for k, other in enumerate(rings):
            if n == k or not (one[0] < other[2] and other[0] < one[2] and one[1] < other[3] and other[1] < one[3]):
                continue
            for near, far in ((0, 2), (1, 3)):   # (beside each other, or one above the other)
                if boxes[n][far] <= boxes[k][near]:
                    middle = (boxes[n][far] + boxes[k][near]) // 2
                    one[far], other[near] = middle - 3, middle + 3
    return [tuple(r) for r in rings]


def marked(shot, boxes: list):
    """A photograph with docs_pictures.py's rings round these boxes, and their numbers where they hide the least."""
    from PIL import Image, ImageDraw, ImageFilter, ImageFont
    big, w, h = 4, *shot.size
    busy = shot.convert("L").filter(ImageFilter.FIND_EDGES)
    over = Image.new("RGBA", (w * big, h * big), (0, 0, 0, 0))
    draw, wide = ImageDraw.Draw(over), 38
    font = ImageFont.truetype(subprocess.run(["fc-match", "-f", "%{file}", "Arial:bold"], capture_output=True, text=True, check=True).stdout, 23 * big)
    rings = around(boxes, w, h)
    numbers = []
    for n, (left, top, right, bottom) in enumerate(rings):
        for grow, thick, colour in ((2, 8, INK), (0, 4, RING)):
            draw.rounded_rectangle([(left - grow) * big, (top - grow) * big, (right + grow) * big, (bottom + grow) * big], 13 * big, outline=(*colour, 255), width=thick * big)
        middle, half = (left + right) // 2 - wide // 2, wide // 2
        places = [(left - half, top - half), (right - half, top - half), (middle, top - half - 4), (middle, bottom - half + 4), (right - half, bottom - half), (left - half, bottom - half)]
        if right - left < 80:   # (a small button would be under its number: beside it, then)
            places = [(middle, top - wide - 2), (middle, bottom + 2), (left - wide - 2, (top + bottom) // 2 - half)]
        places = [(max(2, min(w - wide - 2, x)), max(2, min(h - wide - 2, y))) for x, y in places]

        def hides(place, n=n):
            """How much of what's there it would cover: of the photograph, other rings and numbers."""
            x, y = place
            under = sum(busy.crop((x, y, x + wide, y + wide)).histogram()[40:])
            for a, b, c, d in [r for k, r in enumerate(rings) if k != n] + numbers:
                under += 3 * max(0, min(x + wide, c) - max(x, a)) * max(0, min(y + wide, d) - max(y, b))
            return under
        best = places[0]
        for place in places[1:]:
            if hides(place) < hides(best) - 12:
                best = place
        x, y = best
        numbers.append((x, y, x + wide, y + wide))
        draw.ellipse([x * big, y * big, (x + wide) * big, (y + wide) * big], fill=(*INK, 255))
        draw.ellipse([(x + 2) * big, (y + 2) * big, (x + wide - 2) * big, (y + wide - 2) * big], fill=(*RING, 255))
        draw.text(((x + wide / 2) * big, (y + wide / 2) * big), str(n + 1), fill=(*INK, 255), font=font, anchor="mm")
    out = shot.convert("RGBA")
    out.alpha_composite(over.resize(shot.size, Image.LANCZOS))
    return out.convert("RGB"), rings + numbers


def finish(shots: Path, said: dict, out: Path) -> list[str]:
    """Each photograph, marked, cut to what it's of and saved. What couldn't be found."""
    from PIL import Image
    lost = []
    for name, one in said.items():
        load = lambda n: Image.open(shots / f"{name}-{n}.png").convert("RGB")   # noqa: E731, B023
        plain, boxes = load(0), []
        where = (0, 0, SIZE[0], SIZE[1] - STATUS) if one["dialog"] else tuple(one["tab"])
        for n, mark in enumerate(one["marks"], 1):
            box = mark["box"] if mark.get("box") else changed(plain, load(n), where)
            if not box:
                lost.append(f"{name}: {mark['of']}")
            boxes.append(box)
        if None in boxes:
            continue
        shot, drawn = marked(plain, boxes)
        a, b, c, d = one["shows"]
        if one["within"]:   # a panel (as wide as the tab), or a dialog
            of, room = changed(plain, load(one["within"]), where), 24
            a, b, c, d = of if one["dialog"] else (one["tab"][0], of[1] - 3 * room, one["tab"][2], of[3] + room)
        room = 6
        cut = (max(0, min([a, *(r[0] - room for r in drawn)])), max(0, min([b, *(r[1] - room for r in drawn)])), min(SIZE[0], max([c, *(r[2] + room for r in drawn)])), min(SIZE[1], max([d, *(r[3] + room for r in drawn)])))
        shot.crop(tuple(map(int, cut))).save(out / f"blender-{name}.webp", quality=84, method=6)
    return lost


def main(argv: list[str] | None = None) -> int:
    """Makes the mascot's package and the library, photographs Blender, and marks the pictures."""
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("out", type=Path, nargs="?", default=docs_pictures.OUT)
    ap.add_argument("--lang", default="en,ja,ko,pt-BR")
    ap.add_argument("--only", default="")
    ap.add_argument("--blenders", type=Path, default=REPO / "dist" / "blenders")
    ap.add_argument("--keep", type=Path, help="keep the photographs here, as they were before they were marked")
    args = ap.parse_args(argv)
    program = try_blender.fetch(blender_screenshot.VERSION, args.blenders)
    args.out.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(prefix="hoard-docs-", ignore_cleanup_errors=True) as tmp:
        home, work, shots = Path(tmp) / "home", Path(tmp) / "work", args.keep or Path(tmp) / "shots"
        for folder in (home / "blender", work / "credited", shots):
            folder.mkdir(parents=True, exist_ok=True)
        os.environ["HOARD_DATA_DIR"] = str(home / "hoard" / "data")   # before Hoard is imported: its key goes there
        picture, face = blender_screenshot.drawings(work)
        try_blender.run(program, home, "--factory-startup", "--python-exit-code", "1", "--python", REPO / "promo/blender/avatar.py", "--", work)
        library(home / "hoard", docs_pictures.credited(work / "credited"), picture, *package(work, face, star(work / "star.png")))
        try_blender.install(program, home, build_blender.build(work / "built"), blender_screenshot.VERSION)
        said = photograph(program, home, shots, args.lang.split(","), args.only)
        lost = finish(shots, said, args.out)
    print(f"{len(said) - len({one.split(':')[0] for one in lost})} pictures in {args.out}")
    for one in lost:
        print(f"Not there any more: {one}")
    return 1 if lost else 0


if __name__ == "__main__":
    raise SystemExit(main())
