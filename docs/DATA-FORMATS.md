# Data formats

The machine-readable contracts live in [`schemas/`](schemas/):
[`catalog` version 3](schemas/catalog-v3.schema.json),
[`catalog` version 4](schemas/catalog-v4.schema.json),
[`asset` version 3](schemas/asset-v3.schema.json), and
[`tags` version 3](schemas/tags-v3.schema.json).
The asset tables below describe [`entry-v4.schema.json`](schemas/entry-v4.schema.json).
The Python writer checks these schemas before exporting; the C# reader and Python
writer are tested against the same [`examples.json`](schemas/examples.json).
Store-link checks, clean text, and paths resolving inside their folders remain
additional semantic checks. A schema cannot establish that a path is safe on disk.

After changing a schema, run `python scripts/build_schemas.py` to update the bundled
copy used by installed apps. `tests/test_schemas.py` rejects an out-of-date bundle,
an unrecognized schema rule, or a field missing from the reader. Keep each existing
schema version available when introducing a new format version.

Hoard writes three files in your downloads folder that other programs (a Unity plugin, scripts, spreadsheets) are
welcome to read. This page says what's in them and what they promise, so readers can rely on it.

## What every file promises

These hold for `catalog.json`, `tags.json` and every `asset.json`. The downloader checks each entry
against them (`validate_catalog_entry`) before writing, and leaves out any entry that fails:

- **Text is clean.** Names, creators and variants contain no control characters and no invisible
  formatting characters (such as right-to-left overrides or zero-width spaces), use single spaces, and
  are at most 300 characters (creators 200).
- **Paths are plain and relative.** `folder` and every entry in `files` use `/`, never start with `/`,
  and have no `..`, `.` or empty parts, no drive letters, no `:` and none of `<>"\|?*`. `folder` is
  relative to the download folder; `files` are relative to `folder`.
- **Links lead to the store.** `url` is `null` or an `https://` address on the asset's own store: `booth.pm`,
  `gumroad.com`, `jinxxy.com`, `payhip.com` or `itch.io`, or a subdomain of it (such as a Booth shop's
  `<shop>.booth.pm`, or an itch.io creator's `<creator>.itch.io`),
  with no user name, password or port. These links are for people to open; Hoard never downloads from them.
- **They're sealed.** Each file carries an `integrity` field (below), so an edit made by any other program
  is detectable.
- **Tags follow the tag rules.** Lower case; letters, marks and digits in any script, plus space and
  `- _ . + & '`; at most 40 characters; never `constructor`, `prototype` or `__proto__`.
- **Files are complete.** Each file is written to a temporary file and swapped in, so a reader never
  sees half of one.

Still, treat them as data from outside your program: check `format` and `version`, check the seal if you
can, re-check `url` against the rule above before showing it as a link, and before opening a path,
confirm it resolves inside the download folder. Never run anything named in them.

## The seal

```json
"integrity": { "alg": "HMAC-SHA256", "key_id": "<16 hex digits>", "mac": "<64 hex digits>" }
```

`mac` is HMAC-SHA256, keyed with the 32 bytes hex-encoded in `integrity.key` in Hoard's app-data folder
(`%LOCALAPPDATA%\Hoard` on Windows, `~/Library/Application Support/Hoard` on macOS, `~/.local/share/Hoard`
on Linux), over the file's JSON with the `integrity` field removed, serialised with keys sorted by code
point, no spaces (`,` and `:` separators), non-ASCII characters written as UTF-8 rather than escaped, and
encoded as UTF-8. `key_id` is the first 16 hex digits of the key's SHA-256.

A program running as the same user on the same computer can read the key and check the seal. Hoard for
Unity (`Packages/soloflighter.hoard`) does: its C# `Seal` class is tested against files sealed by this code. if the `mac` doesn't match, something other than Hoard edited the file, and it shouldn't
be trusted. The key is private to your user account, so programs that can't read it can't produce a valid
seal. When a file has been edited, `Hoard.bat verify` (or `./run.sh verify`) reports it and rebuilds the catalog files
from Hoard's own records.

## `catalog.json` (in the download folder)

```json
{
  "format": "hoard-catalog",
  "version": 3,
  "generated_at": "2026-09-23T10:00:00+00:00",
  "assets": [ <asset>, ... ]
}
```

An `<asset>`:

| Field | Type | Meaning |
|---|---|---|
| `store` | string | `Booth`, `Gumroad`, `Jinxxy`, `Payhip`, `Itch` (itch.io) or `Local` (your own packages, from 3.0). Skip an entry with a store you don't know: later versions may add stores |
| `name` | string | Product name |
| `creator` | string | Creator or shop name |
| `folder` | string | The product's folder, e.g. `Booth/Kitsu Studio/Rusk Avatar Base` |
| `url` | string or null | The product's store page, as Hoard opens it for you: often a page of yours as its buyer (your Jinxxy inventory, a Gumroad download page), so never share it |
| `page` | string, only on some entries (4.3.3) | The product's public page on its store (its creator's, when Hoard knows no other): never a page of the buyer's own. What to share, as a credits list does. A reader that doesn't know it ignores it |
| `variants` | string or null | The variant bought, when the store has variants |
| `added` | string or null | When it was first downloaded (ISO 8601) |
| `files` | list of strings | Downloaded files, relative to `folder` |
| `tags` | list of strings | Your tags |
| `suggested_tags` | list of strings | Words shared by several asset names |
| `location` | string, only on some `Local` entries | A Local item listed where it is: its own folder, as a full path written as the system writes it. `files` are relative to it, and `folder` (`Local/_linked/<id>`) is only a name. Believe it only when the catalog's seal is this computer's; otherwise skip the entry |
| `note` | string, only on `Local` entries | Who or what it's for, as you wrote it |
| `your_note` | string, only on some entries (5.2.0) | Your note on the product, from its details in Hoard: lines of clean text (`\n` between them, at most 40 lines and 2,000 characters). Yours alone: never share it. A reader that doesn't know it ignores it |
| `library` | string, only on some entries (version 4) | A product in another of your library folders (another drive, say): that folder, as a full path written as the system writes it. `folder` and `files` are relative to it instead of the download folder. Never on an entry with `location`. Believe it only when the catalog's seal is this computer's; otherwise skip the entry |

