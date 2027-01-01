For working on Hoard itself. How it fits together, part by part, with a sync walked through end to end, is in
[docs/HOW-HOARD-WORKS.md](https://github.com/Soloflighter1010/Hoard-Asset-Manager/blob/main/docs/HOW-HOARD-WORKS.md);
each part in depth is in
[docs/ARCHITECTURE.md](https://github.com/Soloflighter1010/Hoard-Asset-Manager/blob/main/docs/ARCHITECTURE.md). How to
propose a change is in
[CONTRIBUTING.md](https://github.com/Soloflighter1010/Hoard-Asset-Manager/blob/main/CONTRIBUTING.md).

## The repository

| Folder | What's in it |
|---|---|
| `hoard/` | The Python app: store adapters (`stores/`), library and downloads, private metadata (`storage.py`: JSON files; SQLite held back behind a switch), background work (`scheduler.py`), HTTP boundary (`server.py`) and routes (`api/`), desktop window (`app.py`), and safety rules (`safety.py`, `egress.py`) |
| `hoard/web/` | One Library/Downloads shell, shared product components and view modules, served as one inline script; fonts and the compiled Svelte bundle (`ui.generated.js`) |
| `ui/` | Svelte sources for the pages' parts: Look inside, the pop-ups (`Dialog.svelte`), Projects' folder tiles, what's dragged under the pointer and Settings' frame (its cards, Find a setting and Features). A part of the pages that's redone is redone here, so the pages move over to Svelte a part at a time. `scripts/build_ui.mjs` compiles the checked-in bundle |
| `Packages/soloflighter.hoard/` | Hoard for Unity. `Editor/Core` is plain C# with no Unity references, so it can be tested without Unity |
| `blender/hoard_for_blender/` | Hoard for Blender. `library.py`, `contents.py`, `unity.py` and `credits.py` need no Blender, so they're tested without one. It carries `hoard/rules.py`, `packagereader.py` and `paths.py` as they are, so those take nothing from the rest of Hoard. `python3 scripts/try_blender.py` tries it in real Blenders |
| `tests/` | Every test (see below) |
| `scripts/` | `build_release.py` (the source zip), `build_vpm.py` (the Unity package) and `build_blender.py` (the Blender add-on) |
| `shell/` | The apps, from 5.2.0 beta 6: Hoard's window (a Tauri app, `src/main.rs`), how it's built and updated (`README.md`), Windows' installer pictures, and `flatpak/` (the Flatpak, from the .deb). `scripts/build_nuitka.py` compiles the server it runs |
| `packaging/` | Icons, the Flatpak's desktop file and metainfo, and the server's entry point for Nuitka (`hoard_shell.py`). How Hoard 5.1 was built (PyInstaller, Inno Setup, the old Flatpak manifest) is in the tag `v5.2.0-beta.5` |
| `docs/` | How Hoard works, architecture, command line, data formats, and responses to security reviews |
| `wiki/` | This wiki, and its Japanese, Korean and Brazilian Portuguese translations in `wiki/ja/`, `wiki/ko/` and `wiki/pt-BR/`. It's published from here (see [Releasing](Releasing#the-wiki)) |
| `share/` | Hoard's share server, for [short links](Sets#short-links) to shared sets: a Cloudflare Worker (`worker.mjs`), its configuration and its setup guide ([share/README.md](https://github.com/Soloflighter1010/Hoard-Asset-Manager/blob/main/share/README.md)). See [Forks and the share server](#forks-and-the-share-server) |
| `Website/` | The VCC listing's page on GitHub Pages |
| `.github/workflows/` | Checks, releases, the VCC listing and the wiki |

The repository is also a Unity project in VRChat's template-package layout: open it in Unity 2022.3 to work on
Hoard for Unity.

## Running from source

`Hoard.bat` (Windows) or `./run.sh` (macOS, Linux) sets up `.venv` on first run, with every package
hash-checked, then starts Hoard. `Hoard.bat sync`, `./run.sh verify` and so on run commands. See
[Installing Hoard](Installing-Hoard#from-source-windows-macos-linux).

## Tests

```
npm ci --ignore-scripts
node scripts/build_ui.mjs --check
python scripts/test_suite.py --seed 315 --repeat 2
```

- They need the packages in `requirements.txt`, but no network, no store accounts and no real data: stand-in
  stores and pages run on your computer, and Hoard's data folder is a temporary one.
- The browser tests (`test_pages.py`, `test_readers.py`) need Playwright's Chromium:
  `python -m playwright install chromium`.
- The Unity core tests need Mono (`mono-mcs` and `mono-runtime` on Debian and Ubuntu).
- JavaScript parsing, the Svelte build check and share server tests need Node.js 22 or newer and the locked
  development dependencies from `npm ci`. Running the Python app requires neither Node nor npm.
- Without those, their tests are skipped. GitHub Actions has both, and the **Check** workflow runs everything on
  Ubuntu and Windows for every pull request and every push to `main`, then builds the zips, the Unity package and
  Hoard for Windows, macOS (Apple silicon and Intel) and Linux as a release does, unsigned, with the Flatpak made as
  soon as Linux's `.deb` is, and runs each one's self-test. Nuitka's compiler cache is kept between Check's builds
  (`actions/cache`), so a build compiles again only the C files that changed.

Each security test names the review finding it guards.
Tests inherit `tests.isolation.IsolatedTestCase`, whose fixture owns and restores its app-data home and path
aliases. CI balances whole modules across six shards per OS, runs each twice in the same interpreter with
different shuffle seeds, and collects JSON results. Use `--shard 1/6` to reproduce a shard and `--summary`
to save timings; ordinary unittest discovery still works. See
[the roadmap record](https://github.com/Soloflighter1010/Hoard-Asset-Manager/blob/main/docs/ROADMAP-315.md)
for the implementation and desktop measurements still outstanding.

## Rules that keep Hoard safe

Tests enforce most of these, so a change that breaks one fails its check.

- **Every store request goes through `hoard/egress.py`**: https only, public addresses only, redirects checked one
  hop at a time, a store's cookies only for that store. No other module makes its own requests.
- **The share server never gets a set's key.** The page locks a set (`lockSet` in `shared.js`) before Hoard
  sends it, and the key only goes in the link, after its `#`. Hoard's requests to the server go through
  `egress.send`.
- **Every request from a page goes through `api()`**, which sends the access key, and every image through
  `keyed()`. Don't call `fetch()` directly.
- **Pages have one inline script and no inline event handlers.** The Content-Security-Policy allows the script
  by its hash, which is worked out as the page is served.
- **New UI uses text nodes and DOM attributes.** Older sections escape text with `esc()`; store links pass `safeUrl()` and `storeUrl()` in the page, as well as
  `safe_url()` and `store_link()` in Python.
- **Private documents go through `hoard/storage.py`** (`read_document`, `write_document`, `exists`, `remove`):
  they're kept in SQLite (`metadata.sqlite3`), so a test or tool that writes or deletes `tags.json` itself changes
  only its JSON copy. `HOARD_METADATA=json` keeps them in JSON files (docs/STORAGE.md).
- **Shared code has one owner:** the shell mounts common windows once, both views use the same product
  components, and each piece of security code is defined exactly once.
- **Dependencies are hash-locked,** and workflows pin every action to a commit.
- **No invisible formatting characters** anywhere in the project, docs and wiki included.

## Forks and the share server

Short links keep a locked copy of a set on Hoard's share server, `https://hoard-share.furryup.link`, a Cloudflare
Worker deployed from `share/` by Hoard's maintainer. A fork can't change or deploy it: the KV namespace id in
`share/wrangler.toml` only works for whoever is signed in to the Cloudflare account that has it, and only the owner
of `furryup.link` can put a Worker at that address. Nothing in `share/` is a secret.

A fork's own builds still make their short links there, as every copy of Hoard does, within the server's limits (a
set of 48 KB at most, 10 a minute from one address, each gone after 14 days). To run your own server instead, set
it up on your own Cloudflare account and domain, then change its address in `hoard/shortlinks.py` (`SERVER`),
`site/set.js` (`SHARE_SERVER`) and `site/set.html` (`connect-src`), as
[share/README.md](https://github.com/Soloflighter1010/Hoard-Asset-Manager/blob/main/share/README.md#in-a-fork) says.

## Dependencies

`requirements.txt` and `requirements-app.txt` are generated, never edited by hand. Change `requirements.in` or
`requirements-app.in`, then regenerate:

```
pip-compile --generate-hashes --strip-extras --no-emit-index-url requirements.in
uv pip compile requirements-app.in --python-platform x86_64-pc-windows-msvc --python-version 3.12 \
  --generate-hashes --no-header --output-file requirements-app.txt
```

## Writing

Docs, messages and this wiki use plain words: say what happens and what to do, name buttons as they appear, and
keep sentences short.
