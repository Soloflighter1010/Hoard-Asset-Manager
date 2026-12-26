"""Hoard's command line: `python -m hoard` opens Hoard; commands such as `sync` or `verify` run on their own."""
from __future__ import annotations

import argparse
import json
import sqlite3
import sys
from pathlib import Path
from urllib.parse import urlparse

from . import __version__
from .browser import (PlaywrightMissing, ProfileBusy, SigninsUnprotected, _playwright, check_saved_signin, launch,
                      profile_dir, sign_out, signin_protection, start_afresh)
from .common import log
from .config import clean_payhip_shop, load_config, payhip_shops, root_dir, save_config
from .downloader import build_catalog, cmd_sync, cmd_verify, file_rules, remembered_files
from .stores import policy
from .jobs import Jobs
from . import itch, vault
from .library import (DOWNLOADABLE, IMPORTABLE, Library, STORES, import_saved_pages, open_sign_in_pages,
                      saved_pages_in)
from .paths import CONFIG_FILE, DEBUG_DIR, LIBRARY_FILE, data_dir
from .storage import DatabaseIntegrityError

from .safety import scrub
from .kept_pages import open_library, read_found, reader_summary
from .app import InstanceLock, run_app, self_test
from . import links
from .server import serve
from .setup import install_browser, migrate_from


# ----------------------------------------------------------------------------- CLI

def records_problem(error: Exception) -> str:
    """What Hoard says, in place of a traceback, when its records (metadata.sqlite3) can't be opened as it starts:
    saved by a newer Hoard, a damaged file, or one it won't trust."""
    where = data_dir() / "metadata.sqlite3"
    if isinstance(error, sqlite3.DatabaseError) and not isinstance(error, sqlite3.OperationalError):
        return (f"Hoard can't open its records: {where} is damaged ({error}). With Hoard closed, rename that file "
                "(to metadata.damaged.sqlite3, say) and open Hoard again: it starts again from the .json copies kept "
                "beside it.")
    said = str(error).strip() or type(error).__name__
    return f"Hoard can't open its records ({where}). {said[:1].upper()}{said[1:]}{'' if said.endswith('.') else '.'}"


READS_ONLY = {"self-test", "debug", "manifest"}   # commands that change nothing of Hoard's: they run while Hoard is open too


def hold_lock(command: str) -> InstanceLock | None:
    """Hold the lock an open Hoard holds (app.py's running.lock) while a command that changes Hoard's records runs,
    so the two never change the same ones at once: each would write over what the other saved (CORE-5). Exits, having
    changed nothing, when Hoard is open. None for a command that only reads."""
    if command in READS_ONLY:
        return None
    lock = InstanceLock(data_dir() / "running.lock")
    if not lock.acquire():
        sys.exit(f"Hoard is open, so {command} didn't run: the two would change the same records at once. Close Hoard "
                 "(or let its other command finish) and run it again, or do it in Hoard's window.")
    return lock


def retired_asked(args) -> str:
    """What Hoard says when a command names only stores it no longer reaches (stores/policy.py), else "". A command
    for every store leaves those out itself."""
    named = args.store if isinstance(args.store, list) else [args.store] if isinstance(args.store, str) else []
    named = [s for s in named if s != "all"]
    return policy.why(named[0]) if named and not policy.online_stores(named) else ""


def cmd_login(cfg, store):
    """Open Hoard's browser at a store's sign-in page and wait while you sign in. For itch.io: ask for an API key."""
    if store == "itch":
        return cmd_itch_key(cfg)
    with _playwright()() as p:
        said = start_afresh(p, cfg, store)   # (a sign-in made with another browser: signed out of with it first)
        if said:
            print(said)
        ctx = launch(p, cfg, False, store)
        open_sign_in_pages(ctx, cfg, store)
        input(f"Sign in to {STORES[store]['label']} in the browser window, then press Enter here... ")
        ctx.close()
    check_saved_signin(cfg, store)
    Library(LIBRARY_FILE).signing_in(store)
    print(f"Saved in {profile_dir(cfg, store)}, {signin_protection(cfg)}. Never share that folder.")


