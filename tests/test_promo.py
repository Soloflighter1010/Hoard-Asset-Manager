"""Hoard's videos (promo/: issues #273, #274, #291): every scene is one promo/video/film.html draws, a whole or half
number of bars long, so its cuts land on the beat; what a film points at is something promo/regions.json finds on a
screen scripts/screenshots.py takes; a film has every word in each language it has; the videos' Heap is the one
hoard/heap.py draws everywhere; the music's loop wraps round with no seam; a thing's box on a screen holds all it
draws, so a close-up of it never cuts it off; every video has a thumbnail, its title (in Japanese) broken only
between phrases; and every poster's screen, words and close-up are there, in each language."""
from __future__ import annotations

import ast
import importlib.util
import json
import re
import shutil
import subprocess
import sys
import tempfile
import unittest
from unittest import mock
from tests.isolation import IsolatedTestCase
from pathlib import Path

REPO = Path(__file__).resolve().parent.parent
PROMO = REPO / "promo"
if str(REPO / "scripts") not in sys.path:
    sys.path.insert(0, str(REPO / "scripts"))   # (scripts/promo_products.py)
FILMS = {p.stem: json.loads(p.read_text("utf-8")) for p in sorted((PROMO / "films").glob("*.json"))}
REGIONS = json.loads((PROMO / "regions.json").read_text("utf-8"))
REGIONS["blender"] = json.loads((REPO / "promo" / "blender" / "regions.json").read_text("utf-8"))   # (the website's picture: promo/build.py)
BAR = 4 * 60 / 100   # the music is 100 beats a minute, four to a bar
SHOTS_PY = (REPO / "scripts" / "screenshots.py").read_text("utf-8")
STILL = (PROMO / "video" / "still.html").read_text("utf-8")
POSTERS = json.loads((PROMO / "posters.json").read_text("utf-8"))

try:
    import numpy  # noqa: F401
    import scipy  # noqa: F401
    MUSIC = True
except ImportError:   # (promo/requirements.txt: not in the app's own requirements)
    MUSIC = False
try:
    from tests.test_packages import BROWSER
except ImportError:
    BROWSER = False
try:
    from PIL import Image  # noqa: F401
    PILLOW = True
except ImportError:   # (promo/requirements.txt: not in the app's own requirements)
    PILLOW = False


def load(name: str, path: Path):
    spec = importlib.util.spec_from_file_location(name, path)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def words(v, where=""):
    """Every set of words in a film (a dict with "en"), and where it is."""
    if isinstance(v, dict):
        if "en" in v:
            yield where, v
        else:
            for k, x in v.items():
                yield from words(x, f"{where}.{k}")
    elif isinstance(v, list):
        for i, x in enumerate(v):
            yield from words(x, f"{where}[{i}]")


class Films(IsolatedTestCase):
    def test_every_scene_is_drawn(self):
        page = (PROMO / "video" / "film.html").read_text("utf-8")
        drawn = set(re.findall(r"^BUILD\.(\w+) =", page, re.M)) & set(re.findall(r"^DRAW\.(\w+) =", page, re.M))
        self.assertTrue(FILMS)
        for name, film in FILMS.items():
            for s in film["scenes"]:
                self.assertIn(s["type"], drawn, name)

    def test_cuts_on_the_beat(self):
        for name, film in FILMS.items():
            self.assertEqual(film.get("bpm", 100), 100, name)
            for s in film["scenes"]:
                self.assertEqual(s["bars"] * 2, int(s["bars"] * 2), f"{name}: {s['type']} is {s['bars']} bars")
            self.assertEqual(sum(1 for s in film["scenes"] if s.get("ending")), 1, f"{name}: one scene has the ending chord")
            self.assertTrue(film["scenes"][-1].get("ending"), f"{name}: the ending chord is on its last scene")

    def test_lengths(self):
        for name, film in FILMS.items():
            seconds = sum(s["bars"] for s in film["scenes"]) * BAR
            if name == "promo-short":
                self.assertTrue(25 <= seconds <= 40, seconds)   # (#273: about 30 seconds)
            elif name == "promo-long":
                self.assertTrue(60 <= seconds <= 180, seconds)  # (#273: 1 to 3 minutes)
            else:
                self.assertTrue(20 <= seconds <= 90, f"{name}: {seconds}")

    def test_what_a_film_points_at_is_found(self):
        for name, film in FILMS.items():
            for s in film["scenes"]:
                if "image" not in s:
                    continue
                self.assertIn(s["image"], REGIONS, f"{name}: regions.json has nothing on {s['image']}")
                for f in s.get("focus", []):
                    box, lens = (f[1], f[3] if len(f) > 3 else None) if isinstance(f, list) else (f["box"], f.get("lens"))
                    self.assertIn(box, REGIONS[s["image"]], f"{name}: {s['image']} has no {box}")
                    if isinstance(lens, str):
                        self.assertIn(lens, REGIONS[s["image"]], f"{name}: {s['image']} has no {lens}")

    def test_hoards_own_files_are_put_back_through_its_storage(self):
        # the hidden-library film hides three products, then puts marks.json back as it was. Since 6.0 Hoard keeps it
        # in its storage (SQLite), so a file written or deleted beside it is never read: the next theme's pictures
        # had those three hidden, and Mix and match found no avatar (Media run 51408590206)
        for wrong in ("ms.path.unlink", "ms.path.write_bytes", "ms.path.read_bytes"):
            self.assertNotIn(wrong, SHOTS_PY)
        for right in ("storage.read_document(ms.path)", "storage.write_document(ms.path", "storage.remove(ms.path"):
            self.assertIn(right, SHOTS_PY)

    def test_every_screen_is_taken(self):
        # each screen regions.json names, and each a film shows, is one scripts/screenshots.py photographs: on the
        # way round the website's pictures, or among the videos' own (VIDEO_SHOTS)
        video = _literal("VIDEO_SHOTS")
        shown = set(REGIONS) | {i for f in FILMS.values() for s in f["scenes"] for i in s.get("images", [])}
        shown |= {i for f in FILMS.values() for i in [f["thumb"].get("image"), *f["thumb"].get("images", [])] if i}
        self.assertIn("blender", shown)   # (the website's own picture, in Blender itself: scripts/blender_screenshot.py)
        self.assertTrue((REPO / "site" / "img" / "blender-dark.webp").is_file())
        for image in shown - {"blender"}:
            if image not in video:
                self.assertRegex(SHOTS_PY, rf'snap\(\s*"{re.escape(image)}"|"{re.escape(image)}"\)', image)

    def test_every_word_in_each_language(self):
        for name, film in FILMS.items():
            for where, w in words(film):
                en = w["en"]
                for lang, said in w.items():
                    self.assertIn(lang, ("en", "ja", "ko"), f"{name}{where}")
                    if isinstance(en, dict):
                        self.assertEqual(set(said), set(en), f"{name}{where}: {lang} hasn't the same words as en")
                        for k, v in said.items():
                            self.assertTrue(v if isinstance(v, list) else str(v).strip(), f"{name}{where}.{k}: no {lang}")
                            if isinstance(v, list):
                                self.assertEqual(len(v), len(en[k]), f"{name}{where}.{k}: {lang}")
                    else:
                        self.assertTrue(str(said).strip(), f"{name}{where}: no {lang}")

    def test_the_heap_is_hoards(self):
        from hoard import heap
        parts = load("promo_build", PROMO / "build.py").heap_parts()
        self.assertEqual([b["box"] for b in parts["boxes"]], [p["box"] for p in heap.layout(heap.FULL)])
        self.assertEqual(parts["boxes"][-1]["box"], "gold")   # your own files, on top
        self.assertIn("projects", [b["box"] for b in parts["boxes"]])
        self.assertEqual(parts["svg"], heap.boxes_svg(heap.FULL))


