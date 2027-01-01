"""The docs' pictures of Hoard (issue #824): each page of it with numbered marks on what to press, in English, Japanese,
Korean and Brazilian Portuguese, for the wiki's pages (which say what each number is).

    python scripts/docs_pictures.py [OUT_FOLDER] [--lang=en,ja,ko,pt-BR] [--only=library,sets] [--products=FOLDER]

They go in site/img/docs/ (unless OUT_FOLDER is given) as <name>-<language>.webp, and the wiki shows them from there, at
https://hoard.furryup.link/img/docs/. Hoard runs on a made-up library, as for the website's pictures (screenshots.py),
of the products the website credits (site/credits.html), with their pictures from there: so nothing else is needed,
and none is shown that isn't credited. --products shows others, in a folder as screenshots.py takes.

Each function below goes to a page and takes its pictures (d.snap: its name, what's marked, in the order of the numbers, and
which part of the page is shown). When Hoard's pages change, run this again; a mark whose thing isn't on the page any more is said.
"""
from __future__ import annotations

import html
import io
import json
import re
import shutil
import sys
import tempfile
from pathlib import Path

REPO = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(REPO / "scripts"))
OUT = REPO / "site" / "img" / "docs"
CREDITED = re.compile(r'<li class="credit (?P<store>\w+)">\s*<img src="img/credits/(?P<image>\d+\.webp)".*?<strong translate="no">(?P<name>.*?)</strong>\s*'
                      r'<span>by <span translate="no">(?P<creator>.*?)</span> · <span.*?</span></span>(?:\s*<a href="(?P<url>[^"]+)")?', re.S)
WIDEST = 1600   # pixels, of a picture as it's kept (the pages are photographed at twice their size)