def cmd_refresh(cfg, stores):
    """Refresh stores from the command line, printing progress as it goes."""
    lib = Library(LIBRARY_FILE)
    jobs = Jobs(cfg, lib)
    last = [""]

    def show(**kw):
        """Update the job's state, printing each new message once."""
        jobs.state.update(kw)
        if jobs.state["message"] != last[0]:
            last[0] = jobs.state["message"]
            print(" ", last[0])
    jobs._set = show
    jobs._refresh(stores)
    for s in stores:
        info = lib.data["stores"].get(s, {})
        print(f"{STORES[s]['label']:<8} {info.get('error') or str(info.get('count', 0)) + ' items'}")


SENSITIVE_NOTE = ("These files were saved with --raw: they're the pages exactly as your store showed them, with your "
                  "purchases, account name or email address, and possibly signed download links or license keys. "
                  "Only share them with someone you trust, and delete them when you're done.\n")


def cmd_itch_key(cfg) -> None:
    """Ask for an itch.io API key (typed without showing), check it with itch.io, and keep it."""
    import getpass
    print(f"Make an API key on itch.io ({itch.KEYS_PAGE}), then paste it here. It isn't shown as you type.")
    key = vault.clean_key(getpass.getpass("itch.io API key: "))
    if not key:
        sys.exit("That doesn't look like an itch.io API key. Copy the whole key from itch.io.")
    sess = itch.session(key)
    try:
        who = itch.profile(sess)
    except itch.KeyRefused:
        sys.exit("itch.io didn't accept that key. Check you copied all of it, and that it hasn't been deleted.")
    finally:
        sess.close()
    vault.save_key(cfg, "itch", key)
    print(f"Signed in to itch.io as {who.get('display_name') or who.get('username') or 'you'}. The key is kept "
          f"{vault.key_protection(cfg)}. Run: refresh --store itch")


def cmd_debug_itch(cfg) -> None:
    """For troubleshooting itch.io: what its API returned, counted rather than listed (no purchases, no key)."""
    key = vault.load_key(cfg, "itch")
    if not key:
        sys.exit("There's no itch.io API key yet. Run: login itch")
    sess = itch.session(key)
    try:
        keys = itch.owned_keys(sess)
        first = next((k for k in keys if itch.game_of(k)["id"]), None)
        files = itch.uploads(sess, itch.game_of(first)["id"], first["id"]) if first else []
    finally:
        sess.close()
    summary = {"library": reader_summary([itch.game_of(k) for k in keys]),
               "first_project_files": reader_summary(files),
               "file_fields": sorted({f for u in files for f in u}), "systems": [itch.systems(u) for u in files]}
    DEBUG_DIR.mkdir(parents=True, exist_ok=True)
    (DEBUG_DIR / "itch_summary.json").write_text(json.dumps(summary, indent=2), "utf-8")
    print(f"itch.io's API lists {len(keys)} items, and {len(files)} files for the first. Saved in {DEBUG_DIR}.")