@unittest.skipUnless(BROWSER, "needs Playwright's Chromium (python -m playwright install chromium)")
class Opening(IsolatedTestCase):
    def test_every_box_stays_on_the_frame_and_off_the_others(self):
        # The films' opening, in each language and shape, checked as promo/build.py checks every frame of a video
        # (film.html's checkFrame), so a Media run doesn't make every video only to throw them all away: each chip
        # and box on the frame, none over another, and a box waiting its turn never over one that has landed. (The
        # Heap's boxes grew when Jinxxy's went, and the gold one waited half off the frame.) As the chips turn into
        # boxes, every frame of it (a thirtieth of a second), as that's quicker than a video's checks see.
        from playwright.sync_api import sync_playwright
        build = load("promo_build", PROMO / "build.py")
        openings = {json.dumps(s, sort_keys=True): s for film in FILMS.values() for s in film["scenes"] if s["type"] == "intro"}
        self.assertEqual(len(openings), 1)   # (the long promo opens as the short one does)
        film = {**FILMS["promo-short"], "scenes": list(openings.values())}
        problems = []
        with sync_playwright() as pw:
            browser = pw.chromium.launch(args=["--disable-lcd-text", "--font-render-hinting=none"])
            for lang in ("en", "ja", "ko"):
                for shape, (w, h) in build.SIZES.items():
                    page = browser.new_page(viewport={"width": w, "height": h})
                    page.on("pageerror", lambda e: problems.append(f"page error: {e}"))
                    page.goto((PROMO / "video" / "film.html").as_uri())
                    page.evaluate(build.FONTS)
                    length = page.evaluate("cfg => window.setup(cfg)", build.setup_for(film, lang, shape, REPO))["duration"]
                    seen = set()
                    turn = 8 * 60 / FILMS["promo-short"]["bpm"]   # (film.html's tTurn: bar 2)
                    times = sorted({i / 4 for i in range(int(length * 4))}   # every quarter of a second, as a video is
                                   | {turn - .1 + i / 30 for i in range(45)})   # checked; and each frame of the turn
                    for t in times:
                        page.evaluate("t => window.seek(t)", t)
                        seen |= {it for it in page.evaluate("() => SC[0].items.map(it => it.now + ' ' + it.shape)")}
                        problems += [f"{lang} {shape} {t:.2f}s: {p}" for p in page.evaluate("window.checkFrame()")]
                    self.assertTrue({"waiting chip", "waiting turning", "waiting box", "landed box"} <= seen, seen)   # (all checked)
                    page.close()
            browser.close()
        self.assertEqual(problems, [])


def _mascot_does() -> tuple[set, set]:
    """What the mascot does in Hoard: its poses, and its moments (hoard/web/mascot.js)."""
    js = (REPO / "hoard" / "web" / "mascot.js").read_text("utf-8")
    poses = re.search(r"const MASCOT_POSES = \[(.*?)\]", js, re.S)[1]
    acts = re.search(r"const MASCOT_ACT_MS = \{(.*?)\}", js, re.S)[1]
    return set(re.findall(r'"(\w+)"', poses)), set(re.findall(r"(\w+):", acts))


