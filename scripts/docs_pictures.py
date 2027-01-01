"""The docs' pictures of Hoard (issue #824): each page of it with numbered marks on what to press, in English, Japanese,
Korean and Brazilian Portuguese, for the wiki's pages (which say what each number is).

    python scripts/docs_pictures.py [OUT_FOLDER] [--lang=en,ja,ko,pt-BR] [--only=library,sets] [--products=FOLDER]

They go in site/img/docs/ (unless OUT_FOLDER is given) as <name>-<language>.webp, and the wiki shows them from there, at
https://hoard.furryup.link/img/docs/. Hoard runs on a made-up library, as for the website's pictures (screenshots.py),
of the products the website credits (site/credits.html), with their pictures from there: so nothing else is needed,
and none is shown that isn't credited. --products shows others, in a folder as screenshots.py takes.

Each function below goes to a page and takes its pictures (d.snap: its name, what's marked, in the order of the numbers, and
which part of the page is shown; with nothing marked, a picture needs no list after it). When Hoard's pages change, run this again; a mark whose thing isn't on the page any more is said.
"""
from __future__ import annotations

import hashlib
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


def finding(d: Docs) -> None:
    """Finding things in the Library: what the search box offers, copies as one tile, and what's out of the way."""
    d.go(size=ROOMY)
    d.click("#q", "#qMenu:not([hidden])")
    d.snap("library-search", [], ["#q", "#qMenu"], room=12)
    d.page.keyboard.press("Escape")
    lib = d.srv.lib
    had = list(lib.data["items"])
    pick = [i for i in had if "Hoodie" in i["name"]][:3]
    lib.data["items"] = had + [{**i, "id": f"{i['id']}{n}"} for i, more in zip(pick, (1, 2, 1)) for n in range(1, more + 1)]   # (bought again)
    try:
        d.go(size=SIZE)
        if d.page.locator("#stackCopies").get_attribute("aria-pressed") != "true":
            d.page.locator("#stackCopies").click()
        d.page.evaluate("state.q = 'hoodie'; render()")
        d.snap("library-copies", ["#stackCopies", ".slot.stacked .badge"], [".slot", "#stackCopies"], room=12)
    finally:
        lib.data["items"] = had
    d.go(size=SIZE)
    d.page.evaluate("DATA.items.slice(4, 15).forEach((a, n) => { a.mark = n < 6 ? 'archived' : n < 8 ? 'removed' : 'hidden'; }); state.view = 'archive'; render()")
    d.snap("library-archive", ["#views [data-view=archive]", "#views [data-view=removed]"], ["#views", ".headrow", ".slot"], room=12)


def marked(d: Docs) -> None:
    """A product for adults (a made-up one of your own), and one with something wrong, in their details."""
    d.go("downloads#store=Local")
    d.page.evaluate("Object.assign(DATA.assets.find(a => a.name === 'My Texture Set'), { adult: true, adult_from: 'you' }); render()")
    d.click(".slot", "#detail", text="My Texture Set")
    d.snap("library-adults", [".slot .adult-mark", "#detail .d-adult"], [".slot", "#detail .d-adult", "#detail .d-art"], room=12)
    d.go(size=ROOMY)
    d.page.evaluate("""() => { const a = DATA.items.find(x => x.name.includes("Hoodie / まめひなた"));
      a.problems = [{ kind: "missing", n: 1 }]; render(); }""")
    d.click(".slot", "#detail", text="Hoodie / まめひなた")
    d.snap("library-something-wrong", [".slot .problem-mark", "#detail .d-problems"], [".slot.has-problem", "#detail .d-name", "#detail .d-problems"], room=12)


