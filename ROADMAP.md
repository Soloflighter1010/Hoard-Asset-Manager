# Hoard roadmap

The live task tracker is [roadmap issue #363](https://github.com/Soloflighter1010/Hoard-Asset-Manager/issues/363).
This document consolidates roadmap issues
[#308](https://github.com/Soloflighter1010/Hoard-Asset-Manager/issues/308) and
[#315](https://github.com/Soloflighter1010/Hoard-Asset-Manager/issues/315).
Individual issues own requirements, discussion and completion status. Sections group
work; they do not promise release dates or rank the new requests.

## Jinxxy (5.2.1)

Jinxxy doesn't allow apps to reach its customers' accounts: no inventory reads, scheduled checks or automated downloads. It won't make an exception for Hoard, or list it.

- [x] [#682](https://github.com/Soloflighter1010/Hoard-Asset-Manager/issues/682) — Hoard no longer contacts Jinxxy in any way: no sign-in, library, gift or wishlist reads, update checks, downloads, product pages or pictures. Everything people already have from Jinxxy stays, now managed by hand: download on jinxxy.com, then add to Local (PR #481, [v5.2.1](https://github.com/Soloflighter1010/Hoard-Asset-Manager/releases/tag/v5.2.1)).
- [x] Every release before 5.2.1 says it's unsupported and to upgrade. Their files stay, since GitHub doesn't let an immutable release lose its files (PR #483).
- [x] Jinxxy's answer to the rest (December 2026): it won't support, allow or endorse Hoard. So Hoard isn't listed on
  Jinxxy, and gets nothing new for it:
  - saved Jinxxy pages (and receipts or inventory exports) aren't imported;
  - links to Jinxxy products stay what they are, bookmarks: in your library, wishlists and sets, and in sets you share.
    Hoard never opens or reads one itself (your browser does, when you click it), and adds nothing to it;
  - a set's Jinxxy products keep their links, but their prices aren't read.
- Issues updated for it:
  - #306: followed creators, but not on Jinxxy (since decided against: see the end of this file).
  - #449: Jinxxy's ratings only from before 5.2.1.
  - #460: Jinxxy products keep their initials in the demo.
  - #474: now about any store a sync can't reach.

Next, from the compliance plan (no issues yet):

- [ ] Manual workflow:
  - each store's capabilities as flags: done, as the capability policy (#687);
  - a download watcher for purchases downloaded in your own browser;
  - metadata editing: done, as Local's **Edit...** (#416);
  - file matching, checksums and local version history.
- [x] [#687](https://github.com/Soloflighter1010/Hoard-Asset-Manager/issues/687) — Compatibility control: a signed capability policy for official builds, with a minimum online version. What works offline keeps working (PR [#486](https://github.com/Soloflighter1010/Hoard-Asset-Manager/pull/486), beta 4).
- [ ] Ecosystem:
  - an open asset manifest and a generator for creators: done ([#684](https://github.com/Soloflighter1010/Hoard-Asset-Manager/issues/684), [#685](https://github.com/Soloflighter1010/Hoard-Asset-Manager/issues/685), [#686](https://github.com/Soloflighter1010/Hoard-Asset-Manager/issues/686): PR [#485](https://github.com/Soloflighter1010/Hoard-Asset-Manager/pull/485), and PR [#489](https://github.com/Soloflighter1010/Hoard-Asset-Manager/pull/489) for a browser extension that makes one; beta 4);
  - a proposal for an approved buyer inventory export or API;
  - a check of each other store's terms on automated access.

## Open bugs and investigations

- [x] [#327](https://github.com/Soloflighter1010/Hoard-Asset-Manager/issues/327) — Windows Defender quarantined the Tauri experiment; investigate the detection.
- [x] [#335](https://github.com/Soloflighter1010/Hoard-Asset-Manager/issues/335) — Project package updates reported complete without the expected result.
- [x] [#368](https://github.com/Soloflighter1010/Hoard-Asset-Manager/issues/368) — Local products listed on a NAS or drive that doesn't answer stopped the library from loading; fixed in PR #369 (#366 is the offline rescue for a library that already stopped).
- [x] [#473](https://github.com/Soloflighter1010/Hoard-Asset-Manager/issues/473) — The Linux AppImage froze on scrolling, then its page crashed: the window now draws without the graphics card once its page stops, and Hoard's log says what it draws with. Beta 4's AppImage didn't freeze or crash with up to 1,190 products, scrolled for up to five minutes (on a computer without a graphics card).

## Architecture and rollout

- [x] [#316](https://github.com/Soloflighter1010/Hoard-Asset-Manager/issues/316) — Test isolation and parallel CI: each test its own folders, shuffled and run twice in six shards per system; one run of the suite takes about a third of the 16 to 19 minutes it did.
- [x] [#322](https://github.com/Soloflighter1010/Hoard-Asset-Manager/issues/322) — Store adapters and health checks: the store-specific branches moved behind each store's adapter (PR #365).
- [x] [#324](https://github.com/Soloflighter1010/Hoard-Asset-Manager/issues/324) — Choose one desktop shell using cross-platform measurements and tester results (Tauri, from 5.2.0 beta 6); the signed Mac app was decided against for now (see the end of this file).
- [x] [#320](https://github.com/Soloflighter1010/Hoard-Asset-Manager/issues/320) — SQLite metadata and stable product IDs: on by default in beta 14 (PR #431), with `HOARD_METADATA=json` to keep the JSON files.
- [x] [#348](https://github.com/Soloflighter1010/Hoard-Asset-Manager/issues/348) — JSON compatibility, recovery, sealing cost and identity collisions are addressed in PR #365; the installed app is checked on Windows, macOS and Linux, and SQLite is on from beta 14 (PR #431).

Implementation evidence and reproduction commands live in [the architecture implementation notes](docs/ROADMAP-315.md).

## Requested features and UI improvements

Each of these is done in PR #365, for the next beta.

- [x] [#354](https://github.com/Soloflighter1010/Hoard-Asset-Manager/issues/354) — Export and import sets and lists as JSON (PR #365).
- [x] [#355](https://github.com/Soloflighter1010/Hoard-Asset-Manager/issues/355) — Improve the sets and lists interface (PR #365).
- [x] [#356](https://github.com/Soloflighter1010/Hoard-Asset-Manager/issues/356) — Explain source control for new users (PR #365).
- [x] [#357](https://github.com/Soloflighter1010/Hoard-Asset-Manager/issues/357) — Automatically update a project’s assets, packages, or both (PR #365).
- [x] [#358](https://github.com/Soloflighter1010/Hoard-Asset-Manager/issues/358) — Placeholder entries for local, unfound or not-yet-created assets in sets (PR #365).
- [x] [#359](https://github.com/Soloflighter1010/Hoard-Asset-Manager/issues/359) — Currency conversion in wishlists (PR #365).
- [x] [#360](https://github.com/Soloflighter1010/Hoard-Asset-Manager/issues/360) — Replace underlined actions with buttons (PR #365).
- [x] [#362](https://github.com/Soloflighter1010/Hoard-Asset-Manager/issues/362) — List dependencies for the set as a whole (PR #365).

## Beta 9 notes

Testers' notes on beta 9, filed as one issue each. The rest of the list (sets and lists as JSON, placeholders,
currency conversion and the others above) was done in PR #365.

- [x] [#372](https://github.com/Soloflighter1010/Hoard-Asset-Manager/issues/372) — Read my wishlists offers only the stores you're signed in to (PR #389).
- [x] [#373](https://github.com/Soloflighter1010/Hoard-Asset-Manager/issues/373) — The setup assistant is no longer held up by store reads after a sign-in (PR #389).
- [x] [#374](https://github.com/Soloflighter1010/Hoard-Asset-Manager/issues/374) — The setup assistant's browser choice is the size of its words (PR #389).
- [x] [#380](https://github.com/Soloflighter1010/Hoard-Asset-Manager/issues/380) — Star us on GitHub, in the app and on the website (PR #389).
- [x] [#381](https://github.com/Soloflighter1010/Hoard-Asset-Manager/issues/381) — The total price of what isn't yours yet, on wishlists and sets (PR #389).
- [x] [#383](https://github.com/Soloflighter1010/Hoard-Asset-Manager/issues/383) — Next gives a small shake after 3 minutes without input in the setup assistant (PR #389).
- [x] [#384](https://github.com/Soloflighter1010/Hoard-Asset-Manager/issues/384) — Sets added from someone's link show prices, read from the products' public pages (PR #389).
- [x] [#375](https://github.com/Soloflighter1010/Hoard-Asset-Manager/issues/375) — Projects: the packages you use most, first in Add packages (PR #391).
- [x] [#376](https://github.com/Soloflighter1010/Hoard-Asset-Manager/issues/376) — Projects: a new project's products from your library as tiles, with Leave out on each (PR #391).
- [x] [#378](https://github.com/Soloflighter1010/Hoard-Asset-Manager/issues/378) — Projects: take a product out of a project again, only the files Hoard put in for it (PR #391).
- [x] [#386](https://github.com/Soloflighter1010/Hoard-Asset-Manager/issues/386) — Projects: a new project from a backup, with its Git history and packages (PR #391).
- [x] [#385](https://github.com/Soloflighter1010/Hoard-Asset-Manager/issues/385) — Settings: change the location of each of Hoard's folders (Hoard's own folder, its logs and sign-ins move as Hoard next starts).
- [x] [#388](https://github.com/Soloflighter1010/Hoard-Asset-Manager/issues/388) — Local: a sync folder on this computer whose contents are added by themselves (files over 100 MB and folders over 1 GB refused; no network drives).
- [x] [#387](https://github.com/Soloflighter1010/Hoard-Asset-Manager/issues/387) — Payhip: products added to wishlists by their link (read in Hoard's browser when Cloudflare refuses), and Payhip wishlists read.
- [x] [#379](https://github.com/Soloflighter1010/Hoard-Asset-Manager/issues/379) — Sets on the website: build and share a set without Hoard (as a long link: the share server takes sets only from Hoard).
- [x] [#377](https://github.com/Soloflighter1010/Hoard-Asset-Manager/issues/377) — Research: preparing a new Unity project ahead of time: [docs/PREPARING-NEW-PROJECTS.md](docs/PREPARING-NEW-PROJECTS.md) (PR #391); what's worth building is #390.
- [x] [#382](https://github.com/Soloflighter1010/Hoard-Asset-Manager/issues/382) — Research: a .unitypackage from a Local asset without opening Unity: built as Make a Unity package ([docs/UNITYPACKAGE-FROM-LOCAL.md](docs/UNITYPACKAGE-FROM-LOCAL.md)).

## Requested after beta 10

- [x] [#396](https://github.com/Soloflighter1010/Hoard-Asset-Manager/issues/396) — `hoard://` links: open a shared set, a product to add to a wishlist, or a product in your library, with **Open in Hoard** on the website's set viewer and set maker.
- [x] [#394](https://github.com/Soloflighter1010/Hoard-Asset-Manager/issues/394) — Try Hoard on the website: Hoard's own pages in the browser at demo/, with a pretend sign-in, the maintainer's products, and sets brought in by code, short link or file, or from the set viewer.
- [x] [#410](https://github.com/Soloflighter1010/Hoard-Asset-Manager/issues/410) — The Local sync folder in Windows' File Explorer: Hoard's icon on it, and Add to Hoard, Sync with Hoard now and Open in Hoard in the right-click menu.
- [x] [#411](https://github.com/Soloflighter1010/Hoard-Asset-Manager/issues/411) — The same in macOS's Finder and on Linux: Quick Actions in Finder; GNOME Files' Scripts, Dolphin's service menus and Nemo's actions; the icon in each (only Dolphin's in the Flatpak).
- [x] [#413](https://github.com/Soloflighter1010/Hoard-Asset-Manager/issues/413) — Send to Hoard: a bookmark that sends a store's product page, or a set shared from the website, to Hoard as a `hoard://` link.
- [x] [#414](https://github.com/Soloflighter1010/Hoard-Asset-Manager/issues/414) — Hoard for Unity: a tool a product carries (lilToon, Poiyomi) is left out of the import when the project has it at the same version or a newer one.

### Beta 10 notes

- [x] [#398](https://github.com/Soloflighter1010/Hoard-Asset-Manager/issues/398) — Projects: each package shows its own version again after a page refresh.
- [x] [#399](https://github.com/Soloflighter1010/Hoard-Asset-Manager/issues/399) — Clearer words: moving a folder in Settings, the editable copies folder, a download check's changed files.
- [x] [#400](https://github.com/Soloflighter1010/Hoard-Asset-Manager/issues/400) — A file changed after it was downloaded has its own mark (a blue circle with a pencil), apart from errors.
- [x] [#401](https://github.com/Soloflighter1010/Hoard-Asset-Manager/issues/401) — Downloading a product waits for its whole list of files, and opens it.
- [x] [#402](https://github.com/Soloflighter1010/Hoard-Asset-Manager/issues/402) — The download panel tucks itself away 10 seconds after a download starts; the bar brings it back.
- [x] [#403](https://github.com/Soloflighter1010/Hoard-Asset-Manager/issues/403) — Tasks side by side: a small task runs beside a download or store read when they share nothing; settings wait only for a task that uses them.
- [x] [#404](https://github.com/Soloflighter1010/Hoard-Asset-Manager/issues/404) — A set's photos are small previews on its page, with Show larger.
- [x] [#405](https://github.com/Soloflighter1010/Hoard-Asset-Manager/issues/405) — Export JSON works in the app: Hoard writes the file itself, in Exported sets.
- [x] [#406](https://github.com/Soloflighter1010/Hoard-Asset-Manager/issues/406) — Pictures that don't flicker or go blank: kept across redraws, asked for again when one doesn't load.
- [x] [#407](https://github.com/Soloflighter1010/Hoard-Asset-Manager/issues/407) — Hoard for Unity's pictures: kept at the size they're drawn, never let go on screen, retried; WebP and AVIF get a PNG copy.

### Beta 12 notes

- [x] [#417](https://github.com/Soloflighter1010/Hoard-Asset-Manager/issues/417) — A set's or wishlist's JSON file dropped on Hoard's window comes in, in the Library or Downloads (PR #426).
- [x] [#418](https://github.com/Soloflighter1010/Hoard-Asset-Manager/issues/418) — A tile's Update mark is clear of its selection box, in Downloads' column of marks (PR #426).
- [x] [#419](https://github.com/Soloflighter1010/Hoard-Asset-Manager/issues/419) — What's dragged follows the pointer: a small copy of the product's or project's tile (PR #426, Svelte).
- [x] [#420](https://github.com/Soloflighter1010/Hoard-Asset-Manager/issues/420) — One tab marked in the bar (PR #426).
- [x] [#424](https://github.com/Soloflighter1010/Hoard-Asset-Manager/issues/424) — A folder of projects looks like a folder, single wide, with its first projects tucked in (PR #426, Svelte).
- [x] [#425](https://github.com/Soloflighter1010/Hoard-Asset-Manager/issues/425) — PawPaint projects (`.pawpaint`) are a kind of their own (PR #426).
- [x] [#423](https://github.com/Soloflighter1010/Hoard-Asset-Manager/issues/423) — The AppImage opens every time: hidden, not minimized, on Wayland, and WebKit without DMA-BUF (PR #427).
- [x] [#421](https://github.com/Soloflighter1010/Hoard-Asset-Manager/issues/421) — A new look for Settings: cards, a row for each setting, and Find a setting (PR #428, Svelte).
- [x] [#422](https://github.com/Soloflighter1010/Hoard-Asset-Manager/issues/422) — Turn off the parts of Hoard you don't use, in Settings' Features card (PR #428).
- [x] [#416](https://github.com/Soloflighter1010/Hoard-Asset-Manager/issues/416) — Local: a product's page on a store, Edit..., Fill in from its page, tabs by store, and Bring in from BB's Library Manager (PR #429).

## Requested after beta 13

- [x] [#433](https://github.com/Soloflighter1010/Hoard-Asset-Manager/issues/433) — Settings uses a wide window: two columns, or centred.
- [x] [#434](https://github.com/Soloflighter1010/Hoard-Asset-Manager/issues/434) — Workbench style: bigger pictures in the list.
- [x] [#435](https://github.com/Soloflighter1010/Hoard-Asset-Manager/issues/435) — Switching tabs quickly ends on the last one clicked.
- [x] [#436](https://github.com/Soloflighter1010/Hoard-Asset-Manager/issues/436) — A dragged product's or project's ghost stays by the pointer at any scaling.
- [x] [#437](https://github.com/Soloflighter1010/Hoard-Asset-Manager/issues/437) — Projects: folders in a sidebar.
- [x] [#438](https://github.com/Soloflighter1010/Hoard-Asset-Manager/issues/438) — Acknowledgements: up to date, with BB's Library Manager and KonoAsset.
- [x] [#439](https://github.com/Soloflighter1010/Hoard-Asset-Manager/issues/439) — Setup assistant: features on or off, and presets.
- [x] [#440](https://github.com/Soloflighter1010/Hoard-Asset-Manager/issues/440) — Mix and match by product type; tags without their own kinds.
- [x] [#441](https://github.com/Soloflighter1010/Hoard-Asset-Manager/issues/441) — Spring and Summer themes and seasonal sorts; Spooky becomes Fall until October.
- [x] [#443](https://github.com/Soloflighter1010/Hoard-Asset-Manager/issues/443) — Marking as 18+ shows at once.
- [x] [#445](https://github.com/Soloflighter1010/Hoard-Asset-Manager/issues/445) — Delete one downloaded file, not all of a product's.
- [x] [#446](https://github.com/Soloflighter1010/Hoard-Asset-Manager/issues/446) — Files you chose not to download aren't updates.
- [x] [#447](https://github.com/Soloflighter1010/Hoard-Asset-Manager/issues/447) — Disk space, reworked: charts by file type, drive and more (Svelte, with Hoard's own charts and Bits UI's tabs: #465).
- [x] [#448](https://github.com/Soloflighter1010/Hoard-Asset-Manager/issues/448) — An icon beside each of the views in the filters.
- [x] [#449](https://github.com/Soloflighter1010/Hoard-Asset-Manager/issues/449) — 18+: common words in many languages (a list chosen from LDNOOBW), so Hoard marks products ahead of time.
- [x] [#450](https://github.com/Soloflighter1010/Hoard-Asset-Manager/issues/450) — Hidden: Bring in all 18+ products.
- [x] [#451](https://github.com/Soloflighter1010/Hoard-Asset-Manager/issues/451) — A converted price is easy to see.

## Hoard 5.2.1 to 5.3.4

Done without issues of their own, which were filed in December 2026.

- [x] [#683](https://github.com/Soloflighter1010/Hoard-Asset-Manager/issues/683) — Jinxxy products leave the library the second time Hoard 5.2.1 starts (PR [#488](https://github.com/Soloflighter1010/Hoard-Asset-Manager/pull/488)).
- [x] [#688](https://github.com/Soloflighter1010/Hoard-Asset-Manager/issues/688) — Hoard's logo without Jinxxy's box (PR [#514](https://github.com/Soloflighter1010/Hoard-Asset-Manager/pull/514)).
- [x] [#689](https://github.com/Soloflighter1010/Hoard-Asset-Manager/issues/689) — The website's download buttons stay on the release before (PR [#525](https://github.com/Soloflighter1010/Hoard-Asset-Manager/pull/525)).
- [x] [#690](https://github.com/Soloflighter1010/Hoard-Asset-Manager/issues/690) — Running the VirusTotal scan again gives the same old result (PR [#526](https://github.com/Soloflighter1010/Hoard-Asset-Manager/pull/526)).
- [x] [#691](https://github.com/Soloflighter1010/Hoard-Asset-Manager/issues/691) — The promo videos and posters made by a workflow (PR [#528](https://github.com/Soloflighter1010/Hoard-Asset-Manager/pull/528), PR [#646](https://github.com/Soloflighter1010/Hoard-Asset-Manager/pull/646), PR [#653](https://github.com/Soloflighter1010/Hoard-Asset-Manager/pull/653)).
- [x] [#692](https://github.com/Soloflighter1010/Hoard-Asset-Manager/issues/692) — Local's folders as tiles in the grid, as Projects has (PR [#533](https://github.com/Soloflighter1010/Hoard-Asset-Manager/pull/533)).
- [x] [#693](https://github.com/Soloflighter1010/Hoard-Asset-Manager/issues/693) — Projects: a picture of your own on a project's tile (PR [#534](https://github.com/Soloflighter1010/Hoard-Asset-Manager/pull/534)).
- [x] [#694](https://github.com/Soloflighter1010/Hoard-Asset-Manager/issues/694) — Local's sync folder takes bigger files (PR [#535](https://github.com/Soloflighter1010/Hoard-Asset-Manager/pull/535)).
- [x] [#695](https://github.com/Soloflighter1010/Hoard-Asset-Manager/issues/695) — Two cyberpunk themes: Neon Circuit and Redline (PR [#536](https://github.com/Soloflighter1010/Hoard-Asset-Manager/pull/536), PR [#545](https://github.com/Soloflighter1010/Hoard-Asset-Manager/pull/545)).
- [x] [#696](https://github.com/Soloflighter1010/Hoard-Asset-Manager/issues/696) — Settings: themes in tabs, with a picture of each (PR [#545](https://github.com/Soloflighter1010/Hoard-Asset-Manager/pull/545)).
- [x] [#697](https://github.com/Soloflighter1010/Hoard-Asset-Manager/issues/697) — A search you just cleared comes back (PR [#537](https://github.com/Soloflighter1010/Hoard-Asset-Manager/pull/537)).
- [x] [#698](https://github.com/Soloflighter1010/Hoard-Asset-Manager/issues/698) — Text that reads naturally, in English, Japanese and Korean (PR [#546](https://github.com/Soloflighter1010/Hoard-Asset-Manager/pull/546)).

## 6.0 betas 1 to 3

Filed in December 2026 too, after they were done.

- [x] [#699](https://github.com/Soloflighter1010/Hoard-Asset-Manager/issues/699) — Moving one of Hoard's folders, or cleaning up in Unity, can touch files that aren't Hoard's (PR [#594](https://github.com/Soloflighter1010/Hoard-Asset-Manager/pull/594), PR [#595](https://github.com/Soloflighter1010/Hoard-Asset-Manager/pull/595)).
- [x] [#700](https://github.com/Soloflighter1010/Hoard-Asset-Manager/issues/700) — Unity projects: packages overwrite each other's files, and a delete goes ahead without a full backup (PR [#596](https://github.com/Soloflighter1010/Hoard-Asset-Manager/pull/596)).
- [x] [#701](https://github.com/Soloflighter1010/Hoard-Asset-Manager/issues/701) — A damaged records file stops Hoard from starting, and some downloads can't recover (PR [#597](https://github.com/Soloflighter1010/Hoard-Asset-Manager/pull/597)).
- [x] [#702](https://github.com/Soloflighter1010/Hoard-Asset-Manager/issues/702) — Setup, the tour and Settings that make sense to someone new (PR [#598](https://github.com/Soloflighter1010/Hoard-Asset-Manager/pull/598)).
- [x] [#703](https://github.com/Soloflighter1010/Hoard-Asset-Manager/issues/703) — The README, wiki, website and demo brought up to date for someone new (PR [#599](https://github.com/Soloflighter1010/Hoard-Asset-Manager/pull/599)).
- [x] [#704](https://github.com/Soloflighter1010/Hoard-Asset-Manager/issues/704) — Release builds can't be signed, as building and signing share a job (PR [#600](https://github.com/Soloflighter1010/Hoard-Asset-Manager/pull/600)).
- [x] [#705](https://github.com/Soloflighter1010/Hoard-Asset-Manager/issues/705) — Restoring a backup dates every product today (PR [#615](https://github.com/Soloflighter1010/Hoard-Asset-Manager/pull/615)).
- [x] [#706](https://github.com/Soloflighter1010/Hoard-Asset-Manager/issues/706) — Long sets and wishlists open faster (PR [#617](https://github.com/Soloflighter1010/Hoard-Asset-Manager/pull/617)).
- [x] [#707](https://github.com/Soloflighter1010/Hoard-Asset-Manager/issues/707) — The keyboard loses its place when a list is drawn again (PR [#618](https://github.com/Soloflighter1010/Hoard-Asset-Manager/pull/618)).
- [x] [#708](https://github.com/Soloflighter1010/Hoard-Asset-Manager/issues/708) — Your own themes (PR [#620](https://github.com/Soloflighter1010/Hoard-Asset-Manager/pull/620)).
- [x] [#709](https://github.com/Soloflighter1010/Hoard-Asset-Manager/issues/709) — A theme builder on the website (PR [#622](https://github.com/Soloflighter1010/Hoard-Asset-Manager/pull/622)).
- [x] [#711](https://github.com/Soloflighter1010/Hoard-Asset-Manager/issues/711) — Mix and match as a slot machine (PR [#621](https://github.com/Soloflighter1010/Hoard-Asset-Manager/pull/621)).
- [x] [#712](https://github.com/Soloflighter1010/Hoard-Asset-Manager/issues/712) — Link a folder dropped on Hoard into Local, where it is (PR [#624](https://github.com/Soloflighter1010/Hoard-Asset-Manager/pull/624)).

## 6.0 beta 3 notes

From beta testers and the maintainer, after 6.0 beta 3.

- [x] [#715](https://github.com/Soloflighter1010/Hoard-Asset-Manager/issues/715) — Payhip's Cloudflare check kept Hoard out again: Hoard says so, and what to do (sign in in a window nothing drives, your own browser, saved pages) (PR [#629](https://github.com/Soloflighter1010/Hoard-Asset-Manager/pull/629)).
- [x] [#719](https://github.com/Soloflighter1010/Hoard-Asset-Manager/issues/719) — Importing a long list of links to a wishlist met Cloudflare's check, on Gumroad most: links are read a few at a time at each store's pace, and the refused pages are read in Hoard's browser for that store (PR [#630](https://github.com/Soloflighter1010/Hoard-Asset-Manager/pull/630)).
- [x] Importing links said nothing while it worked: a card says how far it's got, with Stop (PR [#630](https://github.com/Soloflighter1010/Hoard-Asset-Manager/pull/630)).
- [x] [#717](https://github.com/Soloflighter1010/Hoard-Asset-Manager/issues/717) — The More menu's options, Remove most, were confusing: each says what it does, and Remove is Remove from library and asks first (PR [#630](https://github.com/Soloflighter1010/Hoard-Asset-Manager/pull/630)).
- [x] [#718](https://github.com/Soloflighter1010/Hoard-Asset-Manager/issues/718) — The slot machine was too small on large displays (PR [#630](https://github.com/Soloflighter1010/Hoard-Asset-Manager/pull/630)).
- [x] The slot machine with the dyslexic font (PR [#630](https://github.com/Soloflighter1010/Hoard-Asset-Manager/pull/630)).
- [x] [#716](https://github.com/Soloflighter1010/Hoard-Asset-Manager/issues/716) — Quit Hoard in the Menu when Hoard closes to the taskbar (PR [#630](https://github.com/Soloflighter1010/Hoard-Asset-Manager/pull/630)).
- [x] [#721](https://github.com/Soloflighter1010/Hoard-Asset-Manager/issues/721) — Jinxxy links in wishlists: kept as links (Hoard doesn't contact Jinxxy), for you to fill in (PR [#643](https://github.com/Soloflighter1010/Hoard-Asset-Manager/pull/643)).
- [x] [#722](https://github.com/Soloflighter1010/Hoard-Asset-Manager/issues/722) — 18+ on a wishlist's products (PR [#643](https://github.com/Soloflighter1010/Hoard-Asset-Manager/pull/643)).
- [x] [#710](https://github.com/Soloflighter1010/Hoard-Asset-Manager/issues/710) — Theme builder links are too long: short links on Hoard's share server (PR [#631](https://github.com/Soloflighter1010/Hoard-Asset-Manager/pull/631)).
- [x] Export the mascot as GIFs for social sites (PR [#632](https://github.com/Soloflighter1010/Hoard-Asset-Manager/pull/632)).
- [x] [#713](https://github.com/Soloflighter1010/Hoard-Asset-Manager/issues/713) — New animations and actions for the mascot (PR [#633](https://github.com/Soloflighter1010/Hoard-Asset-Manager/pull/633)).
- [x] [#634](https://github.com/Soloflighter1010/Hoard-Asset-Manager/issues/634): the mascot as the teacher in onboarding and the tour (PR [#638](https://github.com/Soloflighter1010/Hoard-Asset-Manager/pull/638)).
- [x] [#635](https://github.com/Soloflighter1010/Hoard-Asset-Manager/issues/635): an expanded look for the mascot (PR [#639](https://github.com/Soloflighter1010/Hoard-Asset-Manager/pull/639)).
- [x] [#637](https://github.com/Soloflighter1010/Hoard-Asset-Manager/issues/637): the mascot in Hoard's promo materials: every scene of the films and help videos, the thumbnails, the posters (and so the store covers) and the press kit.

## Hoard 6

- [ ] [#442](https://github.com/Soloflighter1010/Hoard-Asset-Manager/issues/442) — Hoard 6.0 comes out with VRChat's move to Unity 6. Projects is ready for it: a new project for Unity 6, and moving a Unity 2022 project to it, with VRChat's open beta of its SDK until there's a finished one (PR [#664](https://github.com/Soloflighter1010/Hoard-Asset-Manager/pull/664)). Left: trying it in Unity 6 itself, and the release, once VRChat's finished SDK is out.
- [x] [#444](https://github.com/Soloflighter1010/Hoard-Asset-Manager/issues/444) — Hoard 6's pages in Svelte wherever they can be; the last parts in PR [#665](https://github.com/Soloflighter1010/Hoard-Asset-Manager/pull/665). What stays in plain script, and why, is in [docs/APP-SHELL.md](docs/APP-SHELL.md).
- [x] [#734](https://github.com/Soloflighter1010/Hoard-Asset-Manager/issues/734) — The website's pages in Svelte too: the set viewer and Make a set, the manifest maker, the theme builder and what every page shares (PR [#657](https://github.com/Soloflighter1010/Hoard-Asset-Manager/pull/657)).
- [x] [#465](https://github.com/Soloflighter1010/Hoard-Asset-Manager/issues/465) — shadcn-svelte and Bits UI for tabs, and charts drawn by Hoard itself (LayerChart was tried, and cost too much), in Hoard's colours, piloted on Disk space (ui/kit/README.md).

## 6.0 beta 5 to 8

Betas 5 to 7 were withdrawn: they were missing files (GitHub had no Mac to build them on). Beta 8 has everything in
them, with all of its files for Windows and Linux. Betas 8 to 10 have no builds for Macs; from
beta 11 a beta has them when they're built in time (#750).

- [x] [#732](https://github.com/Soloflighter1010/Hoard-Asset-Manager/issues/732) — What you change shows at once, and tasks run side by side: tags, types, notes, archiving, hiding and sets, with a store read or signed in to beside another store's download (PR [#655](https://github.com/Soloflighter1010/Hoard-Asset-Manager/pull/655)).
- [x] [#733](https://github.com/Soloflighter1010/Hoard-Asset-Manager/issues/733) — A first-time user's way through the app, and an audit of the code since beta 4: [docs/audit-2026-12-24.md](docs/audit-2026-12-24.md) (PR [#655](https://github.com/Soloflighter1010/Hoard-Asset-Manager/pull/655)).
- [x] [#728](https://github.com/Soloflighter1010/Hoard-Asset-Manager/issues/728) — Booth wishlists: **Get the free ones** (PR [#652](https://github.com/Soloflighter1010/Hoard-Asset-Manager/pull/652)).
- [x] [#730](https://github.com/Soloflighter1010/Hoard-Asset-Manager/issues/730), [#731](https://github.com/Soloflighter1010/Hoard-Asset-Manager/issues/731) — How sets and wishlists look: a slim search row, the right-click menu, and the slot machine's missing pictures (PR [#654](https://github.com/Soloflighter1010/Hoard-Asset-Manager/pull/654)).
- [x] [#724](https://github.com/Soloflighter1010/Hoard-Asset-Manager/issues/724) — Sets and wishlists open once their pictures have loaded, in the app and on the website (PR [#647](https://github.com/Soloflighter1010/Hoard-Asset-Manager/pull/647)).
- [x] [#725](https://github.com/Soloflighter1010/Hoard-Asset-Manager/issues/725) — Payhip: signing out asks first and keeps a backup (PR [#648](https://github.com/Soloflighter1010/Hoard-Asset-Manager/pull/648)), and Hoard says so when Cloudflare blocks its browser outright (PR [#649](https://github.com/Soloflighter1010/Hoard-Asset-Manager/pull/649)).
- [x] [#735](https://github.com/Soloflighter1010/Hoard-Asset-Manager/issues/735) — A long wishlist's pictures, the page opened from another device, and a start from source, each quicker (PR [#658](https://github.com/Soloflighter1010/Hoard-Asset-Manager/pull/658), PR [#659](https://github.com/Soloflighter1010/Hoard-Asset-Manager/pull/659), PR [#660](https://github.com/Soloflighter1010/Hoard-Asset-Manager/pull/660), PR [#661](https://github.com/Soloflighter1010/Hoard-Asset-Manager/pull/661)).
- [x] [#726](https://github.com/Soloflighter1010/Hoard-Asset-Manager/issues/726) — Share anonymous counts, off unless you turn it on (PR [#650](https://github.com/Soloflighter1010/Hoard-Asset-Manager/pull/650)).
- [x] [#674](https://github.com/Soloflighter1010/Hoard-Asset-Manager/issues/674) — Two themes, each the other's opposite: Catacomb (goth, with drips and skulls) and Paws and Bows (pink, with cats and dogs).
- [x] [#729](https://github.com/Soloflighter1010/Hoard-Asset-Manager/issues/729) — Free Booth products got with **Get the free ones** join your Booth library (PR [#675](https://github.com/Soloflighter1010/Hoard-Asset-Manager/pull/675)).
- [x] [#727](https://github.com/Soloflighter1010/Hoard-Asset-Manager/issues/727) — The website's **Hoard in numbers** page, and the counter it reads (PR [#651](https://github.com/Soloflighter1010/Hoard-Asset-Manager/pull/651)): the page and its counter are up. Downloads show already; Hoards and assets fill in as people turn on Share anonymous counts, each day's once it's over.
- [x] [#714](https://github.com/Soloflighter1010/Hoard-Asset-Manager/issues/714) — Settings: the keyboard falls behind the window when Turn off hides (PR [#628](https://github.com/Soloflighter1010/Hoard-Asset-Manager/pull/628)).
- [x] [#720](https://github.com/Soloflighter1010/Hoard-Asset-Manager/issues/720) — A setting goes back to the choice before for a moment (PR [#641](https://github.com/Soloflighter1010/Hoard-Asset-Manager/pull/641)).
- [x] [#723](https://github.com/Soloflighter1010/Hoard-Asset-Manager/issues/723) — Acknowledgements for Hoard's window, and for what makes the videos (PR [#645](https://github.com/Soloflighter1010/Hoard-Asset-Manager/pull/645)).
- [x] [#736](https://github.com/Soloflighter1010/Hoard-Asset-Manager/issues/736) — Shorter waits for a pull request's checks (PR [#662](https://github.com/Soloflighter1010/Hoard-Asset-Manager/pull/662), PR [#663](https://github.com/Soloflighter1010/Hoard-Asset-Manager/pull/663)).
- [x] [#737](https://github.com/Soloflighter1010/Hoard-Asset-Manager/issues/737) — Hoard on a phone runs off the side, and some words stay in English (PR [#666](https://github.com/Soloflighter1010/Hoard-Asset-Manager/pull/666)).
- [x] [#738](https://github.com/Soloflighter1010/Hoard-Asset-Manager/issues/738) — A beta comes out with files missing, or unsigned, when GitHub has no Mac free (PR [#668](https://github.com/Soloflighter1010/Hoard-Asset-Manager/pull/668), PR [#669](https://github.com/Soloflighter1010/Hoard-Asset-Manager/pull/669)).
- [x] [#739](https://github.com/Soloflighter1010/Hoard-Asset-Manager/issues/739) — The letters on the website's feature cards are missing (PR [#670](https://github.com/Soloflighter1010/Hoard-Asset-Manager/pull/670)).
- [x] [#740](https://github.com/Soloflighter1010/Hoard-Asset-Manager/issues/740) — The splash for sets is out of place when the text size isn't 100% (PR [#671](https://github.com/Soloflighter1010/Hoard-Asset-Manager/pull/671)).
- [x] [#741](https://github.com/Soloflighter1010/Hoard-Asset-Manager/issues/741) — Sets and Wishlists look broken when opened from Downloads (PR [#672](https://github.com/Soloflighter1010/Hoard-Asset-Manager/pull/672)).
- [x] [#742](https://github.com/Soloflighter1010/Hoard-Asset-Manager/issues/742) — Test notifications say "Shown" when Windows has notifications off (PR [#677](https://github.com/Soloflighter1010/Hoard-Asset-Manager/pull/677)).

## Next, for 6.0

The newest work, and what's left before 6.0 besides Unity 6 (#442).

- [x] [#743](https://github.com/Soloflighter1010/Hoard-Asset-Manager/issues/743) — Get the free ones only adds them to your library (PR [#680](https://github.com/Soloflighter1010/Hoard-Asset-Manager/pull/680)).
- [x] [#744](https://github.com/Soloflighter1010/Hoard-Asset-Manager/issues/744) — A little surprise for whoever has Hoard in their Hoard (PR [#680](https://github.com/Soloflighter1010/Hoard-Asset-Manager/pull/680)).
- [x] [#745](https://github.com/Soloflighter1010/Hoard-Asset-Manager/issues/745) — The Mac installer's build stops with "Resource busy" (PR [#680](https://github.com/Soloflighter1010/Hoard-Asset-Manager/pull/680)).
- [x] [#746](https://github.com/Soloflighter1010/Hoard-Asset-Manager/issues/746) — Hoard for Blender: Open in Hoard (PR [#679](https://github.com/Soloflighter1010/Hoard-Asset-Manager/pull/679)).
- [x] [#747](https://github.com/Soloflighter1010/Hoard-Asset-Manager/issues/747) — Hoard for Blender on the website (PR [#679](https://github.com/Soloflighter1010/Hoard-Asset-Manager/pull/679)).
- [x] [#748](https://github.com/Soloflighter1010/Hoard-Asset-Manager/issues/748) — A release's checksum file lists itself, so checking it fails (PR [#679](https://github.com/Soloflighter1010/Hoard-Asset-Manager/pull/679)).
- [x] [#749](https://github.com/Soloflighter1010/Hoard-Asset-Manager/issues/749) — The press kit has a GIF of everything the mascot does (PR [#681](https://github.com/Soloflighter1010/Hoard-Asset-Manager/pull/681)).
- [x] [#758](https://github.com/Soloflighter1010/Hoard-Asset-Manager/issues/758) — Hoard for Blender: your products as big pictures.
- [x] [#761](https://github.com/Soloflighter1010/Hoard-Asset-Manager/issues/761) — Hoard for Blender: pictures as big as you have room for.
- [x] [#763](https://github.com/Soloflighter1010/Hoard-Asset-Manager/issues/763) — Hoard for Blender: animated product pictures show.
- [x] [#769](https://github.com/Soloflighter1010/Hoard-Asset-Manager/issues/769) — New users see stores as signed in, and can't sign in from Stores.
- [x] [#764](https://github.com/Soloflighter1010/Hoard-Asset-Manager/issues/764) — Hoard for Blender: import several models at once.
- [x] [#753](https://github.com/Soloflighter1010/Hoard-Asset-Manager/issues/753) — Hoard for Blender: an avatar as its owner has it, not only its models.
- [x] [#765](https://github.com/Soloflighter1010/Hoard-Asset-Manager/issues/765) — Pictures of the images inside a download, in Blender and in Look inside.
- [x] [#766](https://github.com/Soloflighter1010/Hoard-Asset-Manager/issues/766) — Look inside: extracting a material takes its images out too.
- [x] [#768](https://github.com/Soloflighter1010/Hoard-Asset-Manager/issues/768) — See inside a Unity prefab, in Look inside and in Hoard for Blender.
- [x] [#770](https://github.com/Soloflighter1010/Hoard-Asset-Manager/issues/770) — Hoard for Blender: a Unity material as a Blender one.
- [x] [#773](https://github.com/Soloflighter1010/Hoard-Asset-Manager/issues/773) — Hoard for Blender: your own files get a thumbnail when they're imported.
- [x] [#774](https://github.com/Soloflighter1010/Hoard-Asset-Manager/issues/774) — Hoard for Blender: import from your Unity projects.
- [x] [#775](https://github.com/Soloflighter1010/Hoard-Asset-Manager/issues/775) — Projects: a picture of the scene, taken as Unity closes.
- [x] [#777](https://github.com/Soloflighter1010/Hoard-Asset-Manager/issues/777) — Select several: remove the ones you chose from Local.
- [x] [#784](https://github.com/Soloflighter1010/Hoard-Asset-Manager/issues/784) — Hoard for Blender: avatars whose models were unpacked come in right, and their toggles are switches.
- [x] [#750](https://github.com/Soloflighter1010/Hoard-Asset-Manager/issues/750) — Mac builds back in the betas.
- [x] [#785](https://github.com/Soloflighter1010/Hoard-Asset-Manager/issues/785) — Hoard for Blender: a Unity material's matcaps.
- [x] [#786](https://github.com/Soloflighter1010/Hoard-Asset-Manager/issues/786) — Hoard for Blender: a download's folders, and a search in it.
- [x] [#787](https://github.com/Soloflighter1010/Hoard-Asset-Manager/issues/787) — Hoard for Blender: a bone collection for each armature an avatar is made of.
- [x] [#788](https://github.com/Soloflighter1010/Hoard-Asset-Manager/issues/788) — Hoard for Blender: a prefab's own bones for a mesh, not its model's.
- [x] [#789](https://github.com/Soloflighter1010/Hoard-Asset-Manager/issues/789) — Hoard for Blender: drag a material onto a part.
- [x] [#790](https://github.com/Soloflighter1010/Hoard-Asset-Manager/issues/790) — Hoard for Blender: every shape key a model has.
- [x] [#791](https://github.com/Soloflighter1010/Hoard-Asset-Manager/issues/791) — Hoard for Blender: VRChat's constraints, and Unity's.
- [x] [#792](https://github.com/Soloflighter1010/Hoard-Asset-Manager/issues/792) — Hoard for Blender: shape keys as strong as Unity has them, and kept in range.
- [x] [#793](https://github.com/Soloflighter1010/Hoard-Asset-Manager/issues/793) — Hoard for Blender: merge armatures, or don't.
- [x] [#794](https://github.com/Soloflighter1010/Hoard-Asset-Manager/issues/794) — Hoard for Blender: pictures of what's in a Unity project.
- [ ] [#795](https://github.com/Soloflighter1010/Hoard-Asset-Manager/issues/795) — Hoard for Blender: Poiyomi's glitter.
- [x] [#798](https://github.com/Soloflighter1010/Hoard-Asset-Manager/issues/798) — Hoard for Blender: show that a material is being dragged.
- [x] [#816](https://github.com/Soloflighter1010/Hoard-Asset-Manager/issues/816) — Hoard for Blender: a progress bar you can't miss while something's imported.
- [x] [#817](https://github.com/Soloflighter1010/Hoard-Asset-Manager/issues/817) — Restoring a backup as a new project no longer suggests the old project's folder.
- [x] [#818](https://github.com/Soloflighter1010/Hoard-Asset-Manager/issues/818) — Projects: when each was last opened, on its tile.
- [x] [#819](https://github.com/Soloflighter1010/Hoard-Asset-Manager/issues/819) — Hoard for Blender: a project's avatars in a section of their own.
- [x] [#820](https://github.com/Soloflighter1010/Hoard-Asset-Manager/issues/820) — Hoard for Blender: Unity's particle systems, and turning them on and off.
- [x] [#821](https://github.com/Soloflighter1010/Hoard-Asset-Manager/issues/821) — Hoard for Blender: a VRChat world's baked lightmaps.
- [x] [#822](https://github.com/Soloflighter1010/Hoard-Asset-Manager/issues/822) — Hoard for Blender: a simple IK/FK rig for an imported avatar.
- [ ] [#823](https://github.com/Soloflighter1010/Hoard-Asset-Manager/issues/823) — Hoard for Blender: follow the avatar's whole Unity animator.
- [x] [#832](https://github.com/Soloflighter1010/Hoard-Asset-Manager/issues/832) — Hoard for Blender: pose controls that join up, from an avatar's hips to its head.
- [x] [#833](https://github.com/Soloflighter1010/Hoard-Asset-Manager/issues/833) — Hoard for Blender: particle systems as Blender's own emitters.
- [x] [#834](https://github.com/Soloflighter1010/Hoard-Asset-Manager/issues/834) — Hoard for Blender: IK and FK controls for an avatar's tail.
- [ ] [#824](https://github.com/Soloflighter1010/Hoard-Asset-Manager/issues/824) — More pictures in the documentation.
- [ ] [#751](https://github.com/Soloflighter1010/Hoard-Asset-Manager/issues/751) — The promo films, posters and store covers made again for 6.0.

## Later and research

- [x] [#673](https://github.com/Soloflighter1010/Hoard-Asset-Manager/issues/673) — Hoard for Blender (4.0 and newer): your library in Blender, as Hoard for Unity is in Unity. It has releases of its own: [Hoard for Blender](https://github.com/Soloflighter1010/Hoard-Asset-Manager/wiki/Hoard-for-Blender).
- [x] [#332](https://github.com/Soloflighter1010/Hoard-Asset-Manager/issues/332) — Research a Hoard domain and self-hosted Kutt links: the recommendation is in [docs/DOMAIN-AND-SHARING.md](docs/DOMAIN-AND-SHARING.md) (PR #365); nothing bought or moved.

## Legacy work awaiting review

The old roadmap included these unfinished entries without dedicated issues.
They remain here until reviewed against current behavior; their presence does not
mean they are confirmed missing or scheduled.

- Unity plugin/VPM integration and Pages listing.
- Standalone apps, installer, macOS/Linux support and app updater; reconcile the remaining desktop work with #324.
- Library: manual add/remove/archive, configurable owned-asset update checks,
  selected-asset highlighting, accessibility controls, multiple drives,
  striped duplicate highlighting, and new-asset indicators.
- Validate itch.io readers against real accounts and broaden Gumroad testing.
- Server paging for very large libraries (P-01); only rewrite changed `asset.json` files (P-09).
- Store-ID migration for tags and marks (B-02; related to #320/#348).
- SHA-256 download manifests checked by Unity before import (S-02).
- Remove only known default product pictures, not all matching pictures (P-10).

The creator-listing request was #306, since decided against. Historical Payhip notes do not
promise downloads: Payhip remains a library reader.

## Completed work and previous decisions

Completed feature work: #303 code information in Look inside, #304 private product
notes and #305 KonoAsset import.
Completed architecture work: #317 export schemas, #318 translation parsing,
#319 route registry, #321 incremental app shell, and #323 background scheduler.
See the individual issues for scope and the implementation notes for evidence.

Previous decisions remain: no full stack rewrite, wholesale frontend migration,
SvelteKit migration or central internet server for Hoard libraries. Outfit-fit
metadata, per-product license tracking, update changelogs and unused-project-asset
reporting were not planned in #308.

Decided against (closed as not planned):

- [#306](https://github.com/Soloflighter1010/Hoard-Asset-Manager/issues/306) — New products and sales from creators you buy from (December 2026).
- [#307](https://github.com/Soloflighter1010/Hoard-Asset-Manager/issues/307) — Patreon, Ko-fi and pixivFANBOX readers (November 2026): Hoard has no reader for them.
- [#390](https://github.com/Soloflighter1010/Hoard-Asset-Manager/issues/390) — Projects: getting a new project ready in the background, in Unity's batch mode (December 2026). It has to be timed on a PC with Unity first (`scripts/measure_new_projects.py`), and that isn't planned.
- [#636](https://github.com/Soloflighter1010/Hoard-Asset-Manager/issues/636) — A name for the mascot (December 2026): it stays unnamed.
- [#324](https://github.com/Soloflighter1010/Hoard-Asset-Manager/issues/324) — Signing and notarizing the Mac app, so it opens with a double-click the first time:
  shelved in December 2026 until there's an Apple Developer ID. The one desktop shell it also asked for was chosen
  (Architecture and rollout, above).

[Historical roadmap](docs/ROADMAP-HISTORY.md) preserves the earlier release notes
and original wording. Update this file when work changes; keep technical evidence
in the linked implementation documents rather than maintaining another plan.