# The marks: a mint ring (a colour Hoard has nowhere) round each thing, with its number on its edge, where it
# hides no words and can't be taken for its neighbour's; drawn in the page, over everything
MARK = """({ sels, pad }) => {
  document.querySelectorAll(".doc-mark").forEach(e => e.remove());
  const shows = e => { const r = e.getBoundingClientRect(); return r.width > 0 && r.height > 0 && r.bottom > 0 && r.top < innerHeight && getComputedStyle(e).visibility !== "hidden"; };
  const box = sel => {   // (the first that shows; of several things that are one mark, the box round them all)
    const all = [sel].flat().map(s => [...document.querySelectorAll(s)].find(shows)).map(e => e && e.getBoundingClientRect());
    if (all.some(r => !r)) return null;
    const least = k => Math.min(...all.map(r => r[k])), most = k => Math.max(...all.map(r => r[k]));
    return { left: least("left"), top: least("top"), right: most("right"), bottom: most("bottom") };
  };
  const host = [...document.querySelectorAll("dialog[open]")].pop() || document.body, missing = [], out = [], words = [], numbers = [];
  const walk = document.createTreeWalker(host, NodeFilter.SHOW_TEXT), range = document.createRange();
  while (walk.nextNode()) if (walk.currentNode.data.trim() && shows(walk.currentNode.parentElement)) { range.selectNodeContents(walk.currentNode); words.push(...range.getClientRects()); }
  const rings = sels.map(sel => {
    const r = box(sel);
    if (!r) { missing.push([sel].flat().join(" and ")); return null; }
    const left = Math.max(3, r.left - pad), top = Math.max(3, r.top - pad);
    return { left, top, right: Math.min(innerWidth - 3, r.right + pad), bottom: Math.min(innerHeight - 3, r.bottom + pad) };
  });
  const covers = (x, y, all) => all.reduce((sum, r) => sum + Math.max(0, Math.min(x + 28, r.right) - Math.max(x, r.left)) * Math.max(0, Math.min(y + 28, r.bottom) - Math.max(y, r.top)), 0);
  rings.forEach((r, n) => {
    if (!r) return;
    const ring = document.createElement("div"), num = document.createElement("div"), others = rings.filter(o => o && o !== r);
    ring.className = num.className = "doc-mark";
    ring.style.cssText = `all:initial;position:fixed;box-sizing:border-box;z-index:2147483646;pointer-events:none;left:${r.left}px;top:${r.top}px;width:${r.right - r.left}px;height:${r.bottom - r.top}px;border:3px solid #4DF0C8;border-radius:12px;box-shadow:0 0 0 1.5px #1B1512, inset 0 0 0 1.5px #1B1512;`;
    const middle = (r.left + r.right) / 2 - 14, up = r.top - 13, down = r.bottom - 15;
    const places = [[r.left - 13, up], [r.right - 15, up], [middle, up - 4], [middle, down + 4], [r.right - 15, down], [r.left - 13, down]].map(([x, y]) => [Math.max(2, Math.min(innerWidth - 30, x)), Math.max(2, Math.min(innerHeight - 30, y))]);
    const hides = ([x, y]) => covers(x, y, words) + covers(x, y, numbers) + covers(x, y, others);
    const [x, y] = places.reduce((best, p) => hides(p) < hides(best) - 6 ? p : best);
    numbers.push({ left: x, right: x + 28, top: y, bottom: y + 28 });
    num.style.cssText = `all:initial;position:fixed;box-sizing:border-box;z-index:2147483647;pointer-events:none;left:${x}px;top:${y}px;width:28px;height:28px;border-radius:50%;background:#4DF0C8;color:#1B1512;border:2px solid #1B1512;font:700 16px/24px Arial,sans-serif;text-align:center;`;
    num.textContent = n + 1;
    host.append(ring, num);
    out.push([r.left, r.top, r.right, r.bottom]);
  });
  return { missing, boxes: out };
}"""
BOX = """sels => sels.map(sel => {
  const all = [...document.querySelectorAll(sel)].map(e => e.getBoundingClientRect()).filter(r => r.width > 0 && r.height > 0);
  return all.length ? [Math.min(...all.map(r => r.left)), Math.min(...all.map(r => r.top)), Math.max(...all.map(r => r.right)), Math.max(...all.map(r => r.bottom))] : null;
})"""
SIZE = (1280, 800)   # of the page
TALL = (1280, 1600)   # for what would have to be scrolled to
ROOMY = (1280, 1000)   # for what is a little further down


def credited(folder: Path) -> Path:
    """The products the website credits, as screenshots.py takes them: written in folder."""
    found = []
    for m in CREDITED.finditer((REPO / "site" / "credits.html").read_text("utf-8")):
        p = {k: html.unescape(v) for k, v in m.groupdict().items() if v}
        shutil.copy(REPO / "site" / "img" / "credits" / p["image"], folder / p["image"])
        found.append(p)
    (folder / "products.json").write_text(json.dumps(found, ensure_ascii=False), "utf-8")
    return folder