class MascotInTheVideos(IsolatedTestCase):
    """Issue #637: the mascot is in every scene of every video, on every thumbnail and on every poster (and so on the
    store covers), showing what Hoard is doing: Hoard's own drawing of it, doing what it does in Hoard."""

    def test_in_every_scene(self):
        poses, acts = _mascot_does()
        for name, film in FILMS.items():
            for i, s in enumerate(film["scenes"]):
                where = f"{name}, scene {i}"
                self.assertIn("mascot", s, where)
                beats = [at for at, _ in s["mascot"]]
                self.assertEqual(beats[0], 0, where)
                self.assertEqual(beats, sorted(set(beats)), where)
                self.assertLess(beats[-1], s["bars"] * 4, f"{where}: it does that after the scene is over")
                for _, what in s["mascot"]:
                    self.assertIn(what, poses | acts, where)
                    self.assertNotIn(what, ("error", "offline"), f"{where}: red, or grey, only when something's wrong")

    def test_on_every_still(self):
        moments = re.search(r"const MASCOT_MOMENT = \{(.*?)\}", (PROMO / "video" / "mascot.js").read_text("utf-8"), re.S)[1]
        moments = set(re.findall(r"(\w+):", moments))
        poses, acts = _mascot_does()
        self.assertLessEqual(moments, poses | acts)
        for name, film in FILMS.items():
            self.assertIn(film["thumb"].get("mascot"), moments, name)
        for p in POSTERS["posters"]:
            self.assertIn(p.get("mascot"), moments, p["name"])

    def test_the_help_videos_end_well(self):
        # worried on the first card, and glad by the time the last step is done
        for name, film in FILMS.items():
            if film.get("style") != "help":
                continue
            self.assertEqual(film["scenes"][0]["mascot"], [[0, "problems"]], name)
            self.assertEqual(film["scenes"][-1]["mascot"][1][1], "wave", name)

    @unittest.skipUnless(BROWSER, "needs Playwright's Chromium (python -m playwright install chromium)")
    def test_a_moment_looks_the_same_whenever_its_drawn(self):
        # each worker draws every third frame, and any of them may be drawn again: a frame is the moment's, not what
        # was drawn before it. It wakes on top of the Heap in the gold box's place, and wears no hat (in December too).
        from playwright.sync_api import sync_playwright
        build = load("promo_build", PROMO / "build.py")
        film = {**FILMS["promo-short"], "scenes": [s for s in FILMS["promo-short"]["scenes"] if s["type"] in ("intro", "end")]}
        look = """t => { window.seek(t); return SC.filter(s => s.root.style.display !== "none").map(s => s.m.style.display === "none" ? "" : [s.m.doing,
            s.m.style.transform, ...[...s.m.querySelectorAll("g")].map(g => getComputedStyle(g).transform)].join("|")).join("\\n"); }"""
        with sync_playwright() as pw:
            browser = pw.chromium.launch()
            for lang, shape in (("en", "landscape"), ("ja", "portrait")):
                problems = []
                page = build.opened(browser, build.setup_for(film, lang, shape, REPO), problems)
                self.assertEqual(problems, [])
                times = [9, 9.9, 10.3, 11, 13.2, 15, 17.5]
                onwards = [page.evaluate(look, t) for t in times]
                back = [page.evaluate(look, t) for t in reversed(times)][::-1]
                self.assertEqual(onwards, back)
                self.assertEqual(len(set(onwards)), len(times), "and it moves")
                gold = "t => { window.seek(t); return [SC[0].m.style.display, SC[0].gold.chip.style.opacity]; }"
                self.assertEqual(page.evaluate(gold, 9)[0], "none")
                self.assertEqual(page.evaluate(gold, 11), ["block", "0"])   # (the gold box is the mascot now: never both)
                self.assertEqual(page.locator(".hm[data-hat]").count(), 0)
                page.close()
            browser.close()

    def test_the_pictures_have_no_hat_of_the_day(self):
        # (hidden for good, by a style in every page the pictures are taken of: the page puts the hat back now and then)
        self.assertIn(".hm .hm-hat { display: none !important; }", SHOTS_PY)
        self.assertEqual(SHOTS_PY.count("add_init_script(NO_VERSION)"), len(re.findall(r"= (?:ctx|browser)\.new_page\(", SHOTS_PY)))

    @unittest.skipUnless(BROWSER, "needs Playwright's Chromium (python -m playwright install chromium)")
    def test_as_it_climbs_up_it_is_held_too(self):
        # the first frame it shows in, whichever that is for a worker: held at that moment, never running by itself
        from playwright.sync_api import sync_playwright
        build = load("promo_build", PROMO / "build.py")
        looks = next(s for s in FILMS["promo-long"]["scenes"] if s["type"] == "looks")   # (it points at nothing)
        film = {**FILMS["promo-long"], "scenes": [{k: v for k, v in looks.items() if k != "images"} | {"images": []},
                                                  FILMS["promo-long"]["scenes"][-1]]}
        film["scenes"][0]["images"] = looks["images"]
        with sync_playwright() as pw:
            browser = pw.chromium.launch()
            page = build.opened(browser, build.setup_for(film, "en", "landscape", REPO), [])
            page.evaluate("window.seek(1)")
            self.assertEqual(page.evaluate("SC[0].m.style.display"), "none")
            page.evaluate("window.seek(1.8)")
            held = page.evaluate("SC[0].m.getAnimations({ subtree: true }).map(a => [a.playState, a.currentTime])")
            browser.close()
        self.assertTrue(held)
        for state, at in held:
            self.assertEqual((state, round(at)), ("paused", 1800))

    def test_every_video_is_checked_before_any_is_filmed(self):
        media = (REPO / ".github" / "workflows" / "media.yml").read_text("utf-8")
        self.assertLess(media.index("promo/build.py --check"), media.index("promo/build.py $(cd"))
        build = load("promo_build", PROMO / "build.py")
        tags = [tag for tag, *_ in build.videos(sorted(FILMS), ["en", "ja", "ko"], ["landscape", "portrait"])]
        self.assertEqual(len(tags), len(set(tags)))
        self.assertEqual(len(tags), 3 * sum(len(f.get("shapes", (1, 2))) for f in FILMS.values()))
        self.assertIn("help-hidden-pin-ko-landscape", tags)
        self.assertNotIn("help-hidden-pin-ko-portrait", tags)

    def test_it_says_how_many_themes_there_are(self):
        from hoard import themes
        for name, film in FILMS.items():
            for s in film["scenes"]:
                if s["type"] == "looks":
                    for lang, tx in s["text"].items():
                        self.assertRegex(tx["body"], rf"(?<!\d){len(themes.THEMES)}(?!\d)", f"{name} ({lang})")
                        self.assertRegex(tx["body"], r"Three|3", f"{name} ({lang})")
        self.assertEqual(len(themes.STYLES), 3)


