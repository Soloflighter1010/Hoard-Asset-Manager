# The website's Svelte parts

Hoard's website (`site/`, deployed to GitHub Pages by `.github/workflows/build-listing.yml`) draws its pages' working
parts in Svelte, as Hoard 6's own pages do (`ui/`, issue #444). Each page keeps its address, its `<script>` and its
words; what its script draws is written here, and built into the file the page has always loaded:

| Page | Its script | Built from |
|---|---|---|
| Every page, and the docs | `site/site.js` | `site.js`: Toast, Latest, DocSearch, Lightbox and Confetti |
| `set.html` | `site/set.js` | `set.js`: SetPage, SetView, SetMaker and Picture, with `set-core.js`'s checks |
| `manifest.html` | `site/manifest.js` | `manifest.js`: ManifestPage |
| `theme-builder.html` | `site/theme-builder.js` | `theme-builder.js`: ThemeBuilder and ThemePreview |
| `stats.html` | `site/stats.js` | `stats.js`: StatsPage, StatsTrend, StatsRows, StatsMonths and StatsTip, with `stats-core.js`'s sums |

Each of them but `stats.js` (whose page loads `site.js` too) also has Hoard's mascot, from `mascots.js`: on the heap at the
top of the front page (HeapMascot), and going along with you (Companion) until you send it away (MascotSwitch, in the footer).
What it does, and when, is in `mascot-core.js` and `mind.svelte.js`. Its drawing and poses are the app's own: the build takes them
from `hoard/web/mascot.js` and `hoard/web/mascot.css`, and writes `site/mascot.css`. When your computer asks for less motion
it only stands on the front page, still.

Build them after a change, and check them in with it:

```sh
npm ci --ignore-scripts
node scripts/build_site_ui.mjs          # writes site/*.js, site/mascot.css and site/site-ui.LICENSE.txt
node scripts/build_site_ui.mjs --check  # what Check (CI) and the deploy run: fails if anything is stale
```

As with the app's bundle, what's built is checked in, so the site needs no Node step to be served, and Check fails a
change whose built scripts don't match its sources.

What stays a plain script, loaded before the page's own: `site-theme.js` (in every page's head, so a page is drawn in
your theme from the start), the theme builder's `theme-presets.js` (written from `hoard/themes.py`), `theme-core.js` and
`theme-link.js`, and the manifest maker's `manifest-rules.js` and `manifest-zip.js` (the browser extension and Try Hoard
carry copies). The pages' words, bars and footers are still written into each page's HTML (`scripts/site_chrome.py`),
so the site reads the same to search engines, and without JavaScript.

What the scripts draw is translated on a page in another language: see `say.js` and `scripts/site_translations.py`.

Every value a page shows from a link, a file or GitHub is shown as text: no `{@html}`, and no `innerHTML` in the
sources, but for the mascot's own drawing, which takes nothing from any of them (the tests check). Each function says what it's for in a comment above it.