class Docs:
    """Hoard's pages, open in a browser, and the pictures taken of them."""
    def __init__(self, srv, signed: set, page, out: Path, lang: str, work: str, only: set | None):
        self.srv, self.signed, self.page, self.out, self.lang, self.work, self.only = srv, signed, page, out, lang, work, only
        self.taken, self.lost = [], []

    def go(self, path: str = "", size: tuple[int, int] = SIZE) -> None:
        """Open one of Hoard's pages afresh, with its tiles drawn."""
        self.page.set_viewport_size({"width": size[0], "height": size[1]})
        self.page.goto(self.srv.entry_url())   # (its address with the key that lets this browser in)
        if path:
            self.page.goto(self.srv.url + path)
        self.page.reload()
        self.page.locator(".slot").first.wait_for()
        self.page.wait_for_timeout(900)

    def click(self, selector: str, wait: str | None = None, text: str | None = None, settle: int = 500) -> None:
        """Press something (in the bar's Menu, when it's in there), and wait for what it opens."""
        page = self.page
        if selector in ("#tagsBtn", "#storesBtn", "#settingsBtn") and not page.locator(selector).first.is_visible():
            page.click("#menuBtn")
        (page.locator(selector, has_text=text) if text else page.locator(selector)).first.click()
        if wait:
            page.locator(wait).first.wait_for()
        page.wait_for_timeout(settle)

    def snap(self, name: str, marks: list, shows: list[str] | None = None, room: int = 24, pad: int = 5) -> None:
        """Take a picture: marks (selectors, in the order of their numbers; a list of them is one mark), and the part of the page that has shows in it (all
        of it when there are none), with some room round it."""
        import screenshots
        if self.only and name not in self.only:
            return
        page, size = self.page, self.page.viewport_size
        page.mouse.move(size["width"] - 2, size["height"] - 2)
        page.wait_for_timeout(350)
        page.evaluate(screenshots.SHOW_PATHS, self.work)
        said = page.evaluate(MARK, {"sels": marks, "pad": pad})
        boxes = page.evaluate(BOX, shows or [])
        lost = said["missing"] + [s for s, b in zip(shows or [], boxes) if b is None]
        if lost:
            self.lost.append(f"{name}: {', '.join(lost)}")
            return
        clip = None
        if shows:
            boxes += [[b[0] - 12, b[1] - 12, b[2], b[3]] for b in said["boxes"]]   # (the marks and their numbers are always whole)
            left, top = max(0, min(b[0] for b in boxes) - room), max(0, min(b[1] for b in boxes) - room)
            right, bottom = min(size["width"], max(b[2] for b in boxes) + room), min(size["height"], max(b[3] for b in boxes) + room)
            clip = {"x": left, "y": top, "width": right - left, "height": bottom - top}
        from PIL import Image
        with Image.open(io.BytesIO(page.screenshot(clip=clip))) as shot:
            shot = shot.convert("RGB")
            if shot.width > WIDEST:
                shot = shot.resize((WIDEST, round(shot.height * WIDEST / shot.width)), Image.LANCZOS)
            shot.save(self.out / f"{name}-{self.lang}.webp", quality=78, method=6)
        page.evaluate("document.querySelectorAll('.doc-mark').forEach(e => e.remove())")
        self.taken.append(name)


def setup(d: Docs) -> None:
    """The setup assistant: which stores, and signing in to them."""
    d.go()
    d.page.evaluate("openSetup()")
    d.page.locator("#setup:not([hidden]) #setupNext").wait_for()
    step = "step => { SETUP.step = setupSteps().indexOf(step); renderSetup(); }"
    d.page.evaluate(step, "stores")
    d.page.wait_for_timeout(500)
    d.snap("setup-stores", [".storepick", "#setupNext"], [".setup-card"], room=10)
    d.page.evaluate(step, "signin")
    d.page.wait_for_timeout(500)
    d.snap("setup-signin", ["[data-signin=booth]", "[data-signin=itch]", "#setupNext"], [".setup-card"], room=10)


def library(d: Docs) -> None:
    """The Library: the page, what its bar's Menu opens, a product's details, and several chosen."""
    d.go()
    d.snap("library", [["nav.apptabs", "nav.apptabs ~ nav.apptabs"], "#q", "#storeSeg", "#filters", ["#sort", "#stackCopies"], "#syncBtn"])
    d.click("#menuBtn", "#barMenu:not([hidden])")
    d.snap("menu", ["#tagsBtn", "#storesBtn", "#settingsBtn"], ["#barMenu", "#syncBtn"])
    d.page.keyboard.press("Escape")
    for n in (1, 2, 3):
        d.page.locator(".slot").nth(n).click(modifiers=["Control"])
    d.snap("library-select", ["#bulk [data-main='0']", "#bulk [data-group=Tags]", "#bulk [data-group=Sets]", "#bulk [data-group=Projects]", "#bulk [data-group=More]"])
    d.go(size=TALL)
    d.click(".slot:has-text('Hoodie')", "#detail")
    d.snap("library-details", ["#detail .actions .primary", ["#detail [data-kind=archived]", "#detail [data-kind=removed]"], "#detail [data-act=noteedit]",
                               "#detail [data-ptypeset]", "#tagInput", "#setPick"], ["#detail .d-name", "#detail .d-store", "#setPick", "#setPick + button"])


