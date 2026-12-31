# The open asset manifest (version 1)

An asset's creator says what it is in one small file, `asset-manifest.json`, at the top of the folder or zip they
sell. Hoard reads it when you add the asset to **Local**, and any other tool can read the same file. It's the
creator's own description of their asset: nothing in it comes from a store, a buyer or an account.

- Its shape: [schemas/asset-manifest-v1.schema.json](schemas/asset-manifest-v1.schema.json) (JSON Schema 2020-12).
- Make one: [hoard.furryup.link/manifest.html](https://hoard.furryup.link/manifest.html), in your browser, and try it in
  Hoard's demo before you ship it.
- See one: Hoard's example product, [examples/hoard-mascot-sticker](../examples/hoard-mascot-sticker) (its zip is on the
  maker's page, made by `scripts/example_product.py`).
- Check one: `hoard-server manifest <file, folder or zip>` (from source, `python -m hoard manifest ...`).
- Hoard's reader: [hoard/asset_manifest.py](../hoard/asset_manifest.py).

## An example

```json
{
  "schema_version": 1,
  "asset_id": "example-creator.cyberpunk-jacket",
  "name": "Cyberpunk Jacket",
  "creator": "Example Creator",
  "version": "2.4.0",
  "category": "Clothing",
  "compatible_avatars": ["Novabeast", "Rexouium"],
  "store_links": {"booth": "https://booth.pm/en/items/1234567"},
  "dependencies": ["Poiyomi Toon Shader"],
  "thumbnail": "preview.png",
  "files": ["CyberpunkJacket.unitypackage"]
}
```

## Where it goes

- In a folder, at its top: `Cyberpunk Jacket/asset-manifest.json`.
- In a zip, at its top, or at the top of the zip's one folder (`jacket.zip` holding `Cyberpunk Jacket/...`). What
  a system adds to a zip it makes (macOS Finder's `__MACOSX/` and `.DS_Store`, Windows's `Thumbs.db`) is never counted
  as the asset's.
- A zip's file names are best saved as UTF-8 (7-Zip and macOS Finder do): names saved in another encoding, as some
  older tools write Japanese names, are read as zips' old encoding (cp437), so a manifest can't name them.
- Every path in it is from that same place.

## Fields

| Field | Required | What it is |
|---|---|---|
| `schema_version` | yes | `1`. A later version of the format changes this number; a reader skips a version it doesn't know. |
| `asset_id` | yes | The asset's own ID, the same in every version of it. Lower case letters, digits and `-`, in two or more parts joined by dots: yours first, then the asset's (`example-creator.cyberpunk-jacket`). At most 120 characters. |
| `name` | yes | Its name, as on its product page. At most 300 characters. |
| `creator` | yes | Your name as a creator. At most 200 characters. |
| `version` | yes | This version: letters, digits, `.`, `+` and `-`, starting and ending with a letter or digit (`2.4.0`, `1.0-beta.2`). At most 40 characters. |
| `category` | no | What it is: one of `Avatar`, `Clothing`, `Accessory`, `Hair`, `Texture`, `Shader`, `Gimmick`, `Script`, `Tool`, `Animation`, `World`, `Other`. |
| `compatible_avatars` | no | The avatars it fits, by name: at most 50, each at most 100 characters. |
| `store_links` | no | Its public product pages, by store: `booth`, `gumroad`, `payhip`, `itch`, `jinxxy`. Each an `https` address of a product's own page on that store (or of its creator's shop). No other store is named. Hoard keeps them as links to open and never reads them by itself; a Jinxxy page not even when asked (Hoard no longer reaches Jinxxy). |
| `dependencies` | no | What it needs that it doesn't include (a shader, a tool, another asset), by name: at most 30, each at most 200 characters. |
| `thumbnail` | no | A PNG, JPEG, WebP or GIF picture of it, by its path in the asset. |
| `files` | yes | The files it ships, by their paths in the asset: 1 to 500. |
| `generator` | no | Set only by a tool that wrote the manifest itself, from somewhere other than the creator: its name and version (Hoard writes `Hoard 5.3.0`, from a store page). A creator leaves it out. At most 100 characters. |

No other field is allowed in version 1, so a typing mistake is caught rather than ignored.

## What a reader checks, beyond the shape

- **Plain text.** `name`, `creator`, each avatar and each dependency have no control characters and no invisible
  formatting characters (right-to-left overrides, zero-width spaces: they can make a name look like another), no
  spaces at their ends and none in runs. No name is given twice in a list. No JSON member is given twice.
