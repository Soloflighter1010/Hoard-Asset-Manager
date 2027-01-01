"""Build Hoard for Blender: python3 scripts/build_blender.py [--tag blender-vX.Y.Z] [--out DIR] [--listing ZIP]

Writes dist/blender/hoard-for-blender-<version>.zip and RELEASE_NOTES.md. One zip for every Blender from 4.0: the
add-on (blender/hoard_for_blender) in a folder of its name, which 4.0 and 4.1 install as an add-on and 4.2 and newer
as an extension, with the parts of Hoard it shares (SHARED), as they are, in its shared folder. The same files always
build the same zip.

--listing ZIP builds nothing: it writes, in DIR, what the website serves at blender/ (build-listing.yml): a copy of a
released zip, and index.json, the listing Blender 4.2 and newer reads to offer its updates.
"""
from __future__ import annotations

import argparse
import ast
import hashlib
import json
import re
import shutil
import sys
import zipfile
from pathlib import Path

REPO = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(REPO / "scripts"))
from build_release import build_date  # noqa: E402

SOURCE = REPO / "blender" / "hoard_for_blender"
NAME = SOURCE.name
SHARED = ("rules.py", "packagereader.py", "paths.py", "unityyaml.py", "unitymaterials.py", "fbxparts.py", "particles.py", "unitybinary.py", "lightmaps.py", "prefabs.py", "dressing.py", "animators.py", "added.py", "toggles.py", "prefabparts.py", "constraints.py", "swinging.py", "targa.py", "vpm/litedb.py")   # Hoard's own: plain Python 3.10, nothing from the rest of Hoard
KEPT = (".py", ".json", ".toml", ".png", ".md")
VERSION = re.compile(r"\d+\.\d+\.\d+")


def version() -> str:
    """The version, from the manifest; bl_info, for Blender 4.0 and 4.1, has to say the same."""
    said = re.search(r'^version = "([^"]+)"$', (SOURCE / "blender_manifest.toml").read_text("utf-8"), re.M)[1]
    if not VERSION.fullmatch(said):
        sys.exit(f"blender_manifest.toml's version {said!r} isn't one Hoard for Blender uses (1.2.3).")
    tree = ast.parse((SOURCE / "__init__.py").read_text("utf-8"))
    info = next(ast.literal_eval(n.value) for n in tree.body if isinstance(n, ast.Assign) and n.targets[0].id == "bl_info")
    if ".".join(map(str, info["version"])) != said:
        sys.exit(f"__init__.py's bl_info says {info['version']}, and blender_manifest.toml says {said}.")
    return said


def files() -> dict[str, bytes]:
    """What goes in the zip: {its name there: what it holds}."""
    out = {f"{NAME}/{p.relative_to(SOURCE).as_posix()}": p.read_bytes() for p in sorted(SOURCE.rglob("*"))
           if p.is_file() and p.suffix in KEPT and "__pycache__" not in p.parts and p.relative_to(SOURCE).parts[0] != "shared"}
    out[f"{NAME}/shared/__init__.py"] = b'"""Parts of Hoard itself, as they are (scripts/build_blender.py puts them here)."""\n'
    for name in SHARED:
        out[f"{NAME}/shared/{Path(name).name}"] = (REPO / "hoard" / name).read_bytes()
    out[f"{NAME}/logo.png"] = (REPO / "packaging" / "icons" / "hoard-128.png").read_bytes()
    out[f"{NAME}/LICENSE"] = (REPO / "LICENSE").read_bytes()
    return out


