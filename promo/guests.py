"""A guest in a video: a character that was posed and drawn beforehand, and stands in it beside the mascot.

    python promo/guests.py --pack FRAMES_FOLDER promo/guest/NAME.mkv     packs drawings (PNGs, see-through round the character) as a clip
    python promo/guests.py --take ZIP promo/guest                       takes the clips out of a zip of them

A clip is one plain H.265 video, 60 pictures a second: the colours on the left, and on the right how solid each point is (white: all of it).
That's a fifth the size of a video that's see-through itself. A film says which it has, and when ("guest" in promo/films/), and
promo/build.py has unpack() make pictures of them again for the page that draws the film.

The clips are the maintainer's own and aren't in the repository: the Media workflow takes them from a zip at the address in the
PROMO_GUEST_URL secret. A film whose clips aren't in promo/guest is made without its guest, and laid out as if it had none.
"""
from __future__ import annotations

import hashlib
import importlib.util
import re
import shutil
import subprocess
import sys
import zipfile
import zlib
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

GUEST = Path(__file__).resolve().parent / "guest"
FPS = 60
NAME = re.compile(r"[a-z0-9]+(-[a-z0-9]+)*\.mkv")
MAX_CLIPS, MAX_CLIP = 60, 60 << 20   # clips in a zip, and the bytes of one
# from the clip's two halves to one picture that's see-through (what's nearly clear, or nearly solid, is quite so)
JOINED = ("[0:v]scale=in_color_matrix=bt709:in_range=tv:out_range=pc,format=rgb24,split[c][a];[c]crop=iw/2:ih:0:0[colours];"
          "[a]crop=iw/2:ih:iw/2:0,format=gray,lut=y='if(lt(val,8),0,if(gt(val,247),255,val))'[solid];[colours][solid]alphamerge")


def there(film: dict) -> bool:
    """Has a film a guest, with every one of its clips here?"""
    return bool(film.get("guest")) and all((GUEST / f"{c['clip']}.mkv").is_file() for c in film["guest"])


def take(packed: Path, folder: Path) -> int:
    """The clips in a zip, put in a folder once all of it is checked: how many. ValueError says what's wrong with it."""
    spec = importlib.util.spec_from_file_location("promo_products", Path(__file__).resolve().parents[1] / "scripts" / "promo_products.py")
    products = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(products)
    held: dict[str, bytes] = {}
    try:
        with zipfile.ZipFile(packed) as z:
            entries = products.listed(z)
            if len(entries) > MAX_CLIPS:
                raise ValueError(f"the zip has {len(entries)} files; at most {MAX_CLIPS}")
            for info, name in entries:
                if not NAME.fullmatch(name) or name in held:
                    raise ValueError(f"{name!r} isn't a clip's name, or is there twice")
                with z.open(info) as f:
                    data = f.read(MAX_CLIP + 1)
                if len(data) > MAX_CLIP or data[:4] != b"\x1a\x45\xdf\xa3":   # (as every .mkv begins)
                    raise ValueError(f"{name!r} isn't a clip, or is more than {MAX_CLIP} bytes")
                held[name] = data
    except (zipfile.BadZipFile, RuntimeError, NotImplementedError, EOFError, zlib.error, OSError) as exc:
        raise ValueError(f"it couldn't be read ({type(exc).__name__}: {exc})") from None
    if not held:
        raise ValueError("the zip has no clips")
    folder.mkdir(parents=True, exist_ok=True)
    for name, data in held.items():
        (folder / name).write_bytes(data)
    return len(held)


def unpack(name: str, into: Path) -> tuple[Path, int]:
    """A clip as pictures, 0001.png on, made once: (their folder, how many there are)."""
    clip = GUEST / f"{name}.mkv"
    if not clip.is_file():
        sys.exit(f"promo/guest/{name}.mkv isn't there")
    folder = into / f"{name}-{hashlib.sha256(clip.read_bytes()).hexdigest()[:12]}"
    if not folder.is_dir():
        part = into / f"{name}.part"
        shutil.rmtree(part, ignore_errors=True)
        part.mkdir(parents=True)
        subprocess.run(["ffmpeg", "-hide_banner", "-loglevel", "error", "-y", "-i", str(clip), "-filter_complex", JOINED,
                        "-compression_level", "1", str(part / "%04d.png")], check=True)
        part.rename(folder)
    return folder, sum(1 for _ in folder.glob("*.png"))


def _halves(path: Path) -> bytes:
    """One drawing as the clip has it. Where there's nothing of the character, its nearest colour, so nothing dark gets mixed in at its edge."""
    import numpy as np
    from PIL import Image, ImageFilter
    blur = lambda held, by: np.asarray(Image.fromarray(held.astype(np.uint8)).filter(ImageFilter.GaussianBlur(by)), np.float32)   # noqa: E731
    drawn = np.asarray(Image.open(path).convert("RGBA"), np.float32)
    there = drawn[..., 3] > 12
    colours, todo = drawn[..., :3].copy(), ~there
    for by in (3, 12):
        near = blur(there * 255.0, by)
        now = todo & (near > 4)
        spread = np.dstack([blur(drawn[..., k] * there, by) for k in range(3)])
        colours[now] = (spread[now] / near[now][:, None] * 255).clip(0, 255)
        todo &= ~now
    colours[todo] = 128
    return np.hstack([colours, np.repeat(drawn[..., 3:], 3, 2)]).astype(np.uint8).tobytes()


def pack(frames: Path, clip: Path) -> None:
    """Drawings as a clip."""
    from PIL import Image
    files = sorted(frames.glob("*.png"))
    with Image.open(files[0]) as first:
        wide, tall = first.size
    ff = subprocess.Popen(["ffmpeg", "-hide_banner", "-loglevel", "error", "-y", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{wide * 2}x{tall}", "-r", str(FPS), "-i", "-",
                           "-vf", "scale=out_color_matrix=bt709:out_range=tv,format=yuv444p", "-colorspace", "bt709", "-color_primaries", "bt709", "-color_trc", "bt709",
                           "-color_range", "tv", "-c:v", "libx265", "-preset", "slow", "-crf", "20", "-x265-params", "log-level=error:info=0", "-map_metadata", "-1",
                           "-fflags", "+bitexact", "-flags:v", "+bitexact", "-an", str(clip)], stdin=subprocess.PIPE)
    with ff, ThreadPoolExecutor(4) as pool:   # (a few at a time: each is several megabytes)
        for n in range(0, len(files), 16):
            for halves in pool.map(_halves, files[n:n + 16]):
                ff.stdin.write(halves)
    if ff.returncode:
        sys.exit("ffmpeg couldn't pack it")
    print(f"{clip}: {len(files)} pictures, {clip.stat().st_size / 1e6:.1f} MB")


if __name__ == "__main__":
    if len(sys.argv) != 4 or sys.argv[1] not in ("--pack", "--take"):
        sys.exit(__doc__)
    if sys.argv[1] == "--pack":
        pack(Path(sys.argv[2]), Path(sys.argv[3]))
    else:
        try:
            print(f"{take(Path(sys.argv[2]), Path(sys.argv[3]))} clips in {sys.argv[3]}")
        except ValueError as e:
            sys.exit(f"::error::The guest's zip wasn't used: {e}")