def cmd_debug(cfg, store, raw: bool = False):
    """Save what a store's library page looks like and what the reader found, for troubleshooting.

    By default, what's saved is scrubbed (email addresses, form values such as license keys, tokens, and every
    URL's query values, which is where signed download links keep their secrets), there's no screenshot, and the
    reader's findings are a summary rather than your purchases. raw=True saves everything as it is.
    """
    DEBUG_DIR.mkdir(parents=True, exist_ok=True)
    with _playwright()() as p:
        ctx = launch(p, cfg, False, store)
        page = ctx.pages[0] if ctx.pages else ctx.new_page()
        open_library(page, cfg, store)
        content = page.content()
        (DEBUG_DIR / f"{store}.html").write_text(content if raw else scrub(content), "utf-8")
        links = sorted({urlparse(h).path for h in page.eval_on_selector_all("a[href]", "els => els.map(e => e.href)")})
        (DEBUG_DIR / f"{store}_links.txt").write_text("\n".join(links), "utf-8")
        parsed = read_found(page, cfg, store)
        if parsed is None:
            parsed = {"note": "Gumroad is read from page data, not the layout"}
        summary = reader_summary(parsed)
        (DEBUG_DIR / f"{store}_summary.json").write_text(json.dumps(summary, indent=2), "utf-8")
        if raw:
            page.screenshot(path=str(DEBUG_DIR / f"{store}.png"), full_page=True)
            (DEBUG_DIR / f"{store}_parsed.json").write_text(json.dumps(parsed, indent=2, ensure_ascii=False), "utf-8")
            (DEBUG_DIR / "SENSITIVE-README.txt").write_text(SENSITIVE_NOTE, "utf-8")
        print(f"Page: {urlparse(page.url).scheme}://{urlparse(page.url).netloc}{urlparse(page.url).path}")
        ctx.close()
    print(f"The reader found {summary['items']} items. Saved in {DEBUG_DIR}.")
    if raw:
        print("These files are exactly what the store showed you, including your purchases and account details. "
              "Only share them with someone you trust.")
    else:
        print("Email addresses, form values, tokens and signed links were removed, and there's no screenshot. "
              "If someone helping you needs the page exactly as it is, run again with --raw.")

def cmd_import(cfg: dict, args, batch: int = 20) -> int:
    """Import library pages saved from your own browser: files, and folders of them. Returns 1 when any page
    wasn't imported, so a script can tell."""
    trust = []
    for given in args.trust_shop or []:
        shop = clean_payhip_shop(given)
        if not shop:
            sys.exit(f"{given} isn't a Payhip shop's address. Use the shop's own address, such as myshop.store or "
                     "payhip.com/MyShop.")
        trust.append(shop)
    files = saved_pages_in(args.paths)
    if not files:
        sys.exit("There are no saved pages (.mhtml, .mht, .html or .htm) there.")
    shops_before, lib = payhip_shops(cfg), Library(LIBRARY_FILE)
    items_by_store: dict[str, int] = {}
    totals: dict[str, int] = {}
    problems, new_shops = [], {}
    for start in range(0, len(files), batch):   # a batch at a time, so a large folder isn't all in memory at once
        pages = []
        for f in files[start:start + batch]:
            try:
                pages.append((f.name, f.read_text("utf-8", errors="replace")))
            except OSError as e:
                problems.append(f"{f.name}: couldn't be opened ({e.strerror or e})")
        results = import_saved_pages(cfg, pages, args.store, trust, progress=lambda n, _total, name, done=start:
                                     print(f"Reading {name} ({done + n} of {len(files)})"))
        found: dict[str, list] = {}
        for r in results:
            if "items" in r:
                found.setdefault(r["store"], []).extend(r["items"])
                items_by_store[r["store"]] = items_by_store.get(r["store"], 0) + len(r["items"])
            elif "confirm_shop" in r:
                new_shops.setdefault(r["confirm_shop"], []).append(r["filename"])
            else:
                problems.append(f"{r['filename']}: {r['error']}")
        for store, items in found.items():
            totals[store] = lib.merge_store(store, items)
    if payhip_shops(cfg) != shops_before:
        save_config(cfg, args.config)
    if items_by_store:
        print("Imported " + ", ".join(f"{n} {STORES[s]['label']} {'item' if n == 1 else 'items'}" for s, n in items_by_store.items()) + ". "
              + "Your library now has " + ", ".join(f"{n} from {STORES[s]['label']}" for s, n in totals.items()) + ".")
    for shop, names in new_shops.items():
        address = shop.split("://", 1)[1]
        problems.append(f"{', '.join(names)}: from the Payhip shop {address}, which isn't in your list. If it's the "
                        f"shop you bought from, import again with: --trust-shop {address}")
    if problems:
        print(f"{len(problems)} {'page wasn' if len(problems) == 1 else 'pages weren'}'t imported:")
        for line in problems:
            print(f"  - {line}")
    return 1 if problems else 0


