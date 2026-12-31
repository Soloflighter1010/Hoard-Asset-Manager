"""The browser extension (extension/): an asset-manifest.json for your product, made from its store page in your own
browser, step by step. One source, built for Chrome (and the browsers made from it) and for Firefox, with the website
maker's rules (site/manifest-rules.js) copied in, so both check a manifest the same way.

    python3 scripts/build_extension.py              dist/extension/{chrome,firefox}/ and a zip of each, to load or upload
    python3 scripts/build_extension.py --out DIR    somewhere else
    python3 scripts/build_extension.py --site SITE  SITE/extension/hoard-asset-manifest-{chrome,firefox}.zip, the
                                                    website's downloads (manifest.html), as its deploy makes them

Load one unpacked to try it: Chrome's chrome://extensions (Developer mode, Load unpacked: dist/extension/chrome), or
Firefox's about:debugging (This Firefox, Load Temporary Add-on: dist/extension/firefox/manifest.json).
"""
from __future__ import annotations

import json
import shutil
import sys
import tempfile
import zipfile
from pathlib import Path

REPO = Path(__file__).resolve().parent.parent
SOURCE = REPO / "extension"
RULES = REPO / "site" / "manifest-rules.js"
ZIP_READER = REPO / "site" / "manifest-zip.js"   # (the zip reader the website's maker and demo use, as zip.js)
GECKO_ID = "asset-manifest@hoard.furryup.link"


def manifest_for(browser: str) -> dict:
    """extension/manifest.json as one browser takes it: Chrome's background is a service worker; Firefox's, scripts,
    with its own id, the version it needs, and that it collects nothing."""
    m = json.loads((SOURCE / "manifest.json").read_text("utf-8"))
    if browser == "firefox":
        m["background"] = {"scripts": ["read-page.js", "background.js"]}
        m["browser_specific_settings"] = {"gecko": {"id": GECKO_ID, "strict_min_version": "128.0",
                                                    "data_collection_permissions": {"required": ["none"]}}}
    return m


def build(out: Path) -> list[Path]:
    """Each browser's folder in out, and a zip of it. Returns the zips."""
    zips = []
    version = json.loads((SOURCE / "manifest.json").read_text("utf-8"))["version"]
    for browser in ("chrome", "firefox"):
        target = out / browser
        if target.exists():
            shutil.rmtree(target)
        shutil.copytree(SOURCE, target, ignore=shutil.ignore_patterns("README.md", "*.map"))
        shutil.copy2(RULES, target / "manifest-rules.js")
        shutil.copy2(ZIP_READER, target / "zip.js")
        (target / "manifest.json").write_text(json.dumps(manifest_for(browser), indent=2) + "\n", "utf-8")
        zipped = out / f"hoard-asset-manifest-{browser}-{version}.zip"
        with zipfile.ZipFile(zipped, "w", zipfile.ZIP_DEFLATED) as z:
            for f in sorted(p for p in target.rglob("*") if p.is_file()):
                z.write(f, f.relative_to(target).as_posix())
        zips.append(zipped)
    return zips


def for_site(site: Path) -> list[Path]:
    """The website's downloads: each browser's zip in SITE/extension/, named without its version, so its link stays the
    same from one version to the next."""
    folder = site / "extension"
    folder.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory() as tmp:
        return [Path(shutil.copy2(z, folder / f"hoard-asset-manifest-{browser}.zip"))
                for browser, z in zip(("chrome", "firefox"), build(Path(tmp)))]


def main(argv: list[str]) -> int:
    """Build, and say where."""
    if "--site" in argv:
        for z in for_site(Path(argv[argv.index("--site") + 1])):
            print(f"Wrote {z}")
        return 0
    out = Path(argv[argv.index("--out") + 1]) if "--out" in argv else REPO / "dist" / "extension"
    out.mkdir(parents=True, exist_ok=True)
    for z in build(out):
        print(f"Wrote {z}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main(sys.argv[1:]))
