**Projects** (at the top of either page) is your Unity projects: make one ready to use, with the packages and the
products from your library it needs, open it in Unity, and change its packages. It
takes the whole window, with its views as tabs along its top: **Projects**, **Repositories**, **Backups**, **Unity and
folders**, and **Logs**. Rows alternate in colour, and the one under the pointer is outlined.

It's the same list of projects as [ALCOM](https://vrc-get.anatawa12.com/en/alcom/)'s and the VRChat Creator
Companion's. A project you add or take off in any of the three is added or taken off in all of them, and Hoard keeps
the Creator Companion's other settings as they are. Hoard does what ALCOM does from its own code, so it doesn't need
ALCOM or the Creator Companion installed: it chooses the same package versions, and makes the same projects.

## The list

![The list of projects](https://hoard.furryup.link/img/docs/projects-en.webp)

1. **New project** makes one.
2. **Add a project...** lists one you already have.
3. A project: choose it for its details.
4. **Backups** of your projects.

Each project shows its kind (avatars or worlds), its Unity version, and when you last opened it, on its tile too
(6.0.0 beta 15; rest the pointer on it for the date); the one you opened
last is marked **Last opened**. **★** makes it a favourite, at the top of the list. A project also shows what's new for it, two ways apart: how many
of its packages have newer versions (outlined), and how many products from your library in it have updates (filled,
from what [Hoard for Unity](Hoard-for-Unity) reported of it).

### A project's details

![A project's details](https://hoard.furryup.link/img/docs/project-details-en.webp)

1. Its picture. Press it to choose your own.
2. **Open in Unity**.
3. How many packages have newer versions. Press it to see them.
4. **Make it a favourite**, and it stays at the top.

Choose a project to open its details beside the list, as a product's open beside the Library: its
letters in its kind's colour, where it is, its size on disk, when it was last opened and made, how many packages and
backups it has, and what's new (each leads to it: its packages in **Manage**, its products in what Hoard for Unity
reported). Then **Open in Unity**, **Manage** (its packages and more) and **Show in folder**; under **Organise**, the
favourite, **Back up...**, **Rename...** and **Take off the list**; its folder and tags, changed right there; what takes its room
(its assets, its packages, Unity's cache, and everything else); its packages, each with any newer version; what Hoard
put in it from your library; and its backups, with **Back up...** and **See backups**. Unity's cache (its `Library`
and `Temp` folders) is made again when the project's opened, and a backup leaves it out. Choose the project again, or
**×**, to put its details away. A project whose folder has gone (moved, or on a drive that isn't connected) says so,
with **Take off the list** in its details.

**Rename...** renames the project's folder where it is, and it stays where it was on the list, under
its new name, with Hoard's notes on it (its favourite, folder and tags, what went in from your library). It's refused
while Unity has the project open, and for a name that's taken beside it or that a folder can't have. Unity Hub's
list and the project's backups keep the old name: add it to the Hub again if you use it.

A project's details put it in a folder of your own (**Folder**: one you have, **New folder...**, or **Not in
a folder**) and give it tags (**Tags**: type one and **Add**, or **×** to take one off): words to find it by, such as
`quest` or `poiyomi`. They're Hoard's own (the Creator Companion and ALCOM have only a favourite). Once a project is
in a folder, the folders show in a sidebar at the list's left (a row above the list in a narrow window), each
with how many projects it holds: choose one to see just its projects, **Not in a folder** for the rest, or **All
projects**. Right-click a folder there, or its tile, to **Rename folder...** (its projects move with it) or **Take
its projects out** (so it goes). Choose a tag in a project's details to see those that have it, and choose it again,
or its **×** in the sidebar, to see them all. **Find a project** looks at folders and tags too. Or drag: drop a project on another to make a folder of them, named as it's made (on one that's in a folder, it goes
in that folder), or on a folder's tile or its name in the sidebar to move it in. A small copy of
the project follows the pointer as you drag, and a folder's tile opens a little as it's dragged over.