def panels(d: Docs) -> None:
    """Stores, Tags and Settings, from the bar's Menu."""
    d.go(size=ROOMY)
    d.click("#storesBtn", "#storeRows")
    d.snap("stores", ["[data-login=booth]", "[data-refresh=booth]", "[data-import=booth]", "#refreshAll"], ["#stores"], room=10)
    d.go()
    d.click("#tagsBtn", "#tagPanel")
    d.snap("tags", ["#newTag", "[data-tact=keep]", "[data-tact=hide]"], ["#tagPanel"], room=10)
    d.page.keyboard.press("Escape")
    d.click("#settingsBtn", "#settingsPanel")
    d.snap("settings", ["#setFind", ["[data-jump=card-folders]", "[data-jump=card-help]"], "#setRoot"], ["#settingsPanel"], room=10)
    d.page.keyboard.press("Escape")


def downloads(d: Docs) -> None:
    """Downloads: the page, a product's files, how much room everything takes, and what's in a package."""
    d.go("downloads")
    d.snap("downloads", ["#views [data-view=updates]", "#views [data-view=space]", "[data-sec=file-types]", "#localAdd", "#downloadNew"])
    d.go("downloads", size=TALL)
    d.click(".slot:has-text('Hoodie')", "#detail")
    d.snap("downloads-details", ["#detail [data-act=open]", "#detail [data-act=edit-copy]", "#detail ul.files [data-act=inside]", "#detail [data-act=check-one]", "#detail [data-act=more]"], ["#detail .d-name", "#detail ul.files", "#detail .update"])
    d.go("downloads#store=Local")
    d.click(".slot", "#detail", text="My Texture Set")
    d.click('#detail [data-act="inside"]', "#insideWin:not([hidden])")
    for folder in ("Assets", "My Texture Set", "Fabric", "Metal"):
        d.page.locator("#insideWin summary", has_text=folder).last.click()
        d.page.wait_for_timeout(250)
    d.snap("look-inside", ["#insideWin input[type=search]", "#insideWin li input[type=checkbox]", "#insideWin .primary", "#insideWin .ghost.sm"], ["#insideWin"], room=10)
    d.page.keyboard.press("Escape")
    d.page.keyboard.press("Escape")
    import screenshots
    screenshots.list_folders(d.srv.cfg, True)   # (folders of your own, listed where they are, for this one picture)
    d.go("downloads#store=Local", size=ROOMY)
    d.snap("local", ["#viewBar [data-local-do=add]", "#viewBar [data-local-do=sync]", ".lf-tile"])
    screenshots.list_folders(d.srv.cfg, False)
    d.click("#viewBar [data-local-do=add]", "dialog.localadd[open]")
    d.click("[data-la=folder]", "#localPreview li")
    d.snap("local-add", ["[data-la=other]", ".la-set:not(.two)", ".la-set.two", ".la-more summary", "[data-localadd=go]"], ["dialog.localadd"], room=10)
    d.page.keyboard.press("Escape")
    d.click("#viewBar [data-local-do=sync]", "dialog.localsync[open]")
    d.snap("local-sync", ["label:has([data-ls=menu])", ".ls-row", "label:has([data-ls=open])", "[data-localsync=go]"], ["dialog.localsync"], room=10)
    d.page.keyboard.press("Escape")