def working(d: Docs) -> None:
    """Syncing, which files to save, what's running and waiting in Tasks, and closing Hoard while it works."""
    d.go()
    d.click("#syncBtn", "dialog[open]")
    d.snap("downloads-sync", [], ["dialog[open]"], room=12)
    d.page.keyboard.press("Escape")
    d.page.evaluate("""() => askFiles({ key: "booth:1040", store: "booth", name: DATA.items.find(a => a.name.includes("Hoodie / まめひなた")).name, creator: "RAKOKO",
      names: ["Hoodie_v1.2.unitypackage", "Hoodie_PSD.zip", "Hoodie_Textures_4K.zip", "Hoodie_README.pdf"] }, () => {})""")
    d.page.locator("#filesList input").first.wait_for()
    d.page.locator("#filesList input").nth(1).uncheck()
    d.snap("downloads-which-files", ["#filesList", "#filesAll"], ["#filesDialog"], room=12)
    d.page.keyboard.press("Escape")
    busy = {"id": "now", "task": "download", "label": "Download: Booth, Gumroad", "message": "Downloading from Booth", "log": [], "running": True,
            "transfer": {"file": "Hoodie_v1.2.unitypackage", "product": "Hoodie", "got": 101_000_000, "total": 164_000_000, "speed": 9_400_000, "eta": 7}}
    jobs = json.loads(d.page.evaluate("async () => JSON.stringify(await (await api('/api/tasks')).json())"))
    jobs.update(current=busy, queue=[{"id": "next", "label": "Check downloads"}])
    d.page.route("**/api/tasks*", lambda r: r.fulfill(json=jobs))
    d.click("#tasksTab", "#tasksBody", settle=900)
    d.snap("downloads-tasks", ["#tasksBody [data-task=stop]", "#tasksBody [data-task=remove]", "#tasksBody details"], ["#tasksWin"], room=12)
    d.page.keyboard.press("Escape")
    d.page.unroute("**/api/tasks*")
    d.page.route("**/api/status*", lambda r: r.fulfill(json={"job": {"running": True, "job_label": "Download: Booth, Gumroad", "task": "download", "queue": [{"id": "next", "label": "Check downloads"}]}}))
    d.page.evaluate("DATA.can_background = true; askClose()")
    d.page.locator("#closeDialog[open]").wait_for()
    d.snap("downloads-closing", [], ["#closeDialog"], room=12)
    d.page.unroute("**/api/status*")
    d.page.keyboard.press("Escape")


def looking_after(d: Docs) -> None:
    """Looking after your downloads: updates, checks, room on disk, a copy to change, and what a product needs."""
    d.go("downloads", size=ROOMY)
    d.page.evaluate("""() => { const day = new Date(Date.now() - 36e5).toISOString(); DATA.updates_checked = { booth: day, gumroad: day };
      DATA.assets.filter(a => a.store !== "Local").slice(2, 6).forEach(a => { a.update = [{ file: a.files[1].path, kind: "updated" }]; }); state.view = "updates"; render(); }""")
    d.snap("downloads-updates", ["#views [data-view=updates]", "#viewBar button"], ["#views", ".headrow", "#viewBar", ".slot"], room=12)
    d.page.evaluate("state.view = 'downloads'; render()")
    d.click(".slot:has(.badge)", "#detail") if d.page.locator(".slot:has(.badge)").count() else None
    found = {"checked": d.page.evaluate("new Date(Date.now() - 6e5).toISOString()"), "problems": [
        {"kind": "changed", "store": "booth", "name": "【3Dモデル】Hoodie / まめひなた用 Mamehinata", "path": "Textures/Hoodie_Base.png"},
        {"kind": "changed", "store": "booth", "name": "【3Dモデル】Hoodie / まめひなた用 Mamehinata", "path": "Textures/Hoodie_Mask.png"},
        {"kind": "missing", "store": "gumroad", "name": "Basic Tee for Spiri'vali", "path": "Textures.zip"}]}
    d.page.route("**/api/integrity", lambda r: r.fulfill(json=found))
    d.go("downloads")
    d.page.evaluate("openCheck()")
    d.page.locator("#checkDialog[open]").wait_for()
    d.snap("downloads-checking", ["#checkList [data-check=again]", "#checkList [data-check=keep]", "#checkList [data-check=forget]"], ["#checkDialog"], room=12)
    d.page.unroute("**/api/integrity")
    d.page.keyboard.press("Escape")
    d.go("downloads", size=ROOMY)
    d.click("#views [data-view=space]", settle=1500)
    d.snap("downloads-disk-space", [], ["#spaceGlance"], room=12)
    d.go("downloads", size=ROOMY)
    d.page.evaluate("""() => { const a = DATA.assets.find(x => x.name.includes("Hoodie / まめひなた")), other = DATA.assets.find(x => x.name.includes("まめひなた Mamehinata"));
      a.needs = { read: true, tools: [{ name: "lilToon", versions: ["1.8.5"], url: "https://lilxyzw.github.io/lilToon/" }, { name: "Modular Avatar", versions: [], url: "https://modular-avatar.nadena.dev/" },
        { name: "VRChat SDK", versions: [], common: true }], products: other ? [{ name: other.name, creator: other.creator, id: other.id }] : [], unknown: false }; }""")
    d.click(".slot", "#detail", text="Hoodie / まめひなた")
    d.page.locator("#needsHead").scroll_into_view_if_needed()
    d.snap("what-it-needs", [], ["#needsHead", "#detail ul.needs"], room=14)
    d.click("#detail [data-act=edit-copy]", "dialog[open]")
    d.snap("downloads-editable-copy", [], ["dialog[open]"], room=12)
    d.page.keyboard.press("Escape")


