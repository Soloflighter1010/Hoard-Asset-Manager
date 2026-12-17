# Library and Downloads in one app

Issue #321 replaces page navigation with one document. `/`, `/index.html` and
`/downloads` serve the same shell; links and Back/Forward retain their public
addresses and hash parameters. Modified clicks and external links retain browser
behavior. The bar, windows, details element, access key and polling survive a view
change. Product selection is cleared when moving between views.

## Ownership

- `hoard/web/library.html` contains the common markup. `downloads.html` contains
  Downloads' styles, a template for its store tabs, and its additional windows.
  The two older stylesheets remain separate during this incremental migration;
  only the active view's stylesheet applies. Downloads now uses `#storeSeg`, as
  Library does; `#stores` consistently identifies the Stores window.
- `app.js` owns navigation and the data cache. One authenticated request for each
  existing API projection populates the cache. A tab change does not request the
  products, tags, sets or settings again. Successful mutations invalidate both
  projections; concurrent refreshes coalesce, and a response overtaken by a
  mutation is refreshed before publication. Progress and UI-only state do not
  invalidate the product cache. Explicit refreshes and completed jobs still do.
- `library.js` and `downloads.js` keep view filters and indexes in closures.
  `view-common.js` owns the formerly duplicated request, tag-manager, settings,
  download-progress and window wiring helpers. Shared windows are wired once;
  view listeners are admitted only for their active view, with persistent windows
  retaining their owner's handlers.
- `products.js` renders one tile and one details frame for both projections.
  Names, creators, notes, paths and other dynamic values use text nodes and DOM
  attributes. View models provide badges, facts and actions. Existing escaped
  detail sections and the package tree cross `legacyFragment`, a deliberately
  narrow migration boundary; new sections must not introduce HTML interpolation.
- `shared.js` retains existing window behavior and translation helpers. The
  shell's property getters adapt those helpers to the active view. This is a
  compatibility boundary, not a new general-purpose component API; new components
  should take explicit models, as `products.js` does.

Initial navigation fetches both projections, so first load does more work than
one of the former pages alone. Subsequent tab changes avoid document, script and
product reloads. This tradeoff is covered by request-count and DOM-identity tests,
not a claim that every initial-load workload is faster.

## Svelte: the pages move over a part at a time

`ui/` holds the pages' Svelte components; `ui/main.js` exposes them as one global, `HoardUI`, with a small boundary
for each. **A part of the pages that's redone is redone in Svelte**, as a component here with its own styles, so the
pages move over to Svelte a part at a time rather than in one rewrite. A fix to a part that's still in `shared.js` or
a view's script stays there. The parts so far:

- **Look inside** (`ui/LookInside.svelte`, `HoardUI.inside`): the window's filename, code summary, search field and
  extraction controls. It mounts once and updates its model without replacing the search field or open folders. The
  existing lazy package tree is attached as an owned DOM fragment while that part is migrated separately.
- **The pop-ups** (`ui/Dialog.svelte`, `HoardUI.dialogs`): every one the pages' scripts open, as one card like a
  product's details: an icon, the title in the display font, a line under it, a close button, and the buttons under a
  hairline. Its kinds: a question (`ask`), a name or a tag (`askName`), a folder (`askFolder`), a choice from a list
  (`askChoice`: the set and project pickers), a form (`askForm`: Projects', Git's, backups', reading wishlists, adding
  by link; its blocks are data, not markup: text, headings, preformatted text, lists, boxes, ticks, lists of ticks
  or choices, columns, in steps with Back and Next when it has them), and a window whose inside the page still draws
  (Mix and match, Share, marks on a photo), moved into the card whole as an owned DOM node, as Look inside's tree is. `open(spec)` returns a promise
  of the answer; `heading(text)` turns a translated question into its title and what follows (at its `?` or `？`, else
  its first sentence; a box's title also at a colon). The wrappers in `shared.js` keep their signatures, so their
  callers didn't change, and the ids the pages and tests know (`#askDialog`, `#askText`, `#askName`, `#askFolder`,
  buttons valued `yes` and `no`). The tag prompt offers your tags as chips, in place of the browser's own list.
  The card's styles live in the component; a style's corners come from `--dlg-radius` and `--dlg-field-radius`
  (`web/looks.css`). The pages' own dialogs in their HTML (the support report, PIN, the itch.io key, closing Hoard,
  a download's files, the check's results) take the same ground, outline, corners and backdrop from the pages' CSS.
  The style guide draws the component itself, in place (`dialogs.example`).