def sets(d: Docs) -> None:
    """Sets: every one of them, one that's open, and Mix and match."""
    d.go(size=ROOMY)   # (the Wishlists' button is under the sets, further down in a language with longer words)
    d.click('#storeSeg [data-store="Sets"]', "[data-setopen]", settle=1200)
    d.snap("sets", ["[data-setx=new]", "[data-setx=import]", "[data-setx=mix]", "[data-setopen]", "[data-setx=readwish]"])
    d.click("[data-setx=mix]", "dialog.mixdlg")
    d.page.locator("#mixFit").uncheck()   # (what's made up isn't tagged for its avatar)
    d.page.wait_for_timeout(900)
    d.snap("mix", ["[data-mixhold=avatar]", "[data-mix=again]", ["[data-mixmode=list]", "[data-mixmode=slots]"]], ["dialog.mixdlg"], room=10)
    d.page.keyboard.press("Escape")
    d.click("[data-setopen]", "[data-setx=back]", settle=1200)
    d.snap("set", ["[data-setx=back]", "[data-setx=share]", "[data-setx=addproducts]", "[data-setx=download]"])


def projects(d: Docs) -> None:
    """Projects: the list, a project's packages and its source control, and a new one."""
    d.go(size=TALL)
    d.click("#projectsTab", ".pj-row")
    d.page.locator("#pjSplash").wait_for(state="hidden")   # (the first time it's opened)
    d.page.wait_for_timeout(900)
    d.snap("projects", ["[data-pj=new]", "[data-pj=add]", ".pj-open", ".pj-tab.t-backups"], ["#projectsBody > *", "#projectsWin h2", ".pj-row"], room=14)
    d.click(".pj-row .pj-open", ".pj-detail", text="My Avatar", settle=1500)
    d.click(".pj-detail [data-pj=manage]", "[data-pj=back]", settle=900)
    d.snap("project-manage", ["[data-pj=unity]", "[data-pj=backup]", "[data-sub=add]", "[data-sub=library]", "[data-pj=updateall]"], [".pj-h", ".pj-subs", "#projectsBody tr"], room=14)
    d.click(".pj-subs [data-sub=git]", ".pj-git", settle=1200)
    d.snap("project-git", ["#pjGitBranch", ".pj-git input[type=checkbox]", "[data-pj=gitstage]"], [".pj-h", ".pj-subs", ".pj-git"], room=14)
    d.click("[data-pj=back]", ".pj-row")
    d.click("[data-pj=new]", "[data-pj=back]", settle=900)
    d.snap("project-new", ["#pjName", "#pjTemplate", ["[data-pj=addpkg]", "[data-pj=addset]"], "[data-pj=make]"], [".pj-h"], room=14)


