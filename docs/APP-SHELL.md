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
- **Projects' list, a project's details and its page** (`ui/ProjectItems.svelte`, `ui/ProjectDetail.svelte`, `ui/projects.js`,
  `HoardUI.projects`, issue #444): each project as a row or a tile (with `ui/ProjectChips.svelte` for its kind and Unity
  and `ui/ProjectUpdates.svelte` for its updates), each folder's tile among them (`ui/FolderTile.svelte`, issue #424: single wide, a folder in
  Hoard's gold with its first projects' tiles tucked into it, its name and how many it holds), the folders' sidebar
  (`ui/ProjectFolders.svelte`, issue #437), and the details beside the list, with the project's picture
  (`ui/ProjectPicture.svelte`), and a project's own page (`ui/ProjectPage.svelte`: its buttons, how it keeps itself up to
  date, its tabs and its Packages tab), Add packages, a project's tab or New project's page (`ui/ProjectAddList.svelte`), and its Source control tab
  (`ui/ProjectGit.svelte`), From your library and what Hoard for Unity found, as the library's tiles with the credits
  (`ui/ProjectTiles.svelte`, `ui/ProjectReport.svelte`, drawn into the page's `.pj-part`), Projects' tabs (`ui/ProjectTabs.svelte`), what's above the list and the projects opened with Hoard for Unity that
  aren't on it (`ui/ProjectListTop.svelte`, `ui/ProjectUnlisted.svelte`), and
  Repositories, Unity and folders, Logs, Backups and New project (`ui/ProjectRepos.svelte`, `ui/ProjectSettings.svelte`, `ui/ProjectLogs.svelte`, `ui/ProjectBackups.svelte`,
  `ui/ProjectNew.svelte`, with its library tiles (`ui/ProjectTiles.svelte`, `projects.picks`), the packages they need
  (`ui/ProjectSuggest.svelte`, `projects.suggest`) and each ticked package's version (`ui/ProjectVerPick.svelte`,
  `projects.verPick`)), what Projects' own lane is doing (`ui/ProjectJob.svelte`, `projects.job`), and the log's rows
  (`ui/ProjectLogRows.svelte`, `projects.logRows`). The view around them is `ui/ProjectFrame.svelte` (`projects.frame`,
  and `projects.part` for a project's tab its page doesn't draw): `shared.js`'s views give it a list of pieces, with a
  place for each part, and make the parts' models (`pjList`, `pjDetail`); `projects.items`, `projects.sidebar`, `projects.detail`, `projects.page`, `projects.add`, `projects.git`, `projects.tabs`, `projects.top`, `projects.unlisted` and `projects.screen(box, model, tr)` put them in
  their places, letting go of the ones drawn before, and `projects.about(data, error)` gives the details what
  `/api/vpm/about` read without drawing the rest again (a tag being typed stays). They keep the ids, classes and data
  Projects' clicks, drags and Find read from them.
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