### Tiles or a list

**List** and **Tiles** (beside **Add a project...**) choose how the list shows, as ALCOM's and the
Creator Companion's grid view do, and Hoard remembers it. As tiles, each project is a tile in its kind's colour, twice
as wide as it's tall, and (with all projects shown) each folder is one tile drawn as a folder in Hoard's gold, half a
project's width, its first projects tucked into it and how many it holds: choose it to see them.

### Pictures on the tiles

**A picture for a project**: choose the picture at the top of a project's details (its letters in its kind's
colour, until it has one) to pick one from your computer, or drop a picture on it, or paste one while its details are
open (Ctrl+V, or Cmd+V on a Mac). It shows on the project's tile, over its letters, with its kind's colour along its
foot, and on its paper in its folder's tile. **Take the picture off** goes back to its letters. It's made smaller (at most 640 pixels across) and kept in Hoard's own folder,
never in the project, and it stays with the project when it's renamed.

**Its scene, by itself** (6.0 beta 10): a project with [Hoard for Unity](Hoard-for-Unity#your-scene-on-its-tile) 0.13.0 or newer in it
shows its scene there, as you last saw it in Unity, until you choose a picture of your own. It's blurred when the project
uses a product for adults, as the product's own picture is, and left out while **Products for adults** is turned off. While your hidden library is locked, the scene is left out for a project that
uses a hidden product, and for one Hoard for Unity hasn't said anything about yet (it does once you open its window there).

### Adding projects you have

**Add a project...** lists one you already have: in Hoard's own window it opens your computer's folder picker, in your
projects folder (in a web browser, you type the folder's full path). **Take off the list** leaves its folder as it is;
to delete a project from your computer, see [Managing a project](#managing-a-project).

To add many at once, choose the folder they're in. Hoard looks in it and in the folders in it, two down, and lists the
Unity projects it finds, with their Unity versions. Each one that isn't in the list yet is ticked, and the ones that
are already in it are shown apart. Hoard also says how many folders in it aren't projects. Untick any you don't
want, and **Add them** lists the rest together, each with its folder where it is. Each one is checked on its own, so
one that can't be added (gone since, or not a project after all) doesn't stop the others: Hoard says which were
added, which were in the list already, and which couldn't be, and why. Adding the same folder again adds nothing
twice. Hidden folders, links, and the folders inside a project aren't looked in.

Projects you've opened Hoard's window in ([Hoard for Unity](Hoard-for-Unity)) that aren't on the list show below it,
with what they use and their credits, and **Add to the list**.

## A new project

![The New project page](https://hoard.furryup.link/img/docs/project-new-en.webp)

1. Its name.
2. What it starts from: avatars, worlds, blank, or a template of yours.
3. The packages and products to put in it.
4. **Make the project**.

**New project** makes one in your projects folder, from:

- **VRChat Avatars** or **VRChat Worlds**: VRChat's templates (the same as ALCOM's), for Unity 2022.3.22f1 (the
  VRChat SDK's own version), 2022.3.6f1 or 2019.4.31f1. The VRChat SDK is installed in it from VRChat's repository.
  From Hoard 6, Unity 6 (6000.0.67f1) can be chosen too. While VRChat's SDK for it is an open beta, it says so, and a
  new project never starts with it: see [Unity 6](#unity-6).
- **Blank**: an empty project, for any Unity you have.
- An ALCOM template (`.alcomtemplate`) you have, which ALCOM keeps in the Creator Companion's folder, in
  `vrc-get/templates`.

A Unity version marked ✕ isn't installed on this computer: the project is made either way, and Unity Hub installs
that version to open it. The name is checked as you type, as ALCOM checks it (a name Windows can't use as a folder
name, one already there).

[Hoard for Unity](Hoard-for-Unity) is in a new project to begin with (its repository is added for you if you haven't
got it); click it to leave it out. **Add packages** opens a view of its own: every VPM package from your repositories
that works in the project's Unity, in groups by the repository it comes from (VRChat's own first, your package folders
last; each folds away, and what you find opens its group), to tick (with a version, if you'd rather not have the newest), then **Add the
chosen packages**. **Used most in your projects** comes first: the packages your projects ask for most, with how
many ask for each (not VRChat's own SDK, which the template gives). **Add Assets** opens Downloads in **Select** mode, for this project: tick
the products you want, then **Add to project**, and you're back at the new project as you left it, with them in
(**Cancel** goes back without them). A product with several packages (one for PC, one for Quest, a few variants)
asks which this project needs. **Put in a set** puts in what's downloaded of one of your [sets](Sets). What's
chosen shows as each product's library tile, with **Leave out** on it; a product with several packages lists
them on its tile, each with a × to leave out just that one.
What the products need ([What it needs](Downloads#the-downloads-view): lilToon, Poiyomi Toon, Modular Avatar, VRCFury,
NDMF, Avatar Optimizer, the VRChat SDK) is offered beside them, to add with a click; the repository it comes from is
added for you, unless a repository you have already gives it (one added in ALCOM or the Creator Companion too, under
any spelling of its address), which is used instead, so no repository is ever added twice. What the project already
has isn't offered again: it's said, as **Already in the project**.

**Make the project** makes it as a task (see [Projects' tasks](#projects-tasks)): the template, its packages, then
your products. A `.unitypackage` goes straight into the project (as ALCOM puts one in, without opening Unity), a VPM
package in a `.zip` goes into `Packages`, and whatever those packages need is installed with them.

### From anywhere in your library

Products don't have to be chosen in Projects. In the Library or Downloads, choose some (tick them, Ctrl- or
Shift-click, or **Select**) or right-click one, then **Projects**:

- **Put in a project...** chooses a project from the list and shows what goes in, with what the products need (to
  leave out with a tick), before it's put in. Nothing already in the project is replaced.
- **New project with these...** opens **New project** with them already in it.

A product with several packages to choose from (one for PC and one for Quest, say) asks which, in two steps:
first its packages, each with its size and its variant (PC or Quest) marked, with **Select all** and **Select none**;
then, after **Next**, what it needs, before **Put these in**. One that isn't downloaded, or has no Unity or VPM
package, is left out, and Hoard says which.

### Presets

**Save as a preset** keeps the template, Unity version, packages and products as a preset, to start a project from
again (**Start from a preset**): your usual avatar base, say. **Save it for ALCOM too** writes the preset as an ALCOM
template, so ALCOM can make the same project. ALCOM can't open a package inside a `.zip`, so those are left out of it
(Hoard says which).

## Managing a project

![A project's page, with its packages](https://hoard.furryup.link/img/docs/project-manage-en.webp)

1. **Open in Unity**.
2. **Back up** the project to a zip.
3. **Add packages** from your repositories.
4. **From your library**: what Hoard put in it, and more to add.
5. Update every package with a newer version.

**Manage** shows a project, with tabs of its own: **Packages** (in columns: each package, the version installed, any
update, and the repository it comes from), **Add
packages**, **From your library**, and, when [Hoard for Unity](Hoard-for-Unity#projects-in-hoard) has reported on it,
what it found. From there:

### Packages

- **Add packages** (its tab: tick them, then **Add the chosen packages**), **Update** one or all of them, or
  **Remove** one (with what only it needed).
- **Another version of a package**: choose a package's version (the button with its number on it) to see every
  version that works in the project's Unity, newest first, and install any of them, an older one too. The packages
  it needs change to match. **Add packages** can choose a version as well, instead of the newest.
- **Put it right**, when the project's packages aren't installed the way it says (after cloning it from Git, say).

Every change to packages is shown before it's made: what's installed, what's removed and why, and anything old the
new packages replace (moved to `Replaced by packages` in your backups folder, never deleted). It's made as a task
(see [Projects' tasks](#projects-tasks)); **Stop** puts everything back as it was. If Unity has the project open,
Hoard says so: close it first, so nothing it has open is replaced under it.

**Logs** says each package's version now and the one it gets (`lilToon 2.4.0 -> 2.4.1`, or **(new)**,
**(again)** or **(removed)**), and so does the task when it's done. Once the change is made, Hoard reads the project
back. If a package's entry in `vpm-manifest.json`, or its own folder in `Packages`, isn't at the version it was to
have (Unity putting the old one back while it had the project open, say), the task fails and names it, rather than
ending as done. Close Unity, then try again.

Each package download is checked against the SHA-256 its repository lists for it, and downloads are kept where ALCOM
keeps them, so neither downloads one twice.

### What you put in it

![From your library, on a project's page](https://hoard.furryup.link/img/docs/project-products-en.webp)

1. **Add assets** from your library.
2. **Show the list in the project**, for Hoard for Unity.
3. **Take out...** what a product put in it.

- **Add Assets**, later: Downloads opens in **Select** mode for this project, with nothing to
  do there but **Add to project** or **Cancel**. What's chosen is shown before it goes in, with what it needs.
  Nothing already in the project is replaced: a file that's there (with the same asset ID, or at the same path) is
  left as it is. **From your library** shows what Hoard has put in the project, each product as its library tile, with
  the files that went in and when (rest the pointer on a file for the folders it added); choose a tile to see the
  product in your library.
- **Take a product out again**: **Take out...** on its tile, or right-click it. Hoard says first which files
  it would delete: only those it put in for that product, from its own record of them, each with its `.meta` file,
  and the folders that leaves empty. Files you changed since are kept unless you tick **Delete those too**. It's backed
  up first unless you untick that, and it waits until Unity has the project closed. The project's lists of imports
  say it was taken out. Packages it added stay (something else may need them): remove them in **Packages**. A product
  put in before Hoard kept that record (before 5.2.0 beta 9) can't be taken out this way: delete its folders in Unity.
- **What went in, and where.** Each time Hoard puts products in a project (making it, or later), it adds them to
  `Hoard imports.md`, beside the project's `Assets` folder: each product, its file, when, and the folders it added
  (or the package, in `Packages`), with anything left as it was because the project already had it. Unity doesn't
  use that file, and deleting it changes nothing. Hoard also adds them to `ProjectSettings/Hoard/imports.json`, the
  list [Hoard for Unity](Hoard-for-Unity) keeps of what it imported, so it knows they're in the project.

### Open it, back it up or delete it

![The buttons at the top of a project's page](https://hoard.furryup.link/img/docs/project-open-and-delete-en.webp)

1. **Open in Unity**.
2. **Back up** the whole project.
3. **Take off the list**: the project itself stays.
4. **Delete from this computer...**: Hoard asks first.

- **Open in Unity**, with the version the project uses; when that one isn't installed, another you have (which
  may change the project to its own version).
- **Open folder**, and **Back up**: everything in the project but what Unity makes again by itself (`Library`,
  `Temp`, `Logs`, `obj`) in a zip, in your backups folder. Packages from repositories can be left out, since they're
  downloaded again.
- What [Hoard for Unity](Hoard-for-Unity#projects-in-hoard) reports about it: the products it uses, as their library
  tiles (with how each is in it, and which have updates), and its credits. Choose a tile to see the product in your
  library.
- **Delete from this computer...**: the project's folder is deleted, and it's taken off the list. It's backed up into
  your backups folder first, unless you untick that (without a backup, it can't be restored), and only once you've
  typed its name. Hoard won't delete a project Unity has open, or one that holds its own folders (the downloads
  folder, or your backups folder).

### Keep a project up to date

In a project's details, **Keep this project up to date** offers **Off** (the
default), **Packages only**, **Assets only**, or **Assets and packages**. Hoard
checks hourly while it is open. Existing tasks take priority, and project changes
wait until Unity is closed. Results and failures appear in Tasks.

Package updates use your repositories and stop for conflicts. Asset updates check
for newer downloads first and replace only managed Unity-package files whose
content and metadata still match Hoard's import record. Local edits stay yours.
Disabling the option also prevents queued project updates from applying changes.

Older imports are tracked only when their asset and metadata exactly match the
selected package; different files need manual review. Updates with newly added
assets, changed package filenames or unsupported archive/package types also need
manual review; Hoard will not partially apply a package with missing new assets.
Files removed from a package are retained. Keep project backups as well.

### Unity 6

VRChat is moving to Unity 6. Its SDK for Unity 6 is an **open beta**: things in it can still change, and what's
uploaded with it may break when a later version comes out. The SDK for Unity 2022 is still the one to use for anything
you care about.

![Move to Unity 6..., on a project's page](https://hoard.furryup.link/img/docs/project-unity-6-en.webp)

**Move to Unity 6...**, on the page of a Unity 2022 project with the VRChat SDK, gets the project ready for it. Hoard
says first what it would do: the SDK's version now and the one it gets, and which of the project's other packages ask
for another version of the SDK (they may need an update from whoever makes them). Then you choose:

- **A copy** (what we suggest): a copy of the project beside it, with a name of your choosing, is moved. The project
  itself stays as it is. The copy leaves out what Unity makes again by itself, the project's Git history, and links to
  folders elsewhere on your computer (Hoard names those, so you can put them back).
- **This project itself**: it's backed up into your backups folder first. If a file can't be backed up (something has
  it open, say), nothing is changed.

It's a task, like any other in Projects. When it's done, choose **Open in Unity**. Unity 6000.0.67f1 upgrades the rest
of the project as it opens it for the first time, which takes a while (if it asks whether to upgrade the project, say
yes), and VRChat's own Upgrade Wizard then goes through what changed in it. You need that version of Unity installed:
get it with Unity Hub.

Two things to know before you upload anything:

- **It's one way.** Unity 2022 can't open a project Unity 6 has upgraded.
- **Once you've uploaded an avatar or world with Unity 6, you can't upload it with Unity 2022 again.** Test it first.

A project on Unity 2019 has to move to Unity 2022.3.22f1 first.
[VRChat's own guide](https://creators.vrchat.com/sdk/upgrade/unity-6000) says more about what's different in Unity 6.

## Source control (Git)

A project's **Source control** tab keeps its history with Git: what changed, and when, to look
back on or go back to. Hoard uses the Git you have installed (get it from [git-scm.com](https://git-scm.com/downloads);
Hoard needs 2.28 or newer), and it needs no account: a repository online is up to you.

![A project's Source control tab, with one change](https://hoard.furryup.link/img/docs/project-git-en.webp)

1. The branch you're on.
2. Tick what changed.
3. **Stage** it, then write what changed below and **Commit**.

- **Set up Git...** shows first what it writes: GitHub's Unity ignore rules in `.gitignore`, and VRChat's in
  `Packages/.gitignore`, as [VRChat recommends](https://vcc.docs.vrchat.com/vpm/source-control/). The project's own
  files are kept (its assets with their `.meta` files, its settings, its package manifests and the VPM resolver);
  what Unity makes again (`Library`, `Temp`, `Logs`, `obj`) and the VPM packages the resolver restores are left out.
  An ignore file that's there already is never replaced: only the rules it lacks are added at its end. A project
  inside another repository is only set up if you tick that you mean it to be. A copy of it made from Git opens
  without its VPM packages: Unity's resolver offers to restore them.
- **Changes** lists what's new, changed, deleted and renamed. Choose files and **Stage** them (nothing is staged for
  you), or **Unstage** them; a file's **Changes** shows its lines added and taken out (a binary file, such as a
  texture, says so instead). Write what changed and **Commit**: Git needs a name and email to sign commits with, asked
  for the first time if Git hasn't one. **Look again** reads the changes again (Unity may have saved some since).
- **History** shows the latest commits: choose one for the files it changed, and a file for its changes.
- **Remotes**: **Add a remote...** (its address, without a password or token in it: signing in is Git's own, with Git
  Credential Manager or your SSH key, and Hoard keeps no Git passwords). Then **Fetch** (only looks), **Pull** (brings
  its commits into your files) and **Push** (sends yours) run as Projects' tasks, which **Stop** stops; how far ahead
  and behind you are shows by the branch.
- **Branch**: choose one to switch to, or **New branch...**; other branches can be deleted once their commits are on
  another one. Switching and pulling wait until Unity is closed, and switching until your changes are committed.
- **Conflicts**: a pull that found files changed both here and on the remote lists them; sort them out in your Git
  app, or **Abort the merge...** to put your files back as they were.
- **Open in your Git app** opens the project in the one you choose (GitHub Desktop, Fork, SourceTree...). A project
  that uses Git LFS, with Git LFS not installed, says so.
- **Get from a Git address...** (above the list) copies a repository into your projects folder and puts it on the list.
- A project's details say its branch and how many changes it has. **Back up...** leaves its `.git` folder out, and can
  put its history in as a Git bundle (`git-history.bundle` in the zip; `git clone` it to get the history back). A
  bundle doesn't hold Git LFS files, and a push online isn't a backup of what isn't committed. The backup made before a
  project is deleted keeps its `.git` folder, so its history is never lost with it.
- Hoard never resets or cleans a project, and runs Git only for a project on the list, one named action at a time.
- **Settings that run programs**: a repository's own Git settings can have Git run a program (a filter as files are
  read, a hook as you commit), and a project made by someone else could carry them. Before Git runs in a project
  Hoard didn't set up or get itself, Hoard reads its settings and hooks (reading them runs nothing). If any run a
  program, the **Source control** tab shows them, and Git isn't used there until you choose **Trust them...**; a change
  to them asks again. Git LFS's own filter and hooks don't count, and a project's details never run a repository's
  hooks or filters at all.

### Learning source control

Open **New to source control?** in a project’s Source control tab for a short guide
to local checkpoints, staging files, commits, branches and remote synchronization.
Review files, stage the ones you want, write a message, then commit. Push sends
committed history to a configured remote; saving a file alone does not upload it.
Use project backups as well when you need an independent recovery copy.

## Projects' tasks

Making a project, changing its packages, putting products in it, backing it up or deleting it, and refreshing the
repositories are Projects' tasks, and they run on their own, beside the rest of Hoard's: a project's change never
waits behind a sync or a download, and they never wait behind it. Projects' tasks wait their turn after each other.
What Projects is doing shows at its top, with **Stop**, and in **Tasks**. **Stop** stops a task at its next step, and
puts back what it was changing; it never closes a store's browser that a download is using.

## Repositories

Where packages come from: VRChat's own (Official and Curated) and any you add, the same list ALCOM and the Creator
Companion use. **Add a repository**, at the top, takes its address; for a private one, **For a private repository** takes the
headers it asks for, sent only to its own address. **Refresh them all** fetches the newest listing of each.

![Repositories, in Projects](https://hoard.furryup.link/img/docs/project-repositories-en.webp)

1. Paste a repository's address here, and **Add**.
2. **Refresh them all**.

## Unity and folders

The Unity versions Hoard found, the way ALCOM finds them (the ones Unity Hub installed or was told about), and the
folders new projects and backups go in. **Offer prerelease versions of packages** lists packages' prereleases too.
These are kept in the Creator Companion's settings, so ALCOM and the Creator Companion use them too.

## Backups

**Backups** (beside **Repositories**) lists every project backup in your backups folder, newest first, with its size,
and how much room the drive it's on has left. A backup is **old** when it's past the newest few of its project (3
unless you choose 1, 2, 5 or 10) and older than a month (or a week, 2 weeks, 3 or 6 months, or a year). **Delete the old
ones**, or **Move the old ones...** to a folder on another drive with more room; or tick the ones you want, then **Delete
Selected** or **Move Selected**.

![Backups, newest first](https://hoard.furryup.link/img/docs/project-backups-en.webp)

1. How many of each project's backups to keep.
2. **Delete the old ones**.
3. Or tick the ones you mean.
4. **New project from this...**

- When the drive your backups are on runs low on room (less than 10 GB, or a tenth of the drive, free) and there are
  old backups, the top of Projects says so, with **Delete or move them**.
- Moving copies each backup, checks the copy is whole, and only then deletes it where it was, as a task. The ones you
  moved are listed under **Moved to**, to delete later too.
- Only zips named as a backup is (`<project>-<date>T<time>.zip`, as Hoard and ALCOM name them), directly in your
  backups folder or the folder you moved them to, are ever listed, deleted or moved. Anything else there is left as it
  is.
- **New project from this...**, on each backup, makes a new project from it: a name (the project's, with the
  backup's date) and the folder it goes in, which you choose (from 6.0.0 beta 15 nothing is filled in, so it can't be
  mistaken for the original's), then it's unpacked there as a task and put on the list. It never
  goes over the original project or any folder that's there. A backup with its Git history gets it back, on the
  branch it was on, and the project's packages are installed as it lists them.

## Logs

**Logs** shows what Hoard did to your projects, packages and repositories since it started, and what went wrong, as
ALCOM's Logs page and the Creator Companion's Logs tab show theirs: each entry's time, its level (**Info**,
**Warning** or **Error**) and what happened, the newest at the bottom. That's every step of Projects' tasks and how
each ended; a project opened in Unity, put on the list or taken off it; a repository added or removed, or one that
couldn't be read; **Unity and folders** saved; presets saved or deleted; backups deleted; and anything Projects
couldn't do.

![The log of what Hoard did to your projects](https://hoard.furryup.link/img/docs/project-logs-en.webp)

1. **Find in the log**.
2. Leave out the kinds you don't need.
3. **Open logs folder**.

- **Find in the log** finds entries by their words. Untick **Info**, **Warnings** or **Errors** to leave those out
  (which ones you show is kept, in this browser).
- New entries come in as they happen. **Follow new entries** keeps the newest in view; turn it off to read back
  without being moved.
- Each time Hoard starts, Projects' log is written to a file of its own, `projects-<date>_<time>.log`, in Hoard's logs
  folder (**Open logs folder**), beside Hoard's own logs; the newest 30 are kept, as ALCOM keeps its own. **Logs**
  shows this run's; earlier runs' are in those files.

ALCOM and the Creator Companion keep logs of what they do: ALCOM's in `vrc-get/gui-logs` in the Creator Companion's
folder, the Creator Companion's in its `Logs` folder. Hoard leaves those alone.

## Where it's kept

The project list, repositories and these settings are the Creator Companion's, in its folder: `%LOCALAPPDATA%\VRChatCreatorCompanion`
on Windows, `~/.local/share/VRChatCreatorCompanion` on macOS and Linux. Hoard reads the Creator Companion's database
there (`vcc.liteDb`) and never writes to it. Favourites, folders and tags, when you opened a project from Hoard, and what you put in
each from your library are Hoard's own, in `vpm-projects.json`, with which backups count as old and where you last moved
some; the pictures you chose for projects' tiles are in `project-pictures`, and those of their scenes in `project-scenes`; presets are in `vpm-presets.json` (see
[Where Hoard keeps things](Where-Hoard-Keeps-Things)).