- **Plain paths.** Every path in `files` and `thumbnail` is relative and written with `/`: no `..`, `.` or empty
  parts, no drive letter, no `:` and none of `<>"\|?*`. `files` doesn't list a file twice (letter case aside), nor
  `asset-manifest.json` itself.
- **What's there.** Every file listed, and the thumbnail, is in the folder or zip (letter case aside, as Windows and
  macOS compare names). A zip is read without extracting it: only the manifest, at most 64 KB of it.
- **Public pages only.** Each store link is a product's public page on that store's own website, never a page of a
  buyer's own: not a Gumroad download page (`gumroad.com/d/...`), a library or an itch.io download page. A link's query and anything after `#` are dropped.

A manifest that fails any check isn't used at all, and the reader says why. One larger than 64 KB isn't read.

## What never goes in one

No buyer's details, no download links, no license keys, nothing that proves someone bought the asset, and nothing
private of the creator's. The manifest ships with the asset, to everyone who gets it.

## What Hoard does with one

Hoard reads a manifest on this computer only. **It never fetches a store link from one**, nor its page, nor its
picture: links are kept for you to open, as a Local product's page on a store is.

When you add a folder or zip to **Local** and it has a manifest that checks out:

- its `name` and `creator` are the product's, unless you typed your own;
- its first store link (in the order Booth, Gumroad, Payhip, itch.io) is the product's page on a store,
  unless you gave one;
- its `category` and `compatible_avatars` are suggested tags, as a store's own tags are;
- its `compatible_avatars` are its note, unless you wrote one (the page says *For Novabeast, Rexouium.*);
- its `thumbnail` is its tile's picture (a copy, in Hoard's own folder), unless you chose one;
- its `asset_id`, `version`, `thumbnail` and `dependencies` are kept with the product's record (`from_manifest` in
  Local's `_manifest.json`), for keeping track of versions.

A manifest that doesn't check out is left aside: the product is added as if it had none, and Hoard's log says why.

In its details (Downloads, Local), such a product shows **Hoard ready**, with the version its creator gives and what
it needs (*Described by its creator: version 2.4.0. Needs Poiyomi Toon Shader.*). One a tool wrote (`generator`) says
so instead (*Described by Hoard 5.3.0 from its store page: version 2.4.*).

## Across your library

Hoard reads the manifest at the top of every download too (one its creator shipped, or the one Hoard writes
beside it, or, for a download that's one zip, the creator's inside it), and uses what creators say there:

- **What it needs, from your downloads.** Each of a product's `dependencies` is looked for among your downloads,
  by name (*Poiyomi Toon Shader* is *Poiyomi Toon Shader 9.0*): its details say *in your downloads (Booth)*, with
  **View**, or *not in your downloads*. Only your own downloads are looked in; nothing is fetched.
- **The same asset on two stores.** Products whose creators' manifests give the same `asset_id` are the same asset,
  whatever each store calls it (a Japanese name on Booth, an English one on Gumroad): each says *You also have this
  from…*, as a copy found by its name does. The IDs Hoard writes (`booth.1234567`) are never matched.
- **The schema at its address.** `https://hoard.furryup.link/schemas/asset-manifest-v1.schema.json`, the schema's
  `$id`, is on Hoard's website, for any tool to check a manifest against.

The **Hoard ready** chip is for a creator's manifest (and, on your own Local products, the one that came with the
files): the ones Hoard writes beside downloads are its record of them, and aren't shown as the creator's.

## Making one in Hoard

**Menu** › **Make an asset manifest…** makes one for a folder you choose (the folder you ship, or the one you'll zip),
and **Asset manifest…** in a product's details makes or changes the one in that product's folder. Hoard reads the
folder's files and the manifest already there, starts from it (or from the product's details), checks what you type
as it reads any manifest, and saves `asset-manifest.json` at the folder's top. It asks before replacing one you or the
creator wrote; one Hoard wrote is simply replaced, and once you save it, it's yours, so Hoard never writes over it.
One a store's product came with is one of its files, so Hoard leaves it as it is. A Local product listed where it is
(not copied in) is never changed either: choose **Make an asset manifest…** and its folder to save one there yourself.
One you save for a Local product makes it Hoard ready, as one it was added with does. Moving a product to another
library folder takes the one you saved with it.
The maker is `ui/ManifestMaker.svelte`; `hoard/api/manifest.py` reads, checks and saves.

## The website's maker, and trying it in the demo

