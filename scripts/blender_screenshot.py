"""The picture of Hoard for Blender on the website, taken in Blender itself (Linux, with Xvfb and ImageMagick).

    python scripts/blender_screenshot.py PRODUCTS_FOLDER [OUT_FOLDER] [--blenders=dist/blenders]

PRODUCTS_FOLDER is the one scripts/screenshots.py takes: real products' pictures, with products.json. They're the
library in Blender's sidebar, by name, creator and picture; what's in their downloads is made up and never opened. What
is opened is Hoard's own mascot: promo/blender/mascot.py builds it as a model from the drawing in hoard/web/mascot.js,
it goes in a Unity package as a creator's would, and the add-on's own Import brings it in, with its picture. OUT_FOLDER
(site/img unless given) gets blender-dark.webp and its smaller copies (site_images.py). Nothing is fetched but Blender, once."""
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

import build_blender  # noqa: E402
import mascot_gifs  # noqa: E402
import site_images  # noqa: E402
import try_blender  # noqa: E402
from tests.blender import sample_library  # noqa: E402

VERSION = "5.3.1"
SIZE = (1600, 950)
MASCOT = "Hoard mascot"
FACE = 1024   # one side of face.png's front, in pixels
STORES = {"booth": "Booth", "gumroad": "Gumroad", "payhip": "Payhip", "itch": "Itch", "jinxxy": "Jinxxy"}