def code_inside(d: Docs) -> None:
    """Look inside a package that has scripts in it, and taking some of its files out (in a made-up package)."""
    import screenshots
    kept = next(Path(d.work).glob("Hoard/Local/*/My Texture Set/My Texture Set.unitypackage"))
    had = kept.read_bytes()
    kept.write_bytes(screenshots.texture_package(("Scripts/TextureSwap.cs", "Editor/TextureSetWindow.cs")))
    try:
        d.go("downloads#store=Local")
        d.click(".slot", "#detail", text="My Texture Set")
        d.click('#detail [data-act="inside"]', "#insideWin:not([hidden])")
        d.click("#insideWin [data-only-code]")
        d.snap("look-inside-code", ["#insideWin [data-only-code]", "#insideWin li .codetag"], ["#insideWin"], room=10)
        d.click("#insideWin [data-only-code]")
        for folder in ("Assets", "My Texture Set", "Fabric"):
            d.page.locator("#insideWin summary", has_text=folder).last.click()
            d.page.wait_for_timeout(250)
        for name in ("Denim.png", "Wool.png"):
            d.page.locator("#insideWin li", has_text=name).last.locator("input[type=checkbox]").check()
        d.page.wait_for_timeout(300)
        d.snap("look-inside-extract", ["#insideWin li input:checked", "#insideWin .primary"], ["#insideWin"], room=10)
    finally:
        kept.write_bytes(had)


def each_store(d: Docs) -> None:
    """The Stores window a store at a time: one signed in to, signing out of it, an API key for itch.io, and saved pages."""
    d.signed.add("booth")
    was = d.srv.cfg["jinxxy"]
    d.srv.cfg["jinxxy"] = {**was, "enabled": True}
    try:
        d.go(size=TALL)
        d.click("#storesBtn", "#storeRows", settle=900)
        d.snap("store-booth", ["[data-refresh=booth]", "[data-quick=booth]", "[data-download=booth]", "[data-logout=booth]"], [".store-row:has([data-refresh=booth])"], room=12)
        d.snap("store-gumroad", ["[data-login=gumroad]", "[data-refresh=gumroad]", "[data-download=gumroad]"], [".store-row:has([data-refresh=gumroad])"], room=12)
        d.snap("store-payhip", ["[data-login=payhip]", "[data-refresh=payhip]", "[data-import=payhip]"], [".store-row:has([data-refresh=payhip])"], room=12)
        d.snap("store-jinxxy", [".store-row.retired a", "[data-bring-back=jinxxy]"], [".store-row.retired"], room=12)
        d.snap("saved-pages", ["#importPages", "#importFolder", "#payhipSaver"], ["#importPages", "#stores .saver"], room=46)
        d.click("[data-login=itch]", "#itchDialog[open]")
        d.snap("store-itch", ["#itchDialog input", "#itchDialog .primary"], ["#itchDialog"], room=12)
        d.page.keyboard.press("Escape")
        d.click("[data-logout=booth]", "dialog[open]")
        d.snap("signing-out", [], ["dialog[open]"], room=12)
        d.page.keyboard.press("Escape")
    finally:
        d.srv.cfg["jinxxy"] = was
        d.signed.discard("booth")


def first_days(d: Docs) -> None:
    """The tour, Hoard's own updates, and the note an old Hoard shows about the new one."""
    d.go(size=ROOMY)
    d.page.evaluate("tourStart(2)")
    d.page.wait_for_timeout(1200)
    d.snap("tour", [], ["#q", ".tour-card"], room=14)
    d.page.evaluate("tourEnd(false)")
    d.go(size=ROOMY)
    d.page.evaluate("showUpdate({ moving_kind: 'windows', moving: false, releases_page: '' })")
    d.page.wait_for_timeout(400)
    d.snap("moving-note", ["#movingHow", "#movingOk"], ["#movingNote", "nav.apptabs", "#menuBtn"], room=12)