| `needs` | list, only on some entries (4.0) | What the product's packages use that isn't in them (What it needs): see below |
| `code` | object, only on some entries (5.2.0) | The code its packages hold, as far as Hoard has read them: `{"scripts", "plugins", "editor"}` (whole numbers: scripts, DLLs and other plugins, and how many of them run in the editor, never more than the two together; at least one of the first two), `"tools"` (at most 20 names of tools Hoard knows by GUID that some of it is from) and `"folders"` (at most 8 plain relative paths, where the rest goes). Information, not a verdict. A reader that doesn't know it ignores it |

A set's products are kept in `sets.json` in the app-data folder (4.0; 4.2.0 added the rest):
`{"version": 1, "sets": [{"id", "name", "items": [<product key>, ...], "note"?, "photos"?: [<https link>, ...],
"picture"?: "<8 hex digits>.<png|jpg|webp>", "products"?: {<product key>: {"store", "id"?, "name", "creator"?, "url"?,
"thumbnail"?}}, "marks"?: {<photo link>: [[<product key>, x, y], ...]}, "short"?: {"id", "key", "token", "expires",
"made"}, "short_ended"?: <Unix seconds>}]}`. `marks` (5.2) are where the set's products are on its photos: `x` and `y`
whole numbers from 0 to 1000, of the photo's width and height, each product once a photo and at most 30 a photo,
only for photos and products the set has. `short_ended` (5.2) is when the set's short link ran out, kept until it has
a new one. `picture` names the picture you chose for the set's tile, `set-pictures/<id>-<picture>` beside
`sets.json` (a new name each time it changes). A product key is
the one tags use (`booth:rusk`). `products` is what each was when it was added, so a set can list products that
aren't in your library; `url` is only ever a public page on the store's own website, the product's or its creator's
(never the buyer's own: not a Gumroad purchase's download page, `gumroad.com/d/...`, or Jinxxy's inventory, from
4.2.1), `thumbnail` only on its image host, and
`photos` only on the photo sites `hoard/sets.py` names. `short` is the set's short link (4.3.0, below): its `id` on the
share server, the `key` it's locked with, the `token` that lets this Hoard update or delete it, when it `expires`
(Unix seconds; one that has is dropped when the file is read) and `made`, the first 16 hex digits of the SHA-256 of
the code it holds, to tell whether the set has changed since.

