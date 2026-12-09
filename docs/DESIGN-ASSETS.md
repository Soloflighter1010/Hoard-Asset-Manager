# Hoard's design assets in Figma and Canva

Issue #466: the design elements of Hoard's Svelte interface, editable in Figma and Canva, each tied to the code it
matches and to the Hoard version it was made for. This page says what's exchanged automatically, what's done by hand,
and where each source is.

## What's here

| Source | What it is | Made by | Kept current by |
|---|---|---|---|
| `design/tokens.json` | Every theme's colours in light and dark, the kinds of file's colours, the colour-blind store colours, and the two fonts, in the Design Tokens Community Group's format | `scripts/export_design_tokens.py`, from `hoard/themes.py` | `tests/test_design_tokens.py` fails when a colour changes and the file doesn't |

The tokens carry the Hoard version their colours last changed in (`$extensions.hoard.version`). Git's history of
`design/` holds each archived revision, with its commit: to reopen one, check out that commit, or a release's tag.

## Into Figma

- **Colours and fonts:** import `design/tokens.json` with a tokens import that reads the Design Tokens format, as
  variables. Groups are `color/<theme>/<mode>/<name>`, so each theme and mode is a set of its own. The fonts, Dela
  Gothic One and Zen Maru Gothic, are Google Fonts, so Figma has both.
- **Components** (next): the Settings switch and a product tile, each in its states, in light and dark, as SVG made
  from the components themselves. Figma keeps an SVG's text as text and its shapes as shapes, so a label or a colour
  can be changed there.

## Into Canva

- **Colours and fonts:** a brand kit, with the colours from `design/tokens.json` and the two fonts.
- **Components** (next): the same two, as PDF, which Canva imports with its text editable.

## Done by hand, and next

The Figma and Canva steps need those tools connected to Claude (claude.ai, Settings, Connectors), in a session that
starts after they're connected. With them:

1. Make the two components' SVG and PDF from the live components (their sizes, colours and fonts as the page
   computes them), stamped with the Hoard version, in `design/`.
2. Import them, and the tokens, into a Figma file and a Canva design, and record each one's link here, with the Hoard
   version it shows.
3. Change a label and a theme colour in each tool, read the change back, and note here what came across and what had
   to be redone by hand.

Until then, a colour changed in `hoard/themes.py` reaches the designs only through a new `design/tokens.json`; a
design changed in Figma or Canva reaches Hoard only by hand, in the Svelte component and `hoard/themes.py`.
