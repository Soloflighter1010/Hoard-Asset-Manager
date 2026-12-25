"""Try Hoard for Blender in a real Blender: python3 scripts/try_blender.py [VERSION ...] [--keep DIR]

For each version (all of BLENDERS when none is named): downloads that Blender from blender.org (or one of its mirrors) into DIR (dist/blenders),
checked against the SHA-256 kept here, unless it's there already; builds the add-on and installs it the way you would,
in a home of its own; has Blender make a few models; fills a library with them, sealed by Hoard's own code; and runs
tests/blender/in_blender.py there. Ends with 1 when anything failed. No window is needed. (.github/workflows/blender.yml)
"""
from __future__ import annotations

import argparse
import hashlib
import http.client
import os
import platform
import shutil
import subprocess
import sys
import tempfile
import urllib.request
from pathlib import Path

REPO = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(REPO))
sys.path.insert(0, str(REPO / "scripts"))
import build_blender  # noqa: E402

# The oldest Blender the add-on is for, the oldest with extensions, and the newest: each one's SHA-256, from blender.org
BLENDERS = {
    "4.0.2": {"linux": "5583a5588736da8858c522ef17fff5d73be59c47a6fe91ad29c6f3263e22086a",
              "windows": "bddb7ab6880bbb80297b93731506a48bbebdce214ee5edd17dbef8380daecded"},
    "4.2.23": {"linux": "bea0eb3146be13eae6225409a117b215184f41b7f79e799f97cb3abb8f6dc404",
               "windows": "82e791475779a7342424a480bdde9a20b43710da9264c60346125aa16cd910cb"},
    "5.3.1": {"linux": "32949925325bb85ee4273ea4c05841aa7abad81c5549c1543409f6824bc182fe",
              "windows": "7545c1e6e505297e8ba63d2cd6939daeba6c90c91946a8f6b7ef741e334b8005"},
}


# blender.org itself, then its official mirrors: it turns some of GitHub's computers away (403). Whichever it comes from,
# the SHA-256 above says it's the file.
SITES = ("https://download.blender.org/release", "https://mirror.clarkson.edu/blender/release", "https://ftp.nluug.nl/pub/graphics/blender/release",
         "https://ftp.halifax.rwth-aachen.de/blender/release")


def download(site: str, packed: Path, wanted: str, folder: str) -> str | None:
    """Download a Blender from one site: None when it's the file wanted, else what went wrong."""
    url = f"{site}/{folder}/{packed.name}"
    print(f"Downloading {url}", flush=True)
    seen = hashlib.sha256()
    try:
        with urllib.request.urlopen(url, timeout=120) as got, open(packed, "wb") as out:
            while chunk := got.read(1 << 20):
                seen.update(chunk)
                out.write(chunk)
    except (OSError, http.client.HTTPException) as e:
        return str(e)
    return None if seen.hexdigest() == wanted else f"it isn't the file it should be (its SHA-256 is {seen.hexdigest()})"


def fetch(version: str, keep: Path) -> Path:
    """This Blender's program, downloaded into keep when it isn't there."""
    kind = "windows" if os.name == "nt" else "linux"
    if platform.machine().lower() not in ("x86_64", "amd64") or sys.platform == "darwin":
        sys.exit("This runs on Linux and Windows, on an ordinary (x64) processor.")
    name = f"blender-{version}-{kind}-x64"
    program = keep / name / ("blender.exe" if kind == "windows" else "blender")
    if program.is_file():
        return program
    keep.mkdir(parents=True, exist_ok=True)
    packed = keep / (name + (".zip" if kind == "windows" else ".tar.xz"))
    for site in SITES:
        wrong = download(site, packed, BLENDERS[version][kind], f"Blender{version.rpartition('.')[0]}")
        if wrong is None:
            break
        print(f"  not from there: {wrong}", flush=True)
        packed.unlink(missing_ok=True)
    else:
        sys.exit(f"{packed.name} couldn't be downloaded.")
    shutil.unpack_archive(packed, keep)
    packed.unlink()
    return program


def run(program: Path, home: Path, *args, show: bool = False) -> str:
    """Run Blender with no window, in a home of its own, and return what it said. Stops everything when it fails."""
    env = {k: v for k, v in os.environ.items() if not k.startswith(("BLENDER_", "XDG_"))}
    env.update(HOME=str(home), USERPROFILE=str(home), APPDATA=str(home / "appdata"), LOCALAPPDATA=str(home / "localappdata"),
               BLENDER_USER_RESOURCES=str(home / "blender"), PYTHONUTF8="1", PYTHONIOENCODING="utf-8",
               HOARD_DATA_DIR=str(home / "hoard" / "data"))
    done = subprocess.run([str(program), "-b", *map(str, args)], env=env, stdout=subprocess.PIPE, stderr=subprocess.STDOUT,
                          timeout=600, encoding="utf-8", errors="replace")
    if show or done.returncode:
        print(done.stdout, flush=True)
    if done.returncode:
        raise SystemExit(f"{program.parent.name} ended with {done.returncode}")
    return done.stdout


def install(program: Path, home: Path, zipped: Path, version: str) -> None:
    """Install the add-on: as an add-on before Blender 4.2, as an extension from then on, which checks its manifest too."""
    if tuple(map(int, version.split(".")[:2])) < (4, 2):
        run(program, home, "--python-exit-code", "1", "--python-expr",
            f"import bpy; bpy.ops.preferences.addon_install(filepath={str(zipped)!r}); "
            f"bpy.ops.preferences.addon_enable(module={build_blender.NAME!r}); bpy.ops.wm.save_userpref()")
    else:
        run(program, home, "--command", "extension", "validate", zipped)
        run(program, home, "--command", "extension", "install-file", "--repo", "user_default", "--enable", zipped)


def trial(version: str, keep: Path) -> None:
    """Everything, in one Blender."""
    program = fetch(version, keep)
    with tempfile.TemporaryDirectory(prefix="hoard-blender-", ignore_cleanup_errors=True) as tmp:
        home, models = Path(tmp) / "home", Path(tmp) / "models"
        for folder in (home / "blender", models):
            folder.mkdir(parents=True)
        run(program, home, "--factory-startup", "--python-exit-code", "1", "--python", REPO / "tests/blender/make_models.py", "--", models)
        os.environ["HOARD_DATA_DIR"] = str(home / "hoard" / "data")
        subprocess.run([sys.executable, "-m", "tests.blender.sample_library", str(models), str(home / "hoard")], cwd=REPO, check=True,
                       env={**os.environ, "PYTHONUTF8": "1"}, stdout=subprocess.DEVNULL)
        shutil.rmtree(models)   # (a model that names its pictures by their full paths mustn't find them here)
        install(program, home, build_blender.build(Path(tmp) / "built"), version)
        run(program, home, "--python-exit-code", "1", "--python", REPO / "tests/blender/in_blender.py", show=True)


def main(argv: list[str] | None = None) -> int:
    """Each version asked for, one after another."""
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("versions", nargs="*", choices=[*BLENDERS, []], metavar="VERSION")
    ap.add_argument("--keep", type=Path, default=REPO / "dist" / "blenders")
    args = ap.parse_args(argv)
    for version in args.versions or BLENDERS:
        trial(version, args.keep)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