A **share code** is `H1.` and then that set as JSON, compressed with raw DEFLATE and written in URL-safe base64
without padding: `{"v": 1, "n": name, "d"?: note, "p"?: [photo links], "i": [[store, id, name, creator, url,
thumbnail, adult?], ...], "a"?: 1, "m"?: [[photo, row, x, y], ...]}` (a row's empty parts at its end are left out;
Local and hidden products never are in it). A row's seventh part is `1` for a product for adults, and `"a": 1` says
the set has one, so the viewer asks its age first (5.2). `"m"` (5.2) is what's marked on the photos: each mark by its
photo's place in `"p"` and its product's row in `"i"`, counting from 0, and its place as in `sets.json`. The
set viewer (`site/set.js`) and **Add a shared set** read it, checking every part as above. From 5.0 it's shared
only inside a short link (below); Hoard before 5.0 shared it as a long link, `https://hoard.furryup.link/set.html#<code>`,
which the viewer and **Add a shared set** still read.

A **short link** (4.3.0) is `https://hoard.furryup.link/set.html#S1.<id>.<key>`: `<id>` is 10 letters and digits,
and `<key>` 16 random bytes in URL-safe base64 without padding (22 characters). The share code, as UTF-8, is locked
with AES-GCM under that key, with a new random 12-byte nonce each time and `Hoard set S1` as additional data; the
locked set is the nonce, then the ciphertext and its 16-byte tag, at most 48 KiB. Hoard's share server
(`share/worker.mjs`, at `https://hoard-share.furryup.link`) keeps it for 14 days: `POST /v1/sets {"data"}` (the
locked set in URL-safe base64) answers `{"id", "token", "expires"}`; `GET /v1/sets/<id>` answers `{"data",
"expires"}`; `PUT` (new data, 14 days from now) and `DELETE` take `Authorization: Bearer <token>`. The key never
reaches the server, and the server keeps only the token's SHA-256. See `share/README.md`.

A theme's short link (the website's theme builder, 6.0) is `theme-builder.html#t=<id>.<key>`: the theme's link code
(what a long link has after `#theme=`), locked in the page with AES-GCM under a new random 128-bit key, a new
12-byte nonce and `Hoard theme T1` as additional data, at most 8 KiB. The share server keeps it a year:
`POST /v1/themes {"data"}`, from the theme builder's page only, answers `{"id", "expires"}`, and
`GET /v1/themes/<id>` answers `{"data", "expires"}`. It's never changed or deleted.

The catalog can also have `sets` (4.0): `[{"name": "Rusk, winter", "items": ["Booth/Kitsu Studio/Rusk", ...]}]`, your
sets, each product by its `folder` (every copy of it), only products the catalog lists, and only sets with any. A
reader that doesn't know it ignores it.

`version` is 4 when any entry has `library`, and 3 otherwise, so a reader that doesn't know `library` (Hoard for
Unity before 0.5.0) still reads a library that's all in one folder.

Each of `needs` (at most 30) is one of:

- **A tool:** `{"kind": "tool", "name": "Poiyomi Toon", "url": "https://www.poiyomi.com/", "versions": ["8.1"],
  "guids": [...]}`. `url` is the tool's own website, one of those in `hoard/known_tools.json`; `versions` (each
  `major.minor`) says which versions' files are named, when the tool's versions have files of their own.
- **Another product you've downloaded:** `{"kind": "product", "name", "creator", "store", "folder", "guids"}`, where
  `store` and `folder` are as in an `<asset>`: the entry it names.

`guids` (1 to 50, each 32 lowercase hex digits) are GUIDs the product's materials, prefabs and other text assets name
and the tool or product has. A need is met in a Unity project when every one of them is there. GUIDs nothing Hoard
knows has aren't listed. A reader that doesn't know `needs` (Hoard for Unity before 0.8.0) ignores it, so the version
doesn't change.

## `asset.json` (in each product's folder)

The same fields as one `<asset>` above, plus `"format": "hoard-asset"` and `"version": 2`.

## `tags.json` (in the download folder)

```json
{
  "format": "hoard-tags",
  "version": 2,
  "generated_at": "...",
  "total_assets": 612,
  "tags":      { "<your tag>":   { "count": 12, "assets": ["<folder>", ...] } },
  "suggested": { "<suggestion>": { "count": 30, "assets": ["<folder>", ...] } }
}
```