def website(d: Docs) -> None:
    """The website's own tools: a shared set in its viewer, making a set, and the theme builder. In the docs' language when the website is
    in it (scripts/site_translations.py), else in English."""
    if d.only and not d.only & {"site-set", "site-make", "site-theme"}:
        return
    from urllib.parse import urlsplit
    import site_translations
    from hoard import sets as hoard_sets
    site, page = "https://hoard.furryup.link", d.page
    folder = site_translations.LANGS.get(d.lang, {}).get("folder", "")
    here, made = f"{site}/{folder}".rstrip("/"), Path(d.work) / "site"
    if folder:
        made.mkdir(parents=True, exist_ok=True)
        site_translations.build(made)
    shown = [{k: html.unescape(v) for k, v in m.groupdict().items() if v} for m in CREDITED.finditer((REPO / "site" / "credits.html").read_text("utf-8"))]
    shown = [p for p in shown if p["store"] == "booth" and p.get("url")][:4]
    # Its pages, and the pictures of what's in the set (which come from their store), are the ones here: nothing's asked of either
    def ours(route) -> None:
        """One of the website's files: a translated page, or as it is in site/."""
        path = urlsplit(route.request.url).path.lstrip("/")
        route.fulfill(path=made / path if (made / path).is_file() else REPO / "site" / path)
    page.route(f"{site}/**", ours)
    page.route("https://booth.pximg.net/**", lambda route: route.fulfill(path=REPO / "site" / "img" / "credits" / route.request.url.rsplit("/", 1)[-1]))
    code = hoard_sets._pack({"name": "Winter meetup", "note": "What I'm bringing to the winter meetup."},
                            [["booth", p["url"].rsplit("/", 1)[-1], p["name"], p["creator"], p["url"], f"https://booth.pximg.net/docs/{p['image']}"] for p in shown])
    page.set_viewport_size(dict(zip(("width", "height"), TALL)))
    page.goto(f"{here}/set.html#{code}")
    page.locator("#setItems img").first.wait_for()
    page.wait_for_timeout(700)
    d.snap("site-set", ["#setItems .sv-item .button", "#setHoard", "#setCopy", "#setDemo"], ["#setView .eyebrow", "#setView .lead", "#setItems", "#setHoardNote"], room=16)

    page.goto(f"{here}/set.html#new")   # (the page reads itself again, as what's after its # changed)
    page.locator("#makeName").wait_for()
    page.fill("#makeName", "Winter meetup")
    page.fill("#makeLinks", "\n".join(p["url"] for p in shown[:2]))
    page.click("#makeAdd")
    first = page.locator("#makeItems .sv-make-fields").first
    first.locator("input").nth(0).fill(shown[0]["name"])
    first.locator("input").nth(1).fill(shown[0]["creator"])
    page.fill("#makeLinks", shown[2]["url"])
    page.evaluate("document.activeElement.blur()")
    d.snap("site-make", ["#makeName", "#makeLinks", "#makeAdd", "#makeItems .sv-make-fields", "#makeItems .sv-check", "#makeShare"], [".sv-make .eyebrow", ".sv-make h1", ".sv-form"], room=16)

    page.goto(f"{here}/theme-builder.html")
    page.locator("#tbSave").wait_for()
    page.wait_for_timeout(700)
    d.snap("site-theme", [["#tbPreset", "#tbUsePreset"], ".tb-controls summary", "#tbColours .tb-colour", "#tbPreviews", "#tbFix", "#tbSave", "#tbLink"], ["#builder"], room=16)
    page.unroute_all()


SCENES = [setup, library, panels, downloads, sets, projects, website]


def main(argv: list[str]) -> int:
    """Take the pictures, in each language."""
    import screenshots
    from playwright.sync_api import sync_playwright
    given = [a for a in argv if not a.startswith("--")]
    opts = dict(a[2:].split("=", 1) for a in argv if a.startswith("--") and "=" in a)
    langs = opts.get("lang", "en,ja,ko,pt-BR").split(",")
    if len(langs) > 1:   # (each in a Hoard of its own: what's made up is made once a run)
        import subprocess
        rest = [a for a in argv if not a.startswith("--lang=")]
        return max(p.wait() for p in [subprocess.Popen([sys.executable, __file__, *rest, f"--lang={lang}"]) for lang in langs])
    lang, out = langs[0], Path(given[0]) if given else OUT
    out.mkdir(parents=True, exist_ok=True)
    only = set(opts["only"].split(",")) if opts.get("only") else None
    held = Path(tempfile.mkdtemp(prefix="hoard-docs-"))
    try:
        items = screenshots.products(Path(opts["products"]) if opts.get("products") else credited(held))
        srv, _made, signed = screenshots.started(items, lang=lang)
        with sync_playwright() as pw:
            browser = pw.chromium.launch()
            page = browser.new_page(viewport=dict(zip(("width", "height"), SIZE)), device_scale_factor=2, color_scheme="dark", locale=screenshots.LOCALES[lang])
            page.add_init_script(screenshots.SEEDED)
            page.add_init_script(screenshots.NO_VERSION)
            docs = Docs(srv, signed, page, out, lang, str(screenshots.WORK), only)
            for scene in SCENES:
                scene(docs)
            browser.close()
        srv.shutdown()
    finally:
        shutil.rmtree(held, ignore_errors=True)
        shutil.rmtree(screenshots.WORK, ignore_errors=True)
    print(f"{lang}: {len(docs.taken)} pictures in {out}")
    if docs.lost:
        print(f"{lang}: these aren't on their page any more, so their pictures weren't taken:", *docs.lost, sep="\n  ")
    return 1 if docs.lost else 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
