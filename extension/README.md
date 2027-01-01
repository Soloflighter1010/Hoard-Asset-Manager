# Hoard asset manifest: the browser extension

Make an `asset-manifest.json` for a product you sell, from its own page on Booth, Gumroad, Payhip or itch.io, step
by step, in your own browser. The format is open: [docs/ASSET-MANIFEST.md](../docs/ASSET-MANIFEST.md). It doesn't read
Jinxxy's pages: Jinxxy won't support, allow or endorse Hoard, so the button reads nothing there and the guide says why.

1. Open your product's page on its store, and click Hoard's button in the toolbar.
2. A guide opens beside it, in four steps:
   - **The page:** the store, its page, its name and your name, as read from the page. Check them: stores change
     their pages.
   - **Your files:** choose the folder you ship, or the zip you sell. Only the files' names are read, in your browser.
   - **About it:** its ID (suggested from your name and the product's), its version (from the page or your files'
     names), what kind it is, the avatars it fits and what it needs.
   - **Check and save:** Hoard's own checks (the website maker's `manifest-rules.js`), then save
     `asset-manifest.json` and put it at the top of the folder or zip you sell. The Hoard Ready badge is on Hoard's
     website.

It's in English, Japanese, Korean and Brazilian Portuguese, as your browser is.

## What it may do

Only `activeTab` and `scripting`: it reads the page you click its button on, then, in that tab, and no other page,
ever. It has no access to any site until you click, never runs in the background, and sends nothing anywhere. What it
reads (the store, the product's name and creator, its public page, a version the page mentions) is plain text, passed
to the guide in its own address.

## Installing it

Download it from [Hoard's website](https://hoard.furryup.link/manifest.html#extension), which has the steps for Chrome,
Edge, Brave, Opera, Vivaldi and Firefox. It isn't in the Chrome Web Store or on Firefox's add-ons site.

## Building it

`python3 scripts/build_extension.py` writes `dist/extension/chrome/` and `dist/extension/firefox/`, with a zip of
each, the website maker's rules copied in (`--site` makes the website's downloads, as its deploy does). To try one: Chrome's `chrome://extensions` (Developer mode, Load unpacked),
or Firefox's `about:debugging` (This Firefox, Load Temporary Add-on, its `manifest.json`).

`tests/test_extension.py` checks what it may do, its words in each language, what it reads from each store's page,
the guide from the page to a manifest Hoard reads, and that Chromium loads it.