`type` (5.0 to 5.2) was what a tag of yours was about, when you'd said: `avatar`, `world`, `clothing`, `gimmick`,
`script`, `texture` or `other`. Tags have no kinds now (issue #440), so Hoard no longer writes it; the schema still
allows it, for files from before.

## `marks.json` (in Hoard's app-data folder)

Your archive, hidden and removed choices, sealed like the other files. Each of `archived`, `unarchived`,
`removed` and `hidden` is a sorted list of product keys (the same keys tags use, such as
`booth:rusk`), so a choice applies in the Library and in Downloads. Those keys come from products' names, so
`ids` holds, for each of the four, the store's own key of each product it was made for (`{"booth:4242":
"booth:rusk"}`): when a product's name changes, its new name gets the same choice. `pin` holds the hidden library's
PIN as an scrypt hash with its own salt and parameters, `recovery` holds the recovery phrase the same
way (never the words themselves), and `failures` and `wait_until` hold the
lockout after wrong guesses. If the file is changed outside Hoard, the choices are kept but the PIN is
dropped. It's a private record, not a promise to other tools.

## Records Hoard keeps for itself

`package-needs.json` in Hoard's app-data folder records, for each downloaded `.unitypackage` (and each one in a
`.zip`), the GUIDs of its assets (`own`) and the other GUIDs its text assets name (`refs`), with the file's size and
time, so it's read again only when it changes. It's sealed; one that isn't as Hoard sealed it is read again from
the packages.

`_manifest.json` in each store folder records what's downloaded and where. It's sealed the same way.
Other programs shouldn't write to it: when the seal shows it was changed, Hoard keeps its
records but stops using their store links, keeps a copy of the changed file as
`_manifest.changed-<date>.json`, and fetches the links from the store again on the next sync.

## Your tags (`tags.json` in Hoard's app-data folder)

This one belongs to Hoard. Don't write to it; use the Tags panel. It also keeps what you set in a product's details:
its type (5.0) and your note on it (5.2.0). It's private to your user
account, Hoard check every entry when they read it, and a damaged copy is kept as
`tags.damaged-<date>.json` rather than overwritten.

## `projects/<id>.json` (in Hoard's app-data folder)

Written by Hoard for Unity (0.4.0 and newer), one per Unity project, for Hoard's **Projects** (issue #86). `<id>` is
the first 16 hex digits of the SHA-256 of the project's full path. Hoard reads every field as untrusted: it checks
each one as it checks `catalog.json` entries, and leaves out what doesn't pass.

```json
{"format": "hoard-project", "version": 1, "name": "My Avatar", "path": "C:\\Unity\\My Avatar", "unity": "2022.3.22f1",
 "updated": "2026-10-01T12:00:00+00:00",
 "assets": [{"store": "Booth", "name": "...", "creator": "...", "folder": "Booth/...", "url": "https://booth.pm/...",
             "status": "yes"}],
 "credits": {"title": "Assets used", "style": "List", "left_out": ["Booth/<name>"],
             "added": [{"name": "...", "creator": "...", "url": "https://..."}]}}
```

`status` is `yes` (a package of it is all in the project), `partly`, or `imported` (only the project's import log
says so). `style` is `List`, `Markdown` or `ByCreator`. `folder` matches the product's `folder` in `catalog.json`.

## `unity-projects.json` (in Hoard's app-data folder)

The Unity projects Hoard has (its **Projects** page), for Hoard for Blender (6.0, issue #774). Hoard writes it each time it lists
them, when something in it is new. It's sealed (above): a reader believes it only when the seal is this computer's.

```json
{"format": "hoard-unity-projects", "version": 1,
 "projects": [{"name": "My Avatar", "path": "C:\\Unity\\My Avatar", "unity": "2022.3.22f1", "picture": "<16 hex digits>.png",
               "opened": 1766700000000, "scene": null}],
 "integrity": {"alg": "HMAC-SHA256", "key_id": "...", "mac": "..."}}