def cmd_logout(cfg: dict, args) -> None:
    """Sign out of one store, or of every store, in Hoard."""
    with _playwright()() as p:
        log(sign_out(p, cfg, args.store))
    log("Hoard doesn't keep store passwords, so there's nothing else to remove.")


def main(argv=None) -> None:
    """Open Hoard, or run one command from the command line (for power users and computers without a desktop)."""
    ap = argparse.ArgumentParser(prog="hoard", description="Everything you've bought for VRChat, in one place. "
                                 "Run it without a command to open Hoard.")
    ap.add_argument("--version", action="version", version=f"Hoard {__version__}")
    ap.add_argument("--config", type=Path, default=CONFIG_FILE, help="settings file (default: in Hoard's app-data folder)")
    ap.add_argument("--host", default="127.0.0.1", help="0.0.0.0 to also use Hoard from other devices on your network")
    ap.add_argument("--port", type=int, default=0, help="port for Hoard's page (default: any free port)")
    ap.add_argument("--tls-cert", help="with --host: your HTTPS certificate file (PEM)")
    ap.add_argument("--tls-key", help="with --host: the certificate's private key file (PEM)")
    ap.add_argument("--plain-http", action="store_true",
                    help="with --host: serve plain HTTP, only when the network is already encrypted (a VPN such as Tailscale)")
    ap.add_argument("--no-open", action="store_true", help="run Hoard as a server only, without opening it")
    ap.add_argument("--browser", action="store_true", help="open Hoard in your web browser instead of its own window")
    ap.add_argument("--shell", action="store_true", help=argparse.SUPPRESS)   # (its Tauri shell's window: hoard/shell.py)
    ap.add_argument("--open", metavar="LINK", help="open a hoard:// link in Hoard: a shared set, a product to add to a "
                    "wishlist, or a product in your library (in the Hoard that's running, if one is)")
    sub = ap.add_subparsers(dest="cmd", metavar="command")
    s = sub.add_parser("login", help="sign in to a store in a browser window (itch.io: with an API key)")
    s.add_argument("store", choices=list(STORES))
    s = sub.add_parser("logout", help="sign out of a store in Hoard, or of every store")
    s.add_argument("store", choices=[*STORES, "all"])
    s = sub.add_parser("refresh", help="read what you own from the stores")
    s.add_argument("--store", choices=list(STORES), action="append", help="repeat for several; default: all")
    s = sub.add_parser("import", help="add library pages you saved from your own browser (.mhtml or .html), or folders of them")
    s.add_argument("paths", type=Path, nargs="+", metavar="file-or-folder")
    s.add_argument("--store", choices=list(IMPORTABLE), help="only needed if the store can't be worked out")
    s.add_argument("--trust-shop", metavar="ADDRESS", action="append",
                   help="add the Payhip shop a page is from (its exact address); repeat for several")
    s = sub.add_parser("sync", help="download everything new or changed")
    s.add_argument("--store", choices=[*DOWNLOADABLE, "all"], default="all")
    s.add_argument("--dry-run", action="store_true", help="list what would download, download nothing")
    s.add_argument("--only", help="only products whose name or creator contains this text")
    s.add_argument("--headed", action="store_true", help="show the browser while downloading from Booth")
    sub.add_parser("tags", help="rebuild catalog.json and tags.json from what's downloaded")
    sub.add_parser("verify", help="check whether any data file was changed outside Hoard, and rebuild the catalog")
    s = sub.add_parser("debug", help="save a store's library page, for troubleshooting (scrubbed of personal details)")
    s.add_argument("store", choices=list(STORES))
    s.add_argument("--raw", action="store_true", help="save the page as it is, with a screenshot (contains your details)")
    sub.add_parser("self-test", help="check this copy of Hoard has everything it needs (used by the build)")
    sub.add_parser("install-browser", help="download Hoard's own browser (only needed without Microsoft Edge)")
    s = sub.add_parser("migrate", help="bring over the library list and downloads folder from Hoard 1.x")
    s.add_argument("folder", type=Path, help="the folder you ran Hoard 1.x from")
    s = sub.add_parser("manifest", help="check an asset's asset-manifest.json: the file, or the folder or zip it's in")
    s.add_argument("paths", nargs="+", type=Path, help="manifests, or folders or zips with one at their top")
    argv = sys.argv[1:] if argv is None else list(argv)
    if len(argv) == 1 and links.is_link(argv[0]):   # (a desktop entry's %u: a hoard:// link alone, issue #396)
        argv = [f"--open={argv[0]}"]
    args = ap.parse_args(argv)
    if args.open and args.cmd:
        ap.error("--open opens a link in Hoard's window: give it without a command")
    # a server: for other devices, a fixed port, or no page (stop it with Ctrl+C where it runs)
    server = args.cmd is None and (args.no_open or args.host not in ("127.0.0.1", "localhost", "::1") or args.port)
    lock = hold_lock(args.cmd) if args.cmd else None   # (before the records are opened: nothing is changed)
    try:
        cfg = load_config(args.config)   # (the first that opens Hoard's records: before any window or log)
    except (DatabaseIntegrityError, sqlite3.DatabaseError) as e:
        if lock:
            lock.release()
        if args.cmd is not None or server:
            sys.exit(records_problem(e))   # (said on stderr, and exits 1)
        from . import app
        if args.shell:   # (its window says it, as it does why Hoard ended before its page opened)
            from . import shell as tauri
            tauri.SHELL = tauri.SHELL or tauri.claim_pipes()
        app.message(records_problem(e))
        sys.exit(1)
    try:
        if args.cmd in ("login", "refresh", "sync"):   # (official builds: the signed policy, fetched when it's due, as
            from . import capability_policy           # the app does before a store task: capability_policy.py)
            capability_policy.refresh()
        if server:
            serve(cfg, args.host, args.port, not args.no_open, args.tls_cert, args.tls_key, args.plain_http,
                  config_path=args.config)
        elif args.cmd is None:
            sys.exit(run_app(cfg, args.config, browser=args.browser, shell=args.shell, link=args.open))   # the app, in its own window
        elif args.cmd == "self-test":
            sys.exit(self_test())
        elif args.cmd in ("login", "debug", "refresh", "sync") and retired_asked(args):
            sys.exit(retired_asked(args))   # (a store Hoard no longer reaches: stores/policy.py)
        elif args.cmd == "login":
            cmd_login(cfg, args.store)
        elif args.cmd == "logout":
            cmd_logout(cfg, args)
        elif args.cmd == "refresh":
            cmd_refresh(cfg, policy.online_stores(args.store or list(STORES)))
        elif args.cmd == "import":
            sys.exit(cmd_import(cfg, args))
        elif args.cmd == "sync":   # the files to leave out, as in the app (issue #225: Settings, and each product's)
            args.rules, args.remembered = file_rules(cfg), remembered_files(cfg)
            cmd_sync(cfg, args)
        elif args.cmd == "tags":
            build_catalog(cfg, root_dir(cfg))
        elif args.cmd == "verify":
            sys.exit(cmd_verify(cfg, root_dir(cfg)))
        elif args.cmd == "debug":
            cmd_debug_itch(cfg) if args.store == "itch" else cmd_debug(cfg, args.store, args.raw)
        elif args.cmd == "install-browser":
            install_browser(print)
            print("Hoard's browser is installed.")
        elif args.cmd == "migrate":
            cmd_migrate(cfg, args.folder, args.config)
        elif args.cmd == "manifest":   # (read on this computer only: a store link in one is never fetched)
            from .asset_manifest import _main as check_manifests
            sys.exit(check_manifests([str(p) for p in args.paths]))
    except KeyboardInterrupt:
        log("\nStopped. Anything half-downloaded picks up where it left off next time.")
    except (ProfileBusy, SigninsUnprotected) as e:
        log(f"\n{e}")
    except PlaywrightMissing as e:
        sys.exit(str(e))
    finally:
        if lock:
            lock.release()


def cmd_migrate(cfg: dict, folder: Path, config_path: Path) -> None:
    """Bring over a Hoard 1.x library list and downloads folder."""
    print(migrate_from(cfg, folder, config_path))

