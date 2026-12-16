# Store adapters

Each module in `hoard/stores/` owns one store's purchase, wishlist, saved-page
and download parsers. Its `STORE` value implements the common `Adapter`
contract. The registry discovers these modules, orders them by `STORE.order`,
and derives the purchase, wishlist and download registries from capabilities.
Payhip explicitly refuses downloads; itch.io explicitly refuses wishlists.

The shared browser and HTTP boundary, rate limiter, retries, file selection,
download records and metadata remain outside the adapters. `list_files` and
`check_updates` force read-only mode while retaining the caller's selected
products and files. Quick reads use the existing bounded pagination rules.
The Jinxxy adapter declares its 120 requests/minute limit; `pace.py` still
enforces it across browser and HTTP requests together. Since 5.2.1 Jinxxy is
retired (below): its adapter's code stays for reading records Hoard already
has, but nothing runs it.

Existing imports such as `library.fetch_booth`, `downloader.sync_gumroad` and
`itch.owned_keys` remain available. They refer to the store implementations;
there is no second parser. Lazy shared-service references keep the established
test injection points working, including the request and browser fakes. These
compatibility names may be retired independently after downstream callers move.

To add a store, add its adapter and recordings under `tests/data/stores/<key>`.
Declare unsupported capabilities explicitly. The registry and contract tests
find the new module automatically. A store with new authentication, host
permissions or settings also needs those policies in the shared configuration
and network boundary; a parser must never grant itself additional host access.

`test_store_adapters.py` reads every library recording through its adapter.
`test_wishlists.py`, `test_readers.py` and `test_quick.py` cover the larger
recorded layouts, pagination and partial reads. The fixtures contain synthetic
account data only. See their README for how to capture a layout change.

## Health and reporting

The private SQLite document `store-health.json` keeps each operation's last
attempt, last success and fixed failure category. With a failure, it also keeps
the error's kind: its class name (`TimeoutError`, `PayhipSignInLoop`) and the
browser's own error code when there is one (`ERR_TOO_MANY_REDIRECTS`), each
checked to be a plain name. A failed attempt preserves the previous successful
timestamp. Partial downloads do not claim success; cancellation does not count
as a store failure. An error class can name its category itself
(`health_problem`): Payhip's sign-in loop is `signin`, not `layout`.

Stores shows this state and provides a **Report a problem** link. The prefilled
GitHub issue contains only Hoard's version, the store, the operation, a fixed
failure code and the error's kind, then asks for the support report that
**Create report** makes beside the store's message (issue #542: `layout` alone
could not be acted on). Exception messages, purchase names, local paths,
addresses, cookies and download tokens are never copied into that report. The
user can review and add a description before submitting it. Hoard does not
submit the issue itself.

## What each store is read for

The website's page for stores (`site/stores.html`) links its older claims to code
pinned at Hoard 4.3.1. These are the newer ones, by where they're done:

- **Quick refresh** (issues #300, #331): `common.quick_done()` ends a read after
  `QUICK_PAGES` pages or `QUICK_ITEMS` products, whichever comes first; each
  adapter's reader asks it. `jobs.Jobs._quick_refresh()` reads every store you
  use, or one, then the start of the wishlists kept from them;
  `jobs.Jobs._quick_wishlist()` reads one list, named to its reader by
  `wishlists.wanted()`. What a quick read doesn't reach is kept
  (`library.Library.replace_store(keep_others=True)`, a wishlist's `"partial"`).
- **Wishlists** (issue #158): `wishlists.READERS`, each adapter's
  `wish_read_*()`, read only when asked, in the store's own signed-in window.
- **Creators' tags and the adult flag** (issues #206, #311):
  `library.store_tags_from_pages()` reads at most `STORE_TAG_PAGES` (40) owned
  products' public pages each time a store is refreshed, never in a quick
  refresh; `adult.on_a_page()` reads the store's own flag from what's read.
- **Each store's record** (issue #322): `stores/health.py`, from the results of
  what was done anyway. It sends nothing.
- **Pacing**: `pace.py`, with each adapter's `requests_per_minute` (Jinxxy's 120).

## Retired stores (5.2.1)

`stores/policy.py` names the stores Hoard no longer reaches at all, with the reason the pages show: Jinxxy, whose
support said automated access to customers' accounts (inventory reads, scheduled checks, automated downloads) isn't
allowed there. There is no setting or switch that turns it back on. Every layer refuses it on its own, so no one
check missing lets a request through:

- **The adapter:** a retired store's capabilities are all off, and `read_library`, `read_wishlists`, `transfer`,
  `read_saved`, `saved_wishlist` and `login_pages` raise `RetiredStore` before doing anything.
- **Tasks:** `Jobs.start` drops a retired store from an online task, and turns away one that names nothing else; a
  queue restored from `job-queue.json` loses those entries; the routine check (`Schedule.stores()`) skips it.
- **The API and command line:** `/api/stores` answers 400 with the reason; `login`, `debug`, `refresh` and `sync`
  naming only Jinxxy say why and stop, and with every store they leave it out. `probe jinxxy` is gone.
- **The network:** `safety._connect_public` (egress, `fetch_public`, and the public opener) refuses its hosts and
  their subdomains before connecting, and Hoard's Chromium is started with `--host-resolver-rules` mapping them to
  nothing, so a page that links to or loads from them gets nothing (a backstop: behind a proxy, which looks names up
  itself, the rule doesn't apply, and the adapter never opening a browser for the store is what holds). `library.fetch_picture` serves only a picture already on
  disk; the shared-set viewer, the demo and `sets.STORE_IMAGE_HOSTS` load no picture from it.
- **Sign-ins:** at start, `browser.forget_retired_signins` deletes a kept Jinxxy profile from the computer without
  contacting Jinxxy, and `sign_out` does the same and says so. `jobs.forget_deleted_signins` (issue #31: a sign-in
  folder deleted by hand is a sign-out, and its list goes) leaves retired stores out: in 5.2.1 it took the profile
  Hoard had deleted itself for a sign-out and removed Jinxxy's list on the next start (fixed in 5.2.2).
- **Bringing a list back:** `backup.bring_back` (**Bring back from a backup…** on the store's row, POST
  `/api/backup/bring-back`, a retired store only) puts a backup's products of that store back, beside what's listed,
  and nothing else from it. Each one's picture is saved from its downloaded folder (`_thumbnail.*`, else a preview
  image, read with `open_under`), keyed by its picture address as `fetch_picture` keeps them, since none can be
  fetched.

Beyond these compiled rules, official builds obey a signed capability policy (docs/CAPABILITY-POLICY.md) through
the same check, `policy.why_not(store, capability)`: it can switch a store's sign-in, reading, downloads, pages
and pictures, or wishlists off, one by one, and never switch on what the build doesn't do.

What's already in the library stays as it is: products, files on disk and their records, tags, sets, projects and
saved pictures. The pages show the store as **Managed by hand**: download on jinxxy.com in your own browser, then
add the files to Local.

## Store policy hooks

The adapter also owns login-page selection, saved-page embedded data, saved
library status fields, direct-download links and the names used in file selection.
Defaults cover stores without special behavior. Payhip supplies buyer-shop login
pages and discovered shops; Jinxxy supplies embedded saved-page data and its
product link; Gumroad supplies page-image selection names. Shared callers use
these hooks without branching on store identity.