def more_sets(d: Docs) -> None:
    """Adding to a set, sharing it by a short link, and wishlists: all of them, one that's open, and adding to it."""
    from hoard import sets as hoard_sets
    d.go(size=ROOMY)
    d.click('#storeSeg [data-store="Sets"]', "[data-setopen]", settle=1200)
    d.click("[data-setopen]", "[data-setx=back]", settle=900)
    d.click("[data-setx=addproducts]", "dialog[open]")
    d.page.locator("dialog[open] input[type=checkbox]").nth(1).check()
    d.page.locator("dialog[open] input[type=checkbox]").nth(3).check()
    d.snap("set-add-products", ["dialog[open] input[type=search], dialog[open] input[type=text]", "dialog[open] input:checked", "dialog[open] .primary"], ["dialog[open]"], room=12)
    d.page.keyboard.press("Escape")
    d.click("[data-setx=share]", "dialog[open]")
    d.snap("set-share", ["[data-short=make]"], ["dialog[open]"], room=12)
    d.page.keyboard.press("Escape")
    d.page.evaluate("setExtraOpen = true; render()")
    d.page.wait_for_timeout(600)
    d.snap("set-note-photos", ["[data-setx=picture]", "[data-setx=photo]", "[data-setx=save]"], [".sethead", "[data-setx=picture]", "[data-setx=photo]", "[data-setx=save]"], room=18)
    # Two wishlists, of products the website credits: for these pictures they aren't in the library
    lib, store = d.srv.lib, hoard_sets.SetStore()
    had, kept = list(lib.data["items"]), store.path.with_suffix(".docs")
    shutil.copy(store.path, kept)
    wanted = {"booth": [i for i in had if i["store"] == "booth"][2:8], "gumroad": [i for i in had if i["store"] == "gumroad"][2:6]}
    own = [i["id"] for s in wanted.values() for i in s[:-1]]   # (the last of each: yours already)
    costs = {"booth": ("¥{:,}", 1, "JPY", (2500, 1800, 3200, 900, 2000, 1500)), "gumroad": ("${:.2f}", 100, "USD", (25, 12, 8, 30))}
    for when in (1.25, 1):   # (read twice: the first of each is cheaper now)
        store.put_wishlists([{"store": s, "list": name, "products": [
            {"store": s, "id": i["id"], "name": i["name"], "creator": i["creator"], "url": i.get("url"), "thumbnail": wished(i),
             "price": {"text": costs[s][0].format(c * (when if n == 0 else 1)), "amount": round(c * (when if n == 0 else 1) * costs[s][1]), "currency": costs[s][2]}}
            for n, (i, c) in enumerate(zip(wanted[s], costs[s][3]))]} for s, name in (("booth", "Loved items"), ("gumroad", "Wishlist"))])
    lib.data["items"] = [i for i in had if i["id"] not in own]
    try:
        d.go(size=(1280, 1200))
        d.click('#storeSeg [data-store="Sets"]', "[data-setopen]", settle=1200)
        d.snap("wishlists", ["[data-setx=readwish]", "[data-setx=importwish]", ".wish-h ~ .setgrid .settile"], [".wish-h", "[data-setx=readwish]", ".wish-h ~ .setgrid .settile"], room=18)
        d.page.set_viewport_size({"width": 1280, "height": 1300})
        d.page.locator("[data-setopen]", has_text="Booth").first.click()
        d.page.locator("[data-setx=back]").first.wait_for()
        d.page.wait_for_timeout(1200)
        d.snap("wishlist", ["[data-setx=addlinks]", ".slot .price.down"], [".sethead", ".slot"], room=18)
        d.click("[data-setx=addlinks]", "dialog[open]")
        d.snap("wishlist-add-links", ["dialog[open] textarea", "dialog[open] .primary"], ["dialog[open]"], room=12)
        d.page.keyboard.press("Escape")
    finally:
        lib.data["items"] = had
        shutil.move(kept, store.path)