def drawings(folder: Path) -> tuple[Path, Path]:
    """The mascot as Hoard draws it: its picture, as a product's, and face.png, the front of its box (left half) beside
    its plain colour (right half)."""
    from PIL import Image
    from playwright.sync_api import sync_playwright
    picture, face = folder / "mascot.png", folder / "face.png"
    with sync_playwright() as p:
        browser = p.chromium.launch()
        page = browser.new_page(viewport={"width": FACE, "height": FACE}, reduced_motion="reduce")
        page.set_content(mascot_gifs.page_html("dark", FACE))
        page.evaluate("document.getElementById('stage').innerHTML = mascotMarkup('idle')")
        page.screenshot(path=picture)
        # the box alone, filling the page: 60 of the drawing's units across, from (-30, -30) of its 112 by 116 from (-56, -66)
        page.add_style_tag(content=f"""html, body, #stage {{ background: var(--gold) !important; display: block !important; overflow: hidden; }}
            #stage .hm {{ position: absolute; width: {FACE * 112 / 60}px !important; height: {FACE * 116 / 60}px !important;
                          left: {-FACE * 26 / 60}px; top: {-FACE * 36 / 60}px; }}
            .hm-line, .hm-rim, .hm-arm, .hm-leg, .hm-shadow {{ display: none !important; }}""")
        front = Image.open(io.BytesIO(page.screenshot())).convert("RGB")
        browser.close()
    both = Image.new("RGB", (FACE * 2, FACE), front.getpixel((FACE // 2, 4)))
    both.paste(front, (0, 0))
    both.save(face)
    return picture, face


def package(fbx: Path, face: Path) -> bytes:
    """The mascot's Unity package: its model, its three materials and the picture on its box."""
    guid = dict(zip(("fbx", "face", "Gold", "Rim", "Limb"), (c * 32 for c in "12345")))
    colours = {"Rim": "{r: 0.13, g: 0.11, b: 0.094, a: 1}", "Limb": "{r: 0.957, g: 0.93, b: 0.89, a: 1}"}
    named = "".join("  - first:\n      type: UnityEngine:Material\n      assembly: UnityEngine.CoreModule\n"
                    f"      name: {m}\n    second: {{fileID: 2100000, guid: {guid[m]}, type: 2}}\n" for m in ("Gold", "Rim", "Limb"))
    meta = f"fileFormatVersion: 2\nguid: {guid['fbx']}\nModelImporter:\n  serializedVersion: 22200\n  externalObjects:\n{named}".encode()
    at = "Assets/Hoard/Mascot"
    return sample_library.package({
        guid["fbx"]: (f"{at}/{MASCOT}.fbx", fbx.read_bytes()),
        guid["face"]: (f"{at}/Textures/face.png", face.read_bytes()),
        guid["Gold"]: (f"{at}/Materials/Gold.mat", sample_library.material("Gold", {"_MainTex": guid["face"]}).replace(
            b"{x: 2, y: 1}", b"{x: 1, y: 1}").replace(b"{x: 0.5, y: 0}", b"{x: 0, y: 0}")),
        **{guid[m]: (f"{at}/Materials/{m}.mat", sample_library.material(m, {"_MainTex": None}, c)) for m, c in colours.items()},
    }, {guid["fbx"]: meta})


def library(items: list[dict], pictures: Path, home: Path, mascot: tuple[Path, bytes]) -> None:
    """Hoard's library, sealed by Hoard's own code: these products, and the mascot's."""
    from hoard import safety
    from hoard.downloader import validate_catalog_entry
    data, root = home / "data", home / "library"
    data.mkdir(parents=True)
    made = [(STORES[p["store"]], p["name"], p["creator"], pictures / p["image"], {"Files.zip": sample_library.zipped({"Read me.txt": b"."})})
            for p in items if (pictures / p["image"]).is_file() and Path(p["image"]).suffix.lower() in (".png", ".jpg", ".jpeg", ".webp")]
    made.append(("Local", MASCOT, "Hoard", mascot[0], {f"{MASCOT}.unitypackage": mascot[1]}))
    assets = []
    for store, name, creator, picture, files in made:
        rel = f"{store}/{safety.safe_name(creator)}/{safety.safe_name(name)}"
        (root / rel).mkdir(parents=True)
        shutil.copyfile(picture, root / rel / f"_thumbnail{picture.suffix.lower()}")
        for f, content in files.items():
            (root / rel / f).write_bytes(content)
        assets.append({"store": store, "name": name, "creator": creator, "folder": rel, "url": None, "variants": None, "added": None,
                       "files": list(files), "tags": [], "suggested_tags": []})
        wrong = validate_catalog_entry(assets[-1])
        if wrong:
            raise SystemExit(f"{name}: {wrong}")
    doc = safety.seal({"format": "hoard-catalog", "version": 3, "generated_at": "2026-12-25T00:00:00+00:00", "assets": assets, "sets": []})
    (root / "catalog.json").write_text(json.dumps(doc, ensure_ascii=False), "utf-8")
    (data / "config.json").write_text(json.dumps({"root": str(root)}), "utf-8")


def photograph(program: Path, home: Path, out: Path) -> None:
    """Blender's own window on a screen nobody sees: imports the mascot, and saves its picture."""
    env = {k: v for k, v in os.environ.items() if not k.startswith(("BLENDER_", "XDG_"))}
    env.update(HOME=str(home), BLENDER_USER_RESOURCES=str(home / "blender"), LIBGL_ALWAYS_SOFTWARE="1",
               XDG_RUNTIME_DIR=str(home),   # (without one, Blender crashes as it looks for Wayland)
               HOARD_DATA_DIR=str(home / "hoard" / "data"))
    w, h = map(str, SIZE)
    done = subprocess.run(["xvfb-run", "-a", "-s", f"-screen 0 {w}x{h}x24", str(program), "--gpu-backend", "opengl", "--window-geometry", "0", "0",
                           w, h, "--python", str(REPO / "promo/blender/shot.py"), "--", str(out), MASCOT],
                          env=env, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, timeout=300, encoding="utf-8", errors="replace")
    if done.returncode or not out.is_file() or "Traceback" in done.stdout:
        raise SystemExit(f"Blender ended with {done.returncode}:\n{done.stdout}")
    print("\n".join(line for line in done.stdout.splitlines() if line.startswith(("IMPORT", "IN ", "MAT "))))


def main(argv: list[str] | None = None) -> int:
    """Makes the mascot, its package and the library, photographs Blender, and saves the website's sizes."""
    from PIL import Image
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("products", type=Path)
    ap.add_argument("out", type=Path, nargs="?", default=REPO / "site" / "img")
    ap.add_argument("--blenders", type=Path, default=REPO / "dist" / "blenders")
    args = ap.parse_args(argv)
    items = json.loads((args.products / "products.json").read_text("utf-8"))
    program = try_blender.fetch(VERSION, args.blenders)
    with tempfile.TemporaryDirectory(prefix="hoard-blender-", ignore_cleanup_errors=True) as tmp:
        home, work = Path(tmp) / "home", Path(tmp) / "work"
        for folder in (home / "blender", work):
            folder.mkdir(parents=True)
        os.environ["HOARD_DATA_DIR"] = str(home / "hoard" / "data")   # before Hoard is imported: its key goes there
        picture, face = drawings(work)
        fbx = work / "mascot.fbx"
        try_blender.run(program, home, "--factory-startup", "--python-exit-code", "1", "--python", REPO / "promo/blender/mascot.py", "--", fbx)
        library(items, args.products, home / "hoard", (picture, package(fbx, face)))
        try_blender.install(program, home, build_blender.build(work / "built"), VERSION)
        shot = work / "shot.png"
        photograph(program, home, shot)
        image = Image.open(shot).convert("RGB")
        args.out.mkdir(parents=True, exist_ok=True)
        whole = args.out / "blender-dark.webp"
        image.save(whole, quality=88, method=6)
        for width in site_images.WIDTHS:
            image.resize((width, round(image.height * width / image.width)), Image.Resampling.LANCZOS).save(
                site_images.copy_of(whole, width), quality=82, method=6)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