```

`path` is the project's folder, as the system writes it. `picture` is the one you chose for its tile, in `project-pictures/`
beside this file, or null. `scene` is the picture of its scene, when that's what its tile shows: `<id>-<when, in hex>.jpg`, for
`project-scenes/<id>.jpg` (below), or null. `opened` is when it was last opened, in milliseconds since 1970, or null. The last opened comes first.

## `project-scenes/<id>.jpg` (in Hoard's app-data folder)

A picture of a Unity project's scene (6.0, issue #775), 640 by 320 pixels, which Hoard for Unity 0.13.0 takes as Unity closes and as
you save a scene (`Editor/SceneShot.cs`), for the project's tile. `<id>` is the first 16 hex digits of the SHA-256 of the project's
full path in UTF-8, with no separator at its end; on Windows the path is in lower case, with backslashes. Hoard shows only a JPEG of at
most 4 MB, and never one that's a link.

## Theme files (`.hoardtheme`)

Your own themes (Settings, **Appearance**, **Import a theme...**), as the
[theme builder](https://hoard.furryup.link/theme-builder.html) on Hoard's website saves them and **Save this theme
as a file** in Settings writes them (`hoard/themes.py`). A theme file is UTF-8 JSON of at most 64 KB:

```json
{"format": "hoard-theme", "version": 1, "name": "Lagoon", "mood": "Warm water and coral.", "author": "Sam",
 "shapes": "rounded",
 "dark":  {"cave": "#0D1820", "ledge": "#13222C", "stone": "#1B2E3A", "seam": "#2C4555", "bone": "#EEF6FA",
           "dust": "#9DB4C2", "gold": "#FF8A65", "gold-ink": "#2E0D00", "gold-text": "#FF9A7A"},
 "light": {"cave": "#EDF4F7", "ledge": "#FFFFFF", "stone": "#DCE8EE", "seam": "#C3D5DF", "bone": "#0F202B",
           "dust": "#536877", "gold": "#B83E1F", "gold-ink": "#FFFFFF", "gold-text": "#9E3518"}}
```

- `format` is `"hoard-theme"`; `version` is `1` (a newer one is refused with a note to update Hoard).
- `name` is needed: one line, at most 40 characters. `mood` (a line about it, 160) and `author` (60) may be left
  out. Characters that don't show are taken out, and all three are shown as text, never markup.
- `shapes` is `"rounded"` (as most themes), `"cut"` (Neon Circuit's and Redline's cut corners), `"drips"` (Catacomb's
  drips and skulls) or `"paws"` (Paws and Bows' lace, ears and paw prints). The last two are new in 6.0.0 beta 8:
  an older Hoard refuses a theme that has them.
- `dark` and `light` each need the nine colours a theme picks: `cave` (the page), `ledge` (panels), `stone` (hover),
  `seam` (lines), `bone` (text), `dust` (quieter text), `gold` (the accent), `gold-ink` (text on the accent) and
  `gold-text` (the accent as text). Each may also have `warn`, a colour for each store (`booth`, `gumroad`, `jinxxy`,
  `payhip`, `itch`, `local`), and `ph-l` and `ph-s` (the stand-in pictures' lightness and saturation, `"0%"` to
  `"100%"`); Hoard's own are used for any left out.
- A colour is `#RRGGBB` or `#RGB`, nothing else: not a name, `rgb()`, `var()` or `url()`. Names Hoard doesn't know
  are left out and listed when it's imported.

Hoard checks every value before it keeps a theme (in `display.my_themes` in its settings, by an id of `my-` and the
theme's name) and again each time it reads one back, and the colours it gives a page are built from those checked
values alone. It also checks the same contrast Hoard's own themes keep (text 4.5:1 on its backgrounds, the accent 3:1,
each store's colour 3:1 and apart from the accent): a theme that misses some is still imported, with a note saying
how many, as the theme builder shows them.

## Version history

- **4** or **3**, still, in 5.2.0: `your_note` and `code`, which readers that don't know them ignore.
- **2**, still, in 5.0: a tag's `type` in `tags.json`, which readers that don't know it ignore (no longer written
  since tags lost their kinds, issue #440).
- **4** or **3**, still, in 4.3.3: `page`, which readers that don't know it ignore.
- **4** or **3**, still, in 4.0: `needs`, which readers that don't know it ignore.
- **4** (3.0): `library`, for products in another library folder. Only written when there are some; otherwise
  the catalog is still version 3.
- **3**, still, in 3.0: `Local` entries, with `location` and `note`. Readers that skip stores they don't know
  carry on as before.

- **3**, still, in 2.5.0: a new store, `Itch` (itch.io). Nothing else changed, so the version didn't; readers
  that skip stores they don't know carry on as before.
- **3** (1.6.2): the `integrity` seal; `url` must be an https address on the asset's own store.
- **2** (1.6.1): `format` and `version` fields; the promises above are checked before writing.
- **1** (1.5.0): `tags` (yours) and `suggested` in `tags.json`; `tags` and `suggested_tags` per asset.
