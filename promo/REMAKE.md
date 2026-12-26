# Remaking the videos and promo materials

Everything here is made in code from Hoard's own screens, with the products in `promo/products` (the maintainer's
own, credited on the website's credits page): no diffusion, no made-up product pictures. This is what's stale since
the last Media run, what remakes each piece, and the order to do it in.

## Before a run

- [x] **The products.** They aren't in the repository: the Media workflow downloads a zip of `promo/products` from
      the address in the `PROMO_PRODUCTS_URL` secret (`scripts/promo_products.py` checks it), and stops at once
      without it. The zip is the 19 products the 5.3.1 posters show (their pictures at most 1024 pixels), all on the
      credits page.
- [x] **A new release each run.** The first media release can't change once published (no release here can), so
      each run makes `media-<date>`; the website takes the newest one's videos, and runs again when Media finishes.
- [x] **The Heap's boxes.** Jinxxy's box left the logo with Jinxxy's support: the Heap is Gumroad and Payhip under
      the gold, then Booth, itch.io and Projects (`hoard/heap.py`). The logo files, icons, installer art, banners,
      press kit and social cards are drawn again; the films' intro pops up four stores' chips, says "Four stores", and
      its glows and the stills' have no Jinxxy cyan. The films, thumbnails and posters themselves are made again by
      the next Media run.
- [ ] **What's released.** Films show only what's in a release: the asset manifest (#485), Hoard Ready and the
      browser extension (#489) came with 6.0.0 beta 4; their scenes (below) can be written once 6.0.0 is out.
- [x] **The mascot** (#637) is in every scene, on every thumbnail and on every poster, and the press kit has a GIF of
      each of six poses. The store covers, made from the English posters, have it with the next ones made.
- [x] **The colour themes** the long promo counts: 15, and your own (it said eleven).
- [x] **Hoard for Blender** (#751) has a scene in the long promo, with the website's picture of it, taken again with 0.6.0's panel.
- [x] **Share a set as a link** pointed at the tabs: the button was scrolled under the bar. The slimmer sets page (#654)
      has it in view, and a thing that's under something else is said as the screenshots are taken.

## What's stale

| Piece | Made by | Stale since | What changes |
|---|---|---|---|
| `promo-short`, `promo-long` (en, ja, ko; landscape, portrait) | `promo/build.py`, `promo/films/` | 5.2.1 | Jinxxy is no longer a store Hoard reads (`promo-long`'s Library scene said so: fixed). The Heap has no Jinxxy box, the intro says "Four stores", and the end card's fine print no longer names Jinxxy (fixed). The screens show 5.2's look: Settings as cards, the Svelte pop-ups. |
| 9 help films | `promo/build.py` | 5.2.0 | The screens they film; their words still match the wiki. |
| Thumbnails, posters | `promo/thumbs.py`, `promo/posters.py` | with the films | Drawn from the same screens; the Heap, the stores' chips and the fine print without Jinxxy. |
| Website screenshots (`site/img/*-dark/light*.webp`) | `scripts/screenshots.py` | 5.2.1 | With no Jinxxy product, the screenshots' settings turn Jinxxy off, so Stores doesn't show it (fixed); the screenshots' sync task no longer lists Jinxxy (fixed). |
| Press kit (`site/img/press/`, its zip) | `scripts/make_press_kit.py`, `scripts/build_press_kit.py` | up to date | Drawn again with the Heap without Jinxxy; the zip is made when the site is built. |
| Banners (`brand/banners/`) | `scripts/make_banners.py` | up to date | Drawn again with the Heap without Jinxxy. |
| Social cards (`site/img/social*.jpg`) | `scripts/make_social_cards.py` | up to date | Drawn again with the Heap without Jinxxy. |
| Hoard Ready badge (`site/img/hoard-ready*`) | `scripts/make_ready_badge.py` (draft #485) | new | Drawn already; comes with the manifest. |

## New scenes, once 6.0.0 is out

- **Asset manifests:** a Local product added from a folder with one (Add to Local's preview, the Hoard ready chip),
  the manifest Hoard writes beside each download, and the maker (Menu › Make an asset manifest…).
- **For creators:** the website's maker, the Hoard Ready badge, and the browser extension's guide.
- **Bring back from a backup…** (5.2.2), in the help films: a store's list put back, with its pictures.

## A dry run

`scripts/screenshots.py` can be run with any folder of pictures to check the pipeline before the real one: its
screens, and the regions the films point at (`promo/regions.json`), each found again in every language. A run with
stand-in pictures (never committed or published) found:

- **Stores outgrew its screenshot.** Jinxxy's explanation and a "No successful read recorded yet." line under each
  store pushed **Refresh all stores** and **Quick refresh** (the regions `all` and `quick`, which `promo-long` points
  at) out of view. The screenshots' library now records each store's last read, as a library in use shows.
- **Sets need matching products.** The sample sets (`SETS` in `scripts/screenshots.py`) are made from products whose
  names contain the words listed there; with none of them in the products folder, there are no sets to photograph and
  the run stops. Keep those products in `promo/products`, or change `SETS` to products that are.
- **Booth needs four products.** The screenshots' sample updates, the stopped download and the Booth-only screens
  use the first four Booth products; with fewer, the run now stops at once and says so (it stopped with an
  IndexError partway through).
- **The Library's Files button had moved.** **Pick files…** is folded away since #401, so the run clicked something
  hidden and waited forever; it now waits for the file list itself.

With those fixed, the run makes every screenshot (48 for one theme). Two regions still came out empty with stand-in
pictures, and neither is used by a film: the same picture on every product made Hoard treat them as copies of each
other, so the Library's first tile was a stack (which opens its copies, not its details) and a download's details
said "You also have this again" above its files, pushing **Look inside** below the fold. Real pictures don't do
this; if a run with them still reports `library-details` or `downloads-details`, look there first.

## The posters for 5.3.1

A run with the maintainer's own products, for the posters, found what had changed since the last Media run:

- **Mix and match is Svelte now (#440).** The run set a page variable that's gone; it unticks the dialog's own
  **Only what shares a tag with the avatar** instead.
- **Tags have no kinds (#440).** Tags named in `KINDS` now set their products' type, which Mix and match picks by,
  as Hoard would guess it (a hat, glasses or wings: an accessory).
- **A wishlist card has more under its price:** **New deal** and **Target** (#457, #472). A region can be a list of
  selectors in one card (`{"in": ..., "parts": [...]}`), ringed together, so `cheaper` takes the price, the old price,
  New deal and Target (it cut across them); a part the card hasn't is said, as a region that shows nothing is.
- **The Japanese Sync poster's title takes two lines,** so its lens had no clear spot at the three sizes it tried; a
  fourth, smaller one is tried only then. Every other poster is drawn as before.
- **With no Jinxxy product, Jinxxy is off** in the screenshots' settings, so Stores doesn't show its row (it showed
  through on the Sync posters).

`downloads-details` still says nothing shows for `inside` (and, in Japanese, `file`) with real products: **Look
inside** is below the fold there. No film or poster uses that screen; the films use `downloads-files`, scrolled to it.