def wished(item: dict) -> str:
    """A product's picture on a wishlist: at its store's own address, and kept already, so it's never fetched."""
    import screenshots
    from hoard import library
    url = f"{screenshots.PICTURE_HOST[item['store']]}{item['thumbnail'].rsplit('/', 1)[-1]}"
    kept = library.saved_picture_file(hashlib.sha1(item["thumbnail"].encode()).hexdigest())[0]
    shutil.copy(kept, kept.with_stem(hashlib.sha1(url.encode()).hexdigest()))
    return url


def your_own(d: Docs) -> None:
    """Your own files: dropped on Hoard's window, what an item says, folders of them, and a Unity package of one."""
    d.go("downloads#store=Local", size=ROOMY)
    d.page.evaluate("""() => { HoardUI.localdrop.open({ files: [new File([new Uint8Array(4_800_000)], "Winter Scarf.zip"), new File([new Uint8Array(2_100_000)], "Scarf Textures.unitypackage")],
      tr, post: apiPost, size: sizeText }); }""")
    d.page.locator("dialog[open] input").first.wait_for()
    d.snap("local-dropped", ["dialog[open] input", "dialog[open] .primary"], ["dialog[open]"], room=12)
    d.page.keyboard.press("Escape")
    d.click(".slot", "#detail", text="My Texture Set")
    d.snap("local-details", ["#detail [data-act=local-edit]", "#detail [data-act=local-picture]", "#detail [data-act=local-package]", "#detail [data-act=local-remove]"],
           ["#detail .d-name", "#detail [data-act=local-remove]", "#detail .actions .primary"], room=14)
    d.snap("local-package", ["#detail [data-act=local-package]"], ["#detail .d-name", "#detail [data-act=local-remove]", "#detail .actions .primary"], room=14)
    d.click("#detail [data-act=local-edit]", "#editName")
    d.snap("local-edit", ["#editName", "#editNote", "#editLink"], ["dialog[open]"], room=12)
    d.page.keyboard.press("Escape")


def local_folders(d: Docs) -> None:
    """Local with folders of your own listed in it, each of a kind in a folder there."""
    import screenshots
    screenshots.list_folders(d.srv.cfg, True)
    try:
        d.go("downloads#store=Local", size=(1280, 900))
        d.snap("local-folders", [".lf-tile", "#grid .slot"], [".headrow", ".lf-tile", "#grid .slot"], room=14)
    finally:
        screenshots.list_folders(d.srv.cfg, False)


def more_projects(d: Docs) -> None:
    """Projects: one's details and what you put in it, its backups, the Creator Companion's repositories, and the log."""
    d.go(size=(1280, 1200))
    d.click("#projectsTab", ".pj-row")
    d.page.locator("#pjSplash").wait_for(state="hidden")
    d.click(".pj-row .pj-open", ".pj-detail", text="My Avatar", settle=1500)
    d.snap("project-details", [".pj-d-art", ".pj-detail [data-pj=unity]", ".pj-detail [data-pj=manage]", ".pj-detail [data-pj=star]"], [".pj-detail .pj-d-art", ".pj-detail [data-pj=forget]"], room=16)
    d.click(".pj-detail [data-pj=manage]", "[data-pj=back]", settle=900)
    d.snap("project-open-and-delete", ["[data-pj=unity]", "[data-pj=backup]", "[data-pj=forget]", "[data-pj=delete]"], ["[data-pj=unity]", "[data-pj=delete]"], room=84)
    d.snap("project-unity-6", [], [".pj-u6"], room=5)
    d.click(".pj-subs [data-sub=library]", settle=900)
    d.snap("project-products", ["[data-pj=addprod]", "[data-pj=importlist]", "[data-pj=takeout]"], [".pj-subs", "[data-pj=addprod]", "[data-pj=takeout]"], room=14)
    d.click("[data-pj=back]", ".pj-row")
    d.click(".pj-tab.t-backups", "#pjBkKeep", settle=900)
    d.snap("project-backups", ["#pjBkKeep", "[data-pj=bkdelold]", ".pj-bkpick", "[data-pj=bkproject]"], ["#projectsBody > *:not(.pj-rows)", "#pjBkKeep"], room=14)
    d.click(".pj-tab.t-repos", "#pjRepoUrl", settle=900)
    d.snap("project-repositories", ["#pjRepoUrl", "[data-pj=refresh]"], [".pj-tab.t-list", "#pjRepoUrl", "[data-pj=addrepo]", "[data-pj=refresh]"], room=14)
    lines = [("info", "Made a backup of My Avatar (1.3 GB)."), ("info", "VRChat SDK - Avatars is now 3.10.5 in My Avatar."), ("warning", "https://packages.vrchat.com/curated didn't answer. Trying again later."),
             ("info", "Added 3D Toon Shaders 2.1.0 to Night World.")]
    d.page.route("**/api/vpm/logs*", lambda r: r.fulfill(json={"run": "docs", "entries": [
        {"n": n, "time": f"2027-01-01T09:{40 + n}:12", "level": lv, "message": words} for n, (lv, words) in enumerate(lines, 1)]}))
    d.click(".pj-tab.t-logs", "#pjLogFind", settle=900)
    d.snap("project-logs", ["#pjLogFind", ["[data-pjlevel=info]", "[data-pjlevel=error]"], "[data-pj=logfolder]"], ["#pjLogFind", "#pjLogBox", "[data-pj=logfolder]"], room=14)
    d.page.unroute("**/api/vpm/logs*")


