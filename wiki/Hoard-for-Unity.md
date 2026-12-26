**Hoard for Unity** brings what Hoard has downloaded into the Unity editor, so you can import an asset without
hunting for it or downloading it again.

## What it does

Open **Hoard › Open Hoard** (Hoard has its own menu in Unity's menu bar, from 0.7.0; before, it was
**Window › Hoard**) to:

- **Browse and search** everything Hoard has downloaded, by name, creator, store or tag, with thumbnails.
  Animated ones (GIFs) play, from 0.3.0. **Pause GIFs** keeps them still (0.7.0).
- **The app's look** (0.7.0): Hoard's colours and logo, a tab for each store, the products as tiles (a slider
  sets their size, the arrow keys move between them, **/** searches), and the chosen one's details beside them.
- **See what's already in this project.** It reads the asset GUIDs inside each `.unitypackage`, without extracting
  anything, and marks products **In this project** or **Partly in project**. Only what's under `Assets/` counts:
  a package's own copy of something VCC installs under `Packages/` (Poiyomi, say) doesn't, from 0.5.1. Only files
  count, not the folders a package puts them in, from 0.5.2: a creator's folder is all their products' folder.
  From 0.5.3, a product counts only by the files that are its own: a shader or texture several products carry
  (a creator's shared files, or a bundle and the product sold alone) doesn't make the others **Partly in project**.
  From 0.8.1, Poiyomi's `OptimizedShaders` folders (written when a material is locked, deleted when it's unlocked)
  don't count either, and the window works this out again only when a change can alter it.
  A product with nothing of its own (the same package from another store) still counts by all its files.
  From 0.10.0, a stray file or two of a big package doesn't count (another product could have brought them): part
  of it counts once enough of its own files are there, and all but a few files of a big one (a sample scene or a
  read-me you deleted) counts as **In this project**.
  **Select** finds their assets in your Project window.
- **Take it out of this project...** (0.10.0), in a product's details while it's in the project: deletes what its
  packages put in `Assets/` (to your system's trash, where Unity can) and the folders that leaves empty, but not a
  file another product in the project also uses (a creator's shared shader, say). It lists what goes and asks
  first. From 0.12.0 a tool the product carries (lilToon in `Assets/lilToon`, say: a folder with the tool's own
  `package.json`) stays, as other things in the project may use it, and it says how many of the product's files are in
  its folder; **Take it out, with lilToon** takes those out too.
- **Import without downloading again.** **Import** opens Unity's own import dialog on the copy Hoard already
  downloaded, so you choose exactly what comes in. Other files (textures, archives) open in Explorer.
- **Packages that came in a .zip** (0.8.0). Many products, on Booth especially, come as a `.zip` with the
  `.unitypackage` inside. Each such package is listed under its `.zip` ("Hoodie.zip › Hoodie/Hoodie_v2.unitypackage"),
  counts towards **In this project** like any other, and **Import** unpacks just that package into the project's
  `Library/Hoard/Unzipped` folder (never into `Assets`), checking it against the zip's checksum as it goes, then
  opens Unity's import dialog. An unpacked copy is reused while the `.zip` is unchanged, and old ones go after a
  day. A `.zip` locked with a password is left out: unzip it yourself.
- **Import set** (0.8.0, with Hoard 4.0). The **Sets** pill (shown once you've made a [set](Sets) in Hoard) shows
  one set's downloaded products, with **Import set**: their packages are imported one after another, each through Unity's import
  dialog (**Cancel** skips one), in name order (with Hoard 4.0.0 to 4.0.2, what's needed first). Packages already
  all in the project are left out, and it says which tools (lilToon, say) the set still needs. Importing carries on
  when a package's scripts make the editor reload; **Stop** ends it.
  From 0.8.2 it imports only the newest version of each of a product's packages (by the version in its name, or its
  zip's, or else the latest download), and leaves out face tracking add-ons (named `FaceTracking`, `FT`, `VRCFT`,
  `Unified Expressions` and the like), whose animations are named like the avatar's own, unless you choose **Import
  with face tracking**. A product that's only face tracking keeps its packages.
- **What it needs** (0.8.0, with Hoard 4.0). A product whose packages use something that isn't in this project (a
  shader such as lilToon or Poiyomi Toon 8.1, Modular Avatar or VRCFury) says so in its details, with **Get it** (the
  tool's own website).
  **Import** asks first when something is missing, as without it parts of the product may be pink or missing. Hoard
  works out what each product needs (see [Downloads](Downloads#the-downloads-view)); the window checks whether this
  project has it.
- **Code in a package** (0.11.0, with Hoard 5.2.0). Before importing a product whose packages hold scripts or DLLs,
  which Unity runs once they're imported, **Import** says so in the same warning: how many, how many run in the
  editor, which are from a tool Hoard knows, and where the rest goes; then **Import** or **Cancel**. **Import set**
  names the products in it with code. A product with none, or one Hoard hasn't read yet, says nothing of it. Hoard
  only says what's there; it doesn't judge whether it's safe. (Look inside, in Hoard's Downloads, lists each file.)
- **A tool the project has already** (0.12.0). Many products carry their own copy of a shader or tool (lilToon,
  Poiyomi Toon, Modular Avatar, VRCFury). When this project already has it at the same version or a newer one,
  through the VCC or in `Assets`, **Import** and **Import set** leave the product's copy out, and the window says so
  ("lilToon 1.7.3 in Rusk.unitypackage was left out because this project already has 1.10.3."). Unity's import dialog offers the
  rest of the package, from a copy in the project's `Library/Hoard/Trimmed` folder (never in `Assets`). Importing the
  older copy over the newer one, or beside the VCC's, made Unity and the tool warn. A tool the project doesn't have,
  or has an older version of, comes in with the product as before. A tool's copy is known by its own `package.json`,
  so one without it (an old Poiyomi, say) is offered as before. A creator's own file in the tool's folder that the
  project hasn't got (a preset or a material, say) comes in all the same, and the window names it; the tool's older
  scripts and shaders never do. Looking at a package and making the copy show how far they've got, and **Cancel**
  stops the import; a package Hoard found no `package.json` in isn't looked at again. A package in a `.zip` is copied
  straight from it. If the copy can't be made (a full disk, say), Hoard asks before offering all of the package.
- **Your note** (0.11.0, with Hoard 5.2.0). A note you wrote on a product in Hoard (its details) shows in its details
  here.
- **Find which product a file came from** (0.6.0). Select files or folders in the Project window, right-click and
  choose **Hoard › Which Product Is This From?** (also in the **Assets** menu). The window lists the products
  whose packages carry them, most files first, with **Show** to find each in the list. It looks at up to 20,000
  files at a time, and says when Hoard is still reading packages.
- **Import updates** (0.6.0). A product in this project shows **Update to import** when Hoard has downloaded a
  newer package of it than the one you have: one downloaded more than an hour after a package that's all in the
  project, or after you last imported the product through Hoard. Its details have **Import update**, which opens
  Unity's import dialog on it. A product whose creator updated it since Hoard last downloaded (what Hoard's last
  **Check for updates** found, in `asset-updates.json` in Hoard's own folder) shows **Update in Hoard**: download
  the update in Hoard (**Downloads**, **Asset updates**), then import it here. **Updates** above the tiles shows just
  those products.

Imports made this way are recorded in `ProjectSettings/Hoard/imports.json`, so a project remembers where its
assets came from (from 0.5.2, a package with scripts too, though Unity reloads its scripts part way through). If
the file is damaged, it's kept beside the new one as `imports.json.unreadable-<time>` rather than written over.

Products the Hoard app put in the project ([Projects](Projects#managing-a-project), 5.0) are added to the same list.
From 0.9.0, a product's details show them under **Put in by Hoard**: when, from which file, the folders it added (or
its package, in `Packages`), and how many of its assets were left as they were because the project already had
them, with **Select** to select what it added in the Project window. The project's `Hoard imports.md`, beside
`Assets`, lists the same for you to read.

## Credits

Creators often ask to be credited when you use their assets. **Create Credits List** in the window's bar lists the
Hoard assets this project uses, ready to paste into an avatar or world description, a post or a store page:

- **What's in it:** each product fully in the project, with all the files of one of its packages there (0.3.1
  and newer; 0.3.0 also took products only partly there, or imported through Hoard and removed since). Untick any you don't want credited. Assets that didn't come through Hoard can be added by
  hand, with a link if you like.
- **Styles:** a list (name, creator, store and store link), Markdown (names linked to their store pages), or
  grouped by creator (one line a creator, however their name's case differs between stores).
- **Links:** each product's public page on its store, the one anyone can open to see it and buy it (0.8.3 and
  newer, with Hoard 4.3.3). Never a page of your own as its buyer: your Jinxxy inventory, or a Gumroad download page,
  which opens the files for whoever has the link. Where Hoard knows no public page for a product, its creator's shop
  page is linked instead, or no link at all.
- **Copy** puts it on the clipboard. **Save as...** writes a text file, in the project's own folder unless you
  choose otherwise; outside `Assets`, it's never part of an upload.

What you change (the title, style, unticked assets and ones added by hand) is kept in
`ProjectSettings/Hoard/credits.json`, beside the import log, so it travels with the project and its version
control. The list is made from what's on your computer; nothing is sent anywhere.

## Projects in Hoard

Each project you open Hoard's window in shows up in Hoard under **Projects** (at the top of the page), from
0.4.0: with the project, when it's on the list of projects Hoard shares with ALCOM and the Creator Companion (see
[Projects](Projects)), or below that list when it isn't. For each one, Projects lists:

- every product of yours it uses, and how much of it: **In the project**, **Partly in the project**, or
  **Imported, not found now** (Hoard imported it there, but its files aren't found any more);
- which of them have an update waiting (after **Check for updates** in Downloads), each linked to its download;
- its credits list, the same one **Create Credits List** makes in Unity, with what you changed there, in any of
  the three styles, ready to copy.

In Downloads, a product says which projects use it. The window tells Hoard what a project uses a few seconds after
anything changes (an import, a deleted folder, the credits settings), by writing a small report to `projects/` in
Hoard's own folder. Hoard doesn't need to be running. **Forget** in Projects takes one that isn't on the list out
until you open its window again. **Make a set** (from 4.0.4) makes a [set](Downloads#sets) of the products in the project, all of
them or partly (not ones imported once and gone since), named for the project: to import them together in another.

## Your scene on its tile

From 0.13.0, the project's tile in Hoard's **Projects** shows its scene as you last saw it (Hoard 6.0 beta 10 or newer). As Unity
closes, and when you save a scene (once a minute at most), Hoard for Unity takes a small picture of what the Scene view shows:
the same view, without its grid, icons and handles, and without what you've hidden with the Hierarchy's eye.

- A picture you [chose for the project](Projects#the-list) always comes first.
- It's kept in Hoard's own folder (`project-scenes/`), never in the project. It's never sent anywhere, and your scene isn't changed.
- With nothing in sight in the Scene view, or in Play mode, none is taken, and the last one stays.
- **Hoard › Show the Scene in Hoard's Projects** turns it off, in every project, and deletes this project's.

## What it needs

- The Hoard app, 2.3.1 or newer, with some downloads. Hoard doesn't need to be running.
- Unity 2022.3, the version VRChat uses.
- For assets from itch.io, which Hoard downloads from 2.5.0: the package's 0.1.3 or newer. Earlier ones leave
  them out, since they only show stores they know.
- For your own packages (Hoard's **Local**, from 3.0) and **Projects** in Hoard: 0.4.0 or newer, with Hoard 3.0.
- For products in Hoard's other library folders (on other drives, from 3.0): 0.5.0 or newer. Older versions say
  the catalog is from a newer Hoard while any product is in another folder.
- For animated pictures and the credits list: 0.3.0 or newer. Unity can't show a picture Hoard saved as WebP or
  AVIF, so from Hoard 5.2.0 beta 11 Hoard saves a PNG or JPEG copy beside it the first time Downloads shows it, and
  the window shows that once it reads Hoard's library again (when it opens, or **Reload**). Until then it uses one of the product's own images when there is one.
- For pictures that don't flicker or go blank in a long list: 0.11.1 or newer. A picture is kept at the size it's
  drawn, one on screen is never let go, and one that couldn't be read is tried again a little later.
- For leaving out a tool the project has already (lilToon, Poiyomi) when importing: 0.12.0 or newer.
- For a Local product's page on a store in a project's credits (Hoard 5.2 beta 13 or newer): 0.12.1 or newer.
- For your scene on the project's tile (Hoard 6.0 beta 10 or newer): 0.13.0 or newer.

## Installing

**With the VRChat Creator Companion (VCC):**

1. Open [Hoard's website](https://hoard.furryup.link/#unity) and choose **Add to VCC**.
   Or, in VCC, go to **Settings › Packages › Add Repository** and paste
   `https://hoard.furryup.link/index.json`.
2. Add **Hoard** to your project, like any other package. VCC offers updates when there's a new version.

**VCC couldn't add the repository, or stopped finding Hoard?** The listing's address changed in October 2026.
The old one (`https://soloflighter1010.github.io/Hoard-Asset-Manager/index.json`) forwards to the website's own
address in a way VCC won't follow. In VCC, remove the old repository under **Settings › Packages**, then add
`https://hoard.furryup.link/index.json`.

**Without VCC:** download the `.unitypackage` from a Hoard for Unity release (its tags start `unity-v`) on the
[releases page](https://github.com/Soloflighter1010/Hoard-Asset-Manager/releases), and import it into your
project.

It finds Hoard's downloads folder the same way the app does. If yours is somewhere else, choose **Folder...** in
the window's bar.

## Safe by design

- **Read-only toward your Hoard library.** It reads `catalog.json`, and from 0.6.0 what Hoard's last check for
  updates found (`asset-updates.json`), and never changes, moves or deletes anything in your downloads folder. The only things it writes outside the project are for **Projects**: the small
  report, in `projects/` in Hoard's own folder (0.4.0), and the picture of your scene, in `project-scenes/` there (0.13.0).
- **Checks Hoard's seal.** Hoard seals `catalog.json`. If something else has edited it, importing pauses and store
  links are hidden until Hoard rebuilds it: choose **Sync** in Hoard, or run `hoard-cli verify`.
- **Checks every entry** against Hoard's documented rules: plain paths inside your downloads folder only, never
  through a link or junction, and store links only to the product's own store. The one exception is a Local item
  you listed where it is, and a product in another of Hoard's library folders, whose folder is used only when
  Hoard sealed the catalog on this computer.
- **Checks every package it reads.** A `.unitypackage` whose headers claim impossible sizes is treated as not a
  package, before anything is read into memory for it (0.1.2). A `.zip` is read with Hoard's own reader: every
  size and place it claims must fall inside the file, and an unpacked package must match the zip's checksum.
- **Editor only.** Nothing from this package is included in avatar or world uploads, and it contacts nobody.

It keeps a cache of what's inside each package in the project's `Library` folder, so it doesn't read the same
package twice.

## If the window says...

- **"catalog.json was changed by something other than Hoard"**: see the seal note above. If you share one
  downloads folder between computers, copy `integrity.key` as described in
  [Where Hoard keeps things](Where-Hoard-Keeps-Things#one-downloads-folder-two-computers).
- **Nothing to show:** check the folder (**Folder...** in the bar) is your Hoard downloads folder, and that Hoard has
  downloaded something (its **Downloads** tab lists it).

The package's own notes are in
[Packages/soloflighter.hoard/README.md](https://github.com/Soloflighter1010/Hoard-Asset-Manager/blob/main/Packages/soloflighter.hoard/README.md),
and its changes in its
[CHANGELOG](https://github.com/Soloflighter1010/Hoard-Asset-Manager/blob/main/Packages/soloflighter.hoard/CHANGELOG.md).
