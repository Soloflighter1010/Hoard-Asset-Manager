<p align="center">
  <picture>
    <source media="(prefers-color-scheme: dark)" srcset="brand/logo-dark.svg">
    <img src="brand/logo-light.svg" alt="Hoard" width="300">
  </picture>
</p>

<p align="center"><b>English</b> · <a href="README.ja.md">日本語</a> · <a href="README.ko.md">한국어</a> · <a href="README.pt-BR.md">Português (Brasil)</a></p>

<p align="center">
  <a href="https://github.com/Soloflighter1010/Hoard-Asset-Manager/releases/latest"><img src="https://img.shields.io/github/v/release/Soloflighter1010/Hoard-Asset-Manager?style=for-the-badge&logo=github" alt="Latest Release"></a>
  <a href="https://github.com/Soloflighter1010/Hoard-Asset-Manager/releases"><img src="https://img.shields.io/github/downloads/Soloflighter1010/Hoard-Asset-Manager/total?style=for-the-badge&color=blue" alt="Downloads"></a>
  <a href="https://github.com/Soloflighter1010/Hoard-Asset-Manager/stargazers"><img src="https://img.shields.io/github/stars/Soloflighter1010/Hoard-Asset-Manager?style=for-the-badge&color=yellow" alt="Stars"></a>
  <a href="https://github.com/Soloflighter1010/Hoard-Asset-Manager/issues"><img src="https://img.shields.io/github/issues/Soloflighter1010/Hoard-Asset-Manager?style=for-the-badge&color=orange" alt="Issues"></a>
  <a href="https://hoard.furryup.link/"><img src="https://img.shields.io/badge/VCC-Supported-00a896?style=for-the-badge&logo=unity" alt="VCC Supported"></a>
  <a href="https://github.com/Soloflighter1010/Hoard-Asset-Manager/blob/main/LICENSE"><img src="https://img.shields.io/github/license/Soloflighter1010/Hoard-Asset-Manager?style=for-the-badge" alt="License"></a>
</p>

<p align="center"><b>Every avatar asset you have, in one pile you can find things in.</b><br>
Point Hoard at the folders you already keep. It shows what's in them as one library with pictures, search and tags,
beside the Unity projects you use them in. Your files stay where they are.</p>

You know you have that hoodie. It's in a zip, in a folder, on one of your drives. Which version is it? Which avatar was
it for? Hoard answers that without you opening five folders.

- **Local:** add the folders and files you already have. Hoard lists them where they are, or keeps its own copy if you'd
  rather. Give each one a picture, a creator and a note, and sort them into folders.
- **A sync folder:** drop something in it and it's in Hoard. Your computer's right-click menu gets **Add to Hoard** too.
- **Find things:** search by name, creator, tag or file name, and look inside a `.unitypackage` or `.zip` without
  extracting it.
