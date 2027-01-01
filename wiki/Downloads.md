Hoard keeps local copies of what you own on Booth, Gumroad and itch.io, and keeps them up to date when creators
update their files. Payhip is listed, not downloaded: see [Payhip](#payhip). Hoard no longer reaches
Jinxxy: your downloads from it stay, and you add new ones by hand (see [Jinxxy](Stores#jinxxy)).

## Downloading

![What Hoard says before a sync: which stores it reads, and that it then downloads anything new](https://hoard.furryup.link/img/docs/downloads-sync-en.webp)

- **Sync** (top right in the Library) reads what you own from each store you use, then downloads anything new,
  as one job. It says what it does, and on which stores, and starts when you choose **Start**.
- **The routine check** (in **Settings**: off unless you choose every 6 or 12 hours, once a day, once a week or
  once a month) runs by itself while Hoard is open: it reads your stores, checks your downloads (see [Checking
  your downloads](#checking-your-downloads)) and checks for updates. It downloads nothing itself: when it found
  something new or updated, both pages say so, with **Choose what to download** (the list **Download new** shows)
  and **Not now**. It leaves Payhip out (Payhip needs you there for its bot check), waits for any other job to
  finish, and when you're offline it tries again 15 minutes later instead of marking your stores as unreachable.
  Hoard doesn't run it while it's closed. With Hoard in the background, a notification from your system
  says how many new products and updates it found (never their names): once, and again only when it finds more.
  Turn that off in [Settings](Settings).
- **Your tasks go first.** Start something while the routine check runs and the check stops safely to make way;
  Tasks says so, and it carries on after yours. Anything you start also waits ahead of automatic ones in Tasks.
- **Download new** (top right in Downloads, and at the top of **Stores**) downloads without refreshing your Library
  list first, from the stores switched on in [Settings](Settings). A store's **Download** button does
  one store. Each first lists what it would get:
  what's in your library with nothing on disk yet, and the updates the last check found. Untick anything you
  don't want this time; left all ticked, it downloads everything new as before. Where Hoard knows a product's
  files before downloading (an update's new and changed files, and a Booth product's files), **Choose files**
  under it lists them to untick one by one; what you leave out is listed as skipped, and Hoard remembers it:
  it's left out of that product's downloads from then on, Sync and the routine check included, and comes unticked
  in this list, to tick again whenever you like. Files your rules leave out (**Files to leave out**, in
  [Settings](Settings): PSDs, say, or files named with Quest) come unticked too. **Always skip** leaves a product
  out of every download and sync, including automatic ones, until you choose **Stop skipping** (under **Always
  skipped** in the same list). **Update all** lists the updates the same way.
- **Download** in an item's details (in the Library) downloads just that product, and so do **Update** in
  Downloads and **Download** for several selected products in the Library. A product you always skip still
  downloads when you choose it like this. For one product, Hoard first asks which of its files to save: see
  [Which files to save](#which-files-to-save). Hoard goes straight to it on Gumroad (its download
  page). On Booth it still reads your library list (Booth lists the files there), and on itch.io it asks
  itch.io's API.

Progress shows as Hoard works. At the end, a summary lists what's new, what was updated, what was skipped and
anything that couldn't be downloaded, with the reason. A file that fails to download is tried again first (twice,
after a short wait; **Failed downloads** in [Settings](Settings)), unless the store says it isn't there or isn't
yours.

### Which files to save

![Hoard asking which files of a product to save](https://hoard.furryup.link/img/docs/downloads-which-files-en.webp)

1. Untick what you don't want.
2. Download the ones that are ticked.

Before one product downloads (**Download** in its details, **Update** in Downloads), Hoard asks **What files do
you want to save?**. It says what the product contains, such as "2 Unity packages, 1 Substance Painter
project, and 3 compressed files", then:

- Its files, listed by kind and all ticked (open from the start, so you see what you can choose), to
  untick what you don't want this time; **Download these** gets the rest.
- **Download everything** gets all of it.

Where the store doesn't list a product's files before downloading (Gumroad and itch.io, and Booth when
your library list doesn't have them), Hoard looks at its download page first, as a short task of its own (**See
what's in it** in Tasks). Nothing is downloaded. You can download once its whole list is in, so
you choose from all of it. When that task waits its turn behind another (a download that's running), **Download
everything** works meanwhile and waits its turn too.

Hoard remembers what you leave out of each product, and asks again whenever you download from it later or it gets
an update: what you left out before, and what your rules leave out (**Files to leave out**, in
[Settings](Settings)), comes unticked. Tick everything and Hoard forgets the choice. **Download more of it...**, in
a downloaded product's details in Downloads, lists only the files it has that aren't on disk, to choose from the
same way. To download straight away instead, turn off **Ask which files to save, before a product downloads** in
[Settings](Settings): what your rules and earlier choices leave out still stays out.

A check for updates doesn't list a file you've left out, new on the store or changed: **Update** wouldn't
download it either. A downloaded product's details in Downloads also have **Delete** beside each of its
files, to delete just that one (after you confirm; its previous versions go with it) while the rest stays
downloaded. It's left out of the product from then on, as if you'd unticked it, so Sync doesn't bring it back. The
details list it under **Left out**, with the others you left out, each with **Download** to get just it again.

### One thing at a time, in turn

Hoard does one big job at a time, but you don't have to wait for it: start a sync, a download, a refresh or a sign-in
while something is running, and it's **queued**, and starts when its turn comes. The same job isn't queued twice.

![The Tasks window: one running, one waiting, and the ones that have finished](https://hoard.furryup.link/img/docs/downloads-tasks-en.webp)

1. **Stop** the one that's running. What it has done so far is kept.
2. Take one that's waiting off the queue.
3. **Progress**: what it's doing, line by line.

**Tasks** (next to Library and Downloads) shows what's running, with its progress, what's waiting, and what
finished, newest first, each with how it went (**Done**, **Partly done** when a store couldn't be read or a file
couldn't be downloaded, **Failed** or **Stopped**), how long it took, any problems and its full progress. A sync
that can't read any of your stores (offline, say, or signed out of them all) fails and says which, without trying
to download. A store that stops answering partway through (your connection drops, or the store goes down) is
stopped once three of its downloads in a row have failed and Hoard can't reach it: the sync says so at the top of its
problems and goes on to your other stores, what came before is kept, and the next sync tries the rest. While a download runs, its panel tucks itself away after 10 seconds, so **Stop** isn't
always under your hand: what's downloading stays in the bar, and choosing it there brings the panel back. The panel
closes by itself a few seconds after a job that went well; one with problems comes back, and stays until you close
it. Take a
waiting job off the queue with its **×**, or **Clear** them all; **Stop** stops a download or sync within a few
seconds. **Force stop** ends any task at once (a refresh or a sign-in too): it closes the store's browser, the
sign-in window or the browser download straight away, and keeps what finished. What's running also shows beside the store tabs; click it to open Tasks. The list of finished tasks is
kept between runs (the last 60), in `tasks.json`. While your hidden library is locked, hidden products' names are
left out of it.

**Tasks side by side**. A small task runs beside what's running when they don't use the same
thing: reading a product's list of files, adding to Local (and rescanning or taking out), bringing in from KonoAsset,
deleting downloaded files and checking downloads. Each shows in Tasks with its own progress, **Stop** and **Force
stop**. Two that use the same thing still take turns: a product's files are read beside a download from another
store, not the same one, and a check of your downloads waits for a download, which it would read part way. A
setting a running task uses waits for it too (the store it's reading, the store browser, the downloads folder),
and the rest change at once: turning off a store a download isn't from, say. A set's prices are read beside
whatever runs. Since 6.0.0 beta 5, reading a store (**Refresh**, **Quick refresh** and its wishlists) and signing in or
out run beside a download too, when the download is from another store. In Stores, only the buttons of a store that's in
use wait.

**Changes you make show at once** (6.0.0 beta 5). A tag, a note, a type, archiving, hiding, removing, sets and Local's
folders show the moment you choose them, and Hoard saves them behind that. If one can't be saved, it goes back as it was
and Hoard says why.

**Stop** pauses safely within a few seconds, even part way through a big file. A file Hoard downloads itself
(Gumroad, itch.io, and Booth unless it turns Hoard away) resumes where it stopped next time; one the
browser downloads (Booth when it does) starts again. Everything that finished is recorded. If the store's
browser has stopped answering, so the job can't notice Stop, Hoard closes that browser after 20 seconds and the
job ends; Hoard's log notes where it was waiting. A job that goes 5 minutes without any progress says so, and
the log notes where it is (**Open logs folder** in [Settings](Settings); see
[Where Hoard keeps things](Where-Hoard-Keeps-Things)).

If a store's browser closes by itself part way through (Booth through the browser, say), Hoard opens it
again and tries the product it was on once more, then carries on. If it keeps closing, Hoard leaves the rest of
that store for next time, with one message saying so, rather than a failure for every product left.

### Closing Hoard while it's working

In Hoard's own window, closing it minimizes Hoard to the taskbar (the Dock on a Mac), and Hoard carries on with
whatever it's doing; click it there to bring the window back. **Quit Hoard** in Settings quits. To have the close
button quit instead, turn off **Closing the window minimizes Hoard to the taskbar** in [Settings](Settings).

With that off, closing Hoard's window (or **Quit Hoard** in Settings) while something is running, or waiting its
turn, asks what to do:

- **Stop it, then close:** what's waiting is taken off the queue, what's running is stopped as **Stop** does,
  and Hoard closes as soon as it has.
- **Minimize, and keep working** (in Hoard's own window): the window goes to the taskbar and Hoard carries on.
- **Close now:** Hoard closes at once, ending any store browser it has open. Use it if stopping takes too long.

![What Hoard asks when you close it while it's working](https://hoard.furryup.link/img/docs/downloads-closing-en.webp)

### While it works

While a file downloads, the download panel and Tasks show a progress bar with how much has come in, how fast,
and how long is left (for a file coming through the browser, how much and how fast: the browser doesn't say how
big it is). A download that stops coming in
(the store stops sending it but doesn't hang up) is given up on after 2 minutes with nothing new, and tried again
like any other failed download, so it can't hold up the job, or the jobs waiting after it.

A sync, a refresh and a full refresh count as they go (Booth's items, Gumroad's purchases, each store's product
pages), and the download panel, Tasks and the task in the bar show that count as a bar, "7 of 40". Once a few have
gone by, they also say about how long that count has left, from how fast it's gone so far. Each store, and each step,
is counted again from its start. While Hoard waits (a store asking it to slow down, a big file coming in), no time is
said: what it's waiting for is what the task says, and the bar is dimmed until the count moves again. When the task
finishes, stops or fails, the time left goes with it.

Hoard waits a moment between pages on a store (1 second from the start of one to the next, `request_delay` in
[`config.json`](Settings#settings-only-in-configjson)) to stay polite. Products' own pages (their creators' tags,
and whether they're for adults) are read from each store beside the others, since they're different sites.

## Your downloads folder

Downloads go to a `Hoard` folder in your Documents unless you choose another in [Settings](Settings). Inside,
everything is sorted by store, creator and product:

```
Hoard/
  Booth/
    Kitsu Studio/
      Rusk Avatar Base/
        Rusk.unitypackage
        _thumbnail.png
        asset.json
    _manifest.json
  Gumroad/  Jinxxy/  Itch/  Payhip/
  catalog.json
  tags.json
```

- A product keeps its folder even if it's renamed on the store.
- Two products or files whose names clean up alike never share a folder or overwrite each other.
- Names are cleaned before anything is saved, including invisible characters that could make a program's name
  look like a picture's.
- Downloads only ever go inside this folder.

The files Hoard writes there (`catalog.json`, `tags.json`, `asset.json` and each store's `_manifest.json`) are
explained in [Where Hoard keeps things](Where-Hoard-Keeps-Things).

### Library folders on other drives

When your downloads drive fills up, add a folder on another drive in [Settings](Settings), under **Library
folders** (up to 10): in Hoard's window, **Add a folder…** opens your system's folder picker and adds the one you
choose; or type its path. Each is laid out like the downloads folder, a folder per store, and Hoard reads them all as
one library: Downloads, Hoard for Unity, the routine checks and syncing cover every one.

- **A tab for each folder.** Once you've added one, Downloads has a tab for every library folder after the stores'
  tabs, named for the folder and its drive ("Hoard (E:)"), with how many downloads it holds. Choose one to see only
  what's in that folder; choose it again, or **Everything**, to see them all. A folder whose drive isn't connected
  shows its tab dimmed.

- **New downloads** go to the downloads folder. A product already in another folder is kept up to date there.
- **Moving products:** open one in Downloads and, under **Library folder**, choose where and **Move here**; or
  choose several (as in the [Library](Library#choosing-several-at-once)) and use **Move** in the selection bar
  (each move is a task of its own). Hoard
  copies its files, checks each one by size and fingerprint, and only then deletes them where they were; if
  anything goes wrong, it stays where it was. Anything of your own in its folder isn't moved. Follow it in Tasks.
- **A drive that isn't connected:** its products are left out of Downloads until it's back, and a sync skips them
  rather than downloading them again. The routine check says which folders it couldn't check.
- **Removing a folder** in Settings only stops Hoard reading it; its files stay, and come back when you add it again.
- A library folder can't be inside the downloads folder or another library folder, or around one, and can't be
  Hoard's own folder or **Hoard Edits**.

## Updates from creators

![Asset updates, in Downloads](https://hoard.furryup.link/img/docs/downloads-updates-en.webp)

1. **Asset updates** shows only what has newer files on its store.
2. **Check for updates** looks again.

A file counts as **updated** when the store offers a new version of it: a different size or file link on
Gumroad or Booth, or a new name or size shown for the same file on itch.io. Updated files are downloaded again and listed as updated in the summary. (When the new version has
a different name, the old file stays in the folder too; Hoard never deletes your files.)

### Sets

A set groups products you use together: an avatar, its outfits and hair, and the shaders they need. **Sets** is a
tab beside the stores, here as in the Library: each set is a big tile, and opening one shows its downloaded products
as their usual tiles, then the rest (not downloaded, or not yours yet). A set can hold products whether they're
downloaded or not, and be shared as a link: see [Sets](Sets). Choosing several products then **Sets** in the
selection bar (or right-click) makes a set of them or adds them to one; a product's details list its sets, with
**Add** and **×**. Hoard for Unity's **Import set** imports a set's downloaded products in one go (see
[Hoard for Unity](Hoard-for-Unity)).

### Previous versions

When an update replaces a file (the same name, new contents), the old one is kept: it goes to
`_Previous versions/<date and time>/` beside it, in the product's own folder (or the subfolder of it the file is in,
as some Gumroad products have; these are listed too). A product's details in Downloads list them under
**Previous versions**, with when each was replaced and **Restore**, which puts it back as the current file and keeps
the one it replaces there in turn, so you can change your mind. Hoard keeps the last one of each file unless you
choose otherwise in [Settings](Settings) (**Previous versions**: none, or the last 1, 2, 3 or 5); older ones are
deleted. They stay out of everything else: the files Hoard checks, Disk space and Hoard for Unity only see the
current files. **Delete downloaded files** deletes a product's previous versions too, and **Move to** takes them
along.

### Checking for updates without downloading

**Check for updates** (in Downloads, under **Asset updates** on the left) reads your stores the way a download
would, but downloads nothing. It lists each thing you've downloaded that has newer files on its store: files
the creator **added** since you downloaded it, and files they **changed**. They show in the **Asset updates** view (apart from **Hoard updates**, which are new versions of Hoard itself),
and with an **Update** badge on the card. Choose **Update all** there, or open one and choose **Update** to
download just that one. Each item's details also have **Check for updates**, to check only it. In the Library,
an item with updates says **Update available**, with a link to it in Downloads.

What counts as changed depends on what each store shows: a new file, size or file link on Booth and Gumroad,
itch.io's checksum (or else the name, size and date it shows). A file you deleted from your computer isn't counted as an update; **Download new** fetches it again. Payhip isn't
checked, because Hoard doesn't download from it, and nor is Jinxxy, which Hoard no longer reaches.

## Resuming

A download that stops partway leaves a `.part` file, and the next download picks up where it ended. Hoard only
adds to it the part of the file that follows, and only puts the file in place once it's complete, so a file is
never stitched together from two versions: if the creator changed the file in the meantime, it's downloaded
again from the start. Beside the `.part` file Hoard keeps what the store said about the file when it started (its
ETag, date and size, in `.part-info`), and only resumes when the store says it's still that file.

## The Downloads view

![The Downloads page, with its parts numbered](https://hoard.furryup.link/img/docs/downloads-en.webp)

1. **Asset updates**: what the stores have a newer version of.
2. **Disk space**: what takes the most room.
3. **File types**: only products with a `.unitypackage`, say.
4. **Add your own** packages and folders, to [Local](Your-Own-Packages).
5. **Download new** gets everything you haven't downloaded yet.

- **Search** matches names, creators, tags and file names, with the Library's prefixes (`type:zip` is a kind of
  file here: see [Finding things](Library#finding-things)). Filter by store, creator, tag or **File types**, and
  sort by name, creator, store, **Recently added** or **Largest first**. The sort you choose is the Library's too, and Hoard
  remembers it next time it starts; **Largest first** is only here, so the Library sorts by name meanwhile.
- Open a product to see its files, sizes and folder. **Open folder** opens it in Explorer (or Finder), **Show in
  folder** shows one file there, and **Copy path** copies the folder's location.
- A file that's been moved or deleted since it was downloaded shows as missing. **Rescan** (in the **Menu**) checks the
  folder again, say after you've tidied it yourself. A product with something wrong (files missing or changed, a
  download that didn't finish, a Local folder that's gone) has a mark on its tile, and the **Problems** view
  (while there are any) lists them: see [Something wrong with a product](Library#something-wrong-with-a-product).

![A downloaded product's details, with its files](https://hoard.furryup.link/img/docs/downloads-details-en.webp)

1. **Open folder** shows its files on your computer.
2. **Make an editable copy**, to change anything in it.
3. **Look inside** a package without importing it.
4. **Check for updates** for this product alone.
5. **Download more of it...**: the files you left out.

## Look inside

**Look inside** (beside each `.unitypackage` and `.zip`) shows what it holds without importing
anything, and takes nothing out until you choose **Extract** (below). A Unity package's files are listed in their folders (each opens as you choose it), with
their sizes and the preview pictures Unity keeps inside the package; **Search in it** finds a file wherever it
is. A `.zip` lists its files, and what each Unity package in it holds. One locked with a password says so (the
store page usually gives the password), and one that isn't what its name says, or is damaged, says that. Hoard
keeps what it read (in its `cache` folder) for the 40 files you looked inside most recently, so a second look
is instant: up to 64 MB of preview pictures for one file (past that, the rest show their kind), and 512 MB in all.

![Look inside, open on a package of textures](https://hoard.furryup.link/img/docs/look-inside-en.webp)

1. Search in the package.
2. Tick the files or folders you want.
3. Extract the ones you ticked.
4. Or **Extract everything**.

### Pictures of its images

An image Unity left no picture of has one too: Hoard makes
it as you scroll to it, from the `.png`, `.jpg`, `.gif`, `.webp`, `.bmp`, `.tga` and `.psd` files in a package or loose in a `.zip`.
Press any picture to see it larger. Hoard keeps the small copies with the rest of what it read, and leaves out an image over
48 MB or 72 million pixels.

### What's in a prefab

**What's in it**, beside a `.prefab`, lists its parts as you'd see
them in Unity: each thing you can see, what it's in, the model it's from, its materials with a picture of each, and whether it's
**Hidden** at first. Hoard works that out as the avatar does, from the prefabs inside it, its animators, and VRCFury's and
Modular Avatar's toggles. It also says what the prefab uses that isn't in the download, such as the avatar an outfit is for.
To see it in 3D, [Hoard for Blender](Hoard-for-Blender-Guide#prefabs) imports it.

### Code in it

![A package with code in it, in Look inside](https://hoard.furryup.link/img/docs/look-inside-code-en.webp)

1. **Only code** shows just those files.
2. What a file is: **Editor** code runs in Unity itself.

Unity compiles and loads a package's scripts (`.cs`, and old
`.js`) and its DLLs and other plugins (`.dll`, `.so`, `.dylib`, `.bundle`) as soon as they're imported, so Look
inside says what code a package holds, above its files: how many of each, how many run in the editor (in an
`Editor` folder, under an editor-only assembly definition, or a plugin whose import settings load it there), which
are from a tool Hoard knows by its GUIDs (lilToon, Poiyomi Toon, Modular Avatar, VRCFury, NDMF, Avatar Optimizer,
the VRChat SDK), so the rest stands out, and where the rest goes. Each is marked in the list (**Script** or
**DLL**, and **Editor**), and **Only code** lists just them. A package with none says "No scripts or DLLs". In a
`.zip`, the same for each package in it, and for scripts and DLLs loose in it. A file with code has a **Code** mark
in its product's details, saying what when you point at it, once Hoard has read it in the background (as it does
for what it needs). It's information, not a verdict: Hoard doesn't judge whether a package is safe, and sends nothing
anywhere to be checked. Most code is what a product needs (lilToon's, Modular Avatar's); it's worth knowing what's
there before importing, from any creator.

### Taking files out

![Two files ticked in Look inside, ready to be taken out](https://hoard.furryup.link/img/docs/look-inside-extract-en.webp)

1. Tick the files or folders you want.
2. Take out the ones you ticked.

**Extract** (in **Look inside**) takes files out. Tick the files and folders you want (a folder brings
everything in it, and searching lets you tick what it finds), then **Extract the N chosen files**, or **Extract
everything**. Hoard writes them into a new folder named after the product and the package, in **Extracted** in your folder for
editable copies (**Hoard Edits** beside your downloads folder, or the one `edits_root` names), and opens it. A Unity
package's files go where their paths say (`Assets/...`); tick **With Unity's .meta files** to have each one's
`.meta` beside it, a folder's too, under the name Unity looks for even when a file was renamed " (2)" for a name
already taken. A material (`.mat`) brings the
images it uses, wherever they are in the package, unless you untick **With the images their materials use** (6.0 beta 10); beside
it, Hoard says how many more files that is, and whether some of them aren't in the download. A zip's files go where their names say, and the files from a Unity package in a zip
go in a folder named after that package, where it is in the zip, so two of the same name stay apart. Nothing is
written outside that folder, whatever a package's paths say, nothing already there is written over, a name no
system allows is changed to one that works, and files get the permissions any new file does. Hoard checks
there's room first, and stops if the disk fills. A file it can't write (a path too long for your system, or a
file of the same name where a folder should go), one a zip locks with a password, and one whose path leads
outside the folder are left out, and Hoard says which and why; the rest still come out.

## What it needs

![What it needs, in a product's details: lilToon, Modular Avatar, the VRChat SDK and the avatar it's for, each with a way to get it](https://hoard.furryup.link/img/docs/what-it-needs-en.webp)

**What it needs** (in a product's details) lists what its packages use that isn't in them: tools such
as lilToon, Poiyomi Toon (with the version its materials were made with), Modular Avatar, VRCFury, NDMF, Avatar
Optimizer and the VRChat SDK, each with **Get it** (its own website); and whether it also uses files from other
products (often a base avatar or a paid shader). Hoard works it out by reading each package once, in the background
while nothing else is running, and again only when it changes: Unity names everything an asset uses by an ID, so
the IDs a package's materials and prefabs name, less its own, are what it needs from elsewhere. Hoard knows the
tools' IDs from their own published releases.
Hoard for Unity uses the same list to warn you before importing.

## Checking your downloads

When you choose **Check now**, and as part of the routine check if you've turned it on in Settings, Hoard checks
that your downloads are as it downloaded them: every file there, the size it was downloaded at, and unchanged
since. The first check reads each file in full and keeps its fingerprint (SHA-256) in Hoard's records; later checks read a file again only if its
size or modified time changed, so they're quick. A file downloaded since the last check isn't read until the
next one: it was checked as it came in. It also checks the seal on Hoard's own records.

![What the check found: two files that changed, and one that's missing](https://hoard.furryup.link/img/docs/downloads-checking-en.webp)

1. **Download again** gets the store's file back.
2. **Keep it as it is**, if you changed it yourself.
3. **Forget it**, if you don't want the missing file any more.

The Downloads sidebar says when it last checked and what it found, with **Check now**. When it found files changed
or missing, **See what it found** lists them by product, each with what you can do about it:

- **Download again** gets it again as the store has it. A changed file is first moved to the product's
  `_Previous versions` folder, so nothing of yours is lost. Several at once go as one task.
- **Keep it as it is** (a changed file): it may be your own edit. Hoard takes its fingerprint again, so it's fine
  from then on.
- **Forget it** (a missing file): Hoard stops expecting it, and leaves it out of that product's downloads from then
  on, so a sync doesn't bring it back. Tick it again when Hoard asks which files to save to get it back.
- **Show in folder** (a changed file) opens its folder.

Products you've removed aren't checked: their files are yours to keep or delete. **Keep every change** and **Download them all again** do the same for all of them. The check is a task like a
sync, so Tasks lists it too, with its log. A file that changed may be your own edit; see the next section for
editing safely.

## Disk space

**Disk space** (beside Downloads, Updates and the rest) lists every download biggest first, with how much
it takes, and how much they take in all. You can sort it another way there too. That sort is Disk space's own: the
sort you chose for the rest of Downloads stays as it was.

![Disk space at a glance: what takes up the room, what's free on the drive, and what could be freed](https://hoard.furryup.link/img/docs/downloads-disk-space-en.webp)

**At a glance**, above the downloads, counts the same downloads in four ways. Its totals are those of the
downloads below it.

- **What takes the room:** the biggest kinds of file, stores or creators, as bars, biggest first. Choose which with the
  tabs above the chart (or the arrow keys, once one has focus). Unity packages, 3D models, layered images and the rest
  are the kinds the file chooser names. Past the eighth, the rest are summed under the chart.
- **Drives:** each drive a library folder is on, with what Hoard's downloads take on it, what everything else takes,
  and what's free. Two library folders on one drive are one drive here. A library folder whose drive isn't connected
  says so.
- **What could be freed:** each with the room it would free and **Show them**, which shows just those downloads below
  (as the choices under the bar do):
  - the same file kept twice;
  - products from more than one store, if you kept the biggest copy of each;
  - downloads in no Unity project;
  - archived products.
- **How it grew:** what the downloads here now take, by when Hoard first saw each one. What you've deleted isn't
  counted. A download from before Hoard noted the date is left out, and the chart says how many.

Every chart has **The figures** under it, its values as a table. **Hide** folds it all away, and Hoard remembers that
next time.

Ways to narrow the downloads down:

- **Same file kept twice:** files of 1 MB or more you have more than once: in two products (a bundle and the
  product also sold on its own, the same package bought from two stores) or in two library folders. It says how
  much you'd free by keeping one of each. Open a product to see which of its files are elsewhere, and where.
  This uses the fingerprints [Checking your downloads](#checking-your-downloads) keeps, so it reads nothing
  itself: a file the check hasn't fingerprinted yet, or that changed since, isn't compared, and the view says how
  many there are, with **Check now**.
- **From more than one store**: products you have from several stores, each downloaded (copies of one
  product, as Hoard stacks them: the same name by the same creator, or the same picture). Choose which store's copy
  each keeps, one by one or for all at once (**Keep the copy from** a store, **In every one**), then **Remove**: the
  other copies leave your library, so a sync doesn't download them again, and their downloaded files are deleted
  (anything of your own in their folders stays). **Restore**, under **Removed** in the [Library](Library), brings one
  back, to be downloaded again. Nothing is removed until you've chosen and confirmed. A copy is removed by its
  product key (its store and name without versions or labels, as tags use), so one that shares its key with the copy
  you keep, or with another of your products (Booth's "Hair Pack 1" and "Hair Pack 2"), isn't offered for removal:
  it would take that with it.
- **Not in any Unity project:** downloads none of your projects use, as Hoard for Unity reports them (see
  [Projects](Hoard-for-Unity#projects-in-hoard)).
- **Archived**: downloads of what you archived in the Library. Their files are still on disk.

Choose several (tick their boxes, Ctrl- or Shift-click, or **Select** on a touch screen), then use the selection
bar or right-click: **Tags**, **Sets**, **Projects** (put them in a Unity project, or start a new one with them: see
[Projects](Projects#from-anywhere-in-your-library)), **Move** (to another library folder), and under **More**, **Archive** (as in
the Library; the files stay) or **Delete downloaded files** (after you confirm; anything of your own in their folders
stays, and what's in your library can be downloaded again). For your own in Local, there's **Remove from Local** there
too: see [Your Own Packages](Your-Own-Packages). Those work in every view, not just this one. Your own folders listed
in Local where they are aren't counted: they aren't Hoard's to free.

## Changing a download: make an editable copy

Hoard keeps the downloads folder as the stores sent it: a sync replaces a file there that was changed, so edits
made there are lost. To change a texture or anything else, open the product and choose **Make an editable copy**.
Hoard copies its files into a folder of their own, in **Hoard Edits** beside your downloads folder (or the folder
`edits_root` names in `config.json`). The copy is added to **Local**, listed where it is, as
"<name> (editable copy)", and its details open there; before, Hoard opened the folder. A read-me there says what it is.

![What Hoard says before it makes an editable copy](https://hoard.furryup.link/img/docs/downloads-editable-copy-en.webp)

- Hoard never checks, updates or replaces the copy, and each copy is a new folder (`Rusk (2)` beside an earlier
  one), so your edits stay yours.
- Only files that still match what Hoard downloaded are copied. One that was changed or replaced since is left out,
  and the read-me names it, so a file someone else changed isn't passed on as the store's.
- What you add to the copy later (a texture from a website, a tool someone sent you) hasn't been checked by
  Hoard. Be as careful with it as with any download.

## Payhip

Hoard doesn't download from Payhip: its check for automated browsers made that unreliable. Your Payhip purchases
are in the Library, each with **Open on Payhip**, where you download the files from Payhip. **Sync** and
the download buttons leave Payhip out. What earlier versions of Hoard downloaded from Payhip stays in the
`Payhip` folder, and in this view. See [Stores](Stores#payhip).

## itch.io

itch.io's files go in the `Itch` folder. Game builds (files marked for Windows, macOS, Linux or Android) are
skipped unless you turn off **Skip game builds** in [Settings](Settings), and files kept on other websites are
skipped too; both are listed in the summary. See [Stores](Stores#itchio).
