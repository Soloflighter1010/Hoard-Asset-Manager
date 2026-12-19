"""Fill in what the Unity listing's page (Website/index.html, deployed at vcc/) says about Hoard for Unity from the
package's own package.json, so the page never says a Unity version the package doesn't.

    python3 scripts/build_vcc_page.py [WEBSITE_FOLDER] [PACKAGE_JSON]

Run on deploy (build-listing.yml), before VRChat's listing builder renders the page. The builder fills in each
package's name, description and version from the releases, but it has nothing for the Unity version a package needs,
so the page carries markers (@HOARD_UNITY@ and the like) that this replaces. Standard library only.
"""
from __future__ import annotations

import json
import sys
from pathlib import Path

REPO = Path(__file__).resolve().parent.parent
WEBSITE = REPO / "Website"
PACKAGE = REPO / "Packages" / "soloflighter.hoard" / "package.json"


def markers(package: dict) -> dict[str, str]:
    """The markers the page uses, and what each becomes, from the package's package.json."""
    return {
        "@HOARD_NAME@": package.get("displayName") or package["name"],
        "@HOARD_UNITY@": package["unity"],
    }


def fill(text: str, package: dict) -> str:
    """The page's text with its markers filled in. Fails if a marker is left over (a typo in the page)."""
    for marker, value in markers(package).items():
        text = text.replace(marker, value)
    if "@HOARD_" in text:
        raise ValueError("a marker on the listing's page isn't one this script knows: "
                         + text[text.index("@HOARD_"):][:40])
    return text


def main(argv: list[str]) -> int:
    """Fill in the page in the folder given (Website/ by default) from the package's package.json."""
    if len(argv) > 2 or any(a.startswith("-") for a in argv):
        print(__doc__)
        return 2
    website = Path(argv[0]) if argv else WEBSITE
    package = json.loads((Path(argv[1]) if len(argv) > 1 else PACKAGE).read_text("utf-8"))
    page = website / "index.html"
    page.write_text(fill(page.read_text("utf-8"), package), "utf-8")
    print(f"Filled in {page}: {package.get('displayName')} for Unity {package['unity']}.")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
