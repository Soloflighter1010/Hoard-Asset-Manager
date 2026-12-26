# Changelog

## 0.13.0

- **Your scene on the project's tile in Hoard** (Hoard's issue #775). As Unity closes, and when you save a scene (once a
  minute at most), Hoard takes a small picture of what the Scene view shows, without its grid and handles, and Hoard's
  **Projects** shows it on the project's tile (from Hoard 6.0 beta 10). A picture you chose for the project always
  comes first.
- The picture goes in Hoard's own folder (`project-scenes/`), never in the project. The scene isn't changed, and nothing is
  sent anywhere. Turn it off with **Hoard › Show the Scene in Hoard's Projects**: that deletes this project's picture too.

## 0.12.2

- **Plainer words** in the window's dialogs and notices: importing a set, taking a product out of a project (which
  now says it removes the files, plus any folders left empty), what a package's code is and whose, a tool left out
  of an import because the project already has it, and a catalog sealed on another computer. Nothing else changed.

## 0.12.1

- **A Local product's page in its credits** (Hoard's issue #416). Hoard 5.2 beta 13 lets a Local product have its
  page on a store (Booth, Gumroad, Jinxxy, Payhip or itch.io), and writes it in `catalog.json` as its `page`. The
  window reads it, so a project's credits link a Local product's page as they do a store product's. Only a public
  page on one of those stores is taken (`HoardCatalog.LocalPage`); anything else is left out.

## 0.12.0

- **A tool the project has already is left out of an import** (Hoard's issue #414). A product's package often
  carries its own copy of a shader or tool (lilToon, Poiyomi Toon, Modular Avatar, VRCFury). When this project has
  that tool at the same version or a newer one, through the VCC or in Assets, **Import** and **Import set** give
  Unity's dialog a copy of the package without it (in `Library/Hoard/Trimmed`), and the window says what was left
  out. Importing the older copy over the project's, or beside the VCC's, made Unity and the tool warn. A tool the
  project doesn't have, or has an older version of, comes in as before. A tool's copy is known by its own
  `package.json`.
- **A creator's own files in a tool's folder** that the project hasn't got (a preset or material) still come in, and
  the window names them. The tool's older scripts and shaders never do.
- **Looking at a package shows how far it's got**, and **Cancel** stops the import. A package without a
  `package.json` isn't looked at again. If the copy can't be made, Hoard asks before offering all of the package.
- **Take it out of this project...** keeps a tool's own folder (one with its `package.json`), as other things in the
  project may use it, and says how many of the product's files are in it; **Take it out, with** the tool takes those
  too.

## 0.11.1

- **Pictures don't flicker or go blank in a long list** (#407). A store's picture, which can be thousands of pixels
  across, is kept at the size it's drawn, so many more fit in memory; one on screen is never let go (letting go of
  one read it again at once, and the window flickered between it and its placeholder); and one that couldn't be read
  is tried again a little later, as when Hoard saves it after a download.
- **A WebP or AVIF picture shows** when Hoard 5.2.0 beta 11 or newer has saved a PNG or JPEG copy beside it.

## 0.11.0

