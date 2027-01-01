Hoard keeps what you make beside what you buy. Packages you put together to move textures and materials between
projects, or to hand to the people you make things for, live under **Local**: tagged, searched and imported into
Unity like your downloads.

## Adding something

Open **Local**, in the bar at the top or as a tab in Downloads:

![Local, with its two buttons and a folder numbered](https://hoard.furryup.link/img/docs/local-en.webp)

1. **Add your own** adds a folder or a file you already have.
2. **Set up a sync folder** makes a folder whose contents are added by themselves. Once you have one, this is
   **Refresh sync folder**. See [The Local sync folder](#the-local-sync-folder).
3. A folder in Local, with what you keep in it. See [Folders](#folders).

Choose **Add your own**, then **Choose a folder** or **Choose a file**. You can also drop it on the window, or paste
its full path (for example `D:\Packages\My Textures`). In a web browser rather than Hoard's own window, there's no
picker for folders, so paste the path. Hoard looks inside and says what it found:

![What Hoard found in a folder, with each choice numbered](https://hoard.furryup.link/img/docs/local-add-en.webp)

1. **Choose another**, if it's not the one you meant.
2. What to add it as: one product, or each folder inside it as its own product. Hoard picks the one that suits the
   folder, and lists what it would add.
3. Whether the files stay where they are, or are copied into Hoard. Hoard offers what you chose last time.
4. More, if you want it: its name (the folder's name otherwise), who made it (**You** otherwise), who or what it's
   for (a commission, a project, a friend), and a [folder](#folders) in Local to keep it in.
5. **Add to Local**. It runs as a task, so Tasks shows how far it's got.

| | **Leave them where they are** | **Copy them into Hoard** |
|---|---|---|
| Where the files are | Where they already are | A copy in `Local` inside your downloads folder |
| Changing the original later | Is what Hoard lists: it reads the folder again every few minutes, so files you add, change or remove show by themselves (**Rescan** does it now) | Doesn't change the copy |
| Routine checks ([Checking your downloads](Downloads#checking-your-downloads)) | Left alone: it's your working folder | Checked like a download |
| What Hoard writes there | Nothing, ever | Its copy, and `asset.json` beside it |
| **Remove from Local** | Only forgets it; nothing in the folder is touched | Deletes Hoard's copy (only the files it copied) |
| Its picture | One you choose, else a copy of one of its images in `Local`, made again on **Rescan** | One you choose, else one of its images (one named like a preview first) |
| Disk space | Only that picture | Takes as much again |

To take out several at once, select them in Downloads, then choose **Remove from Local** under **More** in the selection
bar, or with a right-click. Hoard asks once for all of them. Anything else you selected stays as it is.

A folder that's in Local already isn't added twice: Hoard says so, and **Check it now** reads it again.

A single file can only be copied in; to leave something where it is, choose its folder. Links (shortcuts) inside
a folder are left out, and a folder that is itself a link can't be listed. A folder with your downloads folder
inside it (your whole Documents folder, say) can't be added: it would bring Hoard's own downloads into Local. A file
whose name your system can't take is left out, and the rest are still added. If the drive fills up while it copies
(or a file can't be written), nothing is added: what was copied so far is deleted again, and Hoard says why, so
you never keep only part of a product while thinking it's all there.

**Lots of loose packages in one folder?** Added as one product, they share one tile. For a tile each, make that folder
your sync folder: Hoard offers it when it finds more than one.

### Dropping files on Hoard's window

Drag files from File Explorer, Finder or your file manager onto Hoard's window, in the Library or in Downloads. A
product's `.zip` or a `.unitypackage` works, and so does any other file of your own. Hoard asks before adding
anything:

![Two files that were dropped on Hoard's window](https://hoard.furryup.link/img/docs/local-dropped-en.webp)

1. Change its name if you like.
2. **Add to Local**.

- Each file becomes a product of its own, named after the file. Change its name if you like, and paste its page on a
  store (Booth, Gumroad, Payhip or itch.io; a Jinxxy page can be kept as its link, but Hoard can't read it) if it has
  one: **Fill in from its page** can then bring in its picture and its creator's tags.
- **Made by** and **Note** go with all of them. Take a file out of the list with its **×**.
- **Add to Local** sends each file into Hoard, showing how far it's got, then adds them as a task. **Cancel**, at any
  point, adds nothing, and what was sent is deleted.

Hoard keeps its own copy, as **Copy them into Hoard** does: the files you dropped stay where they are, untouched. This
works with or without a sync folder. A set's or wishlist's JSON file still comes in as a set, and saved store pages
dropped on the Library are still imported. A folder you drop is linked instead, as the next part says.

### Dropping a folder

Drag a folder onto Hoard's window, in the Library or in Downloads, and **Add your own** opens with that folder in it,
with the same choices. Hoard adds nothing before you choose **Add to Local**. A folder of folders is kept together: under **Creator, note and folder**, **Keep in
this folder in Local** starts with the dropped folder's name. Leave it empty for none.

**Changes show by themselves.** Every few minutes, while Hoard runs, it reads the folders listed in Local again: a file you
added shows, one you changed is as it is now, and one you removed goes. Add the same folder again to have it
checked now. For a folder of products, only the new folders inside it are added, and the ones
listed already are checked; one you moved into another of Local's folders stays there. A folder that's moved, renamed
or deleted isn't forgotten: its tile says its folder isn't there, with its tags and sets kept, until you choose
**Remove from Local**. One on a drive that isn't connected is left as it was until the drive is back.

**Where Hoard finds it.** A web page is never told where a dropped folder is on your computer. Hoard's own window is,
and tells Hoard: on Windows, and when you run Hoard from source. Elsewhere (Hoard's apps on a Mac or Linux, or Hoard in
a web browser), Hoard asks you to choose the folder, where there's a picker, or to paste where it is.
A folder that's already in Local as a copy in Hoard isn't listed too: take the copy out first.

### The Local sync folder

A sync folder is a folder on this computer that Hoard watches: whatever you put in it is added here by itself, each
thing as a tile of its own. A folder in it is listed where it is, a file in it is copied in.

Don't have one yet? Choose **Set up a sync folder** in Local. Hoard says how it works and asks before it makes anything:

![Setting up a sync folder, with each choice numbered](https://hoard.furryup.link/img/docs/local-sync-en.webp)

1. **Add to Hoard** in your computer's right-click menu, so you can send any file or folder to Hoard from there. Untick
   it if you'd rather not have it.
2. Where the folder goes. Hoard suggests a new one called `Hoard Sync`. You can choose a folder you have already: what's in it is added too.
3. Whether to open it once it's ready, to put things in.
4. **Use this folder** makes it if it isn't there yet, and Hoard watches it from then on. **Not now** makes and changes nothing.

Hoard looks in it every couple of minutes while it's running. **Refresh sync folder**, in Local, has it look right away
and says what it added. Beside it is where the folder is (press it to open the folder), and what's in it that couldn't be added, with why. You can change the folder or
turn it off in [Settings](Settings), under **Local sync folder**.

A file over 800 MB, or a folder or
compressed file (an archive, such as a .zip, or a .unitypackage) over 8 GB, isn't added. A
file over 100 MB is copied in as a task of its own (in Tasks). It has to be on a drive of this computer: not a network drive or a NAS.
Take something out of the sync folder and its tile says so; it's only taken out of Local when you choose **Remove
from Local**.

On Windows, the sync folder has Hoard's own icon in File Explorer, and right-clicking any file or folder offers **Add
to Hoard** (on Windows 11, under **Show more options**): a file is copied into the sync folder, a folder is listed
here where it is. Right-click the sync folder for **Sync with Hoard now** or **Open in Hoard**. Settings' **Show it in
File Explorer** turns them off.

On a Mac it's the same in Finder: the sync folder has Hoard's icon, and **Add to Hoard**, **Sync with
Hoard now** and **Open in Hoard** are Quick Actions, under **Quick Actions** when you right-click. On Linux, Hoard puts
its icon on the folder in GNOME Files, Dolphin and Nemo, and its options in whichever of them you have: in GNOME Files
they're under **Scripts**, and Dolphin and Nemo show them with their own. In the Flatpak, only Dolphin shows the icon
(the sandbox keeps Hoard from where GNOME Files and Nemo keep a folder's icon). Settings' **Show it in Finder** or
**Show it in your file manager** turns them off. If Hoard is uninstalled, its options take themselves away the next
time you choose one.

### Make a Unity package

![Make a Unity package, in a Local item's details](https://hoard.furryup.link/img/docs/local-package-en.webp)

1. **Make a Unity package**. It's a task, and the package is ready when it's done.

**Make a Unity package**, in a Local item's details, makes a `.unitypackage` of it without opening Unity, in
**Unity packages** in your folder for editable copies, and shows it in its folder. Its files go under
`Assets/<its name>/`. A file with its own `.meta` beside it (copied out of a Unity project) keeps it, so whatever
refers to it still finds it; one without gets a new ID, and Unity gives it its usual import settings. Hoard says
which got a new ID, and what it left out (hidden files, those ending in `~`, and stray `.meta` files). Nothing is
written into the item's own folder. More in
[the notes behind it](https://github.com/Soloflighter1010/Hoard-Asset-Manager/blob/main/docs/UNITYPACKAGE-FROM-LOCAL.md).

### A folder of folders

Already keep your things in folders, say one per creator with a folder per product inside? Under **Add it
as**, choose **Each folder inside it as its own product**, or two or three levels down (**My products are further down**, when Hoard doesn't offer them by itself). Each folder that far down becomes
a product of its own, named for its folder; from two levels down, the folder above it is who made it (type a name
under **Made by** to use it for all of them instead). Hoard lists what it would add before you choose **Add to Local**.
Files in the folders above are left out (the list says how many), Hoard's own downloads folder is never one of
them. They're copied or listed together, as you choose, and **Who or what it's for** applies to them all. Left where they are,
there can be any number of them. More than 500 could take a while, and Hoard says so first: you can keep using it
meanwhile, and stop it from **Tasks**. Copied, it's up to 500 at a time. Adding the same folder again later only adds the folders that are new: those already in Local are
marked in the list and left as they are. (Packages added with a beta of 3.0, before beta 6, aren't recognised this way.)

### From KonoAsset

Switching from [KonoAsset](https://github.com/siloneco/KonoAsset)? Choose **Bring in from KonoAsset...** in
Settings, under Bring in from another tool (or, the first time, in the setup assistant's last step), and choose KonoAsset's data folder: the one with
`metadata`, `data` and `images` in it (KonoAsset's Settings say where it is). KonoAsset needn't be running, or
installed. Before anything changes, Hoard says what bringing it in will do; then **Bring in** or **Cancel**.

![Where KonoAsset's library comes in, in Settings](https://hoard.furryup.link/img/docs/bring-in-konoasset-en.webp)

1. **Bring in from KonoAsset...**

- An asset whose BOOTH item is in your Hoard library is matched to that product. The rest become Local products,
  listed where they are: their files stay in KonoAsset's `data` folder, and KonoAsset's picture is the one chosen
  for each.
- Its tags become your tags, and so do its category and the avatars a wearable fits. An avatar is marked as an
  avatar and a world object as a world, unless you've said what it is.
- Its memo becomes the product's note (see [Library](Library#an-items-details)), with what it needs listed after
  it ("Needs: ..."), and a Local product's BOOTH page. A note you've written already stays.
- An asset with no files that isn't in your library is left out, and named.

Hoard only reads KonoAsset's folder: nothing in it is written, moved or deleted. It remembers what it brought in
(`konoasset.json` in its app-data folder), so bringing in again later adds only what's new. It reads KonoAsset's
lists as KonoAsset 1.0 and later write them.

### From BB's Library Manager

Switching from [BB's Library Manager](https://github.com/BunBnnuy/BBLM)? Choose **Bring in from BB's Library
Manager...** in Settings, under Bring in from another tool, and choose its root folder: the one with a folder for each
product in it, each with its `meta.json` (its Settings say where it is). It needn't be running, or installed. Before
anything changes, Hoard says what bringing it in will do; then **Bring in** or **Cancel**.

![Where BB's Library Manager's library comes in, in Settings](https://hoard.furryup.link/img/docs/bring-in-bblm-en.webp)

1. **Bring in from BB's Library Manager...**

- A product whose BOOTH item is in your Hoard library is matched to that product, and one whose folder is in Local
  already (added with **Add your own**, say) to that one. The rest become Local products, listed where they are:
  their files stay in its folder, its `thumbnail.png` is the picture chosen for each, and the page each came from is
  its page on a store (see [Changing it](#changing-it)). BB's Library Manager's own `meta.json` and picture aren't
  among their files. One named like a product in Local gets "BBLM" and its id after its name.
- Its tags become your tags, and a product it marks for adults is marked 18+, unless you said it isn't (**It isn't
  for adults**: your word wins).
- A product still downloading in it, one with no files that isn't in your library, and one that can't be listed
  (with why) are left out, and named.

Hoard only reads its folder: nothing in it is written, moved or deleted. It remembers what it brought in
(`bblm.json` in its app-data folder), so bringing in again later adds only what's new; a product taken out of Local,
or whose folder moved with its root, comes in again. **Stop**, in Tasks, stops it between products, and nothing is
brought in.

## Its picture

An item's tile shows one of its own images to begin with. To show another, open it and choose **Choose a
picture...**: any PNG, JPEG, WebP or GIF on your computer, made at most 640 pixels across (a still picture, saved as a
PNG or JPEG). Hoard keeps it in `local-pictures` in its app-data folder and copies it, as `_thumbnail.png` or
`.jpg`, into its own folder for the item: beside its copy, or in `Local/_linked/...` for one listed where it is, so
nothing in your folder is written. Hoard for Unity shows it too. **Rescan** keeps it. **Take the picture off** (or,
for an item listed where it is, **Use one of its own pictures**) goes back to one of its own. An item with a
`_thumbnail` image of its own shows that one: change that file instead.

## Changing it

![The buttons in a Local item's details](https://hoard.furryup.link/img/docs/local-details-en.webp)

1. **Edit...** its name, note and page.
2. **Choose a picture...** for its tile.
3. **Make a Unity package** of it.
4. **Remove from Local**.

**Edit...**, in an item's details, changes its name, who made it, its note, and its page on a store:
a product's page on Booth, Gumroad, Jinxxy, Payhip or itch.io, such as a free BOOTH item you downloaded yourself.
Renamed, its tags, its note, your choices for it (hidden, 18+) and its places in your sets go with it. Its files and
its folder aren't touched. Its details then open that page (**Open on Booth**, or its store's). Each item in Local
has a name of its own: one another item has is refused.

![Editing something in Local](https://hoard.furryup.link/img/docs/local-edit-en.webp)

1. Its name.
2. Its note, for you alone.
3. Its page on a store, if it has one.

With a page, **Fill in from its page** reads it, as anyone can see it, and fills in its name, who made it, the tags its
creator gave it (as suggestions), and its picture. A product its store marks for adults is marked 18+. Hoard asks
whether to, as soon as you give an item a page.

## Folders

![Folders in Local](https://hoard.furryup.link/img/docs/local-folders-en.webp)

1. Press a folder to open it.
2. What isn't in a folder comes after them.

Keep your own things together in folders, as Projects keeps projects. Choose some in Local (click with Ctrl, or
**Select**), then right-click one, and under **Folder** choose **New folder...**, or **Move to** a folder you have.
You can also drag them onto a folder. Local's folders show at the top of its filters, each with how many it holds,
with **All of Local** and **Not in a folder**. Choose one to see only what's in it. While all of Local is shown,
with no search or filter, each folder is also a tile at the start of the list, as in Projects, with its first
products' pictures tucked into it: what's in a folder is in its tile, not beside it. Click a tile to open the folder,
drop products on it to put them in, or right-click it to rename it. Search finds a product by its folder's name too.

A folder only keeps things together. What's in it stays where it always was: a copy stays in Hoard's Local folder,
and something listed where it is stays in your folder. Right-click a folder to **Rename folder...** (renamed to the
name of another, they become one), or **Take what's in it out**, which takes the folder away and leaves everything in
Local, in no folder. To take one product out, choose it and use **Take out of its folder**. Folders are kept with
Local's records, so they're there after a restart.

## Using it

- Local items are in Downloads under **Local**, with your tags, search and **Make an editable copy**. Once one has a
  page on a store, Local has a tab for each store, and one for those with no page.
- **Hoard for Unity** lists them under **Local** (0.4.0 and newer), and imports their `.unitypackage` files like
  any download. Its credits list includes them when they're in the project.
- An item listed where it is is only trusted from Hoard's own sealed records on this computer: if
  `Local/_manifest.json` is changed by anything else, Hoard and Hoard for Unity stop using the folders it names
  until you add them again.