[The maker](https://hoard.furryup.link/manifest.html) goes in four steps. **Your files**: the folder or zip you sell
(read by name in your browser: its file list, its picture, a version in its file names, and the manifest already in
it, if there is one), or a manifest you have, to check or change; or **Start from the example**, Hoard's example
product's. **About it**: its name, creator, ID, version and the rest. **Check and save**: Hoard's own checks
(`site/manifest-rules.js`), with a file it lists that isn't in what you chose said too, and where to put the file.
**Try it in Hoard**: Hoard's demo opens with your product in **Local**, shown as a buyer's Hoard shows it from your
manifest: its name, creator and picture, Hoard ready, version, and its store page kept as a link. What the maker made
(the manifest, the names of the files beside it, and its picture) is handed to the demo in the browser's own storage,
read once and taken away; nothing is sent anywhere, and it's gone when you leave the demo.

In the demo, **Add your own** in Local does the same with a folder, a zip or an `asset-manifest.json` you choose or
drop (read in your browser by `site/manifest-zip.js`, as Hoard reads a zip: its top, or its one top folder). One whose
manifest doesn't check out says why, and can be seen as Hoard adds it without one. Local starts with the example
product in it.

## The browser extension

For a creator on their own product page: `extension/` (Chrome and Firefox, in English, Japanese, Korean and Brazilian Portuguese) reads the
page you click its button on (the store, the product's name, your name, its public page, a version it mentions) and
opens a guide: your files (a folder or a zip, read by name in your browser), what it is, then Hoard's own checks
(`site/manifest-rules.js` and `site/manifest-zip.js`, shared with the website's maker and the demo) and saving the
file. It may only read the tab you click on, then, and sends nothing anywhere. Get it, and how to install it, on
[the maker's page](https://hoard.furryup.link/manifest.html#extension); `extension/README.md` says how to build it.

## The manifests Hoard writes beside your downloads

For the stores Hoard still reads (Booth, Gumroad, Payhip, itch.io), each product Hoard downloads gets an
`asset-manifest.json` at the top of its folder, beside the `asset.json` and `_thumbnail` Hoard keeps there. If a store
can't be reached one day (as Jinxxy can't, since 5.2.1), the folder still says what it is, and any tool that reads the
format can use it.

- It's written from what Hoard knows: the product's name and creator, its public store page, its picture
  (`_thumbnail`, when it's one a manifest can name) and its files. Its `asset_id` is the store and the store's id for it (`booth.1234567`).
- Its `version` is the highest version in its files' names (`Jacket_v2.4.unitypackage`: `2.4`), else the day its
  newest file was downloaded (`2026.12.3`).
- Its `category` is the product type you gave it, if you did. Hoard's own guess from its name isn't written.
- It says `generator: "Hoard <version>"`, so no one takes it for the creator's.
- It's never written over a manifest the creator shipped with the files, or one you wrote, and none is written for a
  download that's one zip with its creator's manifest inside. It's written again when the
  catalog is (after a download, a check, or a change to your tags), and only when what it says changed.
- Deleting a product's files in Hoard deletes it with them; moving a product to another library folder writes it
  there. Jinxxy's products and your own (Local) don't get one.

## The Hoard Ready badge

A creator whose product carries an `asset-manifest.json` that checks out may show this badge on its product page:

![Hoard Ready](../site/img/hoard-ready.png)

- Get it from [the manifest maker](https://hoard.furryup.link/manifest.html) once your manifest checks out, as a PNG
  (776 x 160, for stores that take only pictures) or an SVG, on dark or light:
  [hoard-ready.png](../site/img/hoard-ready.png), [hoard-ready-light.png](../site/img/hoard-ready-light.png),
  [hoard-ready.svg](../site/img/hoard-ready.svg), [hoard-ready-light.svg](../site/img/hoard-ready-light.svg).
- Or show it with Markdown (a README, or a store page that takes Markdown): the maker gives it to copy, on dark or
  light. It shows the SVG from Hoard's website, linked to it:

  ```markdown
  [![Hoard Ready: this asset comes with an asset-manifest.json Hoard reads](https://hoard.furryup.link/img/hoard-ready.svg)](https://hoard.furryup.link/)
  ```

  The website's hosts (GitHub Pages, through Cloudflare) then see the IP address of whoever views the page, as with
  any picture from another site. To keep it all on your own page, save the badge and use your copy's address.
- Only for a product whose files carry a manifest that checks out (the maker, or `hoard-server manifest`). Take it
  off if a version ships without one.
- It says Hoard reads the manifest as the creator describes the asset. It isn't Hoard vouching for the product, nor
  any store.
- Its words for people who can't see it: "Hoard Ready: this asset comes with an asset-manifest.json Hoard reads".

It's drawn in code from Hoard's logo ([scripts/make_ready_badge.py](../scripts/make_ready_badge.py)); the SVGs carry
the font they use (Dela Gothic One, SIL Open Font License), so they look the same anywhere.