- **Code in a package.** Before importing a product whose packages hold scripts or DLLs (which Unity runs as soon as
  they're imported), the warning says so: how many, how many run in the editor, which are from a tool Hoard knows,
  and where the rest goes; then Import or Cancel. Import set names the products in it with code. Hoard 5.2.0 reads
  this; it's information, not a verdict.
- **Your note on a product.** A note you write in a product's details in Hoard (Hoard 5.2.0: what it's for, which
  avatar it's set up for) shows in its details here.
- **Hoard 5.2.0's catalog** (`catalog.json` version 4) is read with its lists checked: an entry whose files or tags
  aren't a list of names is left out, as one that breaks the catalog's other promises is. Older catalogs are read as
  before.

## 0.10.1

- **The Heap, Hoard's new logo.** The window's bar shows the Heap: a box in each store's colour and one with a cube for
  Projects, the gold box with its sparkle on top, as the Hoard app and the website do now.

## 0.10.0

- **A stray file isn't a product.** A file or two of a big package no longer marks its product as in the project
  (another product could have brought them). Part of a product counts once enough of its own files are there, and
  all but a few files of a big one (a sample or read-me you deleted) counts as all of it.
- **Take it out of this project...** In a product's details, while it's in the project: deletes what its packages put
  in `Assets` (to your system's trash, where Unity can) and the folders that leaves empty, but never a file another
  product in the project also uses. It lists what goes and asks first.

## 0.9.0

- **What the Hoard app put in the project, and where.** Hoard 5.0's Projects puts products from your library in a
  project and notes each one in `ProjectSettings/Hoard/imports.json`, with the folders it added (or its package, in
  `Packages`). A product's details now show that under **Put in by Hoard**: when, from which file, where it went, and
  how many of its assets were left as they were because the project already had them, with **Select** to select
  what it added in the Project window.
- **The import list keeps what the Hoard app wrote in it.** Importing a product here rewrote
  `ProjectSettings/Hoard/imports.json` with only what Hoard for Unity notes itself, so the folders the Hoard app had
  listed were lost. Now every entry is written back as it was.
- **Booth links open the item for everyone.** A Booth product's link that names no language
  (`booth.pm/items/<id>`) is printed in credits as its English page (`booth.pm/en/items/<id>`), as the Hoard app now
  keeps it; one that names a language stays as it is.

## 0.8.3

- **Credits link each product's public page.** **Create Credits List** linked each product with the link Hoard keeps
  for you as its buyer: your Jinxxy inventory, which nobody else can open, or a Gumroad download page, which lets
  whoever has the link download the files. Now it links the product's public page on its store, which Hoard 4.3.3
  lists in its catalog (with an older Hoard, a product's link only when it's a public page), else the creator's shop
  page, else nothing. A list you've already copied or saved keeps its old links: make it again and replace it.

## 0.8.2

- **Import set brings in only the newest version of each package.** A product's folder often holds every version
  you've downloaded (`Rusk_v1.0`, `Rusk_v1.2`, a zip for each), and Import set imported them all, oldest and newest.
  Now it imports the newest of each package a product comes as: by the version in its name (1.10 after 1.9; `v1.2`,
  `Ver.1.2`, `1.2.3` or a date), or its zip's, and otherwise the latest download. Older ones are left out, and the
  dialog says how many.
- **Face tracking add-ons are left out of Import set unless you ask.** Their animations are named like the avatar's
  own, and imported beside them they cluttered the project. A package named for face tracking (`FaceTracking`, `FT`,
  `VRCFT`, `Unified Expressions`, `フェイストラッキング` and the like) is left out, and named in the dialog, with
  **Import with face tracking** to bring them in too, each after its product. A product that's only face tracking
  keeps its packages, and **Import** in a product's details imports whichever package you choose, as before.

## 0.8.1

- **Poiyomi's OptimizedShaders are left alone.** Locking a Poiyomi material writes its shader into an
  `OptimizedShaders` folder, and unlocking deletes it, so those files say nothing about what you imported: they no
  longer count towards how much of a product is in the project (a product whose package ships them stayed "partly"
  in it once the material was unlocked). Packages are read again once for this.
- **Quicker after changes in the project.** The window used to work out every product again, and tell Hoard, after
  any change to the project. Now it does that only when a change can alter what it shows: a file a product has
  arriving, moving or going. Saving a material, locking or unlocking one, or making files of your own doesn't.

## 0.8.0

- **Packages that came in a .zip.** Many products, on Booth especially, come as a `.zip` with the `.unitypackage`
  inside, and weren't offered for importing. Each such package is now listed under its `.zip`
  ("Hoodie.zip › Hoodie/Hoodie_v2.unitypackage"), counts towards **In this project**, **Which Product Is This From?**
  and **Update to import** like any other, and **Import** unpacks just that package into the project's
  `Library/Hoard/Unzipped` folder (never into `Assets`), checked against the zip's checksum as it's unpacked, then
  opens Unity's import dialog. A `.zip` locked with a password is left out.
- **What it needs.** With Hoard 4.0, a product's details say what its packages use that isn't in this project: a
  shader (lilToon, Poiyomi Toon, with the version its materials were made with), a tool (Modular Avatar, VRCFury, NDMF,
  Avatar Optimizer, the VRChat SDK) or another product, such as the base avatar an outfit is made for. **Get it**
  opens the tool's website, **Show** finds the product in this window, and **Import** asks first while something is
  missing. A need is in the project when every asset ID Hoard listed for it is.
- **Import set.** With Hoard 4.0's sets (made in Hoard's Downloads), the **Sets** pill shows one set's products, and
  **Import set** imports their packages one after another, each through Unity's import dialog (Cancel skips one),
  what's needed first: an outfit's avatar before the outfit. Packages already all in the project are left out, and it
  says which tools the set still needs. It carries on after a package's scripts reload the editor; **Stop** ends it.
- The `.zip` is read by the package's own reader (stored and deflated files, ZIP64, and Japanese file names), so it
  works on every .NET profile a project can use.

## 0.7.0

- **It looks like Hoard.** The window now has the app's colours (its dark ones, or its light ones with Unity's light
  skin), Hoard's logo, and the app's pieces:
  - a bar with a rounded search box (**/** to search) and the tools;
  - a folder tab for each store, with how many products each has. The shown store's tab is raised;
  - **Unity packages only**, **In this project** and **Updates** as pills that turn gold when they're on;
  - the products as tiles: each picture with its store's colour along its foot and badges for **In this project**,
    **Partly in project** and the updates. A slider sets the tile size, and the arrow keys move between tiles;
  - the chosen product's details beside the tiles, as the app's panel. **Import** is gold, and **Esc** or **×**
    closes the panel.
- **Pause GIFs** beside the tile size shows animated pictures as a still of their first frame, like the app's
  **Pause animated pictures**. Unity remembers your choice for every project.
- **Create Credits List** has the same look.
- **Hoard has its own menu** in Unity's menu bar, beside the other creator tools, in place of **Window › Hoard**:
  **Open Hoard**, **Create Credits List** and **Which Product Is This From?** (still in the Project window's
  right-click menu too).
- **A narrow window** shows the details over the tiles until you close them. The bar's buttons use shorter
  words when the search box needs the room.
- No more warning in the Console about `CreditsWindow.title` when the package compiles.

## 0.6.0

- **Which product is this from?** Right-click files or folders in the Project window (or use the **Assets** menu)
  and choose **Hoard › Which Product Is This From?**. The window lists the products whose packages carry them,
  most files first, with **Show** to find each one in the list. Files no package Hoard downloaded carries are
  said to be from none.
- **Updates for what's in your project.** A product in this project shows **Update to import** when Hoard has
  downloaded a newer package of it than the one you imported (a package downloaded later than the one in the
  project, or than when you last imported it through Hoard), and **Update in Hoard** when Hoard's last check for
  updates found new or changed files you haven't downloaded yet. Its details have **Import update**, or say to
  download the update in Hoard first. **Updates** in the toolbar shows just those.

## 0.5.3

- **A product counts only by the files that are its own.** Products often carry the same files: a creator's shared
  shader, textures or materials in each of their hairs, say, or a bundle and the product also sold on its own.
  Having one of them made every other product carrying those files show as **Partly in project**, in this window,
  in Hoard's Projects view and on the way to the credits list. Files more than one of your products carry are
  left out of the count now, so only what you imported shows. A product that has nothing of its own (the same
  package bought from another store, or a product that's all inside a bundle) still counts by all its files.

## 0.5.2

- **Importing a package with scripts is remembered.** Unity reloads its scripts part way through such an import, and
  the window forgot what it was importing, so the import was never noted in `imports.json`. It's kept through the
  reload now. If `imports.json` can't be written (read-only, say), Import is no longer greyed out for the rest of the
  session, and a damaged `imports.json` is kept beside the new one (`imports.json.unreadable-…`) instead of being
  written over. Its times are written the same way whatever your computer's language.
- **A product's folders don't count as its files.** A package lists the folders it puts things in, and a creator's
  folder is shared by all their products, so having one of them made the others show as **Partly in project**. Only
  files count now (the window reads each package once more, the first time).
- **A library folder that's a whole drive** (`E:\`) works: everything in it showed as missing.
- **"Checking packages: N to go" no longer sticks.** A package queued just as the last one finished could be left
  waiting for good, and with it the project report and the credits list.
- **Choosing Folder... while the library is loading** loads that folder, instead of being ignored; a library that
  can't be read says why, instead of "Loading your library..." for good. Choosing the default folder again (written
  with `/` rather than `\`) no longer pins it.
- **Credits:** a creator whose name's case differs between stores is one line in **By creator**; you can type a
  space in the title; typing saves once you pause rather than on every key; and a read-only `credits.json` is said
  in the Console instead of breaking the window.
- Faster: how much of a package is in the project is worked out once rather than on every redraw; pictures are read
  two at a time however fast you scroll, and none are left behind in memory; an unwritable package cache is tried
  again once a minute, not on every editor tick. `\u` escapes in Hoard's files must be four hex digits.

## 0.5.1

- **Products only count as in your project for what's in Assets** (Hoard's issue #114). Many packages carry their
  own copy of something VCC installs under `Packages/` (Poiyomi, VRCFury, the VRChat SDK), and Unity finds those
  files there too. So a product you hadn't imported could show as **In this project**, and land in the credits
  list. Now only files under `Assets/` count, and **Select** only selects those.
- **Nothing is cut off in a narrow window.** Long names end in "…" instead of being cut through a letter, with the
  whole name when you point at one; a file's name keeps its end ("CyclopsBe….unitypackage") rather than wrapping
  part way through a word; and when the window is too narrow for one row of buttons, Create Credits List, Reload
  and Folder... move to a second row instead of off its edge.

## 0.5.0

- **Library folders on other drives.** Hoard 3.0 can keep your downloads in more than one folder: its downloads
  folder, and folders you add on other drives. Products in those folders are listed and imported like any other.
  As with your own packages listed where they are, the window only uses another folder when Hoard sealed the
  catalog on this computer, and never through a link. Needed for a catalog from Hoard 3.0 that has products in
  another folder (version 4); a library all in one folder still works with earlier versions.

## 0.4.0

- **Your own packages** (Hoard's issue #80). Hoard 3.0 keeps packages you make under **Local**, copied into its
  downloads folder or listed where they are. The window lists them under **Local**, shows who they're for, and
  imports them like any download. A Local item listed where it is has its own folder outside the downloads
  folder; the window only uses it when Hoard sealed the catalog on this computer, and still never through a link.
- **Projects in Hoard** (Hoard's issue #86). The window tells Hoard what this project uses: a few seconds after
  anything changes, it writes a small report (the project's name and folder, each product in it and how much of
  it, and the credits settings) to `projects/` in Hoard's own folder, and only when something in it changed.
  Hoard 3.0's **Projects** lists every project with its assets, their updates and its credits list.

## 0.3.1

- **Create Credits List** (issue #79). The toolbar's **Credits** button is now **Create Credits List**, and the
  list only takes products fully in the project: one with a package whose files are all there. A product that's
  only partly there, or that the import log says was imported but whose files are gone, is no longer credited.
  Ones you added by hand stay.

## 0.3.0

A credits list for your project, and animated pictures.

- **Credits** (issue #51). The **Credits** button in the window's toolbar lists the creators of the Hoard assets
  this project uses, ready to paste where you share your avatar or world: as a list with store links, as
  Markdown, or grouped by creator. An asset counts when its files are in the project, or when it was imported
  through Hoard and hasn't been removed since. Untick any you don't want credited, and add assets that didn't
  come through Hoard by hand. **Copy** puts the list on the clipboard; **Save as...** writes a text file (in the
  project's own folder by default, never part of an upload). What you change is kept in
  `ProjectSettings/Hoard/credits.json`, so it travels with the project.
- **Animated pictures show, and play.** Hoard saves a store's animated picture as `_thumbnail.gif`, which the
  window didn't look for, and Unity can't read GIFs itself. The window now decodes GIFs (every frame, at the size
  it shows them, checked against how a browser shows them) and plays them in the list and the details.
- **A picture for more products.** When a product's saved picture is a kind Unity can't show (WebP or AVIF), the
  window uses one of the product's own images instead: one named like a preview, else any, as Hoard's own pages
  do.
- Pictures are kept within a memory budget as well as a count, so a library of long animations can't fill the
  editor's memory.

## 0.2.0

Fast with large libraries, and no more "made on another computer" for your own catalog.

- **Loads in the background.** The catalog is read and checked, and each product's packages, picture and search
  text worked out, on a background thread, with folders that many products share checked once. The window says
  "Loading your library..." meanwhile, and stays usable when you choose **Reload**. A 3,000-product library
  loads in about a fifth of a second.
- **Draws only what's on screen.** The list used to lay out every product, and read and decode every picture, on
  each repaint. Now it draws the rows you can see, pictures are read in the background for those rows only and
  decoded a few at a time, and at most 256 are kept in memory. Whether a product is in the project is
  remembered, and only worked out again when its package has been read or the project changes.
- **Your own catalog is recognised.** The seal on `catalog.json` is checked with any of this account's Hoard
  keys, including the separate one Windows keeps for Hoard run on Microsoft Store Python, which made a catalog
  look "made on another computer". Hoard 2.8.1 also seals the catalog again when it starts, so if the message
  shows for a real reason, opening Hoard and choosing **Reload** clears it.

## 0.1.3

Knows itch.io, which Hoard 2.5.0 downloads from: its assets show in the window (as "itch.io"), can be picked in
the store filter, and link to their pages on itch.io. Earlier versions left them out of the list, since the
catalog promises never to show a store they don't know.

## 0.1.2

Safer reading of `.unitypackage` files, which anyone could have made: a package whose headers claim a file name
longer than any real path is refused before anything is set aside for it (one claiming an 8 GB name could make
the editor try to allocate it), and a package that would unpack to more than 64 GB is refused instead of being
read to the end. Either counts as "not a package", as a damaged one always has.

## 0.1.1

Published the way VRChat's template-package does: each release now also has a `.unitypackage`, for projects
without VCC, and the VCC listing has moved to https://soloflighter1010.github.io/Hoard-Asset-Manager/index.json
(the earlier `vpm/index.json` address keeps working). No changes inside Unity.

## 0.1.0

First version: **Window › Hoard** browses what the Hoard app has downloaded, shows which products are already
in this project (from the GUIDs inside each `.unitypackage`), and imports a `.unitypackage` through Unity's own
import dialog. Imports are recorded in `ProjectSettings/Hoard/imports.json`.