class Thumbnails(IsolatedTestCase):
    def test_every_video_has_one(self):
        looks = set(re.findall(r"^LOOK\.(\w+) =", STILL, re.M))
        for name, film in FILMS.items():
            self.assertIn("thumb", film, f"{name}: no thumbnail")
            self.assertIn(film["thumb"]["look"], looks, name)
            self.assertEqual(film["thumb"]["look"] == "help", film.get("style") == "help", f"{name}: a help video's has the help look")

    def test_a_help_thumbnail_shows_one_of_its_steps(self):
        for name, film in FILMS.items():
            th = film["thumb"]
            if th["look"] != "help":
                continue
            s = film["scenes"][th["scene"]]
            self.assertIn(s["type"], ("hshot", "hwindow"), name)
            if s["type"] == "hshot":
                self.assertLess(th.get("focus", 0), len(s["focus"]), name)
            else:
                for lang, tx in s["text"].items():
                    self.assertLess(th.get("state", 0), len(tx["win"]), f"{name} ({lang})")

    def test_named_like_its_video(self):
        thumbs = load("promo_thumbs", PROMO / "thumbs.py")
        self.assertEqual(thumbs.SIZES["landscape"], (1280, 720))   # YouTube's size for a video's
        self.assertEqual(thumbs.SIZES["portrait"], (1080, 1920))   # a Short's
        self.assertIn('f"hoard-{tag}.jpg"', (PROMO / "thumbs.py").read_text("utf-8"))
        self.assertIn('f"hoard-{tag}.mp4"', (PROMO / "build.py").read_text("utf-8"))

    @unittest.skipUnless(BROWSER, "needs Playwright's Chromium (python -m playwright install chromium)")
    def test_a_japanese_title_breaks_between_phrases(self):
        from playwright.sync_api import sync_playwright
        with sync_playwright() as pw:
            browser = pw.chromium.launch()
            page = browser.new_page()
            page.goto((PROMO / "video" / "still.html").as_uri())
            got = {t: page.evaluate("t => jaPhrases(t)", t) for t in
                   ("「Boothにサインインしていません」", "itch.ioがAPIキーを受け付けない", "ダウンロードが何度も失敗する")}
            browser.close()
        self.assertEqual(got["「Boothにサインインしていません」"], ["「", "Boothに", "サインインして", "いません」"])
        self.assertEqual(got["itch.ioがAPIキーを受け付けない"], ["itch.ioが", "APIキーを", "受け付けない"])
        self.assertEqual(got["ダウンロードが何度も失敗する"], ["ダウンロードが", "何度も", "失敗する"])


class Posters(IsolatedTestCase):
    def test_each_is_drawn_from_a_screen_the_long_promo_shows(self):
        looks = set(re.findall(r"^LOOK\.(\w+) =", STILL, re.M))
        self.assertEqual(POSTERS["size"], 2048)   # (the most VRChat's poster frames load)
        self.assertEqual(len({p["name"] for p in POSTERS["posters"]}), len(POSTERS["posters"]))
        for p in POSTERS["posters"]:
            self.assertIn(p["look"], looks, p["name"])
            if p["look"] != "feature":
                continue
            s = FILMS["promo-long"]["scenes"][p["scene"]]
            self.assertEqual(s["type"], "shot", p["name"])
            for box in [p["box"], *([] if p["lens"] is None else [p["lens"]] if isinstance(p["lens"], str) else p["lens"])]:
                self.assertIn(box, REGIONS[s["image"]], f"{p['name']}: {s['image']} has no {box}")

    def test_every_word_in_each_language(self):
        posters = load("promo_posters", PROMO / "posters.py")
        for p in POSTERS["posters"]:
            said = posters.words(p)
            self.assertEqual(set(said), {"en", "ja", "ko"}, p["name"])
            for lang, w in said.items():
                self.assertEqual(set(w), set(said["en"]), f"{p['name']} ({lang})")
                for k, v in w.items():
                    self.assertTrue(str(v).strip(), f"{p['name']}: no {k} in {lang}")


