# Hoard's design assets in Figma and Canva

Issue #466: the design elements of Hoard's Svelte interface, editable in Figma and Canva, each tied to the code it
matches and to the Hoard version it was made for. This page says what's exchanged automatically, what's done by hand,
and where each source is.

## What's here

| Source | What it is | Made by | Kept current by |
|---|---|---|---|
| `design/tokens.json` | Every theme's colours in light and dark, the kinds of file's colours, the colour-blind store colours, and the two fonts, in the Design Tokens Community Group's format | `scripts/export_design_tokens.py`, from `hoard/themes.py` | `tests/test_design_tokens.py` fails when a colour changes and the file doesn't |
| `design/parts-dark.svg`, `design/parts-light.svg` | The Settings switch (On; Off; Off, with the part it's in; Keyboard focus) and a product tile (Downloaded, new; Copies stacked, a gift; Not downloaded yet; Chosen, archived), in the Hoard theme, Standard style, each on a sheet with its states named. For Figma | `scripts/export_design_parts.py`, which draws them with the pages themselves (below) | `tests/test_design_parts.py` fails when a part, word, font or colour changes and the sheets don't |
| `design/parts.pdf` | The two sheets, a page each, words as text, Hoard's fonts embedded. For Canva | the same | the same |

**How the parts are made.** `scripts/export_design_parts.py` serves the style guide as Hoard does and lays out a sheet
on it: the switch is `ui/Settings.svelte`'s own, mounted as Settings mounts it, and the tiles are the Library's
(`hoard/web/library.html`'s `.slot`). `scripts/design_parts.js` then writes the sheet out as SVG from what the browser
computed: each box a shape with its colours, corners, edges, outline and glow; each line of words a `<text>` in its
font, size and weight; each icon its paths. Each part is a layer named for what it is (Switch, Knob, Picture, Store
spine, Name...). The PDF is the two SVGs printed by the same browser. Drawn this way, the SVG differs from a
screenshot of the page only at anti-aliased edges.

**Versions.** Each source says the Hoard version it was made in: the tokens in `$extensions.hoard.version`, each sheet
in its corner and, with the commit, in its `<metadata>`. Both scripts rewrite their files only when something other
than the version changed, so a new release alone doesn't mark them out of date. Git's history of `design/` holds
each archived revision, with its commit: to reopen one, check out that commit, or a release's tag, and open or import
its files. The Figma file below is Hoard 5.2.2's, drawn at commit `dc1ec70`.

## In Figma

**[Hoard design parts (#466)](https://www.figma.com/design/JMIzGoYpkv6AQapiHPcXBe)**, a page named `Hoard 5.2.2`:

- the two sheets, as drawn (`design/parts-dark.svg` and `parts-light.svg`, imported as they are);
- **Settings switch** and **Product tile**, component sets with two properties: `State` (the four states above) and
  `Mode` (Dark, Light). The sheets hold an instance of each where it was drawn, so a change to a component shows on
  the sheet too;
- the Hoard theme's colours as variables, in two collections, **Hoard theme · Dark** and **Hoard theme · Light**: cave,
  ledge, stone, seam, bone, dust, gold, gold-ink, gold-text, warn, local and the stores' colours. Each shape and word
  in one of them is bound to its variable (178 in all).

**What came across from the SVG by itself:** every shape with its colour and corners; every word as an editable text
layer in Zen Maru Gothic or Dela Gothic One (Figma has both, as Google Fonts); the icons as vectors; the tiles'
rounded clipping as masks; the chosen tile's glow as a layer blur; and the layers' names.

**What was done in Figma after the import** (with Figma's plugin API, through Claude; by hand it's the same steps):

- Body text came in as Zen Maru Gothic **Regular**: Figma reads the SVG's weight 500 that way. Hoard's body text is
  **Medium**, so its 32 text layers were set to Medium.
- The variables were made from `design/tokens.json`'s Hoard theme, and each colour bound to the variable with its
  value (where gold and gold-text are the same colour, in Dark, text took gold-text and shapes gold).
- The states were made components and combined into the two sets. A variant's name can't hold a comma (Figma reads
  one as the start of another property), so the states with one are named with "and" there: `Off with the part it's
  in`, `Downloaded and new`, `Copies stacked and a gift`, `Chosen and archived`.

**Not variables:** the placeholder pictures' colours (made up for the example), the badges' ground (`#14100C` at
78%) and their light text, which Hoard sets the same in every theme, and the masks' black.

**The edit, checked:** the On switch's label was changed from "Local" to "Local files" in its component, and Dark's
`gold` from `#F0B429` to `#3B82F6`. Read back from the sheet: its instance said "Local files", and the shape bound to
gold showed `#3B82F6`. On the sheet, the On and Keyboard focus switches and the focus ring turned blue, while "Turn on
Wishlists first." stayed gold, as it's gold-text. Both were then put back.

**Limits found:**

- Figma's Starter plan allows one mode in a variable collection, hence the two collections. On a paid plan, one
  collection with Dark and Light as modes lets a frame switch between them.
- Only the Hoard theme was brought in. The other themes are in `design/tokens.json`, for a tokens import plugin that
  reads the Design Tokens format (groups are `color/<theme>/<mode>/<name>`).
- Figma's plugin API can't name a version in the file's history. To mark a revision there, name one by hand: File,
  Save to version history, with the Hoard version and commit.
- Zen Maru Gothic has no "×", so the tile's "×2" badge falls back to another font, in Hoard as in Figma.

## In Canva

**Not yet in a design.** `design/parts.pdf` is uploaded to the Canva account Claude is connected to (Uploads,
`parts.pdf`), but Canva's tools for Claude can't open an uploaded PDF as a design. They can import a PDF only from a
public address, and the file isn't published anywhere for that. Their design maker drew a new design *from* it
instead: different words, colours and fonts. That design, **Hoard design parts (Hoard 5.2.2)**, isn't Hoard's parts
and should be deleted.

By hand, in Canva:

1. Open **Projects** and select `parts.pdf`, which opens it as a design. If it isn't in Uploads, upload
   `design/parts.pdf` first. Name the design for the Hoard version, as `Hoard design parts (Hoard 5.2.2, dc1ec70)`.
2. Check the fonts: Canva swaps a font it doesn't have for a similar one. Zen Maru Gothic and Dela Gothic One are
   Google Fonts, so they may be kept; if not, choose them in the toolbar.
3. Change a label, such as "Local", and the colour of a switch's track, then record here what was editable and what
   came in as a picture. The tile's initials and the "×2" badge print as shapes in the PDF, so expect those to be
   pictures.
4. Record the design's link here.

**Colours and fonts:** a brand kit holds them: the colours from `design/tokens.json` and the two fonts. Brand kits
are made in Canva itself; Claude can only read them (the account has none yet).

## What's exchanged automatically, and what isn't

| From | To | How |
|---|---|---|
| `hoard/themes.py` | `design/tokens.json` | `python3 scripts/export_design_tokens.py`; the test says when it's due |
| The switch and the tile, as the pages draw them | `design/parts-*.svg`, `design/parts.pdf` | `python3 scripts/export_design_parts.py` (needs Playwright's Chromium); the test says when it's due |
| `design/parts-*.svg` | Figma | importing the SVG: shapes, words, fonts and layers come across; weights and variables are set after |
| `design/tokens.json` | Figma variables | by a tokens import plugin, or as described above |
| `design/parts.pdf` | Canva | by hand, from Projects (above) |
| Figma or Canva | Hoard | by hand only: the Svelte component, the page's styles and `hoard/themes.py` |