def settings(d: Docs) -> None:
    """Settings, a part of a card at a time, and the report to send when something's wrong."""
    part = """([from, to]) => { document.querySelectorAll(".doc-part").forEach(e => e.classList.remove("doc-part"));
      let e = document.getElementById(from); while (e.parentElement.children.length < 3) e = e.parentElement;
      for (; e && e.id !== to && !e.querySelector("#" + to); e = e.nextElementSibling) e.classList.add("doc-part"); }"""
    d.go(size=(1280, 1500))
    d.page.route("**/api/update", lambda r: r.fulfill(json={"available": False, "busy": False, "releases_page": "", "version": ""}))
    d.click("#settingsBtn", "#settingsPanel", settle=900)

    def show(first: str, after: str) -> None:
        """One part of Settings, from its heading to the next part's, in the middle of the page."""
        d.page.evaluate(part, [first, after])
        d.page.evaluate("() => { const e = document.querySelectorAll('.doc-part'); e[Math.floor(e.length / 2)].scrollIntoView({ block: 'center' }); }")
        d.page.wait_for_timeout(300)
    show("part-folders", "part-places")
    d.snap("settings-folders", ["#setRoot", "#libPick"], [".doc-part"], room=16)
    show("part-stores", "set-shops")
    d.snap("settings-stores", [], [".doc-part"], room=16)
    show("card-downloading", "card-notify")
    d.snap("settings-downloading", [], [".doc-part"], room=16)
    show("part-device", "part-apprise")
    d.page.evaluate("DATA.can_notify = true; drawDeviceAlerts()")
    d.snap("settings-notifications", [], [".doc-part"], room=16)
    show("part-when", "card-look")
    d.snap("settings-news", [], [".doc-part"], room=16)
    show("part-look", "set-access")
    d.snap("settings-look", [], [".doc-part"], room=16)
    show("set-access", "card-features")
    d.snap("settings-accessibility", [], [".doc-part"], room=16)
    show("card-features", "card-hoard")
    d.snap("settings-features", [], [".doc-part"], room=10)
    show("part-updates", "part-counts")
    d.page.evaluate("document.querySelector('#updStatus').style.display = 'none'")   # (which version this is: the pictures outlast it)
    d.snap("settings-updates", ["#updCheck"], [".doc-part"], room=16)
    show("part-backup", "set-import")
    d.snap("settings-backup", [], [".doc-part"], room=16)
    show("set-import", "card-help")
    d.snap("bring-in-konoasset", ["[data-konoasset]"], [".doc-part"], room=16)
    d.snap("bring-in-bblm", ["[data-bblm]"], [".doc-part"], room=16)
    d.page.unroute("**/api/update")
    d.page.keyboard.press("Escape")
    d.page.evaluate("openSupportReport()")
    d.page.locator("dialog[open]").first.wait_for()
    d.snap("support-report", [], ["dialog[open]"], room=12)
    d.page.keyboard.press("Escape")


def website(d: Docs) -> None:
    """The website's own tools: a shared set in its viewer, making a set, and the theme builder, in the docs'
    language (scripts/site_translations.py)."""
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


SCENES = [setup, library, panels, downloads, sets, projects, finding, marked, working, looking_after, code_inside, each_store, first_days, more_sets, your_own, local_folders,
          more_projects, settings, website]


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
