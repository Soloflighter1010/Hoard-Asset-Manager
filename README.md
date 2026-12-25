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

<p align="center"><b>Every avatar asset you've bought, and the projects you make with them, in one pile.</b><br>
Booth, Gumroad, Payhip and itch.io purchases, and your own files, in a single library you can search, filter and keep, and the
Unity projects you build with them.</p>

You bought that hoodie. Was it on Booth or Gumroad? Did the creator update it? Do you still have the
files? Hoard answers those without opening four tabs.

- **Library:** everything you own on Booth, Gumroad, Payhip and itch.io, and the files you add yourself, in one
  page you can search, filter and tag. It spots products you own on more than one store. (Hoard no longer reaches
  Jinxxy, since 5.2.1: what you have from it stays, and you add new purchases yourself. See
  [Jinxxy](https://github.com/Soloflighter1010/Hoard-Asset-Manager/wiki/Stores#jinxxy).)
- **Downloads:** keep local copies, in tidy `<Store>/<Creator>/<Product>` folders, kept up to date when
  creators update their files. (Payhip is listed, not downloaded: see below.)
- **Projects:** your Unity projects, the same list as the Creator Companion and ALCOM. Make one from VRChat's
  templates with products from your library in it, update its packages, back it up, and keep its history with Git.
- One app, one set of sign-ins, one set of tags, and it works offline.

<p align="center">
<picture>
  <source srcset="site/img/library-light.webp" media="(prefers-color-scheme: light)">
  <img src="site/img/library-dark.webp" width="49%" alt="Hoard's library: products from several stores as picture tiles, with store tabs, search, and your tags grouped by kind down the side.">
</picture>
<picture>
  <source srcset="site/img/downloads-details-light.webp" media="(prefers-color-scheme: light)">
  <img src="site/img/downloads-details-dark.webp" width="49%" alt="Hoard's Downloads page, with a product's details open beside the tiles: its store, the Unity project that uses it, and buttons to open its folder or make an editable copy.">
</picture>
<picture>
  <source srcset="site/img/project-details-light.webp" media="(prefers-color-scheme: light)">
  <img src="site/img/project-details-dark.webp" width="49%" alt="Hoard's Projects: the Unity projects on the Creator Companion's list, with a project's details beside them: its size, packages, backups and branch.">
</picture>
<picture>
  <source srcset="site/img/project-git-light.webp" media="(prefers-color-scheme: light)">
  <img src="site/img/project-git-dark.webp" width="49%" alt="A project's Source control tab: its branch, its changes to stage, a box for the commit's message, its history and its remotes.">
</picture>
<picture>
  <source srcset="site/img/project-manage-light.webp" media="(prefers-color-scheme: light)">
  <img src="site/img/project-manage-dark.webp" width="49%" alt="Managing a Unity project in Hoard: its VRChat packages with updates and other versions to choose, the products put in from the library and the folders each added, and what Hoard for Unity found in it.">
</picture>
<picture>
  <source srcset="site/img/inside-light.webp" media="(prefers-color-scheme: light)">
  <img src="site/img/inside-dark.webp" width="49%" alt="Look inside a Unity package: its folders and files, read without unpacking it.">
</picture>
<picture>
  <source srcset="site/img/sets-light.webp" media="(prefers-color-scheme: light)">
  <img src="site/img/sets-dark.webp" width="49%" alt="The Sets tab: sets as big tiles of their products' pictures, and wishlists read from Booth and Gumroad.">
</picture>
<picture>
  <source srcset="site/img/wishlist-light.webp" media="(prefers-color-scheme: light)">
  <img src="site/img/wishlist-dark.webp" width="49%" alt="A Booth wishlist in Hoard: each product with its price, one cheaper than before with the old price struck through, and a link to buy it.">
</picture>
<picture>
  <source srcset="site/img/mix-light.webp" media="(prefers-color-scheme: light)">
  <img src="site/img/mix-dark.webp" width="49%" alt="Mix and match: an avatar and an outfit picked at random from your clothing tags, with Keep beside each pick, Pick again and Make a set of them.">
</picture>
<picture>
  <source srcset="site/img/local-add-light.webp" media="(prefers-color-scheme: light)">
  <img src="site/img/local-add-dark.webp" width="49%" alt="The Add to Local panel: a folder or file, its name, who made it and who it's for, and a choice to copy it into Hoard or list it where it is.">
</picture>
</p>

<sub>The Library, a product's details in Downloads, a project's details, its source control and its packages in Projects, Look inside, Sets, a wishlist, Mix and match and adding your own, with real products from the maintainer's own library, shown with their creators' pictures. <a href="https://hoard.furryup.link/credits.html">Who made
each one, and where to get it</a>. Thank you for making them.</sub>

Guides for everything, from installing to fixing a problem, are in the
**[wiki](https://github.com/Soloflighter1010/Hoard-Asset-Manager/wiki)**, also in [Japanese](https://github.com/Soloflighter1010/Hoard-Asset-Manager/wiki/ホーム) and [Korean](https://github.com/Soloflighter1010/Hoard-Asset-Manager/wiki/홈).

---

## 📖 Table of Contents
- [Install (Windows)](#install-windows)
- [Install (macOS and Linux)](#install-macos-and-linux)
- [Using Hoard](#using-hoard)
- [Hoard in Unity](#hoard-in-unity)
- [Jinxxy: what changed, and getting your list back](#jinxxy-what-changed-and-getting-your-list-back)
- [Backups](#backups)
- [How Hoard keeps you safe](#how-hoard-keeps-you-safe)
- [Your sign-ins](#your-sign-ins)
- [Tags](#tags)
- [Offline](#offline)
- [Reporting a Problem & Contributing](#reporting-a-problem--contributing)
- [For developers](#for-developers)
- [Legal](#legal)

---

**Try it first, in your browser:** [Try Hoard](https://hoard.furryup.link/demo/) runs Hoard's own pages with a
library of real products and a pretend sign-in. Nothing you do there leaves your browser.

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
   dyslexia-friendly font, spacing, colours, motion), which stores you use, signing in to each one, your Payhip
   shops, and where downloads go. Run it again any time from **Settings**, then **Set up Hoard again**. Once your
   library is read, a short tour shows what else Hoard does, on your own things (again any time: **Settings**, **Take
   the tour**).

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

- **Sync** (top right) reads what you own from each store you use, then downloads anything new, in one
  go. Progress shows as it works, and **Stop** pauses it safely.
- **Stores** (top right): sign in to each store once, in a browser window that opens for it. **Refresh**
  reads what you've bought. **Download** keeps local copies of everything new from that store, and
  **Download new** does all of them.
- **Import pages** (in **Stores**) reads library pages you saved from your usual browser instead
  (Ctrl+S, "Webpage, Single File"): choose any number at once, a whole folder of them, or drop them on the
  window. Handy when a store blocks the refresh, or you'd rather not sign in there.
- **Library** shows everything you own. Open an item to see its details, tag it, open its store page, or
  **Download** it. Items you already have say **On disk**, with a link to them in Downloads, and have a
  small download mark on their picture; **Downloaded** and **Not downloaded yet** (on the left) show just those.
- **Tasks** shows what's running, what's waiting its turn, and what finished, with its progress. Start
  something while another job runs and it's queued rather than refused; take it off the queue in Tasks.
- **Tags**, **Stores** and **Settings** open as windows you can move and resize, and keep open side by side.
  Settings are saved as you change them.
- **Downloads** shows what's on your computer, with its files, sizes and folders. **Download new** fetches
  anything new or updated, with progress as it goes; **Stop** pauses safely, and it carries on next time.
  **Check for updates** (under **Updates**) lists what creators added or changed since you downloaded it,
  without downloading anything; then **Update** one, or **Update all**. **Look inside** (beside a `.unitypackage`
  or `.zip` in a product's files) shows every file it holds, in its folders, with the previews Unity keeps for
  them, without extracting anything; for a `.zip`, what each Unity package in it holds too. **What it needs**
  (in a product's details) lists what its packages use that isn't in them: shaders and tools such as lilToon,
  Poiyomi or Modular Avatar, and whether it also uses files from other products (a base avatar, say). When an update
  replaces a file, the old one is kept (**Previous versions**, with **Restore**). **Sets** group products you use
  together (an avatar, its outfits, its shaders), downloaded or not, in a tab beside the stores: each set a big tile
  (with a picture of your choosing, if you like), opening to a folder of its products; share one as a short link
  that shows what's in it and where to buy each for 14 days (locked first, so Hoard's share server can't read it),
  and Hoard for Unity imports a set in one go.
- **Backup** (in **Settings**) saves what you've set up (settings, tags, sets, choices and your library list, never
  sign-ins or keys) in one file, to keep or to move to another computer, and restores it.
- **Payhip** is listed, not downloaded: Hoard shows everything you bought there, with each product's
  download page, and you download the files from Payhip yourself. Payhip keeps your purchases under the
  shops you bought from, one library page per shop, so the easy way in is to save each shop's library
  page (every page of it) and import them all together; a shop you haven't added is added once you
  confirm it. Or add your shops in **Settings** under **Payhip shops** (the address is in your purchase
  email) and refresh: Payhip checks for automated browsers, so that opens a window where you can complete
  the check.
- **itch.io** signs in with an API key instead of a password, as itch.io's own app does (its website doesn't
  let automated browsers sign in). In **Stores**, choose **Add API key** on itch.io's row: Hoard shows you where
  to make one, checks it with itch.io, and keeps it protected by your operating system. Hoard then reads
  everything in your itch.io library (what you bought, and what you claimed from bundles or "name your own
  price" pages) and downloads it, checking each file against itch.io's checksum. Set Hoard up before 2.5.0?
  Turn itch.io on in **Settings** first. Game builds (files the creator marked for Windows, macOS, Linux or
  Android) are skipped unless you turn off **Skip game builds** in **Settings**, so a library with games in it
  doesn't fill your drive.
- **Signing in without your saved passwords:** Hoard's window is its own browser, so it doesn't have
  the passwords your usual browser saved. The assistant shows where to find and copy them in Chrome,
  Edge, Firefox, Safari or a password manager. If a store emails you a sign-in or confirmation link,
  paste it into the assistant instead of clicking it, and it opens in Hoard's window.
- **Archive, Removed and Hidden** (on the left): open an item, or choose several with **Select**, and
  **Archive** older products you want out of the way (Gumroad's archived purchases start there),
  **Remove** things that don't belong (they stay out, even after a refresh; delete them for good from
  **Removed**), or **Hide** them behind a PIN. Hidden items stay out of view everywhere, Downloads
  included, until you unlock them in that browser. It's a privacy screen, not encryption: the files on
  your disk are still ordinary files. When you set your PIN, Hoard shows 6 recovery words once: write
  them down, because they're how you reset a forgotten PIN without losing your hidden items.
- **Settings** chooses where downloads go (a `Hoard` folder in Documents unless you pick another), which
  stores to include, the browser used for store sign-ins (Microsoft Edge, unless you choose otherwise), and the
  language Hoard is shown in: English, 日本語 (Japanese) or 한국어 (Korean), or whichever of them your computer uses.
- **Tags** works the same in both views; see [Tags](#tags) below.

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
VCC, import the `.unitypackage` from one of its releases ("Hoard for Unity ...", tagged `unity-v...`) on the
[Releases](https://github.com/Soloflighter1010/Hoard-Asset-Manager/releases?q=unity-v&expanded=true) page.
More in [Packages/soloflighter.hoard/README.md](Packages/soloflighter.hoard/README.md).

## Hoard in Blender

**Hoard for Blender** is an add-on for Blender 4.0 and newer. In the 3D View's sidebar (**N**), its **Hoard** tab has your
downloads with their pictures. Choose a product to see the models, `.blend` files and images in it, inside its `.zip` or
`.unitypackage` too, and **Import** takes out just that one. A model from a Unity package comes in with the textures its
Unity materials use. **In This File** lists what your file uses, with a credits list to copy.

Download it from its newest release (tagged `blender-v...`) on the
[Releases](https://github.com/Soloflighter1010/Hoard-Asset-Manager/releases?q=blender-v&expanded=true) page and drag the
`.zip` into Blender. How to use it, and how to get its updates in Blender:
[Hoard for Blender](https://github.com/Soloflighter1010/Hoard-Asset-Manager/wiki/Hoard-for-Blender).

Everything also works from the command line, for scripts and computers without a desktop:
[docs/COMMAND-LINE.md](docs/COMMAND-LINE.md).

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

In plain words, here's what protects you. [SECURITY.md](SECURITY.md) has the technical details.

**Your store accounts**
- **Hoard never sees your passwords.** You sign in on the store's own page. Hoard only keeps the
  "stay signed in" pass the store hands out, the same thing your browser keeps.
- **That pass is locked by your computer.** It's encrypted with your Windows account, your Mac's
  Keychain or your Linux keyring, so copying Hoard's files to another computer doesn't give anyone access.
- **Each store is kept separate.** Your Booth sign-in and your Gumroad sign-in never mix.
- **Signing out really signs you out.** Hoard asks the store to end the session, deletes what it saved,
  checks nothing is left behind, and tells you what it did. That store's items leave your library too, so
  the next person to sign in never sees what you bought. Your downloaded files stay.

**Your computer**
- **Only you can see Hoard's pages.** They only open on the computer running Hoard. Sharing them with
  your other devices is something you have to switch on, and it then needs a secure connection and a key.
- **Websites can't use Hoard against you.** Other sites can't read Hoard's pages, press its buttons, or
  hide it inside their own pages.
- **Nothing from a store can run on your computer.** Names, links and pictures from stores are shown as
  plain text and ordinary images, never as code.
- **Downloads only go where they should.** Every download and store request is checked at each step:
  secure connections only, never to your computer or home network, and your store sign-in is only ever
  sent to that store, never to the servers that host its files.
- **Hoard stays out of your home network.** It only fetches product pictures from the public internet,
  never from your router, NAS or other devices.

**Your files**
- **Downloads stay in your download folder.** Nothing a store sends, and nothing written into Hoard's
  records, can make it save a file anywhere else.
- **File names can't pretend to be something else.** Hidden characters that can make a program's name
  look like a picture's (so a file really named `Hoodie…exe` shows up as `Hoodie…jpg`) are removed.
- **Store buttons only go to the real store.** An **Open on Booth** button can only ever open booth.pm,
  so no one can swap it for a fake sign-in page.
- **Tampering gets noticed.** Hoard seals every record it writes. If another program changes one, Hoard
  tells you, keeps a copy to look at, and doesn't trust the changed links.
- **A damaged file doesn't break anything.** It's set aside for you to look at, and Hoard carries on.

**Hoard itself**
- **Other people on your computer can't change Hoard.** Setup makes sure only your account can change
  the program's files.
- **What Setup installs is checked.** Every package is compared against a fingerprint recorded in
  advance, so a tampered one won't install. The browser comes from its official source, at a fixed version.
- **Releases are built in the open.** GitHub builds each release straight from the source code and
  publishes checksums with it, so you can confirm your download is genuine.
- **Every change is security-tested** automatically before it's released.

**Your privacy**
- **Nothing is sent to the developer** unless you choose to. No accounts, no tracking, no ads, and no analytics
  unless you turn on **Share anonymous counts** (three numbers a day, with no ID). Hoard only talks
  to the stores you use (and, if you make a short link for a set, Hoard's share server, which keeps it locked
  so it can't read it; and a photo site, when you add a set's photo by its page there). [PRIVACY.md](PRIVACY.md) lists everything it keeps and how to delete it.
- **It works offline** for everything except refreshing, signing in and downloading.

**What no app can protect you from**
- **Malware already on your computer.** A virus running as you could use your signed-in stores just as
  you can. Keep your computer up to date and scanned.
- **Someone with administrator access** to your computer.
- **Problems on the stores' own websites.**

**Staying safe yourself**
- Keep Hoard in a folder of your own, such as one inside your user folder.
- Never share Hoard's app-data folder (listed below); it holds your sign-ins.
- Before sharing troubleshooting files, read them: they can show what you've bought.
- Update when a new version comes out (**Settings**, **Updates**).

## Your sign-ins

You sign in to each store once, in a browser window that belongs to Hoard alone (never your everyday
browser). The Library and Downloads share them, so you sign in once. They're kept here, one folder per
store:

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
- **Older versions' sign-ins** (one shared folder, or `.browser-profile` next to the program) are split
  into one folder per store automatically on first run, and the old copies removed.

**Using one download folder from two computers** (say, a NAS): each computer's Hoard seals its records
with its own key, so each would treat the other's changes as unverified and fetch store links again. To
share the folder, copy `integrity.key` from Hoard's app-data folder on one computer to the same place on
the other.

## Tags

Hoard has two kinds of tags:

- **Your tags**, which you create and put on items yourself.
- **Suggested tags**: words that turn up in several item names (`FoxyHoodie v2` gives `foxy` and
  `hoodie`), with filler words and version numbers left out.

Ways to tag:

- **One item:** open it, then type a tag under **Tags**, or click a suggestion to add it. Remove a tag
  with the × next to it. A tag you add applies to every copy of that product you own on other stores.
- **Many items:** choose them (tick their boxes, Ctrl- or Shift-click, or **Select** then click; or **Select all
  shown** after filtering, say by a creator), then **Tags** in the selection bar, or right-click: **Add a tag** or
  **Remove a tag**.
- **The Tags panel** (the **Tags** button) lists all your tags and the suggestions:
  - **Keep** a suggestion to make it your tag on every item whose name has that word, including items
    you buy later. **Hide** one to stop it being suggested.
  - **Rename** a tag. Renaming it to an existing tag's name merges the two.
  - **Match names** gives any tag that automatic matching. **Delete** removes a tag.

Your tags are saved in Hoard's private app-data folder (`%LOCALAPPDATA%\Hoard\tags.json` on
Windows), and the Library and Downloads share them: tag something in one and it's tagged in the other.
Filter by any tag from the sidebar; filters combine.

## Offline

Hoard works without an internet connection for everything except refreshing, signing in and
downloading. It saves every product image after each refresh, so your whole library, its search and
its images work offline, and its typefaces come with it. When a store can't be reached, Hoard says so
and leaves your saved library and downloads as they were.

## Things to know

- Hoard is unofficial, not affiliated with or endorsed by Booth (pixiv), Gumroad, Jinxxy, Payhip or
  itch.io. It only reads purchases in your own accounts, with your own sign-in.
- Stores change their websites. When one does, its reader can stop working until it's updated.
  Payhip already checks for automated browsers: Hoard works around it with your help (a visible
  window you can complete the check in, or pages you save from your own browser).
- Downloading doesn't change what you're allowed to do with an asset. Follow each creator's license
  and each store's terms.

## Reporting a Problem & Contributing

- **Bugs & Issues:** Found a glitch? Open a [Bug Report](https://github.com/Soloflighter1010/Hoard-Asset-Manager/issues/new?template=bug_report.yml) with what you did and what happened. If a store isn't being read correctly, choose **Create report** beside its problem in **Stores** (or **Report a problem** at the top of Hoard) and attach the report it saves. For more, `hoard-server debug <store>` saves the store's page ([Command line](https://github.com/Soloflighter1010/Hoard-Asset-Manager/wiki/Command-Line) says where it is; from source, `Hoard.bat debug <store>` or `./run.sh debug <store>`): check what it saved before you attach it, since those files can show your purchases, and screenshots can show your account name.
- **Feature Requests:** Have an idea to improve the workflow? Open a [Feature Request](https://github.com/Soloflighter1010/Hoard-Asset-Manager/issues/new?template=feature_request.yml).
- **New Storefronts:** Want to see another platform supported? Submit a [Storefront Integration Request](https://github.com/Soloflighter1010/Hoard-Asset-Manager/issues/new?template=storefront_integration.yml).
- **Discussions & Support:** Have a general question? Start a thread in [Discussions](https://github.com/Soloflighter1010/Hoard-Asset-Manager/discussions).
- **Security Problems:** Please report them privately, as [SECURITY.md](SECURITY.md) describes.

## Made with AI

Most of Hoard's code, design and documentation was written by an AI assistant (Anthropic's Claude),
directed and tested by the maintainer. That includes the Japanese and Korean translations of the app and of this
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