def notes(ver: str, released: str = "") -> str:
    """This version's part of the add-on's changelog, and how to install it. With the versions already released (separated
    by spaces), the parts after the newest of them before this one too, newest first: 0.18.0 was never released on its own,
    and what it brought reached people in 0.19.0."""
    def order(v: str) -> tuple:
        """A version as numbers, which sort as versions do."""
        return tuple(int(n) for n in re.findall(r"\d+", v))
    parts = re.findall(r"^## (\S+)\n(.*?)(?=^## |\Z)", (SOURCE / "CHANGELOG.md").read_text("utf-8"), re.M | re.S)
    if ver not in dict(parts):
        sys.exit(f"blender/{NAME}/CHANGELOG.md has no '## {ver}' section")
    since = max((order(v) for v in released.split() if order(v) < order(ver)), default=order(ver))
    shown = [(v, text.strip()) for v, text in parts if v == ver or order(ver) > order(v) > since]
    new = shown[0][1] if len(shown) == 1 else "\n\n".join(f"### {v}\n\n{text}" for v, text in shown)
    return (new + "\n\n## Installing\n\n**Blender 4.2 or newer:** in **Edit › Preferences › Get Extensions › Repositories**, choose "
            "**+ › Add Remote Repository...** and paste `https://hoard.furryup.link/blender/index.json`, then install **Hoard** "
            "from the list. Blender then offers its updates. (A `.zip` dragged into Blender is kept in its **Local** repository, "
            "which never gets updates.)\n\n"
            "**Blender 4.0 or 4.1:** download `hoard-for-blender-" + ver + ".zip` below (don't unpack it), and choose "
            "**Edit › Preferences › Add-ons › Install...**.\n\n"
            "It needs the Hoard app with some downloads.\n\n"
            "[How to use it](https://github.com/Soloflighter1010/Hoard-Asset-Manager/wiki/Hoard-for-Blender)\n")


def build(out: Path) -> Path:
    """The zip, in out."""
    ver, held = version(), files()
    out.mkdir(parents=True, exist_ok=True)
    zipped, date = out / f"hoard-for-blender-{ver}.zip", build_date(sorted(SOURCE.glob("*.py")))
    with zipfile.ZipFile(zipped, "w", zipfile.ZIP_DEFLATED) as zf:
        for name in sorted(held):
            info = zipfile.ZipInfo(name, date_time=date)
            info.compress_type, info.external_attr = zipfile.ZIP_DEFLATED, 0o644 << 16
            zf.writestr(info, held[name])
    return zipped


def listed(zipped: Path) -> dict:
    """What a listing says about a released zip: its own manifest, and the zip's size and SHA-256."""
    with zipfile.ZipFile(zipped) as zf:
        text = zf.read(f"{NAME}/blender_manifest.toml").decode("utf-8")
    out, into = {}, None
    for line in text.splitlines():   # (Python 3.10 has no TOML reader; the manifest is plain lines, which a test checks)
        line = line.strip()
        if line.startswith("["):
            into = out.setdefault(line.strip("[]"), {})
        elif line and not line.startswith("#"):
            key, _, value = line.partition(" = ")
            (out if into is None else into)[key] = json.loads(value)
    data = zipped.read_bytes()
    return {**out, "archive_url": f"./{zipped.name}", "archive_size": len(data), "archive_hash": "sha256:" + hashlib.sha256(data).hexdigest()}


def listing(zipped: Path, out: Path) -> Path:
    """The released zip and its listing, in out."""
    out.mkdir(parents=True, exist_ok=True)
    shutil.copyfile(zipped, out / zipped.name)
    index = out / "index.json"
    index.write_text(json.dumps({"version": "v1", "blocklist": [], "data": [listed(zipped)]}, indent=2) + "\n", "utf-8")
    return index


def main(argv: list[str] | None = None) -> int:
    """Build it, checking the tag being released when there is one."""
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("--tag")
    ap.add_argument("--released", default="", help="the versions already released, separated by spaces: the notes cover every one since")
    ap.add_argument("--out", type=Path, default=REPO / "dist" / "blender")
    ap.add_argument("--listing", type=Path, metavar="ZIP")
    args = ap.parse_args(argv)
    if args.listing:
        print(f"Wrote {listing(args.listing, args.out)}")
        return 0
    ver = version()
    if args.tag and args.tag != f"blender-v{ver}":
        sys.exit(f"{args.tag} isn't this version's tag: blender-v{ver}.")
    text = notes(ver, args.released)
    zipped = build(args.out)
    (args.out / "RELEASE_NOTES.md").write_text(text, "utf-8")
    print(f"Wrote {zipped} ({zipped.stat().st_size // 1024} KB)")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
