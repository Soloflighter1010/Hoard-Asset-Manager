Look for the message you're seeing. If it isn't here, see [Reporting a problem](#reporting-a-problem).

## Opening Hoard

### "Hoard didn't recognise this page"

The page doesn't have this run's access key. That happens with an old bookmark, an address copied from before
Hoard restarted, or a one-time link opened twice. Open Hoard again from the Start menu (it brings its window to
the front), or, if you started it as a server, open the address it printed. See
[Using Hoard on other devices](Using-Hoard-on-Other-Devices#the-access-key).

[![Video: how to fix it (under a minute)](https://hoard.furryup.link/videos/hoard-help-unrecognised-page-en-landscape.jpg)](https://hoard.furryup.link/videos/hoard-help-unrecognised-page-en-landscape.mp4)

### "Hoard is already running, but isn't answering"

Another copy of Hoard is open but not responding, or a Hoard command is running (a scheduled `sync`, say): Hoard
doesn't open beside a command that changes your library, so let it finish. Otherwise close it (in Task Manager, end
**Hoard**; on Linux, end **hoard-server** in your system monitor), or restart your computer, then open
Hoard again.

### Hoard's window is blank, freezes, or closes by itself (Linux)

Some graphics drivers (NVIDIA's, and some Wayland desktops) can't draw Hoard's window with the graphics card.
Hoard takes care of this itself: the first time its page stops while it draws with the graphics card, Hoard opens
the page again and draws it without the card. It keeps drawing that way on later starts, which is a little slower,
but steady. The file `plain-drawing.txt` in Hoard's folder (`~/.local/share/Hoard`) says so. To try the graphics
card again, delete that file.

If the page keeps stopping all the same, Hoard says so, with where its log is, and quits, so it opens again next
time. Hoard's log (in `~/.local/share/Hoard/logs`) says what the window draws with: WebKitGTK's version, the desktop
session and the graphics drivers. It also notes each time the page stopped or stopped answering. Attach it when you
[report the problem](#reporting-a-problem).

If you start Hoard from a terminal: `HOARD_PLAIN_DRAWING=1` before it draws without the graphics card from the
start, and `HOARD_PLAIN_DRAWING=0` tries the card again. The AppImage also leaves the graphics card's buffers
(DMA-BUF) off; `WEBKIT_DISABLE_DMABUF_RENDERER=0` before it turns them back on.

### "Hoard's window couldn't open on this PC"

Hoard's window needs Microsoft Edge WebView2, the part of Windows that shows web pages inside apps. Without it,
Hoard opens in your web browser instead, and everything works there; quit it from **Settings**, then **Quit
Hoard**. To get the window back, install the WebView2 Runtime from Microsoft, then open Hoard again.

### "Hoard isn't running. Open it again."

The page lost Hoard's server: Hoard was quit or closed. Open Hoard again.

### "Windows protected your PC"

Windows says this about any program that not many people have downloaded yet, as each new version of Hoard is for a
while after it comes out. It doesn't mean anything was found in the file. Choose **More info**: Hoard is
code-signed, so the publisher shows as Hoard's maintainer. Then choose **Run anyway**. If the publisher shows as
**Unknown publisher**, don't run it: download Hoard again from its release. See
[Installing Hoard](Installing-Hoard#if-windows-says-it-protected-your-pc).

[![Video: how to fix it (under a minute)](https://hoard.furryup.link/videos/hoard-help-windows-warning-en-landscape.jpg)](https://hoard.furryup.link/videos/hoard-help-windows-warning-en-landscape.mp4)

### Smart App Control, Memory integrity and TPM (Windows 11)

- **Memory integrity** (Core isolation, in Windows Security) can stay on. It stops drivers that aren't safe, and
  Hoard installs no driver: its programs, its browser and its window (Microsoft Edge WebView2) are ordinary apps.
- **Smart App Control** can stay on too. Hoard's programs and its installer are code-signed, and the Python
  runtime, Playwright's browser and Edge WebView2 carry their makers' signatures; a few of the smaller libraries
  Hoard bundles carry none. If Smart App Control ever stops part of Hoard, Windows names the file it stopped:
  please [report it](#reporting-a-problem) with that name (a support report says whether Smart App Control and
  Memory integrity are on). Turning Smart App Control off can't be undone without reinstalling Windows, so report
  it rather than turning it off.
- **A TPM isn't needed.** Your store sign-ins and API keys are protected by your Windows account (DPAPI), which
  works the same with or without a TPM, and whether or not BitLocker or Windows Hello use one.

### Security software stops Hoard, or its browser

Some security software (an antivirus's web protection, a firewall rule, a VPN's block list) stops Hoard's browser
or its connections, as it does other new programs that download files. Hoard then says "Something on this computer
stopped Hoard connecting to ...". Allow Hoard, and the browser it installs, in that software, or report it to the
software's maker as a false positive. Hoard is code-signed and open source, and every release is scanned by
VirusTotal before it's published.

[![Video: how to fix it (under a minute)](https://hoard.furryup.link/videos/hoard-help-windows-warning-en-landscape.jpg)](https://hoard.furryup.link/videos/hoard-help-windows-warning-en-landscape.mp4)

## Signing in

### Signing in with Google, Discord or X doesn't work

They work: the sign-in window is the browser's own, which Google and the others accept. If one still
refuses (or you set `"automated_sign_in": true` in `config.json`), set a password for your store account in your
usual browser, then sign in with that in Hoard's window. See
[Getting started](Getting-Started#signing-in-without-your-saved-passwords) for finding saved passwords.

[![Video: how to fix it (under a minute)](https://hoard.furryup.link/videos/hoard-help-social-signin-en-landscape.jpg)](https://hoard.furryup.link/videos/hoard-help-social-signin-en-landscape.mp4)

### "Not signed in to Booth", or "session expired"

The store ended Hoard's sign-in, as stores do from time to time. In **Stores**, choose **Sign in** on that store
again.

[![Video: how to fix it (under a minute)](https://hoard.furryup.link/videos/hoard-help-booth-signed-out-en-landscape.jpg)](https://hoard.furryup.link/videos/hoard-help-booth-signed-out-en-landscape.mp4)

### "The other Hoard tool is using your ... sign-in right now"

Only one program at a time can use a store's sign-in: a second copy of Hoard, or a `hoard-cli` command, is using
it. Wait for that to finish, or close it.

### Sign-ins aren't saved (Linux)

Hoard only keeps sign-ins it can protect, and that needs a keyring: GNOME Keyring, KeePassXC with its Secret
Service turned on, or KWallet. Install and unlock one, then sign in again. See [Stores](Stores#signing-in).

### "Hoard's browser isn't installed yet"

Signing in to a store downloads Hoard's browser first when it needs to (about 150 MB, once). Anything else that
needs it: open **Settings**, choose **Set up Hoard again**, and choose **Install Hoard's browser**. If
the message names a browser you chose in **Settings**, choose another there instead. On Linux, if the browser
still won't start, it may be missing libraries it needs, such as libnss3 and libgbm1. With the AppImage or the .deb,
install them with your system's package manager, or install Google Chrome, Microsoft Edge or Brave (whose packages
bring them in) and choose it in **Settings**. From source, run `.venv/bin/python -m playwright install-deps
chromium` in Hoard's folder.

## Stores

### A store isn't read correctly

Stores change their websites, and a reader can stop working until Hoard is updated.

1. Check you're on the [latest version](https://github.com/Soloflighter1010/Hoard-Asset-Manager/releases/latest).
2. Meanwhile, you can usually import pages you saved yourself: see
   [Stores](Stores#importing-saved-pages).
3. Choose **Create report** beside the store's message in **Stores**, and send it to us as
   [Reporting a problem](#reporting-a-problem) says.

### Payhip keeps showing a bot check

Complete it in the window Payhip opens in, and Hoard carries on (it waits up to 3 minutes). If the check won't let
you through there, or you closed its window, choose **Sign in** on Payhip's row in **Stores**: that window is your
browser's own, which nothing drives, so pass the check there (and sign in if it asks), then close the window, and
Hoard reads Payhip straight away. If the check still won't let you through, choose a browser you use (Microsoft Edge,
Chrome...) in **Settings** under **Browser for store sign-ins**, and sign in again. Or save each shop's library page
from your usual browser and import them all instead. See [Stores](Stores#payhip).

[![Video: how to fix it (under a minute)](https://hoard.furryup.link/videos/hoard-help-payhip-check-en-landscape.jpg)](https://hoard.furryup.link/videos/hoard-help-payhip-check-en-landscape.mp4)

### Payhip says "Sorry, you have been blocked"

That's Cloudflare's block page, not a check: there's nothing on it to pass, so Hoard says so straight away instead
of waiting. Payhip's website decides who it blocks, and Hoard won't try to get round it. Import your purchases
instead: save each shop's library page from your usual browser and choose **Import pages** in **Stores** (see
[Stores](Stores#importing-saved-pages)). If your usual browser shows the same page, the block is on your
connection (a VPN or proxy often causes it): try without it, or ask Payhip's support, with the Ray ID from the
page.

### Payhip shows nothing, or only some of what I bought

Payhip keeps purchases in each shop, each on pages of 15, so Hoard only sees the shops you've added, or the
pages you've imported. Import every page of every shop's library (**Import a folder** takes them all at once),
or add your shops in **Settings** under **Payhip shops** and refresh.

### "Hoard doesn't download from Payhip"

That's right: Hoard lists what you bought on Payhip, and you download it from Payhip. Open the product in your
library and choose **Open on Payhip**. See [Stores](Stores#payhip).

### Some pages weren't imported

When importing ends, Hoard lists each page it couldn't use, and why:

- **"couldn't tell which store this page is from":** the page wasn't saved from a store's library, or was saved
  as text only. Save the library page itself as **Webpage, Single File**, or import it from that store's row
  in **Stores** (**Import pages**), which tells Hoard the store.
- **"no ... items in that page":** the page was saved before it finished loading. Scroll to the bottom first,
  then save it again.
- **A Payhip shop you didn't add:** Hoard only adds a shop when you confirm it. Import the page again and choose
  **OK** when Hoard asks, or add the shop in **Settings**.

### itch.io: "didn't accept the API key"

The key was mistyped or cut short when it was copied, or it was deleted on itch.io. Make a new one on itch.io
(Settings, API keys), then choose **Change API key** on itch.io's row in **Stores**. See [Stores](Stores#itchio).

[![Video: how to fix it (under a minute)](https://hoard.furryup.link/videos/hoard-help-itch-key-en-landscape.jpg)](https://hoard.furryup.link/videos/hoard-help-itch-key-en-landscape.mp4)

### itch.io: "Something on this computer stopped Hoard connecting to itch.io"

itch.io didn't refuse it: security software, a firewall rule or a VPN on this computer did. Allow Hoard in it (see
[Security software stops Hoard](#security-software-stops-hoard-or-its-browser)), then save the key again.

### itch.io skips some of my files

Files the creator marked as a program for Windows, macOS, Linux or Android are game builds, skipped unless you
turn off **Skip game builds** under itch.io in **Settings**. Files kept on another website (the summary says
so) are downloaded from there, by you. A project from a bundle only counts once you've claimed it on itch.io.

### "Booth turned the direct download away"

Nothing to do: Hoard downloads that file through its browser, by itself (and the rest of the run, if Booth does it
again).

### "Couldn't reach booth.pm, so Booth wasn't refreshed"

You're offline, or the store is down. Your saved library and downloads are unchanged; try again later.

## Downloads

### "The download stopped at ... bytes; the next sync resumes it"

The connection ended before the file was complete. Nothing is lost: the next sync picks up where it stopped.

[![Video: how to fix it (under a minute)](https://hoard.furryup.link/videos/hoard-help-download-fails-en-landscape.jpg)](https://hoard.furryup.link/videos/hoard-help-download-fails-en-landscape.mp4)

### A download keeps failing, or is skipped

The summary at the end of each download gives the reason for everything that failed or was skipped. On Gumroad,
"no download page" means a refund or a membership that ended, and files Gumroad only streams can't be downloaded.
Products you removed from your library are skipped on purpose.

[![Video: how to fix it (under a minute)](https://hoard.furryup.link/videos/hoard-help-download-fails-en-landscape.jpg)](https://hoard.furryup.link/videos/hoard-help-download-fails-en-landscape.mp4)

### A record "was changed by something other than Hoard"

Something edited one of Hoard's records. Hoard kept a copy of the changed file, stopped trusting its links, and
fetches them from the store again on the next sync. Choose **Check now** in the Downloads sidebar to check
everything. If you share the
downloads folder between computers, copy `integrity.key`: see
[Where Hoard keeps things](Where-Hoard-Keeps-Things#one-downloads-folder-two-computers).

### "Hoard's saved list was saved by Hoard on another computer"

Your library list came from another computer's Hoard (a copied app-data folder, say). Its links and pictures are
hidden until you refresh your stores. To keep them, copy that computer's `integrity.key` too.

### A file "is damaged" and was "kept as ...damaged-..."

Hoard couldn't read that file, set it aside rather than overwriting it, and carried on. A refresh or sync
rebuilds what it held.

### The check of my downloads found changed or missing files

Choose **See what it found** beside the summary in Downloads: each file is listed with **Download again**, **Keep
it as it is** (your own edit, say) or **Forget it**. See [Downloads](Downloads#checking-your-downloads).

### A task won't stop

**Stop** stops a download or sync safely within a few seconds. When a task doesn't answer (a refresh or a sign-in
stuck on a page), **Force stop** in **Tasks** ends it at once: it closes the store's browser or the sign-in window,
and keeps what finished.

### A product I removed came back

A removed product stays removed, even when its store renames it. If one comes back all the same, remove it again,
and Hoard remembers it by the store's own number for it too.

## Notifications

### Notifications through Apprise don't arrive

Choose **Send a test** in **Settings**. If it says a service didn't take it, it says what the service answered
(401 is a wrong token, 404 an address that isn't there): check that address against the service's page in
[Apprise's documentation](https://appriseit.com/services/), and that the service can be reached from this computer.
If Settings says Apprise isn't part of this copy of Hoard (running Hoard from its source), run `Setup.bat` (on
Windows) or `setup.sh` again in Hoard's folder. Hoard's log notes each
notification: what it was for, which services took it, and why one didn't, without its address.

[![Video: how to fix it (under a minute)](https://hoard.furryup.link/videos/hoard-help-notifications-en-landscape.jpg)](https://hoard.furryup.link/videos/hoard-help-notifications-en-landscape.mp4)

## The hidden library

- **Forgot your PIN?** Choose **Forgot your PIN?** and enter your 6 recovery words to set a new one. Nothing is
  lost.
- **Lost the words too?** The only way out deletes the hidden items from Hoard's list, without showing them.
- **"Too many wrong tries. Try again in ... seconds."** After five wrong tries, each further try waits longer
  (30 seconds, doubling, up to an hour), even if Hoard restarts.

See [Your library](Library#the-hidden-library).

[![Video: how to fix it (under a minute)](https://hoard.furryup.link/videos/hoard-help-hidden-pin-en-landscape.jpg)](https://hoard.furryup.link/videos/hoard-help-hidden-pin-en-landscape.mp4)

## Reporting a problem

When something goes wrong, the gold box beside Hoard's logo turns red with a "!". Choose it to see what went wrong
since Hoard opened, newest first, and **Create a support report** from there.

![Creating a support report: what goes in it, and what's left out](https://hoard.furryup.link/img/docs/support-report-en.webp)

Let Hoard put together what we need to fix it:

1. Do what went wrong again, if you can.
2. Choose **Report a problem**, at the top of Hoard's page or in **Menu**. (**Create report**, beside a store or
   a download that failed, and **Create support report** in **Settings**, open the same thing.)
3. Choose **Create report**, and read what it shows. Hoard makes the report, a ZIP file, on your computer, with your
   personal details taken out, and sends nothing by itself.
4. Choose **Open GitHub bug report**, say what happened, and attach the ZIP. GitHub's issues are public, so look
   through the ZIP yourself before you attach it.

When a store's library couldn't be read (its page wasn't what Hoard knows) or came back empty, the report also has
that page's layout: every tag and the store's own names for them, with every word, number, address and value
replaced (letters with x, digits with 0), so it doesn't say what you bought or who you are. That's what a fix needs
when a store changes its page. It's kept on your computer until that store reads fine again or you sign out of it.

Found a security problem? Report it privately instead: see
[Security and privacy](Security-and-Privacy#reporting-a-security-problem).