- **A folder's tile in Projects** (`ui/FolderTile.svelte`, `HoardUI.projects`, issue #424): single wide, a folder in Hoard's gold
  with its first projects' tiles tucked into it, its name and how many it holds. `shared.js` draws Projects' list as
  markup with a placeholder for each folder's tile, and `projects.folders(box, tiles, tr)` puts the tiles in their
  places (letting go of the ones drawn before). The tile keeps the data Projects' clicks, Find and drops read from it.
- **What's dragged** (`ui/DragGhost.svelte`, `HoardUI.drag`, issue #419): a small copy of a dragged product's or
  project's tile under the pointer, with how many more go with it. `shared.js`'s pointer drag starts, moves and ends
  it; it never takes the pointer, so what's under it still says what a drop will do.
- **Settings' frame** (`ui/Settings.svelte`, `ui/settings.js`, `HoardUI.settings`, issues #421 and #422): its parts as
  cards (`PARTS`, each setting by its heading's id), **Find a setting**, and **Features**, a switch for each part of
  Hoard you can turn off (`FEATURES`, with the part each is in). The settings themselves are still `library.html`'s
  markup, filled and saved by `shared.js`: `frame(panel, {on, change, tr})` moves each setting (its `h4` and what follows
  it) whole into its card's row, as Look inside's tree is, so its ids and handlers stay. A part turned off is named in
  `html`'s `data-off`, and its pieces in the pages carry `data-feature` (`looks.css` hides them); `shared.js`'s
  `featureData` leaves what's its own out of each view's data, and the server (`config.feature_on`) stops what it
  sends and reads for it.
- **Settings' own fields** (`ui/fields.js`, `HoardUI.fields`, issue #444): the parts of the settings that are filled
  from what Hoard has, each drawn in the box `library.html` keeps for it by `show(box, part, props, tr)`: the library
  folders (`ui/SetLibs.svelte`), Hoard's folders (`ui/SetPlaces.svelte`), what the Local sync folder didn't add
  (`ui/SyncSkipped.svelte`), the stores and their choices (`ui/SetStores.svelte`), Files to leave out and its dropdowns
  (`ui/FileRules.svelte`, `ui/Options.svelte`), the Apprise addresses kept (`ui/AppriseList.svelte`), the
  Acknowledgements (`ui/Acks.svelte`) and your own store colours (`ui/CustomColours.svelte`). `shared.js` makes each
  one's model (`libsModel`, `placesModel`, `storesModel`, `acksModel`, `coloursModel` and the like) and keeps
  answering their buttons and boxes by the same ids and data attributes. The style choices (`ui/StyleChoices.svelte`)
  and an Apprise service's fields (`ui/AppriseFields.svelte`) are parts of it too, which the setup assistant draws as
  well. `release(root)` lets go of the parts drawn inside something that's about to go.
- **The setup assistant** (`ui/SetupStep.svelte`, `ui/SetupDots.svelte`, `ui/setup.js`, `HoardUI.setup`, issue #444):
  each step by its name, `step(box, name, model, tr)`, and how far along you are, `dots(box, count, at)`. `library.js`
  makes each step's model (`SETUP_MODELS`) and wires the step once it's drawn (`SETUP_WIRES`), by the same ids; a step's
  own words are written in the component and translated as the page is.
- **The tour's card** (`ui/TourCard.svelte`, `ui/tour.js`, `HoardUI.tour`, issue #444): its step, title, words, Try it
  and buttons, drawn with each step by `card(box, model)`; a step's words come as parts (words, a name, a link) from
  `trParts`, so nothing is put in as HTML. The New here notes are `ui/SpotNote.svelte`, by `note(box, model)`.
- **The Tasks window** (`ui/TasksPanel.svelte`, `ui/tasks.js`, `HoardUI.tasks`, issue #444): what's running in each
  lane, what's waiting and what's finished, by `panel(box, model, tr)`; `shared.js` makes the model (`renderTasks`),
  keeps each open log open and scrolled where it was, and adds the background work under it. A file's bar
  (`ui/Transfer.svelte`) and a task's count (`ui/Pace.svelte`) are parts of it, and Downloads' panel keeps each in a box
  of its own with `transfer(box, model)` and `pace(box, model)`, changed in place so the bar slides.
- **A product's details** (`ui/LibraryDetail.svelte`, `ui/DownloadDetail.svelte`, `ui/detail.js`, `HoardUI.detail`,
  issue #444): what each page shows under the details' frame, by `show(detail, "library" | "downloads", model, tr)`.
  Your note (`ui/ProductNote.svelte`), its type and tags (`ui/ProductTags.svelte`) and its sets
  (`ui/ProductSets.svelte`) are the same on both pages. `products.js` still draws the frame (picture, name, store,
  facts, 18+), and each page's `showDetail` makes the model from the same helpers as before, which now return data.

- **Disk space at a glance** (`ui/SpaceOverview.svelte`, `ui/space.js`, `ui/spacefigures.js`, `HoardUI.space`, issues
  #447 and #465): above Disk space's downloads, what takes the room (by file type, store or creator), each drive, what
  could be freed and how the room grew. `downloads.js` (`renderGlance`) gives it the downloads its tiles count, so the
  totals agree. Its charts are Hoard's own (`ui/kit/charts`: ranked bars in HTML, and a step line in SVG), and its tabs
  are shadcn-svelte's parts on Bits UI (`ui/kit/tabs`). `ui/kit/README.md` has their states and the theme colours each
  takes, for later screens to reuse, and what they cost: the bundle grew from 153 KB to about 225 KB. LayerChart was
  tried first and drew the same charts, but it took the bundle to 827 KB. `build_ui.mjs` compiles Bits UI's
  `*.svelte.js` rune modules too, and credits only packages with code in the bundle.

None uses `{@html}` or accepts user text as markup. `node scripts/build_ui.mjs` compiles `ui/main.js` into
`hoard/web/ui.generated.js` and copies the licenses of the bundled runtime packages to `hoard/web/ui.LICENSE.txt`. The
bundle is checked in; Python launches and the Nuitka builds need no Node runtime. Changes to the components require
`npm ci --ignore-scripts` and a rebuild. CI runs the builder with `--check`, including license drift. The parser for
translation keys uses Svelte's syntax tree for `.svelte` sources and Acorn for JavaScript; generated minified code is
not treated as the translation source.

Measured locally on Linux with Node 22, Svelte 5.57.3 and esbuild 0.28.2:

| Cost | Look inside alone | With the pop-ups |
| --- | --- | --- |
| Generated script | 57,407 bytes | 111,855 bytes |
| Gzip script | 21,340 bytes | 39,828 bytes |
| Build/check run | 66–94 ms | about 200–260 ms |
| New runtime dependencies in Python/app installer | None | None |
| Bundled JS runtime packages | Svelte, clsx, esm-env | the same; MIT texts shipped |

The trial's first decision kept Svelte to Look inside until a wider move was measured on the desktop runtimes. With
the apps now built on Tauri (WebView2 on Windows, WebKit on macOS and Linux), the pop-ups moved over as the second
part: about 18 KB compressed on top of the runtime already shipped, for one look and one place for every pop-up's
behaviour (focus, Escape, a click outside, an input method's Enter). `tests/test_dialogs.py` covers them in Chromium,
and holds the pages' scripts to what older WebKit reads (no regular expression lookbehind, which Safari before 16.4
can't parse: the one script the page is made of would stop).
`scripts/ui_engines.py` checks each pop-up's answers and times them in another engine, and the Engines workflow
(`.github/workflows/engines.yml`) runs it on WebKit (macOS, and Linux as WebKitGTK's stand-in) and on Edge, whose
engine is WebView2's, whenever `ui/` or the pages change; each run's summary has its table.

| Engine (where measured) | Bundle read and run, once | A pop-up made and shown (first; middle; 90th percentile) | To its next frame |
| --- | --- | --- | --- |
| Chromium 153 (Playwright's, Linux, this change) | 15.9 ms | 12.3; 2.5; 3.1 ms | 3.9 ms |
| WebKit 26.6 (Playwright's, macOS 15, GitHub's runner) | 9.0 ms | 13.0; 1.0; 2.0 ms | 12.0 ms |
| Edge 156 (WebView2's engine, Windows, GitHub's runner) | 10.5 ms | 13.4; 3.1; 3.8 ms | 7.8 ms |
| WebKit 26.6 (Playwright's, Ubuntu 22.04, as WebKitGTK's stand-in) | 4.0 ms | 15.0; 1.0; 2.0 ms | 214 ms* |

The Engines workflow's first run, on the pull request that brought the pop-ups in; all 11 checks passed in each
engine. WebKit's clock gives whole milliseconds. *Linux's runner has no screen, so its first frame waits on a
stand-in compositor: that time says nothing about a desktop's.
