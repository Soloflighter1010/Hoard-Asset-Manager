Hoard reads your purchases from **Booth**, **Gumroad**, **Payhip** and **itch.io**, signed in as you or from pages
you save yourself, and keeps copies of your files from all of them but Payhip. Hoard no longer reaches
**Jinxxy**: what you buy there, you add by hand (see [Jinxxy](#jinxxy)). Everything here
happens in the **Stores** panel (in the **Menu**, top right).

## The Stores panel

![The Stores panel, with a row for each store](https://hoard.furryup.link/img/docs/stores-en.webp)

1. **Sign in**, once for each store.
2. **Refresh** reads what you own there.
3. **Import pages** adds pages you saved yourself, without signing in.
4. **Refresh all stores** reads every one of them.

Each store you use has a row:

- **Sign in** opens the store's sign-in page in Hoard's own window. Sign in as usual, then close the window.
- **Refresh** reads what you've bought. Nothing is downloaded.
- **Download** keeps local copies of everything new from that store. See [Downloads](Downloads). Payhip has
  none: Hoard lists what you bought there, and you download it from Payhip (see [Payhip](#payhip)).
- **Import pages** (Booth, Payhip and itch.io) adds library pages you saved from your usual browser,
  any number at once: for when a store blocks the automatic refresh, or you'd rather not sign in. See
  [Importing saved pages](#importing-saved-pages).
- **Sign out** signs you out of that store in Hoard.

**Add a store** has the stores you haven't said you use. Choose one to add it and sign in to it.

At the top, **Refresh all stores** and **Download new** do every store at once. **Sync** (top
right in the Library, outside the panel) does both in one go: it reads what you own, then downloads anything new.

**Quick refresh** looks for what's new without reading every page. It reads only the start of each
library: the first 2 pages, or the first 50 products, whichever is fewer. Each listing counts on its own, such as
Booth's gifts or each Payhip shop. Then it reads the start of the wishlists you keep from those
stores the same way. A store whose wishlists you've never read isn't started on. What it doesn't reach stays as it
was, so it never takes a product out of your library or a wishlist: only **Refresh** does that, when a product is
gone from the store. It's a task of its own in Tasks, **Quick refresh**.

Each store's row has a **Quick refresh** of its own too, beside its **Refresh**: the start of that store's
library, then of the wishlists you keep from it. A wishlist has one for itself alone, on its page: see
[Wishlists](Sets#wishlists).

Hoard only shows and reads the stores you use. Switch stores on or off in [Settings](Settings).

## Signing in

You sign in to each store once, in a browser window that belongs to Hoard alone, never your everyday browser.
The Library and Downloads share those sign-ins.

**Sign in with Google, Discord or X works.** The sign-in window is the browser's own, not one Hoard
controls, so Google and the others accept it (they refuse browsers a program is driving). Sign in however you
normally do on that store, then close the window (on a Mac, quit the browser with Command-Q); Hoard then reads
the store. If that window ever gives you trouble, `"automated_sign_in": true` in `config.json` brings back the
window Hoard drives, as before 2.11 (without Google sign-in).

- **Hoard never sees your password.** You type it into the store's own page. Hoard only keeps the "stay
  signed in" pass the store hands out, the same thing your browser keeps. For help finding your saved
  passwords, see [Getting started](Getting-Started#signing-in-without-your-saved-passwords).
- **Each store is kept separate,** in its own folder, and encrypted by your operating system: your Windows
  account, your Mac's Keychain, or your Linux keyring. Copying Hoard's files to another computer doesn't give
  anyone access.
- **One program at a time** can use a store's sign-in. If Hoard is busy with a store (or the command line is
  using it), wait for that to finish.
- **Linux without a keyring:** Hoard won't save sign-ins unless it can protect them. Install and unlock GNOME
  Keyring, KeePassXC (with its Secret Service on) or KWallet, then sign in again. On a computer with no desktop
  at all, such as a NAS, you can allow it with `"allow_unprotected_signins": true` in Hoard's `config.json`;
  they're then protected only by being readable by your user account alone.

## Signing out

**Sign out** asks the store to end the session where Hoard can, deletes that store's saved sign-in, checks no
copy of it is left anywhere, and tells you what it did. That store's items leave your library too, so the next
person to sign in on this computer never sees what you bought. Your downloaded files stay where they are.

![What Hoard asks before it signs you out of a store](https://hoard.furryup.link/img/docs/signing-out-en.webp)

**Sign out of every store** does the same for all of them.

Hoard asks before it signs you out, and says how many products will leave your library list. Signing out of one
store keeps a backup from just before: to put its products back, sign in to that store again, then choose
**Settings → Backup → Restore a backup...** (while you're signed out, Hoard removes a list it can't read again when
it starts). Signing out of every store keeps no backup, so nothing of yours is left behind.

To read a store with a different browser, choose **Sign in again** on its row. You don't need to sign out first,
and your library list stays as it is.

## Booth

![Booth's row in the Stores window](https://hoard.furryup.link/img/docs/store-booth-en.webp)

1. **Refresh** reads all of your library.
2. **Quick refresh** only looks for what's new.
3. **Download** gets what you haven't downloaded yet.
4. **Sign out** of Booth.

- Hoard reads your library, your gifts and your free downloads. Gifts and free downloads can be switched off
  in [Settings](Settings).
- Files come from each item's download buttons. If Booth turns Hoard's direct download away, Hoard downloads that
  file through its browser instead, by itself, and after a second time, the rest of the run too. A connection that
  drops part way isn't Booth turning it away: the file is tried again, and carries on where it stopped.
- Your free downloads are listed without their files, so for those Hoard opens the item's own page and takes the
  download buttons from there.
- A purchase whose library entry shows no files has them read from its order page instead: when nothing of it is
  downloaded yet, or you chose it (to download, or to see its files before downloading). It reads them
  however Booth names its buttons.
- Booth signs you in through pixiv.

## Gumroad

![Gumroad's row in the Stores window, before you sign in](https://hoard.furryup.link/img/docs/store-gumroad-en.webp)

1. **Sign in** first, once.
2. Then **Refresh** reads your library.
3. **Download** gets what you haven't downloaded yet.

- Hoard reads your library, including purchases you archived on Gumroad. Those start in your **Archive** (see
  [Your library](Library#archive-removed-and-hidden)); leave them out altogether in [Settings](Settings).
- Each product's own page (what a [set you share](Sets#sharing-a-set) and Hoard for Unity's credits link to) comes
  from its purchase's download page, because Gumroad's library names only the creator: a refresh reads the
  download page of each purchase whose page it hasn't found yet, at most 150 in one refresh, with the usual pause
  between pages, and keeps what it finds. Until then a product links to its creator's page.
- A purchase with no download page (refunded, or a membership that ended) is skipped and listed in the
  summary. So are files Gumroad only streams.
- Some creators put their product in the download page itself, as pictures (a set of PNG textures, say), with no
  files listed. When a download page lists no files, Hoard saves its pictures into a **Page images** folder, in
  page order. (Beside real files, pictures in the page are previews and instructions, and aren't downloaded.)

## Jinxxy

Hoard no longer reaches Jinxxy at all. Asked for permission, Jinxxy said that automated access to its
customers' accounts, including reading their inventory, scheduled checks and automated downloads, isn't allowed on
Jinxxy. So Hoard doesn't sign in to it, read your inventory, gifts or wishlists, read a product's page or picture, or
download or check files there, from the app, the command line or the routine check. Hoard's saved Jinxxy sign-in is
deleted on your computer when 5.2.1 first starts. Jinxxy itself isn't told, so sign out on its website if you want
that session ended too.

![Jinxxy's row in the Stores window](https://hoard.furryup.link/img/docs/store-jinxxy-en.webp)

1. Jinxxy's own site, in your usual browser: that's where you download from it now.
2. Bring a Jinxxy list back from a backup.

What you have from Jinxxy stays, as it was: its products in your library, their downloaded files, your tags, sets,
projects and the pictures Hoard saved. In **Stores**, Jinxxy's row says **Managed by hand**, with **Open Jinxxy** to go
to your inventory in your own browser.

5.2.1 itself took that list out of your library the next time Hoard started: it took the sign-in it had deleted for
a sign-out, and removed every Jinxxy product, with its saved picture. Your downloaded files stayed. 5.2.2 never does
that, and brings the list back from a backup made before (**Settings** › **Backup** makes one, in Documents › Hoard
backups): on Jinxxy's row in **Stores**, choose **Bring back from a backup…** and pick the file. Only Jinxxy's products
come back, beside what's listed now, and nothing else in the backup is used. A product you downloaded gets its picture
from its folder in your downloads; one you never downloaded shows its initials.

To add something new from Jinxxy:

1. Download it on [jinxxy.com](https://jinxxy.com/my/inventory) in your usual browser.
2. Add its files to **Local** (**Add your own**, or drop them in the Local sync folder: see
   [Your own packages](Your-Own-Packages)).

Hoard then keeps it with everything else, in your projects too. It doesn't check Jinxxy for updates: download a newer
version the same way when a creator tells you there is one.

## Payhip

Hoard **lists** what you bought on Payhip, and doesn't download it: Payhip's check for automated browsers made
downloading unreliable. Open a product in your library and choose **Open on Payhip** to get its files from
Payhip. (Files earlier versions of Hoard downloaded from Payhip stay where they are, in [Downloads](Downloads).)

![Payhip's row in the Stores window](https://hoard.furryup.link/img/docs/store-payhip-en.webp)

1. **Sign in**, to have Hoard read your shops itself.
2. **Refresh** reads them again.
3. Or **Import pages** you saved in your own browser.

Payhip has no single library: your purchases live in each shop you bought from, on that shop's own library page
(`<shop>/b-account`), and a page shows 15 products at a time. There are two ways to read them:

- **Import the pages** (the easy way). In your usual browser, open each shop's library page (the shop's
  address followed by `/b-account`, such as `myshop.store/b-account`), sign in there if it asks, and save it:
  - **With the Save for Hoard bookmark** (quickest). Add it to your usual browser from
    [its page](https://hoard.furryup.link/save-for-hoard.html), by dragging it to the bookmarks bar there. In
    **Stores**, under **Import saved pages**, **get it from its page** opens that page in your browser (a link can't
    be dragged out of Hoard's own window); or choose **copy it**, make a new bookmark, and paste it as the
    bookmark's address. On a shop's library page, choose the bookmark: it reads every page of that shop's
    library, as you, and saves them as one file, `Payhip library - <shop>.html`, in your downloads. It only
    reads that shop's own library pages, and sends nothing anywhere. Do the same on each shop.
  - **By hand:** press **Ctrl+S** and save it as **Webpage, Single File**, and each of its pages if it has
    several.

  Then choose **Import pages** on Payhip's row and pick all the files at once, or **Import a folder** with all
  of them in it. See [Importing saved pages](#importing-saved-pages). A shop that isn't in your list yet is
  added when you confirm it: Hoard asks once for all of them, showing each address.
- **Sign in and refresh.** Add your shops in **Settings** under **Payhip shops**, one per line: a shop's
  address is either its own domain (`myshop.store`) or `payhip.com/ShopName`. **Sign in** then opens Payhip's own
  sign-in page first, then a tab for each shop: sign in on payhip.com too, since a shop on its own address asks
  payhip.com whether you're signed in to Payhip on every visit. (Signed in before adding any shops? That's fine: Hoard says so, and reads Payhip once you've added
  them and choose **Refresh**.) Payhip checks for automated browsers, so refreshing happens in a visible window: if a check
  appears, complete it there and Hoard carries on. It waits up to 3 minutes.

**A shop that can't be read doesn't stop the others.** If a shop's site fails or you aren't signed in there, Hoard
reads your other shops, keeps what it already had from that one, and says on Payhip's row which shop it couldn't read
and why. If it says **Payhip kept sending the page back and forth between the shop and its sign-in check**, the shop
asked payhip.com whether you're signed in to Payhip, and never heard yes: choose **Sign in** on Payhip's row, sign in
on payhip.com's own page (the first tab), then refresh. Hoard's log names each address the page went through, for
a support report.

If you sell on Payhip too, your own shop's library page lists everything you've bought on Payhip, from every shop,
without saying who made each product. Hoard shows those as **Unknown creator** rather than crediting them to you.

A shop on payhip.com lists your purchases from every shop, so one is often enough. Hoard only opens the links of
shops in your list, though, so a purchase from a shop on its own address that you haven't added has no **Open on
Payhip**: its details say so, with **Add this shop**. Shops on their own domains that turn up in your library are
also offered in **Stores**: choose **Review** to add them all. Then refresh Payhip to get their links.

## itch.io

![Where itch.io's API key goes](https://hoard.furryup.link/img/docs/store-itch-en.webp)

1. Paste the key here.
2. **Save key**. Hoard tries it, then reads your library.

- If you set Hoard up before 2.5.0, turn itch.io on in [Settings](Settings) first: Hoard keeps the
  stores you chose, so it starts switched off.
- **itch.io signs in with an API key,** not your password: its website doesn't let automated browsers sign in
  (it shows a check that never lets them through), so Hoard uses the API itch.io's own app uses.
  1. On itch.io's row in **Stores**, choose **Add API key**.
  2. Open the **API keys** link it shows (your itch.io settings, in your usual browser), choose **Generate new
     API key**, and copy it.
  3. Paste it into Hoard and choose **Save key**. Hoard checks it with itch.io, then reads your library.

  The key is kept protected by your operating system (your Windows account, your Mac's Keychain or your Linux
  keyring), only ever sent to itch.io's API, and never shown again. **Sign out** deletes it from Hoard; it
  keeps working until you also delete it on itch.io, so do that if you're done with it. From the command line:
  `hoard-cli login itch`.
- Hoard reads your itch.io library: what you bought, and what you claimed from bundles or "name your own
  price" projects. A bundle's projects only count once you've claimed them on itch.io.
- Each project's files are downloaded through the API, resuming if interrupted, and checked against itch.io's
  checksum. A file is downloaded again when itch.io shows a new version of it.
- **Game builds are skipped:** files the creator marked as a program for Windows, macOS, Linux or Android. That
  keeps the games in your library from filling your drive, and VRChat assets are hardly ever marked that way.
  To download them too, turn off **Skip game builds** under itch.io in [Settings](Settings). Files a creator
  keeps on another website (a Google Drive link, say) are skipped as well, and listed in the summary.

## Importing saved pages

Instead of signing in, or when a store blocks the automatic refresh:

1. Open your library on the store's website, in your usual browser.
2. Scroll to the bottom, so everything has loaded.
3. Press **Ctrl+S** and save it as **Webpage, Single File** (`.mhtml`), or as a web page (`.html`). If your
   library has more pages (or, on Payhip, more shops), save each one. On Payhip, the **Save for Hoard**
   bookmark saves all of a shop's pages in one go: see [Payhip](#payhip).
4. In **Stores**, choose **Import pages** and pick them all, or **Import a folder** and pick the folder you saved
   them in. You can also drop the files, or their folder, on Hoard's window.

Hoard reads them all together and shows what came of each page: how many items it found, and why a page
couldn't be read (a page from somewhere else, say), without that stopping the rest. Importing adds to what's
there, so importing a page again, or the pages in any order, is fine.

![Importing saved pages, at the bottom of the Stores window](https://hoard.furryup.link/img/docs/saved-pages-en.webp)

1. **Import pages**: choose the files you saved.
2. **Import a folder** with all of them in it.
3. A button for your own browser that saves a shop's pages in one go.

Imported pages are read with scripts switched off and nothing allowed to load, so a saved page can't do
anything on your computer. A Payhip shop named inside an imported page is only added to your shops after you
confirm its exact address.

From the command line: `hoard-cli import <files or folders>`, as in [Command line](Command-Line).

## When a store can't be reached

Hoard says so ("Couldn't reach booth.pm, so Booth wasn't refreshed") and leaves your saved library and
downloads exactly as they were. Try again when you're connected.

Stores change their websites now and then, and a store's reader can stop working until Hoard is updated. If
one isn't read correctly, see [Troubleshooting](Troubleshooting#a-store-isnt-read-correctly).