@unittest.skipUnless(MUSIC, "needs numpy and SciPy (pip install -r promo/requirements.txt)")
class Music(IsolatedTestCase):
    def test_a_note_past_the_end_lands_on_the_start(self):
        import numpy as np
        loop = load("promo_loop", PROMO / "music" / "loop.py")
        self.assertAlmostEqual(loop.L / loop.SR, 32 * BAR, places=3)   # 32 bars
        bus = loop.Bus()
        bus.add(np.ones(loop.SR), (loop.L - loop.SR // 2) / loop.SR)   # a second long, half a second from the end
        self.assertGreater(abs(bus.L[: loop.SR // 4]).max(), 0.5)
        self.assertGreater(abs(bus.L[-loop.SR // 4:]).max(), 0.5)

    def test_filters_and_echoes_run_round(self):
        import numpy as np
        loop = load("promo_loop", PROMO / "music" / "loop.py")
        x = np.sin(2 * np.pi * 3 * np.arange(loop.L) / loop.L) + np.random.default_rng(1).normal(0, .1, loop.L)
        y = loop.circular(lambda v: loop.lp(v, 400), x)
        jump = abs(y[0] - y[-1])   # across the seam, no bigger than from one sample to the next anywhere else
        self.assertLessEqual(jump, abs(np.diff(y)).max() + 1e-9)
        z = loop.wrap_convolve(np.r_[np.zeros(loop.L - 10), np.ones(10)], np.exp(-np.arange(loop.SR) / 2000.0))
        self.assertGreater(z[:100].max(), .5)   # the echo of the last samples is heard at the start


def _literal(name: str):
    """One of screenshots.py's constants (read without importing it: importing it makes a made-up data folder)."""
    for node in ast.parse(SHOTS_PY).body:
        if isinstance(node, ast.Assign) and getattr(node.targets[0], "id", "") == name:
            return ast.literal_eval(node.value)
    raise AssertionError(f"no {name} in scripts/screenshots.py")


def _region_boxes() -> str:
    return _literal("REGION_BOXES")


@unittest.skipUnless(BROWSER, "needs Playwright's Chromium (python -m playwright install chromium)")
class Boxes(IsolatedTestCase):
    def test_a_box_holds_all_it_draws(self):
        from playwright.sync_api import sync_playwright
        page_html = """<body style="margin:0">
          <div id="row" style="position:absolute;left:100px;top:100px;width:300px;height:40px">
            <button style="position:absolute;left:250px;top:0;width:90px;height:30px;border:2px solid">Show</button></div>
          <div id="cut" style="position:absolute;left:100px;top:300px;width:200px;height:40px;overflow:hidden">
            <span style="position:absolute;left:150px;width:200px;height:20px;display:block">hidden past the edge</span></div>
          <div id="low" style="position:absolute;left:10px;top:580px;width:100px;height:100px"></div></body>"""
        with sync_playwright() as pw:
            browser = pw.chromium.launch()
            page = browser.new_page(viewport={"width": 800, "height": 600})
            page.set_content(page_html)
            found = page.evaluate(_region_boxes(), {"row": "#row", "cut": "#cut", "low": "#low", "none": "#nothing"})
            browser.close()
        boxes = found["boxes"]
        self.assertEqual(boxes["row"], [100, 100, 340, 40])   # the button that sticks out, with its border
        self.assertEqual(boxes["cut"], [100, 300, 200, 40])   # not what its own edge hides
        self.assertEqual(boxes["low"], [10, 580, 100, 20])    # only what's on the page
        self.assertIsNone(boxes["none"])
        self.assertEqual(found["gaps"], [])

    def test_a_thing_in_parts_is_boxed_in_one_card(self):
        # a wishlist card's price, and what's on the line under it: the box round the parts of the first card, each
        # looked for in that card alone (the second card's badge isn't the first's), and the part it hasn't, said
        from playwright.sync_api import sync_playwright
        page_html = """<body style="margin:0">
          <div class="card" style="position:absolute;left:100px;top:100px;width:200px;height:200px">
            <span class="price" style="position:absolute;left:10px;top:150px;width:60px;height:20px"></span>
            <span class="was" style="position:absolute;left:80px;top:150px;width:40px;height:20px"></span></div>
          <div class="card" style="position:absolute;left:400px;top:100px;width:200px;height:200px">
            <span class="price" style="position:absolute;left:10px;top:150px;width:60px;height:20px"></span>
            <span class="deal" style="position:absolute;left:10px;top:175px;width:50px;height:20px"></span></div></body>"""
        parts = {"in": ".card:has(.price)", "parts": [".price", ".was", ".deal"]}
        with sync_playwright() as pw:
            browser = pw.chromium.launch()
            page = browser.new_page(viewport={"width": 800, "height": 600})
            page.set_content(page_html)
            found = page.evaluate(_region_boxes(), {"cheaper": parts, "none": {"in": ".card", "parts": [".nothing"]},
                                                    "nocard": {"in": "#nothing", "parts": [".price"]}})
            browser.close()
        self.assertEqual(found["boxes"]["cheaper"], [110, 250, 110, 20])   # the first card's price and was, only
        self.assertIsNone(found["boxes"]["none"])
        self.assertIsNone(found["boxes"]["nocard"])
        self.assertEqual(found["gaps"], ["cheaper (.deal)", "none (.nothing)"])

    def test_a_thing_under_something_else_is_a_gap(self):
        # "Share a set as a link" had its ring round the tabs: the button was scrolled under the bar. A message that
        # lets clicks through (a toast) isn't under what's behind it.
        from playwright.sync_api import sync_playwright
        page_html = """<body style="margin:0">
          <button id="share" style="position:absolute;left:100px;top:20px;width:120px;height:30px">Share</button>
          <button id="near" style="position:absolute;left:100px;top:90px;width:120px;height:30px"><b>Near</b></button>
          <div id="bar" style="position:fixed;left:0;top:0;width:800px;height:80px;background:#333"></div>
          <div id="toast" style="position:fixed;left:300px;top:500px;width:200px;height:40px;pointer-events:none">Saved</div></body>"""
        with sync_playwright() as pw:
            browser = pw.chromium.launch()
            page = browser.new_page(viewport={"width": 800, "height": 600})
            page.set_content(page_html)
            found = page.evaluate(_region_boxes(), {"share": "#share", "near": "#near", "toast": "#toast"})
            browser.close()
        self.assertIsNone(found["boxes"]["share"])
        self.assertEqual(found["boxes"]["near"], [100, 90, 120, 30])
        self.assertEqual(found["boxes"]["toast"], [300, 500, 200, 40])
        self.assertEqual(found["gaps"], ["share (it's under something else)"])



class ProductsZip(IsolatedTestCase):
    """The Media workflow's products, from a zip at the PROMO_PRODUCTS_URL secret's address (scripts/promo_products.py):
    checked whole before anything is written, so nothing in it lands outside promo/products."""

    def zipped(self, files: dict) -> Path:
        import zipfile
        path = Path(tempfile.mkdtemp()) / "products.zip"
        with zipfile.ZipFile(path, "w") as z:
            for name, data in files.items():
                z.writestr(name, data)
        return path

    def products(self, **more) -> dict:
        items = [{"image": "a.png", "name": "Fox Ears", "creator": "Shop", "store": "booth"}]
        return {"products.json": json.dumps(items), "a.png": b"png", **more}

    def test_a_folder_of_products(self):
        import promo_products
        out = Path(tempfile.mkdtemp()) / "products"
        self.assertEqual(promo_products.unpack(self.zipped(self.products()), out), 1)
        self.assertEqual(sorted(p.name for p in out.iterdir()), ["a.png", "products.json"])
        self.assertEqual((out / "a.png").read_bytes(), b"png")

    def test_nothing_is_written_from_a_wrong_zip(self):
        import promo_products
        wrong = {
            "outside": self.products(**{"../evil.png": b"x"}),
            "a folder": self.products(**{"sub/b.png": b"x"}),
            "a backslash": self.products(**{"..\\evil.png": b"x"}),
            "a drive": self.products(**{"C:evil.png": b"x"}),
            "two folders": {"a/products.json": "[]", "b/a.png": b"x"},
            "deeper": {"products/products.json": "[]", "products/sub/a.png": b"x"},
            "no products.json": {"a.png": b"png"},
            "not JSON": {"products.json": "{", "a.png": b"png"},
            "a picture missing": {"products.json": json.dumps([{"image": "b.png", "name": "X", "store": "booth"}])},
            "no store": {"products.json": json.dumps([{"image": "a.png", "name": "X", "store": "ebay"}]), "a.png": b"x"},
            "no name": {"products.json": json.dumps([{"image": "a.png", "store": "booth"}]), "a.png": b"x"},
        }
        for why, files in wrong.items():
            out = Path(tempfile.mkdtemp()) / "products"
            with self.assertRaises(ValueError, msg=why):
                promo_products.unpack(self.zipped(files), out)
            self.assertFalse(out.exists(), f"{why}: nothing written")

    def test_into_an_empty_folder_only(self):
        import promo_products
        out = Path(tempfile.mkdtemp())
        (out / "yours.txt").write_text("x")
        with self.assertRaises(ValueError):
            promo_products.unpack(self.zipped(self.products()), out)
        self.assertEqual([p.name for p in out.iterdir()], ["yours.txt"])

    def test_sizes(self):
        import promo_products
        out = Path(tempfile.mkdtemp()) / "products"
        with mock.patch.object(promo_products, "MAX_FILE", 2):
            with self.assertRaises(ValueError):
                promo_products.unpack(self.zipped(self.products()), out)
        with mock.patch.object(promo_products, "MAX_FILES", 1):
            with self.assertRaises(ValueError):
                promo_products.unpack(self.zipped(self.products()), out)
        self.assertFalse(out.exists())

    def test_a_zip_that_understates_a_file(self):
        """A zip's own word for a file's size isn't trusted: no more is read than it says, and a mismatch stops it."""
        import promo_products
        path = self.zipped(self.products(**{"b.png": b"0123456789"}))
        data = bytearray(path.read_bytes())
        at = data.rfind(b"b.png")   # the central directory's entry: its uncompressed size, 4 bytes, 22 before the name
        size_at = at - 46 + 24
        data[size_at:size_at + 4] = (3).to_bytes(4, "little")
        path.write_bytes(bytes(data))
        out = Path(tempfile.mkdtemp()) / "products"
        import zipfile
        with self.assertRaises(ValueError):   # (its checksum, for the 3 bytes read, fails)
            promo_products.unpack(path, out)
        self.assertFalse(out.exists())

    def test_what_isnt_a_picture_is_left_out(self):
        """The exporter's review.html, and what a computer leaves in a folder by itself, aren't written."""
        import promo_products
        out = Path(tempfile.mkdtemp()) / "products"
        files = self.products(**{"review.html": "<p>", "run.sh": b"x", ".DS_Store": b"x", "__MACOSX/._a.png": b"x"})
        self.assertEqual(promo_products.unpack(self.zipped(files), out), 1)
        self.assertEqual(sorted(p.name for p in out.iterdir()), ["a.png", "products.json"])

    def test_a_product_without_its_picture_is_left_out(self):
        """As screenshots.py leaves it out: the exporter's way to drop one is to delete its picture."""
        import promo_products
        items = [{"image": "a.png", "name": "Fox Ears", "store": "booth"}, {"image": "b.png", "name": "Gone", "store": "booth"}]
        out = Path(tempfile.mkdtemp()) / "products"
        self.assertEqual(promo_products.unpack(self.zipped({"products.json": json.dumps(items), "a.png": b"x"}), out), 1)

    def test_a_zip_of_the_folder_itself(self):
        """As Finder's Compress or Windows' Send to > Compressed folder makes it: the folder's files, in it."""
        import promo_products
        files = {f"products/{k}": v for k, v in self.products().items()}
        files["__MACOSX/products/._a.png"] = b"x"
        out = Path(tempfile.mkdtemp()) / "products"
        self.assertEqual(promo_products.unpack(self.zipped(files), out), 1)
        self.assertEqual(sorted(p.name for p in out.iterdir()), ["a.png", "products.json"])

    def test_a_japanese_name_not_marked_utf8(self):
        """Windows' Explorer writes names in Shift-JIS without the UTF-8 mark; zipfile reads them as cp437."""
        import promo_products
        name = "モデル.png"
        items = [{"image": name, "name": "Model", "store": "booth"}]
        path = self.zipped({"products.json": json.dumps(items, ensure_ascii=False), "XXXXXX.png": b"x"})
        raw = name.encode("cp932")
        self.assertEqual(len(raw), len(b"XXXXXX.png"))
        path.write_bytes(path.read_bytes().replace(b"XXXXXX.png", raw))   # (its name in both of the zip's lists)
        out = Path(tempfile.mkdtemp()) / "products"
        self.assertEqual(promo_products.unpack(path, out), 1)
        self.assertTrue((out / name).is_file())

    def test_a_zip_that_cant_be_read_is_said_plainly(self):
        import promo_products
        import zipfile
        out = Path(tempfile.mkdtemp()) / "products"
        for exc in (RuntimeError("File is encrypted"), NotImplementedError("compression type 9"), EOFError()):
            path = self.zipped(self.products())
            with mock.patch.object(zipfile.ZipFile, "open", side_effect=exc):
                with self.assertRaises(ValueError):
                    promo_products.unpack(path, out)
            self.assertFalse(out.exists())
        with self.assertRaises(ValueError):
            promo_products.unpack(Path(tempfile.mkdtemp()) / "not-there.zip", out)
        bad = Path(tempfile.mkdtemp()) / "bad.zip"
        bad.write_bytes(b"not a zip")
        self.assertEqual(promo_products.main([str(bad), str(out)]), 1)

    def test_all_or_nothing(self):
        """A write that fails partway leaves no folder, and nothing half-done beside it."""
        import promo_products
        parent = Path(tempfile.mkdtemp())
        real, calls = Path.write_bytes, []

        def fails_second(self_, data):
            calls.append(self_)
            if len(calls) == 2:
                raise OSError("disk full")
            return real(self_, data)
        with mock.patch.object(Path, "write_bytes", fails_second):
            with self.assertRaises(ValueError):
                promo_products.unpack(self.zipped(self.products()), parent / "products")
        self.assertEqual(list(parent.iterdir()), [])

    def test_the_workflow_takes_them_from_the_secret(self):
        flow = (REPO / ".github" / "workflows" / "media.yml").read_text("utf-8")
        self.assertIn("PRODUCTS_URL: ${{ secrets.PROMO_PRODUCTS_URL }}", flow)
        self.assertIn('python scripts/promo_products.py "$RUNNER_TEMP/products.zip" promo/products', flow)
        self.assertNotIn("drive.google", flow, "the address is the secret's, never the repository's")
        self.assertNotIn("set -x", flow)
        self.assertIn('tag="media-$now"', flow, "a new release each run: a published one can't change")
        self.assertIn("--draft", flow)
        self.assertNotIn("--clobber", flow)


if __name__ == "__main__":
    unittest.main()


def _packs() -> bool:
    """Can this computer's ffmpeg make a clip?"""
    if not shutil.which("ffmpeg"):
        return False
    return "libx265" in subprocess.run(["ffmpeg", "-hide_banner", "-encoders"], capture_output=True, text=True).stdout


class AGuest(IsolatedTestCase):
    """Someone beside the mascot in a help video (promo/guests.py): drawn beforehand, from clips that aren't in the repository."""

    def setUp(self):
        self.guests = load("promo_guests", PROMO / "guests.py")
        self.films = {name: film for name, film in FILMS.items() if film.get("guest")}

    def zipped(self, files: dict) -> Path:
        """A zip of these."""
        import zipfile
        path = Path(tempfile.mkdtemp()) / "guest.zip"
        with zipfile.ZipFile(path, "w") as z:
            for name, data in files.items():
                z.writestr(name, data)
        return path

    def test_its_there_from_the_start_to_the_end(self):
        self.assertTrue(self.films)
        for name, film in self.films.items():
            self.assertEqual((film.get("style"), film.get("shapes")), ("help", ["landscape"]), name)
            at = 0
            for clip in film["guest"]:
                self.assertAlmostEqual(clip["at"], at, msg=name)
                self.assertRegex(clip["clip"] + ".mkv", self.guests.NAME)
                at += clip["long"]
            self.assertAlmostEqual(at, sum(s["bars"] for s in film["scenes"]) * BAR + film.get("tail", 0), delta=0.15, msg=name)

    def test_without_its_clips_a_film_has_none(self):
        build, film = load("promo_build", PROMO / "build.py"), next(iter(self.films.values()))
        folder = Path(tempfile.mkdtemp())
        with mock.patch.object(self.guests, "GUEST", folder):
            self.assertFalse(self.guests.there(film))
            for clip in film["guest"]:
                (folder / f"{clip['clip']}.mkv").write_bytes(b"x")
            self.assertTrue(self.guests.there(film))
            (folder / f"{film['guest'][0]['clip']}.mkv").unlink()
            self.assertFalse(self.guests.there(film), "every one of them, or none")
        self.assertEqual(build.guest_in(FILMS["promo-short"], True), [])
        self.assertIn("\npromo/guest/\n", (REPO / ".gitignore").read_text("utf-8"), "they never go in the repository")
        self.assertFalse(subprocess.run(["git", "ls-files", "promo/guest"], cwd=REPO, capture_output=True, text=True).stdout)

    def test_clips_from_a_zip(self):
        clip, folder = b"\x1a\x45\xdf\xa3 and so on", Path(tempfile.mkdtemp())
        self.assertEqual(self.guests.take(self.zipped({"guest/a-1.mkv": clip, "guest/a-2.mkv": clip, "__MACOSX/guest/._a-1.mkv": b"x"}), folder), 2)
        self.assertEqual(sorted(p.name for p in folder.iterdir()), ["a-1.mkv", "a-2.mkv"])
        empty = Path(tempfile.mkdtemp())
        for wrong in ({"../a.mkv": clip}, {"sub/a.mkv": clip, "a.mkv": clip}, {"a.sh": clip}, {"A b.mkv": clip}, {"a.mkv": b"not one"}, {}):
            with self.assertRaises(ValueError, msg=wrong):
                self.guests.take(self.zipped(wrong), empty)
        with mock.patch.object(self.guests, "MAX_CLIP", 8), self.assertRaises(ValueError):
            self.guests.take(self.zipped({"a.mkv": clip}), empty)
        bad = empty / "bad.zip"
        bad.write_bytes(b"not a zip")
        with self.assertRaises(ValueError):
            self.guests.take(bad, empty)
        self.assertEqual([p.name for p in empty.iterdir()], ["bad.zip"], "nothing is written from a wrong one")

    @unittest.skipUnless(PILLOW and _packs(), "needs ffmpeg with libx265, and promo/requirements.txt")
    def test_a_clip_is_what_was_drawn(self):
        import numpy as np
        from PIL import Image, ImageDraw
        frames, folder = Path(tempfile.mkdtemp()), Path(tempfile.mkdtemp())
        for n in range(6):
            drawn = Image.new("RGBA", (64, 96), (0, 0, 0, 0))
            ImageDraw.Draw(drawn).rectangle((10 + n * 4, 20, 40 + n * 4, 80), fill=(200, 40, 60, 255))
            drawn.save(frames / f"{n:04d}.png")
        self.guests.pack(frames, folder / "box.mkv")
        with mock.patch.object(self.guests, "GUEST", folder):
            made, count = self.guests.unpack("box", folder / "out")
            self.assertEqual(count, 6)
            self.assertEqual(self.guests.unpack("box", folder / "out"), (made, 6), "made once")
        for n in range(6):
            was, now = (np.asarray(Image.open(p).convert("RGBA"), int) for p in (frames / f"{n:04d}.png", made / f"{n + 1:04d}.png"))
            self.assertLess(np.abs(was[..., 3] - now[..., 3]).mean(), 1)
            solid = was[..., 3] == 255
            self.assertLess(np.abs(was[solid] - now[solid])[:, :3].mean(), 6)

    @unittest.skipUnless(BROWSER, "needs Playwright's Chromium (python -m playwright install chromium)")
    def test_the_words_make_room_for_one(self):
        from playwright.sync_api import sync_playwright
        build, film = load("promo_build", PROMO / "build.py"), next(iter(self.films.values()))
        cards = {**film, "scenes": [s for s in film["scenes"] if s["type"] == "hcard"]}
        clips = [{**c, "dir": None, "frames": 0, "fps": 60} for c in film["guest"]]
        left = "t => { window.seek(t); return SC.filter(s => s.root.style.display !== 'none').map(s => s.t.getBoundingClientRect().left)[0]; }"
        with sync_playwright() as pw:
            browser = pw.chromium.launch()
            for lang in ("en", "ja", "ko"):
                for guest, at in ((clips, 580), ([], 0)):
                    problems = []
                    page = build.opened(browser, {**build.setup_for(cards, lang, "landscape", REPO), "guest": guest}, problems)
                    for t in (3, 9):
                        self.assertEqual(page.evaluate(left, t), at)
                        problems += page.evaluate("window.checkFrame()")
                    self.assertEqual(problems, [], lang)
                    page.close()
            browser.close()

    @unittest.skipUnless(BROWSER, "needs Playwright's Chromium (python -m playwright install chromium)")
    def test_a_drawn_windows_contents_are_beside_one(self):
        """In a step drawn as a window, what it says and what's clicked aren't behind the guest."""
        from playwright.sync_api import sync_playwright
        build, film = load("promo_build", PROMO / "build.py"), FILMS["help-windows-warning"]
        film = {**film, "scenes": [s for s in film["scenes"] if s["type"] == "hwindow"]}
        clips = [{"clip": "a", "at": 0, "long": 60, "dir": None, "frames": 0, "fps": 60}]
        seen = """t => { window.seek(t); const s = SC.find(s => s.start <= t && t < s.start + s.dur), at = n => n.getBoundingClientRect();
            return { left: at(s.win).left, right: at(s.win).right, shown: [...s.win.querySelectorAll('.dw *')].map(n => at(n).left),
                     clicked: s.states.map(q => q.at[0]), end: Math.max(...s.states.map(q => at(q.el).right)), tick: at(s.wok).left }; }"""
        with sync_playwright() as pw:
            browser = pw.chromium.launch()
            for lang in ("en", "ja", "ko"):
                for guest in (clips, []):
                    problems: list[str] = []
                    page = build.opened(browser, {**build.setup_for(film, lang, "landscape", REPO), "guest": guest}, problems)
                    for t in (3, 11):   # (the first window, then the second)
                        now = page.evaluate(seen, t)
                        nearest = min([*now["shown"], *now["clicked"], now["tick"]]) - now["left"]
                        self.assertEqual(nearest > 350, bool(guest), (lang, t, nearest, "clear of where a guest stands"))
                        self.assertLess(now["end"], now["right"], lang)
                        problems += page.evaluate("window.checkFrame()")
                    self.assertEqual(problems, [], lang)
                    page.close()
            browser.close()

    @unittest.skipUnless(BROWSER, "needs Playwright's Chromium (python -m playwright install chromium)")
    def test_no_pointer_where_nothing_is_clicked(self):
        """A help video's step with nothing to click has no pointer, and no ring of a click, left in the frame's corner."""
        from playwright.sync_api import sync_playwright
        build, film = load("promo_build", PROMO / "build.py"), FILMS["help-unrecognised-page"]
        step = next(s for s in film["scenes"] if s["type"] == "hshot" and not s.get("focus"))
        cfg = {**build.setup_for({**film, "scenes": []}, "en", "landscape", REPO), "film": {**film, "scenes": [step]}, "regions": {step["image"]: {}}}
        with sync_playwright() as pw:
            browser = pw.chromium.launch()
            page = build.opened(browser, cfg, [])
            page.evaluate("window.seek(3)")
            self.assertEqual(page.evaluate("[SC[0].cursor, SC[0].ripple].map(n => getComputedStyle(n).opacity)"), ["0", "0"])
            browser.close()

    def test_the_workflow_takes_them_from_the_secret(self):
        flow = (REPO / ".github" / "workflows" / "media.yml").read_text("utf-8")
        self.assertIn("GUEST_URL: ${{ secrets.PROMO_GUEST_URL }}", flow)
        self.assertLess(flow.index("promo/guests.py --take"), flow.index("promo/build.py --check"))


class MascotGifs(IsolatedTestCase):
    """The mascot as animated GIFs for social sites (promo/mascot_gifs.py, the 6.0 beta 3 notes): each pose as Hoard
    draws it, a loop of it that plays for ever, in a theme's colours."""

    def test_the_themes_colours(self):
        gifs = load("mascot_gifs", PROMO / "mascot_gifs.py")
        dark, light = gifs.theme_colours("dark"), gifs.theme_colours("light")
        self.assertIn("--gold: #F0B429", dark)
        self.assertIn("--gold: #B07A00", light)
        self.assertIn("mascotMarkup", gifs.page_html("dark", 96))

    @unittest.skipUnless(BROWSER and PILLOW, "needs Playwright's Chromium and Pillow (promo/requirements.txt)")
    def test_a_loop_of_each_pose(self):
        from PIL import Image
        gifs = load("mascot_gifs", PROMO / "mascot_gifs.py")
        with tempfile.TemporaryDirectory() as tmp:
            made = gifs.main([tmp, "--size=96", "--fps=8", "--poses=success,downloading"])
            self.assertEqual([p.name for p in made], ["hoard-mascot-success.gif", "hoard-mascot-downloading.gif"])
            for path in made:
                with Image.open(path) as im:
                    self.assertEqual((im.size, im.info.get("loop")), ((96, 96), 0), path.name)
                    self.assertGreater(im.n_frames, 4, f"{path.name}: it moves")
                    first = im.convert("RGB").tobytes()
                    im.seek(im.n_frames // 2)
                    self.assertNotEqual(im.convert("RGB").tobytes(), first, f"{path.name}: and its frames differ")
            # a colour that only comes later in the loop is its own: the boxes, flying in, were grey (they took the
            # nearest of the first frame's colours, where none of them shows)
            for path in made:
                with Image.open(path) as im:
                    seen = set()
                    for n in range(im.n_frames):
                        im.seek(n)
                        seen |= {c for _, c in im.convert("RGB").getcolors(96 * 96)}
                for store in ((0x7E, 0xD6, 0x7A), (0xFF, 0x62, 0x59), (0x95, 0xA0, 0xFF)):   # itch.io's, Booth's and Payhip's
                    near = min(max(abs(a - b) for a, b in zip(c, store)) for c in seen)
                    self.assertLess(near, 16, f"{path.name}: {store}")
            for asked in ("--poses=dancing", "--moments=dancing"):
                with self.assertRaises(SystemExit):
                    gifs.main([tmp, asked])

    @unittest.skipUnless(BROWSER and PILLOW, "needs Playwright's Chromium and Pillow (promo/requirements.txt)")
    def test_a_moment(self):
        """One of the things it does while nothing runs: it waves, then stands as it was, and no pose is drawn with it."""
        from PIL import Image
        gifs = load("mascot_gifs", PROMO / "mascot_gifs.py")
        with tempfile.TemporaryDirectory() as tmp:
            made = gifs.main([tmp, "--size=96", "--fps=10", "--moments=wave"])
            self.assertEqual([p.name for p in made], ["hoard-mascot-wave.gif"])
            with Image.open(made[0]) as im:
                shown, lasts = [], 0
                for n in range(im.n_frames):
                    im.seek(n)
                    shown.append(im.convert("RGB").tobytes())
                    lasts += im.info["duration"]
            self.assertEqual((lasts, im.info.get("loop")), (1900 + 500, 0), "the wave, then half a second standing")
            self.assertGreater(len(set(shown)), 10, "it moves")
            self.assertNotEqual(shown[0], shown[-1], "it stops waving")

