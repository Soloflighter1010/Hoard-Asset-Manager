Hoard is an app for Windows, macOS and Linux (an AppImage, a .deb or a Flatpak). It also runs from source on all
three.

Download it from [Hoard's releases on GitHub](https://github.com/Soloflighter1010/Hoard-Asset-Manager/releases/latest),
or with the Download buttons on [Hoard's website](https://hoard.furryup.link/#download), which link to the same files.
Those are the only places Hoard is published.

## Windows

1. Download **`Hoard-<version>-windows-setup.exe`** from
   [the latest release](https://github.com/Soloflighter1010/Hoard-Asset-Manager/releases/latest) and run it.
   It installs for you only, with no administrator prompt, into your account's own app folder (`%LOCALAPPDATA%\Hoard`,
   which is usually `C:\Users\<your name>\AppData\Local\Hoard`), and adds Hoard to the Start menu. Only your account
   can change that folder, which keeps your store sign-ins safe.
2. Windows may show a blue box that says **"Windows protected your PC"**, with only a **Don't run** button. That's
   expected for a new app, and you can go on: see
   [If Windows says it protected your PC](#if-windows-says-it-protected-your-pc).
3. Open **Hoard** from the Start menu. It opens in its own window, and a short setup assistant walks you
   through the rest: see [Getting started](Getting-Started).

Closing the window quits Hoard. While it's downloading, it asks first: stop and close, keep going in the
background, or close at once (a download stopped part way carries on from where it was next time).

Hoard's window is drawn by Microsoft Edge WebView2, the part of Windows that shows web pages inside apps. It comes
with Windows 11 and is kept up to date on Windows 10, so there's nothing to install.

### If Windows says it protected your PC

**What it looks like:** a blue box, "Windows protected your PC. Microsoft Defender SmartScreen prevented an
unrecognized app from starting", with a **Don't run** button.

**Why it shows:** SmartScreen warns about any program that not many people have downloaded yet, and each new version
of Hoard is new to it for a while after it comes out. It doesn't mean anything was found in the file.

**How to go on:** choose **More info**. The box then shows the publisher: Hoard is code-signed, so it names Hoard's
maintainer. Choose **Run anyway**.

**How to check it's really Hoard:** if the box says **Publisher: Unknown publisher**, don't run it: Hoard's own
installer always carries its maintainer's signature. Download it again from
[the latest release](https://github.com/Soloflighter1010/Hoard-Asset-Manager/releases/latest). For more ways to check
a file, see [Checking a download](#checking-a-download).

### Updating

In **Settings**, under **Hoard updates**, choose **Check now**. When there's a newer version, **Update to** it: Hoard
closes (a download in progress resumes next time), downloads the new version's installer, installs it and opens
again. The installer is kept only if it carries the signature of Hoard's own key, built into Hoard, so nothing else
can be installed in its place. Hoard won't update in the middle of a refresh or download: wait for it, or **Stop**
it.

**Check for updates automatically** (on unless you turn it off) makes Hoard ask GitHub, in the background, each time
it starts and once a day while it's open; a newer version then shows as **Update to** at the top of the page,
beside Hoard's version. A check sends GitHub nothing but the request itself: see
[Security and privacy](Security-and-Privacy).

You can always run the newer installer yourself too, over this one. An update replaces the program files, so
nothing from the old version lingers.

Your settings, library, sign-ins and tags are kept in the same folder as the program, and your files in your
downloads folder, but installing, updating and uninstalling only ever touch the program's own files.

### Uninstalling

Use **Settings › Apps** in Windows, like any other app. That removes the program only (its option to delete the
app's data removes only its window's own cache). To remove everything Hoard keeps, see
[Where Hoard keeps things](Where-Hoard-Keeps-Things#deleting-everything).

### Checking a download

You don't need to do any of this to use Hoard. It's here for anyone who wants to be sure a file is the one Hoard's
maintainer published, untouched.

- **The simplest check:** download only from
  [Hoard's releases on GitHub](https://github.com/Soloflighter1010/Hoard-Asset-Manager/releases/latest) or the
  Download buttons on [Hoard's website](https://hoard.furryup.link/#download). On Windows, the installer's publisher
  (in the warning above, or in the file's **Properties**, on the **Digital Signatures** tab) is Hoard's maintainer.
- **A virus scan:** every file is scanned by VirusTotal before a release is published, and the release's notes link
  each file's report. Hoard's Mac app isn't signed by Apple, and a newly signed program has little reputation yet,
  so an engine or two may occasionally flag one by mistake; the report shows which, and each release is checked by
  hand before it's published anyway.
- **The file's fingerprint:** each release lists a SHA-256 fingerprint of each file, a long string of letters and
  numbers that changes if a single byte of the file does. They're on the release's page, in
  `SHA256SUMS-windows-x86_64.txt` (the Windows installer), `SHA256SUMS-macos-apple-silicon.txt` and
  `SHA256SUMS-macos-intel.txt` (the Macs' files), `SHA256SUMS-linux-x86_64.txt` (the AppImage and the .deb),
  `SHA256SUMS-flatpak.txt` (the Flatpak) and `SHA256SUMS.txt` (the source zip). To see your file's: on Windows, open
  **PowerShell** from the Start menu, type `Get-FileHash ` (with a space after it), drag the downloaded file into the
  window and press Enter; on a Mac, open **Terminal**, type `shasum -a 256 ` and drag the file in; on Linux, use
  `sha256sum` the same way. The string it prints should be the one listed for that file (capital letters or not).
- **How it was built:** every release is built by GitHub Actions straight from this repository, with a signed
  record of how. With the [GitHub CLI](https://cli.github.com/),
  `gh attestation verify <file> -R Soloflighter1010/Hoard-Asset-Manager` checks a file against it.

## macOS

Hoard runs on macOS 11 (Big Sur) or newer.

1. Download the disk image for your Mac from
   [the latest release](https://github.com/Soloflighter1010/Hoard-Asset-Manager/releases/latest):
   **`Hoard-<version>-macos-apple-silicon.dmg`** for a Mac with an M-series chip, or
   **`Hoard-<version>-macos-intel.dmg`** for an Intel Mac. (Apple menu › **About This Mac** says which: "Chip Apple
   M…" or "Processor … Intel".)
2. Open it, and drag **Hoard** to **Applications**.
3. Open Hoard from Applications. The first time, macOS stops it. That's expected, and you can go on: see
   [If macOS says Hoard can't be opened](#if-macos-says-hoard-cant-be-opened). After that, it opens in its own
   window, and a short setup assistant walks you through the rest: see [Getting started](Getting-Started).

The first time Hoard's browser signs in to a store, macOS asks whether it may use the Keychain (where your Mac keeps
passwords). Choose **Always Allow**. Hoard's browser (Chromium, about 150 MB) is downloaded once, into
`~/Library/Caches/ms-playwright`.

### If macOS says Hoard can't be opened

**What it looks like:** a box saying **"Hoard" Not Opened**, or that Apple **could not verify** that Hoard is free
of malware, with **Done** and **Move to Trash**.

**Why it shows:** macOS says this about every app that isn't signed by Apple. Hoard isn't yet (Apple charges for it
every year). It doesn't mean anything was found in the app.

**How to go on:** choose **Done** (not Move to Trash). Open **System Settings › Privacy & Security**, scroll down to
the message about Hoard, and choose **Open Anyway**, then confirm if macOS asks. It won't stop this version again.

**How to check it's really Hoard:** download it only from
[the latest release](https://github.com/Soloflighter1010/Hoard-Asset-Manager/releases/latest) or
[Hoard's website](https://hoard.furryup.link/#download). For more, see [Checking a download](#checking-a-download).

**Updating:** **Settings › Hoard updates**, then **Update to** the newer version, as on Windows: Hoard downloads it,
keeps it only if it carries Hoard's signature, replaces the app in Applications and opens it again.
**Uninstalling:** drag **Hoard** from Applications to the Bin. Your settings, library, sign-ins and tags are in
`~/Library/Application Support/Hoard`, and stay unless you delete them (see
[Where Hoard keeps things](Where-Hoard-Keeps-Things#deleting-everything)).

## Linux

Hoard for Linux is for x86_64 (Intel and AMD) computers, three ways:

- **The AppImage** (`Hoard-<version>-linux-x86_64.AppImage`): one file that runs on most Linux systems. In the
  file's **Properties**, allow it to run as a program, then open it. It updates itself.
- **The .deb** (`Hoard-<version>-linux-amd64.deb`), for Debian, Ubuntu and their relatives: open it with your
  software centre. It updates itself, asking for your password to install the update.
- **The Flatpak** (`Hoard-<version>-linux-x86_64.flatpak`), below: kept apart from the rest of your system
  (sandboxed).

Hoard's window uses WebKitGTK (the part of Linux desktops that shows web pages inside apps), which the .deb installs
with it, the AppImage carries inside it, and the Flatpak gets with its runtime. Each keeps its settings, library,
sign-ins and tags in `~/.local/share/Hoard`, like every Linux Hoard, so a library from another carries over and
Hoard for Unity finds it.

Your sign-ins need a keyring, the password store your desktop keeps: GNOME Keyring, KeePassXC with its Secret
Service turned on, or KWallet. Most desktops have one already.

### The Flatpak

Most desktop Linux systems have Flatpak already; if yours doesn't, see [flatpak.org/setup](https://flatpak.org/setup/).

1. Download **`Hoard-<version>-linux-x86_64.flatpak`** from
   [the latest release](https://github.com/Soloflighter1010/Hoard-Asset-Manager/releases/latest).
2. Open it with your software centre (GNOME Software, KDE Discover), or install it from a terminal:

   ```
   flatpak install --user Hoard-<version>-linux-x86_64.flatpak
   ```

   Hoard runs on the GNOME runtime, which Flatpak gets from [Flathub](https://flathub.org/). If it says it
   can't find `org.gnome.Platform`, add Flathub once and try again:
   `flatpak remote-add --if-not-exists --user flathub https://dl.flathub.org/repo/flathub.flatpakrepo`
3. Open **Hoard** from your applications menu. It opens in its own window, and a short setup assistant walks you
   through the rest: see [Getting started](Getting-Started).

The Flatpak may use the network, show its window, your keyring (for your sign-ins) and your home folder and
removable drives (for your downloads folder), and nothing else. Hoard's browser (Chromium, about 150 MB) is
downloaded once, into `~/.var/app/io.github.soloflighter1010.Hoard/cache`.

**Updating:** when **Settings › Hoard updates** says there's a newer version, download that version's `.flatpak` and
open it as above; it replaces the old one. **Uninstalling:** remove Hoard in your software centre. That leaves your
settings and library; see [Where Hoard keeps things](Where-Hoard-Keeps-Things#deleting-everything) to remove those
too.

## From source (Windows, macOS, Linux)

1. Install [Python 3.10 or newer](https://www.python.org/downloads/).
2. Download `Hoard-<version>.zip` from the
   [latest release](https://github.com/Soloflighter1010/Hoard-Asset-Manager/releases/latest) and extract it
   somewhere of your own.
3. Run `Hoard.bat` (Windows) or `./run.sh` (macOS and Linux).

The first run sets up a private Python environment in that folder, checking every package against a fingerprint
recorded in advance, so a tampered package won't install. On Windows, setup also makes the folder changeable
only by your account.

From source, Hoard opens in your web browser rather than its own window. Quit it from **Settings**, then
**Quit Hoard**, or just close its pages: it stops by itself a few minutes after the last one closes.

Store sign-ins use Microsoft Edge on Windows, and Hoard's own browser elsewhere or without Edge: a copy of
Chromium at a fixed version, about 150 MB, downloaded once.

- **macOS** asks once whether Hoard's browser may use the Keychain. Choose **Always Allow**.
- **Linux** needs a keyring to protect your sign-ins: GNOME Keyring, KeePassXC with its Secret Service turned
  on, or KWallet. See [Stores](Stores#signing-in) for computers without a desktop. If the browser won't
  start, run `.venv/bin/python -m playwright install-deps chromium` in Hoard's folder.

## Moving to the new Hoard

Only for anyone who has Hoard 5.1, or a 5.2.0 beta before beta 6. Those Hoards were built a different way and can't
update themselves to the Hoard of today, so the old one has to go first, or you'd have two Hoards. A newer Hoard just
updates itself.

1. Uninstall the Hoard you have:
   - **Windows:** Windows Settings › Apps › Installed apps › Hoard › Uninstall.
   - **macOS:** quit Hoard, then move it from Applications to the Bin.
   - **Linux (Flatpak):** nothing to uninstall: the new Flatpak installs over the old one (it's the same app to
     Flatpak). If you'd rather have the AppImage or the .deb, remove the Flatpak in your software centre first.
   - **From source:** there's nothing to uninstall.
2. Download the new Hoard for your computer from
   [the latest release](https://github.com/Soloflighter1010/Hoard-Asset-Manager/releases/latest), and install it as
   above.

Your library, settings, sign-ins and downloads stay where they are: uninstalling removes only the program, and the
new Hoard finds them as the old one did.

![The note at the top of Hoard about moving to the new Hoard](https://hoard.furryup.link/img/docs/moving-note-en.webp)

1. **How** opens this page.
2. **Got it** puts the note away.

## Coming from Hoard 1.x

Your sign-ins and tags carry over by themselves. The setup assistant's **Used Hoard before?** step brings over
your library list and downloads folder: choose the folder you ran 1.x from. It's also a command: see
[Command line](Command-Line).
