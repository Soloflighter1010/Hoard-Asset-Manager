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
- Figma's plugin API can't name a version in the file's history, so each revision is named by hand: **Save to Version
  History** (Ctrl+Alt+S, or ⌘⌥S on a Mac), titled with the Hoard version and commit. The parts as drawn in Hoard 5.2.2
  are the named version **Hoard 5.2.2 (dc1ec70)**; reopen it from **Show Version History** (the arrow by the file's
  name). The Starter plan shows only the last 30 days of history, so after that `design/parts-*.svg` at the same
  commit is the archive: importing them rebuilds the sheets.
- Zen Maru Gothic has no "×", so the tile's "×2" badge falls back to another font, in Hoard as in Figma.

## In Canva

**Design:** [Hoard design parts (Hoard 5.2.2, dc1ec70)](https://www.canva.com/d/kNw2lEoLkPjhZRR), opened in Canva
from `design/parts.pdf`. It has two pages, dark and light, the same size as the sheets.

**How it got there.** Canva's tools for Claude can't make it: they hand Canva a file only for its design maker to work
from, and that file never shows up in Uploads or Projects. They import a PDF only from a public address, and only one
that wasn't generated. So the PDF was uploaded and opened by hand, from **Projects**. An earlier try made a design from
the PDF with the design maker instead. That design had different words, colours and
fonts, so it was deleted.

**What came across:**

- **Words:** every word is its own text box and can be edited. That covers the headings, the Svelte references, the
  state names, the switches' labels and hints, the tiles' names, stores, badges and initials, and the "×2". Each box
  keeps its size, weight and colour from the theme. "Turn on Wishlists first." is a gold run inside its hint.
- **Fonts:** there are two, one for the headings and initials and one for everything else, matching Dela Gothic One and
  Zen Maru Gothic. Canva's 500 weight reads as "medium".
- **Shapes:** these are not editable. The page, the cards, the switch tracks and knobs, the tiles and their stripes
  came in as one picture per page. The chosen tile's glow and its corner are two more pictures. A switch's colour
  can't be changed in Canva; it needs a new PDF.
- **No theme colours:** a colour is set on each text box, not shared, so changing the theme's gold means changing
  every box that uses it.

**The edit check** (10 December 2026, on page 1, in a draft that was then discarded, so the design stays the same as
Hoard's):

- The label "Local" changed to "Local files" and read back as "Local files". Its box grew to fit and nothing moved.
- The chosen tile's name, "Shader Pack", went from the theme's gold (#F0B429) to #3B82F6 and read back as #3b82f6.
  The tile's gold border and glow stayed gold, because they're in the picture.

**Making it again** after the switch or a tile changes: run `scripts/export_design_parts.py`. Upload the new
`design/parts.pdf`, open it from **Projects**, and name it for the new version and commit. Keep the old design: it's
the parts as they were in that version.

**Colours and fonts:** a Brand Kit can hold the colours from `design/tokens.json` and the two fonts. Brand Kits are
made in Canva itself; Claude can only list them. The account's Brand Kits are for other brands. Pro can choose
Canva's fonts for a Brand Kit but not upload new ones.

## What's exchanged automatically, and what isn't

| From | To | How |
|---|---|---|
| `hoard/themes.py` | `design/tokens.json` | `python3 scripts/export_design_tokens.py`; the test says when it's due |
| The switch and the tile, as the pages draw them | `design/parts-*.svg`, `design/parts.pdf` | `python3 scripts/export_design_parts.py` (needs Playwright's Chromium); the test says when it's due |
| `design/parts-*.svg` | Figma | importing the SVG: shapes, words, fonts and layers come across; weights and variables are set after |
| `design/tokens.json` | Figma variables | by a tokens import plugin, or as described above |
| `design/parts.pdf` | Canva | uploaded and opened by hand, from Projects: the words are editable text, the shapes are pictures |
| Figma or Canva | Hoard | by hand only: the Svelte component, the page's styles and `hoard/themes.py` |