- **Projects:** your Unity projects, the same list as the Creator Companion and ALCOM, with their packages, backups and
  Git history. [Hoard for Unity](#hoard-in-unity) and [Hoard for Blender](#hoard-in-blender) put your files inside both
  editors.
- **Stores, if you want them:** Hoard can also list what you bought on Booth, Gumroad, Payhip and itch.io, download it,
  and keep it up to date. You can use Hoard without signing in to any of them.

It's free and open source, runs on your own computer, and works offline.

<p align="center">
<picture>
  <source srcset="site/img/local-folders-light.webp" media="(prefers-color-scheme: light)">
  <img src="site/img/local-folders-dark.webp" width="99%" alt="Local in Hoard: folders of your own, such as Avatars, Outfits and Worlds, as big tiles with their products' pictures, and more products beside them, each with its creator's name.">
</picture>
<picture>
  <source srcset="site/img/local-add-light.webp" media="(prefers-color-scheme: light)">
  <img src="site/img/local-add-dark.webp" width="49%" alt="Add your own: a folder has been chosen, and Hoard says what it found in it, with a choice to leave the files where they are or copy them into Hoard.">
</picture>
<picture>
  <source srcset="site/img/inside-light.webp" media="(prefers-color-scheme: light)">
  <img src="site/img/inside-dark.webp" width="49%" alt="Look inside a Unity package: its folders and files, read without unpacking it.">
</picture>
<picture>
  <source srcset="site/img/library-light.webp" media="(prefers-color-scheme: light)">
  <img src="site/img/library-dark.webp" width="49%" alt="Hoard's library: products from several stores as picture tiles, with store tabs, search, and your tags grouped by kind down the side.">
</picture>
<picture>
  <source srcset="site/img/downloads-details-light.webp" media="(prefers-color-scheme: light)">
  <img src="site/img/downloads-details-dark.webp" width="49%" alt="A product's details open beside the tiles: its store, the Unity project that uses it, and buttons to open its folder or make an editable copy.">
</picture>
<picture>
  <source srcset="site/img/project-manage-light.webp" media="(prefers-color-scheme: light)">
  <img src="site/img/project-manage-dark.webp" width="49%" alt="Managing a Unity project in Hoard: its VRChat packages with updates and other versions to choose, the products put in from the library and the folders each added.">
</picture>
<picture>
  <source srcset="site/img/sets-light.webp" media="(prefers-color-scheme: light)">
  <img src="site/img/sets-dark.webp" width="49%" alt="The Sets tab: sets as big tiles of their products' pictures, and wishlists read from Booth and Gumroad.">
</picture>
</p>

<sub>Local, Add your own, Look inside, the Library, a product's details, a Unity project and Sets, with real products from
the maintainer's own library, shown with their creators' pictures.
<a href="https://hoard.furryup.link/credits.html">Who made each one, and where to get it</a>. Thank you for making them.</sub>

Guides for everything, from installing to fixing a problem, are in the
**[wiki](https://github.com/Soloflighter1010/Hoard-Asset-Manager/wiki)**, also in [Japanese](https://github.com/Soloflighter1010/Hoard-Asset-Manager/wiki/ホーム), [Korean](https://github.com/Soloflighter1010/Hoard-Asset-Manager/wiki/홈) and [Brazilian Portuguese](https://github.com/Soloflighter1010/Hoard-Asset-Manager/wiki/Início).

---

## 📖 Table of Contents
- [Install (Windows)](#install-windows)
- [Install (macOS and Linux)](#install-macos-and-linux)
- [Using Hoard](#using-hoard)
  - [Add what you already have](#add-what-you-already-have)
  - [The sync folder, and Add to Hoard](#the-sync-folder-and-add-to-hoard)
  - [Find it again](#find-it-again)
  - [Bring in what you bought](#bring-in-what-you-bought)
- [Hoard in Unity](#hoard-in-unity)
- [Hoard in Blender](#hoard-in-blender)
- [Asset manifests](#asset-manifests)
  - [Add something that has one](#add-something-that-has-one)
  - [Make one](#make-one)
  - [The browser extension](#the-browser-extension)
- [Jinxxy: what changed, and getting your list back](#jinxxy-what-changed-and-getting-your-list-back)
- [Backups](#backups)
- [How Hoard keeps you safe](#how-hoard-keeps-you-safe)
- [Your sign-ins](#your-sign-ins)
- [Tags](#tags)
- [Things to know](#things-to-know)
- [Reporting a Problem & Contributing](#reporting-a-problem--contributing)
- [For developers](#for-developers)
- [Legal](#legal)

---

**Try it first, in your browser:** [Try Hoard](https://hoard.furryup.link/demo/) runs Hoard's own pages with a
library of real products and a pretend sign-in. Nothing you do there leaves your browser.

This page covers the latest release. What's marked **6.0 beta** is only in the
[6.0 beta](https://github.com/Soloflighter1010/Hoard-Asset-Manager/releases) for now.

## Install (Windows)

Coming from Hoard 5.1, or a 5.2.0 beta before beta 6? That Hoard was built a different way and can't update itself to
this one: uninstall it first ([Installing Hoard](https://github.com/Soloflighter1010/Hoard-Asset-Manager/wiki/Installing-Hoard#moving-to-the-new-hoard)
says how). Your library, settings and sign-ins stay. Anyone on a newer Hoard just updates (below).

1. Download **`Hoard-<version>-windows-setup.exe`** from the
   [latest release](https://github.com/Soloflighter1010/Hoard-Asset-Manager/releases/latest) and run it. It installs
   for you only, with no administrator prompt, and adds Hoard to the Start menu.
2. Windows may say **"Windows protected your PC"** for a while after a release. Hoard is code-signed (choose
   **More info** and it names the publisher, Hoard's maintainer), but a new publisher has to earn Microsoft's trust first:
   see [CODE_SIGNING.md](CODE_SIGNING.md). Choose **Run anyway**. To check the download really came from
   this project's GitHub build: `gh attestation verify Hoard-<version>-windows-setup.exe -R Soloflighter1010/Hoard-Asset-Manager`.
3. Open **Hoard** from the Start menu. It opens in its own window. A short
   setup assistant walks you through the rest: your language, what makes Hoard easier to use (text size, a
   dyslexia-friendly font, spacing, colours, motion), where files go, and which stores you use, if any. Run it again any
   time from **Settings**, then **Set up Hoard again**. A short tour shows what else Hoard does, on your own things (again
   any time: **Settings**, **Take the tour**).

**Updating:** in **Settings**, **Hoard updates**, choose **Check now**, then **Update to** the new version: Hoard
closes, and its window downloads the new version, keeps it only if it carries the signature of Hoard's own key,
installs it and opens Hoard again. (**Check for updates automatically** tells you when there's one.) Or run the newer
setup yourself, over this one. Your settings, library, sign-ins and tags live in `%LOCALAPPDATA%\Hoard`, and your
downloads in your downloads folder: installing, updating and uninstalling only ever touch the program's own files.

Hoard's window uses Microsoft Edge WebView2, part of Windows 11 and kept up to date on Windows 10.

## Install (macOS and Linux)

- **macOS 11 or newer:** download `Hoard-<version>-macos-apple-silicon.dmg` (M-series Macs) or
  `Hoard-<version>-macos-intel.dmg` from [Releases](https://github.com/Soloflighter1010/Hoard-Asset-Manager/releases),
  open it and drag Hoard to **Applications**. It isn't signed by Apple yet, so macOS won't open it at first: choose
  **Done**, then **System Settings › Privacy & Security › Open Anyway**.
- **Linux (x86_64):** the AppImage (`Hoard-<version>-linux-x86_64.AppImage`: make it executable and open it), the
  `.deb` for Debian and Ubuntu (`Hoard-<version>-linux-amd64.deb`), or the Flatpak
  (`Hoard-<version>-linux-x86_64.flatpak`: open it with your software centre, or
  `flatpak install --user Hoard-<version>-linux-x86_64.flatpak`; it uses the GNOME runtime from
  [Flathub](https://flathub.org/setup), and installs over an earlier Hoard's Flatpak).

All open in Hoard's own window. The Mac app, the AppImage and the .deb update themselves as on Windows; the Flatpak
by installing the newer `.flatpak` the same way (**Settings › Hoard updates** says which). Details:
[Installing Hoard](https://github.com/Soloflighter1010/Hoard-Asset-Manager/wiki/Installing-Hoard).

**From source (any system):** install [Python 3.10 or newer](https://www.python.org/downloads/),
download `Hoard-<version>.zip`, extract it, and run `Hoard.bat` (Windows) or `./run.sh`. It sets up a private
Python environment (every package checked against a recorded fingerprint), then opens Hoard.

**Coming from Hoard 1.x?** Your sign-ins and tags carry over by themselves. The setup assistant brings over
your library list and downloads folder: choose the folder you ran 1.x from.

## Using Hoard

### Add what you already have

1. Open **Local**, in the bar at the top, and choose **Add your own**.
2. Choose a folder or a file, or drop one on Hoard's window. (Dropping a folder: **6.0 beta**.)
3. Say what it is: one product, or a folder with a product in each folder inside it. If you keep a folder per creator
   with their products inside, Hoard takes the creators' names from it.
4. Choose whether the files stay where they are or Hoard keeps its own copy. Left where they are, Hoard only reads
   them: it never moves, renames or changes anything in your folder.

Each product gets a tile with one of its own pictures, or one you choose. **Edit…** changes its name, who made it, its note
and its page on a store. Select some and right-click to put them in a **folder** in Local, for example one per avatar.

Change something in a folder you added, and Hoard shows it by itself after a few minutes (**6.0 beta**; before that,
choose **Rescan** in its details).

Coming from another tool? **Settings** can bring in what you have in
[KonoAsset](https://github.com/siloneco/KonoAsset) or [BB's Library Manager](https://github.com/BunBnnuy/BBLM), with its tags
and pictures. Hoard only reads their folders.

### The sync folder, and Add to Hoard

A sync folder is a folder Hoard watches. Whatever you put in it is added to Local by itself: a folder is listed where it
is, and a file is copied in.

- **Make one:** choose **Set up a sync folder** in Local (**6.0 beta**), or pick a folder under **Local sync folder** in
  **Settings**. Hoard looks in it every couple of minutes while it's running. **Refresh sync folder** in Local has it look
  right away (**6.0 beta**).
- **Add to Hoard:** with a sync folder set up, right-click any file or folder on your computer and choose
  **Add to Hoard**. On Windows 11 it's under **Show more options**, on a Mac under **Quick Actions**. On Linux it's there in
  GNOME Files (under **Scripts**), Dolphin and Nemo. Settings can turn it off.

More in the wiki: [Your own packages](https://github.com/Soloflighter1010/Hoard-Asset-Manager/wiki/Your-Own-Packages).

### Find it again

- **Search** takes a name, a creator, a tag or the name of a file inside a product. Filters down the side combine.
- **Look inside** shows what's in a `.unitypackage` or `.zip` in its folders, with the previews Unity keeps, without
  extracting anything.
- **What it needs** lists what a product's packages use that isn't in them: shaders and tools such as lilToon, Poiyomi or
  Modular Avatar, or files from another product, such as a base avatar.
- **[Tags](#tags)** are yours to make. Hoard also suggests some from your products' names.
- **Sets** keep things you use together, such as an avatar, its outfits and its shaders. Hoard for Unity imports a set in
  one go, and you can share one as a short link that shows what's in it and where to buy each product.
- **Disk space** shows what takes the most room, and the copies you have twice.
- **Archive**, **Remove** and **Hide** clear things out of the way. **Hide** puts them behind a PIN: it's a privacy screen,
  not encryption. Hoard shows 6 recovery words once when you set the PIN. Write them down, because they're how you reset a
  forgotten PIN.

More in the wiki: [Your library](https://github.com/Soloflighter1010/Hoard-Asset-Manager/wiki/Library),
[Downloads](https://github.com/Soloflighter1010/Hoard-Asset-Manager/wiki/Downloads),
[Sets](https://github.com/Soloflighter1010/Hoard-Asset-Manager/wiki/Sets) and
[Projects](https://github.com/Soloflighter1010/Hoard-Asset-Manager/wiki/Projects).

### Bring in what you bought

This part is optional. If you buy from Booth, Gumroad, Payhip or itch.io, Hoard can list your purchases in the
**Library** and keep copies in tidy `<Store>/<Creator>/<Product>` folders.

1. Open **Stores** and sign in to each store you use, once, in a browser window that opens for it.
2. Choose **Sync**. Hoard reads what you own, then downloads what's new. **Stop** pauses it safely.
3. **Check for updates** lists what creators changed since you downloaded it, and **Update** gets it. The files it replaces are kept under
   **Previous versions**.

| Store | What Hoard does |
|---|---|
| **Booth**, **Gumroad** | Lists what you own, downloads it, and says when there's an update |
| **itch.io** | The same, with an API key instead of a password: **Add API key** in **Stores** shows you where to make one |
| **Payhip** | Lists what you own, with each product's download page. You download the files from Payhip yourself |
| **Jinxxy** | Nothing, since 5.2.1: Jinxxy doesn't allow it. Download it in your own browser and [add it to Local](#add-what-you-already-have) |

- **Rather not sign in?** Save your library page from your usual browser (Ctrl+S, "Webpage, Single File") and drop it on
  Hoard, or use **Import pages** in **Stores**.
- **Your saved passwords** aren't in Hoard's own browser window. The sign-in assistant shows where to find them in Chrome,
  Edge, Firefox, Safari or a password manager.

More in the wiki: [Stores](https://github.com/Soloflighter1010/Hoard-Asset-Manager/wiki/Stores).

**Settings** has the rest: where files go, the theme, text size, a dyslexia-friendly font, and the language (English,
日本語, 한국어 or, in the 6.0 beta, Português). Everything also works from the command line, for scripts and computers without a desktop:
[docs/COMMAND-LINE.md](docs/COMMAND-LINE.md).

## Hoard in Unity

**Hoard for Unity** brings what Hoard has downloaded into the Unity editor. Open **Hoard › Open Hoard** (its own menu in Unity's menu bar) to
search your downloads with thumbnails, see which products are already in the open project (read from
the asset GUIDs inside each `.unitypackage`), and **Import** one through Unity's own import dialog, with no
downloading again. A package a product came zipped in (as many Booth products do) is there too, under its `.zip`:
**Import** unpacks just that package and opens the same dialog. A product whose packages need something this
project doesn't have (a shader or a tool) says what, and **Import** asks first. It only reads Hoard's catalog, checks Hoard's seal on it, and is editor-only, so
nothing reaches your uploads.

Add it in the VRChat Creator Companion: open [Hoard's website](https://hoard.furryup.link/#unity)
and choose **Add to VCC**, or go to **Settings › Packages › Add Repository** and paste
`https://hoard.furryup.link/index.json`. Then add **Hoard** to a project. Without
VCC, import the `.unitypackage` from its newest release, which [its page](https://hoard.furryup.link/vcc/) links.
More in [Packages/soloflighter.hoard/README.md](Packages/soloflighter.hoard/README.md).

## Hoard in Blender

**Hoard for Blender** is an add-on for Blender 4.0 and newer. In the 3D View's sidebar (**N**), its **Hoard** tab has your
downloads with their pictures. Choose a product to see the models, `.blend` files and images in it, inside its `.zip` or
`.unitypackage` too, and **Import** takes out just that one, or all the models you tick. A model from a Unity package comes in with the textures its
Unity materials use. **In This File** lists what your file uses, with a credits list to copy.

Get it from [Hoard's website](https://hoard.furryup.link/#blender): choose **Get Hoard for Blender**, and drag the `.zip`
into Blender. How to use it, and how to get its updates in Blender:
[Hoard for Blender](https://github.com/Soloflighter1010/Hoard-Asset-Manager/wiki/Hoard-for-Blender).

## Asset manifests

An asset manifest is one small file, `asset-manifest.json`, at the top of the folder or zip a creator sells. It says what
the product is: its name, creator, version, the avatars it fits and what it needs. Hoard reads it, so nobody has to type
any of that in, and any other tool can read the same file. The format is open:
[docs/ASSET-MANIFEST.md](docs/ASSET-MANIFEST.md).

### Add something that has one

Hoard reads asset manifests from the **6.0 beta** on.

1. In **Local**, choose **Add your own**, then the product's folder or zip. (Dropping it on the window or putting it in your
   sync folder works too.)
2. Hoard fills in the name, the creator, the picture, the tags and the link to its store page from the manifest. Anything you
   type yourself wins.
3. Its details say **Hoard ready**, with its version and what it needs, and which of those you already have.

A manifest with a mistake in it is left aside and the product is added as usual. `hoard-server manifest <folder or zip>` says
what's wrong with it. Hoard reads the file on your computer and never opens the links in it.

### Make one

For something you sell or give away:

- **On the website:** [the manifest maker](https://hoard.furryup.link/manifest.html). Choose your folder or zip, fill in what
  it is, and save the file. It works in your browser and uploads nothing. There's an example product to start from.
- **In Hoard** (**6.0 beta**): **Make an asset manifest…** in the **Menu**. It saves the file in the folder for you.
- **From your product's page:** [the browser extension](#the-browser-extension).
- **By hand:** copy this, and change it to yours.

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

Put `asset-manifest.json` at the top of the folder or zip, beside the files it lists, and sell it as you always do. Once it
checks out, the website's maker gives you the **Hoard Ready** badge for your product page.

### The browser extension

For creators. It starts a manifest from your product's own page, so you don't type in what the page already says. Open the
page on Booth, Gumroad, Payhip or itch.io and click Hoard's button in the toolbar. A guide opens beside it with the name,
your name and the link filled in, and the version if the page gives one. You choose your files, check it over and save.

It reads only the page you click its button on, and sends nothing anywhere. It isn't in the Chrome Web Store or on Firefox's
add-ons site, so you add it yourself:

**Chrome, Edge, Brave, Opera and Vivaldi**

1. [Download it for Chrome](https://hoard.furryup.link/extension/hoard-asset-manifest-chrome.zip) and extract the zip to a folder
   you'll keep.
2. Open `chrome://extensions` (in Edge, `edge://extensions`) and turn on **Developer mode**.
3. Choose **Load unpacked** and pick the folder.
4. Pin **Hoard asset manifest** from the toolbar's puzzle-piece menu.

**Firefox** (128 or newer)

1. [Download it for Firefox](https://hoard.furryup.link/extension/hoard-asset-manifest-firefox.zip). Leave it zipped.
2. Open `about:debugging#/runtime/this-firefox`.
3. Choose **Load Temporary Add-on…** and pick the zip. Firefox keeps it until you close Firefox.

## Jinxxy: what changed, and getting your list back

> [!IMPORTANT]
> **Jinxxy users: update to 5.2.2 or newer.** Hoard no longer reaches Jinxxy since 5.2.1. 5.2.1 also took your Jinxxy products off
> your library list the next time it started. Your downloaded files stayed. 5.2.2 fixes that and can bring the list back
> from a backup: see [Getting your Jinxxy list back](#getting-your-jinxxy-list-back).

Asked for permission, Jinxxy said it doesn't allow apps to sign in to, read or download from its customers' accounts.
So from **5.2.1**, Hoard doesn't reach Jinxxy at all: no sign-in, no reading your inventory, gifts or wishlists, no
pictures or product pages, no downloads or update checks. Hoard deletes its saved Jinxxy sign-in on your computer
(sign out on jinxxy.com too, if you want that session ended). What you have from Jinxxy stays: its downloaded files,
your tags, sets and projects. In **Stores**, Jinxxy's row says **Managed by hand**. To add something new, download it on
[jinxxy.com](https://jinxxy.com/my/inventory) in your own browser, then add its files to **Local**. More in the wiki:
[Jinxxy](https://github.com/Soloflighter1010/Hoard-Asset-Manager/wiki/Stores#jinxxy).

**5.2.1 took your Jinxxy list away when Hoard started again, and 5.2.2 fixes that.** On its first start, 5.2.1
deleted the Jinxxy sign-in, as planned. The next time Hoard started, an older check took the missing sign-in for a
sign-out. It removed every Jinxxy product from your library list, with the pictures Hoard had saved for them. Your
downloaded files weren't touched, and **Downloads** still lists them. 5.2.2 never removes the list of a store Hoard
can't read again.

### Getting your Jinxxy list back

You need a backup made before the list was removed (see [Backups](#backups); they're in Documents › Hoard backups).

1. Update to **5.2.2**: **Settings** › **Check now**, or [the latest release](https://github.com/Soloflighter1010/Hoard-Asset-Manager/releases/latest).
2. Open **Menu** › **Stores**. On Jinxxy's row, choose **Bring back from a backup…** and pick the backup file.
3. Hoard says how many Jinxxy products the backup has, and asks before it changes anything.

Only Jinxxy's products come back. Anything listed now stays as it is, and nothing else in the backup is used: your
settings, tags and sets stay as they are. A product you downloaded gets its picture from its folder in your downloads,
since Hoard can't fetch pictures from Jinxxy. One you never downloaded shows its initials, and **Open Jinxxy** takes you
there to download it.

Without a backup, your downloaded Jinxxy products are still on disk and in **Downloads**, and your tags and sets still
have them. Only the list of what you own on Jinxxy can't come back, since Hoard can't read it from Jinxxy now.

### No liability for what a store does to your account

Hoard is free software under the [MIT License](LICENSE), provided "as is", without warranty of any kind. As
[TERMS.md](TERMS.md) says, the maintainer and contributors aren't liable for actions a store takes on your account.
That includes Jinxxy, or any other store, limiting, suspending, banning or deleting an account, or what's lost with
one. Using Hoard with your accounts is your choice and your responsibility, so check each store's terms. From 5.2.2,
the Windows installer and the macOS disk image show the license and go on only once you accept it. The Linux
downloads come with the same [LICENSE](LICENSE) and [TERMS.md](TERMS.md).

## Backups

A backup is one file with what you've set up in Hoard: your settings, tags, sets, archive choices and library list.
It never holds your sign-ins, keys or downloaded files: copy the downloads folder yourself if you want those kept too.
Make one now and then, and before updating.

- **Make one:** **Menu** › **Settings** › **Backup** › **Make a backup**. It's saved in Documents › Hoard backups, named
  for the date and time, and never over another. Hidden products go in only while your hidden library is unlocked.
- **Restore one:** **Restore a backup...** in the same place, then pick the file. Hoard says what it holds and asks
  first. It saves how things are now as a backup of its own, so you can undo it. Then your settings, tags, sets and
  choices are replaced with the backup's, and the library list is filled in only for stores with nothing listed yet.
- **Just Jinxxy's list:** **Bring back from a backup…** on Jinxxy's row in **Stores** (above) uses the backup's Jinxxy
  products alone, and nothing else.

## How Hoard keeps you safe

In plain words, here's what protects you. [SECURITY.md](SECURITY.md) has the technical details, and
[Security and privacy](https://github.com/Soloflighter1010/Hoard-Asset-Manager/wiki/Security-and-Privacy) in the wiki says more.

**Your files**
- **What you list where it is stays as it is.** Hoard only reads it. It never moves, renames or writes in your folder.
- **Downloads stay in your download folder.** Nothing a store sends can make Hoard save a file anywhere else.
- **File names can't pretend to be something else.** Hidden characters that make a program's name look like a picture's are
  removed.
- **Tampering gets noticed.** Hoard seals every record it writes. If another program changes one, Hoard tells you, keeps a
  copy to look at, and doesn't trust the changed links.

**Your computer**
- **Only you can see Hoard's pages.** They open only on the computer running Hoard. Sharing them with your other devices is
  something you switch on, and it needs a secure connection and a key.
- **Websites can't use Hoard against you.** Other sites can't read Hoard's pages, press its buttons, or hide it inside their
  own pages.
- **Nothing from a store runs on your computer.** Names, links and pictures from stores are shown as plain text and images.
- **Downloads only go where they should.** Every request is checked at each step: secure connections only, and never to your
  computer or home network.

**Your store accounts, if you use them**
- **Hoard never sees your passwords.** You sign in on the store's own page. Hoard keeps only the "stay signed in" pass the
  store hands out, as your browser does, locked by your computer.
- **Each store is kept separate**, and its sign-in is only ever sent to that store.
- **Signing out really signs you out.** Hoard asks the store to end the session, deletes what it saved, checks nothing is left
  behind, and tells you what it did. Your downloaded files stay.

**Hoard itself**
- **Releases are built in the open.** GitHub builds each one from the source code and publishes checksums with it.
- **What Setup installs is checked** against fingerprints recorded in advance.
- **Every change is security-tested** automatically before it's released.

**Your privacy**
- **Nothing is sent to the developer** unless you choose to. No accounts, no tracking, no ads, and no analytics unless you
  turn on **Share anonymous counts** (three numbers a day, with no ID). Hoard talks only to the stores you use. If you make a
  short link for a set, it also talks to Hoard's share server, which can't read the set, and if you add a set's photo by its
  page on a photo site, to that site. [PRIVACY.md](PRIVACY.md) lists everything Hoard keeps and how to delete it.

**What no app can protect you from:** malware already running on your computer, someone with administrator access to it, and
problems on the stores' own websites. Keep your computer up to date, update Hoard when a new version comes out, never share
its app-data folder, and read troubleshooting files before you share them: they can show what you've bought.

## Your sign-ins

You only have sign-ins if you use a store. You sign in to each one once, in a browser window that belongs to Hoard alone.
They're kept here, one folder per store:

| Windows | macOS | Linux |
|---|---|---|
| `%LOCALAPPDATA%\Hoard\sign-ins` | `~/Library/Application Support/Hoard/sign-ins` | `~/.local/share/Hoard/sign-ins` |

- **macOS** asks once whether Hoard's browser may use the Keychain. Choose **Always Allow**.
- **Linux** needs a keyring to protect them: GNOME Keyring, KeePassXC with its Secret Service turned on, or
  KWallet. Without one, Hoard won't save sign-ins. On a computer without a desktop, such as a NAS, you
  can allow it with `"allow_unprotected_signins": true` in Hoard's `config.json`; they're then protected only by
  being readable by your user account alone.
- **Signing out:** from **Stores**, for one store or all of them. That store's items leave your library
  (your downloaded files stay), so sharing a computer doesn't mix two people's purchases.

**Using one download folder from two computers** (say, a NAS): each computer's Hoard seals its records with its own key.
To share the folder, copy `integrity.key` from Hoard's app-data folder on one computer to the same place on the other.

## Tags

- **One item:** open it, then type a tag under **Tags**, or click a suggestion to add it.
- **Many items:** select them (tick their boxes, Ctrl- or Shift-click, or **Select all shown** after filtering), then choose
  **Tags** in the selection bar, or right-click.
- **The Tags panel** (the **Tags** button) lists all your tags and the ones Hoard suggests from words your products' names
  share. **Keep** a suggestion to put it on every item whose name has that word, including ones you add later. **Hide** it to
  stop it being suggested. **Rename** a tag to another tag's name to merge the two.

The Library, Downloads and Local share your tags. More in the wiki:
[Tags](https://github.com/Soloflighter1010/Hoard-Asset-Manager/wiki/Tags).

## Things to know

- Hoard works without an internet connection for everything except reading stores, signing in and downloading. Pictures are
  saved on your computer, so your whole library and its search work offline.
- Hoard is unofficial, not affiliated with or endorsed by Booth (pixiv), Gumroad, Jinxxy, Payhip, itch.io or VRChat. It only
  reads purchases in your own accounts, with your own sign-in.
- Stores change their websites. When one does, Hoard may not be able to read it until Hoard is updated.
- Adding or downloading something doesn't change what you're allowed to do with it. Follow each creator's license
  and each store's terms.

## Reporting a Problem & Contributing

- **Bugs & Issues:** Found a glitch? Open a [Bug Report](https://github.com/Soloflighter1010/Hoard-Asset-Manager/issues/new?template=bug_report.yml) with what you did and what happened. If a store isn't being read correctly, choose **Create report** beside its problem in **Stores** (or **Report a problem** at the top of Hoard) and attach the report it saves. For more, `hoard-server debug <store>` saves the store's page ([Command line](https://github.com/Soloflighter1010/Hoard-Asset-Manager/wiki/Command-Line) says where it is; from source, `Hoard.bat debug <store>` or `./run.sh debug <store>`): check what it saved before you attach it, since those files can show your purchases, and screenshots can show your account name.
- **Feature Requests:** Have an idea to improve the workflow? Open a [Feature Request](https://github.com/Soloflighter1010/Hoard-Asset-Manager/issues/new?template=feature_request.yml).
- **New Storefronts:** Want to see another platform supported? Submit a [Storefront Integration Request](https://github.com/Soloflighter1010/Hoard-Asset-Manager/issues/new?template=storefront_integration.yml).
- **Discussions & Support:** Have a general question? Start a thread in [Discussions](https://github.com/Soloflighter1010/Hoard-Asset-Manager/discussions).
- **Security Problems:** Please report them privately, as [SECURITY.md](SECURITY.md) describes.

## Made with AI

Most of Hoard's code, design and documentation was written by an AI assistant (Anthropic's Claude),
directed and tested by the maintainer. That includes the Japanese, Korean and Brazilian Portuguese translations of the app and of this
README, so some of their wording may be off: [tell us](https://github.com/Soloflighter1010/Hoard-Asset-Manager/issues/new?template=translation.yml) when something reads wrong.
[AI-DISCLOSURE.md](AI-DISCLOSURE.md) explains what that means for you. Hoard itself doesn't use AI, and your data
never goes to one.

## For developers

[docs/ARCHITECTURE.md](docs/ARCHITECTURE.md) explains how Hoard is built: the store readers, sign-ins,
the local servers and their safety rules, and how releases are made.
The architecture roadmap's implementation and remaining desktop measurements are tracked in
[docs/ROADMAP-315.md](docs/ROADMAP-315.md). The [app shell](docs/APP-SHELL.md),
[private storage](docs/STORAGE.md), [store adapters](docs/STORES.md),
[background scheduler](docs/SCHEDULER.md) and generated [HTTP API](docs/API.md) have dedicated guides.
The wiki's [Development](https://github.com/Soloflighter1010/Hoard-Asset-Manager/wiki/Development) and
[Releasing](https://github.com/Soloflighter1010/Hoard-Asset-Manager/wiki/Releasing) pages cover tests and releases step
by step. The wiki itself is written in `wiki/` and published by the **Wiki** workflow.

To make a release, raise `__version__` in `hoard/__init__.py`, add a section to `CHANGELOG.md`, then push a
tag such as `v2.0.1`. GitHub Actions builds the zip and publishes the release with that version's
changelog. `python scripts/build_release.py` builds the same zip locally into `dist/`.

This repository is also a Unity project in VRChat's [template-package](https://github.com/vrchat-community/template-package)
layout: open the folder in Unity 2022.3 to work on Hoard for Unity in `Packages/soloflighter.hoard`. To release
it, raise `version` in its `package.json` and add a section to its `CHANGELOG.md`; publishing tags
`unity-v<version>`, and **Build Release** publishes the `.zip`, `.unitypackage` and `package.json`, then
**Build Repo Listing** rebuilds the VCC listing on GitHub Pages. Once: add the repository variable
`PACKAGE_NAME` = `soloflighter.hoard`, and set **Settings › Pages › Source** to **GitHub Actions**.

## Star History

<a href="https://www.star-history.com/?repos=soloflighter1010%2Fhoard-asset-manager&type=date&legend=bottom-right">
 <picture>
   <source media="(prefers-color-scheme: dark)" srcset="https://api.star-history.com/chart?repos=soloflighter1010/hoard-asset-manager&type=date&theme=dark&legend=bottom-right" />
   <source media="(prefers-color-scheme: light)" srcset="https://api.star-history.com/chart?repos=soloflighter1010/hoard-asset-manager&type=date&legend=bottom-right" />
   <img alt="Star History Chart" src="https://api.star-history.com/chart?repos=soloflighter1010/hoard-asset-manager&type=date&legend=bottom-right" />
 </picture>
</a>

## Legal

- [LICENSE](LICENSE): MIT. Hoard comes as is, without warranty, and its authors aren't liable for what a store does
  to your account (see [above](#no-liability-for-what-a-store-does-to-your-account)).
- [TERMS.md](TERMS.md): terms of use
- [PRIVACY.md](PRIVACY.md): privacy policy
- [COPYRIGHT.md](COPYRIGHT.md): copyright, the name and logo, third-party software and credits
- [SECURITY.md](SECURITY.md): reporting security problems
- [CODE_SIGNING.md](CODE_SIGNING.md): code signing policy

The logo files are in `brand/`. The logo is the Heap: a box for each store Hoard reads, one with a cube for Projects,
and the gold one on top, drawn by `hoard/heap.py`. `python3 scripts/heap_files.py --write` puts it in the brand files
and the app's pages, and `scripts/make_icons.py` makes the apps' icons from it. The wordmark is outlined from Dela
Gothic One, so the files need no fonts installed. `brand/banners/` has Hoard's banners for a VRChat group (1920 × 1080), X and
Bluesky (1500 × 500), YouTube (2560 × 1440), Discord (960 × 540) and GitHub's social preview (1280 × 640), each with
what matters inside what that site always shows; `scripts/make_banners.py` draws them.
