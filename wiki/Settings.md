Everyday choices are in **Settings** (in the **Menu**, top right; or search for one with `settings:`). A few rarer ones only live in `config.json`.

Settings is a page of its own, the whole window below the bar, as [Projects](Projects) is. Its
settings are in cards, each with a line saying what it's for: **Folders**, **Stores**, **How Hoard
downloads**, **Notifications**, **Look and feel**, **Features**, **Hoard itself** and **Help**. They're listed down the
side to jump to, or along the top in a narrow window. **Find a setting**, above the list, shows only the settings with
the words you type: in their names, what they say, or their boxes' names (in any case). **×** or Escape closes it.
Each change is **saved as you make it**: a box or a list straight away, a folder or the Payhip shops when you leave
the field. The title bar says **Saved**.

![The Settings page](https://hoard.furryup.link/img/docs/settings-en.webp)

1. Find a setting by a word.
2. Its parts: choose one to go to it.
3. Where your downloads are saved.

While Hoard is refreshing or downloading, the downloads folder, the browser, the stores and the Payhip shops
can't change (the job is using them): a change to one of those is put back, and you can make it again once the
job has finished. Everything else changes straight away.

## Folders

![Folders, in Settings](https://hoard.furryup.link/img/docs/settings-folders-en.webp)

1. Your downloads folder.
2. **Add a folder…** on another drive.

- **Downloads folder:** where downloaded files are saved. A `Hoard` folder in your Documents unless you choose
  another: **Browse…** opens your system's folder picker (in Hoard's own window), or type the path. **Default**
  puts it back. Changing it doesn't move files you've already downloaded, so move those
  yourself if you want them in the new place.
- **Library folders:** your downloads folder and any folders on other drives (an external disk, say) that Hoard
  reads as part of your library, each with how many downloads it holds and the space free on its drive (or that
  its drive isn't connected), and **Open**. **Add a folder…** picks one and adds it (in Hoard's window), or type a
  path and choose **Add**. **Remove** only stops Hoard reading a folder: its files stay. Each folder gets a tab in
  Downloads. See [Downloads](Downloads#library-folders-on-other-drives).
- **Hoard's folders:** every folder Hoard uses, what each is for and where it is, each with **Open**: the
  downloads folder and your library folders, editable copies (and what Look inside takes out), Hoard's own folder
  (your settings, library list, tags and sets), logs, backups, support reports, store sign-ins (Hoard's own browser
  profiles: never share what's in it), and Projects' (the Creator Companion's folder, where new projects are made,
  and project backups). One that isn't there yet says so; Hoard's own are made when you open them. See
  [Where Hoard keeps things](Where-Hoard-Keeps-Things).
- **Change...**, beside each, puts it somewhere else (typed, or **Browse…**), or **Put it back where it
  started**. Hoard says what it will do before anything changes:
  - **Downloads folder:** new downloads go in the new folder; the old one stays as a library folder, so everything
    in it is still found. Nothing is copied.
  - **Editable copies, Backups, Support reports:** Hoard uses the new folder from now on, and moves what's there
    too if you tick that (as a task).
  - **Hoard's own folder, Logs, Store sign-ins:** they're in use while Hoard runs, so they're moved when Hoard next
    starts: quit Hoard and open it again. Hoard copies them, checks every file arrived, then deletes the old copy;
    if it can't, it leaves them where they were and says so here. Never onto a network drive, and store sign-ins
    only within your own user folder, where only you can read them.
  - **The Creator Companion's folder:** never moved (it's the Creator Companion's and ALCOM's), only pointed at
    another Creator Companion folder.
  - **New projects, Project backups:** the same as Projects' **Unity and folders**.
  A network drive is refused for Hoard's own folder, its logs and its sign-ins, and warned about for the others.

### The Local sync folder

**Local sync folder**: a folder on this computer whose contents are added to Local by themselves, each as
a tile of its own: a folder in it is listed where it is, a file in it is copied in. **Set one up…** explains it and
can make one, as **Set up a sync folder** in Local does. A file over 800 MB, or a
folder or compressed file (an archive, such as a .zip, or a .unitypackage) over 8 GB, isn't added (before,
100 MB and 1 GB); what wasn't, and why, is listed here. A file over 100 MB is copied in as a task of its own, shown
in Tasks, and something still being copied into the folder waits until it's done. It's off until you choose one, and a network
drive or NAS can't be one. Hoard looks at it as it starts and every couple of minutes, reading only what's new, and right away when you choose
**Refresh sync folder** in Local.
Something taken out of it is marked **Not in the sync folder any more**, and stays in Local (with its tags and
its places in sets) until you **Remove from Local**. See [Your own packages](Your-Own-Packages).
- **Show it in File Explorer** (Windows, on unless you turn it off): Hoard's icon on the sync folder, and
  Hoard in File Explorer's right-click menu. **Add to Hoard**, on any file or folder, copies a file into the sync
  folder (never over one there) or lists a folder in Local where it is; on the sync folder, **Sync with Hoard now**
  and **Open in Hoard** are there too. On Windows 11 they're under **Show more options**. Uninstalling Hoard takes
  them away.
- **Show it in Finder** (a Mac) or **Show it in your file manager** (Linux: GNOME Files, Dolphin, Nemo): the same, with Hoard's options as Quick Actions in Finder, under **Scripts** in GNOME Files, and with the
  file manager's own options in Dolphin and Nemo. In the Flatpak, only Dolphin shows the folder's icon. Once Hoard is
  uninstalled, its options take themselves away the next time you choose one.

## Stores

![Which stores Hoard reads, in Settings](https://hoard.furryup.link/img/docs/settings-stores-en.webp)

- **Stores:** which stores Hoard shows and reads, with a few options:
  - Booth: **Include gifts** and **Include free downloads**.
  - Gumroad: **Include archived purchases**.
  - itch.io: **Skip game builds** (on unless you turn it off): files the creator marked as a program for
    Windows, macOS, Linux or Android aren't downloaded. See [Stores](Stores#itchio).
- **Payhip shops:** the shops you've bought from on Payhip, one per line, such as `myshop.store` or
  `payhip.com/ShopName`. Importing a shop's saved page adds it for you. Hoard lists what you bought there, and
  you download it from Payhip yourself. See [Stores](Stores#payhip).
- **Store tags:** **Read the tags creators give their products** (on unless you turn it off): on Booth
  and itch.io, a few products' public pages each time a store is read. See [Tags](Tags).
- **Browser for store sign-ins:** **Automatic** (Microsoft Edge on Windows, Hoard's own browser elsewhere),
  **Microsoft Edge**, **Google Chrome**, **Brave**, **Vivaldi**, **Opera** or **Opera GX** (each offered where
  it's installed), **Another Chromium browser…**, or **Hoard's own browser**. Another Chromium browser is one you
  choose by its program (**Browse…**, or type its path): its `.exe` on Windows, its `.app` on a Mac, Arc or
  Thorium, say. It has to be built on Chromium, as Hoard drives it the way it drives Edge and Chrome: Firefox and
  Safari can't be it. Whichever you choose, it keeps its own sign-ins, apart from the browser you browse with
  (even when it's the same browser). A store you've signed in to keeps the browser it was signed in with, as one
  browser can't always use another's sign-ins: Hoard reads that store and signs out of it with that browser while
  it's installed. Signing in to the store again moves it to the browser you've chosen: Hoard signs out with the old
  one first, so the new one starts afresh. Vivaldi reads your stores as the plain Chromium window (started with
  `--disable-vivaldi`), as its own interface doesn't start when Hoard drives it; signing in is Vivaldi as you know
  it. The setup assistant offers the ones on your computer too.

## How Hoard downloads

![How Hoard downloads, in Settings](https://hoard.furryup.link/img/docs/settings-downloading-en.webp)

- **Offline:** **Save product images, so the library works offline**.
- **Ask which files to save, before a product downloads** (on unless you turn it off): **Download** in an
  item's details, **Update** and **Download more of it...** ask **What files do you want to save?** first. See
  [Downloads](Downloads#which-files-to-save).
- **Files to leave out**: files to leave out of every download, from every store or one: a kind of file
  (**Unity packages**, **Archives**, **Layered images** such as PSDs, **Pictures and textures**, **Blender files**,
  **Substance Painter projects**, **PawPaint projects**, **3D models**, **Sound**, **Video** or **Documents**), or files whose names have
  words you give (such as `quest, android`). Sync, Download new and the routine check follow them; a file you tick
  in Download new's list, or when Hoard asks which files to save, is downloaded all the same. See
  [Downloads](Downloads#which-files-to-save).
- **New in your library:** how long something that appeared in your library after a refresh keeps its **New**
  badge: a day, 3 days, a week (unless you choose otherwise), 2 weeks or a month, or never. See
  [Library](Library#finding-things).
- **Failed downloads:** a file download that fails (a dropped connection, a busy server) is tried again after a
  short wait: twice unless you choose otherwise, once, 3 times, or not at all. A store saying the file isn't
  there, or isn't yours, isn't tried again.
- **Previous versions**: how many old copies of a file to keep when an update replaces it: the last one unless
  you choose otherwise, none, or the last 2, 3 or 5. See [Downloads](Downloads#previous-versions).
- **Routine check:** **Off** (only when you ask) unless you choose every 6 hours, every 12 hours, once a day, once a
  week or once a month, while Hoard is open. It reads your stores (not Payhip), checks your downloads and checks
  for updates, then asks which of what it found to download. It replaces **Sync automatically** and **Check your
  downloads**: a sync you'd turned on keeps its timing. See [Downloads](Downloads#downloading).

## Notifications

### On this device

![Notifications on this device, in Settings](https://hoard.furryup.link/img/docs/settings-notifications-en.webp)

**Notifications on this device:** while Hoard's app is open, your system can show the news itself, with no
Apprise address at all: tick each kind you want (the same as Apprise's, below). New products and updates the
routine check finds are ticked to begin with, as **Tell me when it finds something to download** was.
Each says what happened in its title: "Galaxy Fit dropped to $20.13", with "Was $20.15 USD. Down $0.02 (0.10%)."
under it, or "Download partly done", with what finished and what to do next. They're in Hoard's language, and your
system's own settings for notifications (quiet hours, the lock screen) still apply. **Show a sample price drop**
and **Show a sample partial download** show one now. If notifications are off in Windows, none from any app can show:
Hoard says so here, with **Open Windows' settings** to turn them on. **Counts only** says how many alone, here and through Apprise:
no product names, prices, links or pictures, for a lock screen or a channel others read. In a browser, the system's
notifications come from Hoard's app instead.

### Through Apprise

**Notifications through Apprise**: send the news you choose to Discord, Telegram, ntfy, email and
[many more](https://appriseit.com/services/), through Apprise. **Add an address**: choose the service (Discord,
Telegram, ntfy, email, Pushover, Slack, Matrix, Gotify or a webhook), fill in what it gives you, and **Add it**.
Each service links its own page in Apprise's documentation. Already have addresses? **Or paste addresses**, one a
line, and **Add these**. Each address holds its service's token, so Hoard keeps them as it keeps API keys (see
[Security and Privacy](Security-and-Privacy)), never in config.json.
Settings lists each address on its own, by its service and what tells it apart (a Discord
webhook's number, an ntfy topic, an email address), never its token: **Send a test** to check it comes,
**Change...** to put a new address in its place, or **Remove** it. **Send a test to them all** and **Forget them
all** do every one at once. Then tick what to send: new products and updates the routine check finds, products on
your wishlists that got cheaper, tasks that finish or fail, the routine check when it's done, and other news (a
new version of Hoard, files the check of your downloads found changed or missing). Nothing is sent unless you
tick it. What's sent says how many, never the name of a product in your library.
The messages read well where they land: on Discord, a card in Hoard's gold with Hoard's name and
icon and a link; on services that show formatting, bold and links; elsewhere, plain text. Products on your
wishlists that got cheaper are named, each with its old price struck out, its new one and a link to its store
page (the first five, then how many more), with the first one's picture where the service shows pictures (on
Discord, inside the card). A new version of Hoard links its releases page. A finished task says how
many: products added to Local and how many were there already, wishlists read and products cheaper, files
moved or deleted, and so on.
Each message's title says what happened: a product's new price ("Galaxy Fit dropped to $20.13"), or a task and how
it went ("Download partly done"), never just "A task finished". On Discord, products that got cheaper come as a
card each: its name linked to its store page, its old price struck out, its new one, how much less ("↓ Down $0.02
(0.10%)") and its picture, large, under them; Hoard's icon is the sender's. A service that shows only text gets
the same in words, and a JSON, form or XML webhook also gets the news's event and counts as fields of their own.
**Send a sample price drop** and **Send a sample partial download** send one to every address.
The [setup assistant](Getting-Started) has a step for this too.

### When the news comes

![When the news comes, in Settings](https://hoard.furryup.link/img/docs/settings-news-en.webp)

Each place Hoard sends the news to, this device and each Apprise address, has it
**Right away**, **In the daily digest** (one message a day with everything since the last one, at the time you
choose: 09:00 to begin with, on this computer's clock; a digest whose time went by while Hoard was closed comes soon
after it opens), or **Off**. While one has the digest, Settings says how many notifications are waiting for it,
and **Send it now** sends it. Below, choose which of your wishlists' price drops are news: **Every drop**, **Drops
that take off at least** a share you choose (10% to begin with), or **Only products that reach the target price I
set**. Set a product's target price with **Target** on its tile in a wishlist (see [Sets](Sets)): a product that
reaches it, from above it, is always news, and its message says so.

## Look and feel

![Appearance, in Settings: the language, light or dark, the theme and the style](https://hoard.furryup.link/img/docs/settings-look-en.webp)

- **Language**: **Match my computer**, **English**, **日本語** (Japanese), **한국어** (Korean) or
  **Português (Brasil)** (from 6.0). Match my computer uses the first of these your system or browser asks for, and English if it asks for none of them.
  The page reloads in the language you choose. Your product names, creators, tags and files are never
  translated. The task log and Hoard for Unity are in English. The website is in all four, in the list its bar's button opens. The Japanese, Korean and Portuguese
  were made with AI help, so some wording may be off: [tell us](https://github.com/Soloflighter1010/Hoard-Asset-Manager/issues/new?template=translation.yml) when something reads wrong.
- **Match my computer**, **Light** or **Dark**: Hoard follows your computer's light or dark setting, or stays the
  one you choose.

### Style

**Style**: how Hoard lays everything out, apart from its colours. **Standard** has tiles with a picture of
each product, and its store's colour along the bottom. **Treasure** shows bigger pictures, each in a frame of
its store's colour with the store's name on it, with round buttons and tabs, and a product's details with its
picture large and a row of what it is. **Workbench** makes the Library, Downloads and sets close-set lists (a
small picture, the name and creator, the store, whether it's downloaded or what's in it, and when it came), in
your computer's own font, with square corners and lower bars, panels and tables: more at a glance. A style shows
as you choose it, on both pages, and is kept with your other settings, so it stays when Hoard starts again or
updates (and in a backup). Every theme, Light or Dark, and the settings under **Accessibility** work with all
three. Hoard for Unity and the shared set page keep their own look.

### Themes

**A theme**, each in a light and a dark version. Settings shows them in tabs, each theme a card with
a small picture of Hoard in its colours, in the mode you'll see, and its tab marked with a dot while it's yours:
- **Classic**: **Hoard** (the cave and its gold), **Midnight & Paper** (true black, for OLED screens, and white)
  and **High contrast**.
- **Nature**: **Dragonfire**, **Frost Cave**, **Geode**, **Mossy Ruins** and **Sakura**.
- **Neon**: **Synthwave**, **Neon Circuit** (electric yellow on black, with cyan lines; yellow paper by
  day) and **Redline** (red type and lines on blue-black, with cyan for what you can press; by day, deep red
  on pale blue-grey, with blue). Neon Circuit and Redline have shapes of their own too: corners cut, the top tabs
  in capitals, and a screen's faint lines, unless **Coloured glow behind the page** is off.
- **Opposites** (6.0): **Catacomb** (goth: cold greys, black lines that drip like run eyeliner, skulls for the
  ticks, gravestones in the rain, and a mascot who's feeling it) and **Paws and Bows** (pink on pink, with lace
  under the bar, paw prints for the ticks, ears on the pictures, a cat and a dog on the footer, and a mascot with
  ears and a bow). What's drawn takes no clicks, stands clear of the words, and goes when your computer asks for
  more contrast; the faint pattern behind the page goes with **Coloured glow behind the page** off too.
- **Seasonal**: **Spring Hoard** (new leaves and daffodils), **Summer Hoard** (a deep blue sea under a coral
  sun), **Fall Hoard** (autumn leaves; in October it turns **Spooky Hoard** for Halloween, pumpkin orange on a
  dusk purple) and **Winter Hoard** (snow and night skies, with holly red).

In a theme whose accent is close to a store's colour, that store's colour shifts a little, so the two aren't
mistaken for each other. **Store colours** (below) still apply in every theme.

### Seasonal Secrets

**Seasonal Secrets**: with one of the seasons' themes, while Hoard is in the background its page
slowly gathers things round its edges: blossoms and petals (Spring), the sun's warmth and sand (Summer), fallen
leaves (Fall), dust and cobwebs (Spooky, in October) or snow and ice (Winter). Move the mouse about to
clear it away, or switch tabs to clear it at once. It keeps to the edges and never gets in the way of a click.
It's off with **Reduce motion**, and you can turn it off here.

## Your own themes

**Your own themes** (6.0.0 beta 3): make one in the
[theme builder](https://hoard.furryup.link/theme-builder.html) on Hoard's website, press **Save theme file**
there, then press **Import a theme...** under the theme cards and choose the file. It's added to a **Yours** tab
and chosen. Importing a theme with the same name as one of yours updates it, so you can go back to the builder,
change it and import it again. Hoard keeps up to 40 of your own.

![The theme builder on Hoard's website](https://hoard.furryup.link/img/docs/site-theme-en.webp)

1. Start from one of Hoard's themes.
2. Or have the whole theme made from a colour you like.
3. Each colour, for dark and for light: press the square, or type it.
4. How Hoard looks in it, as you go.
5. **Fix them for me** changes the colours that would be hard to read, when there are any.
6. **Save theme file**, to import in Hoard.
7. **Copy a link to it**, to share it.

- **Save this theme as a file** saves the chosen theme (yours, or one of Hoard's to start from) in Documents ›
  Hoard themes. Open it in the theme builder with **Open a theme file**, or share it.
- **Copy a link to it**, in the theme builder, copies a short link to your theme (6.0), kept a year on Hoard's
  share server, locked so that only the link opens it. Whoever opens it sees your theme there, and can save it.
  When the share server can't be reached, the link holds the whole theme instead, and works just the same.
- **Remove this theme** takes one of yours out of Settings; Hoard's own theme takes its place.
- A theme file holds only a name, a line about it and colours. Hoard checks every value before it keeps one,
  so a theme can't run anything or load anything from the internet. If some of its colours may be hard to read
  on others, Hoard still imports it and says so; the theme builder shows which.

## Accessibility

![Accessibility, in Settings](https://hoard.furryup.link/img/docs/settings-accessibility-en.webp)

- **Text size:** **Normal**, **Slightly larger**, **Large** or **Largest**. Everything on the page grows with the text.
- **Font:** **Standard**, or **OpenDyslexic, for dyslexia**: a typeface whose letters are weighted at the
  bottom and shaped apart (b, d, p and q), which many people with dyslexia find easier to read. It's for Latin
  letters; Japanese and Korean keep Hoard's own fonts.
- **More space between letters, words and lines**: also easier to read for many, with or without
  OpenDyslexic.
- **Give product cards an outline and a faint background**: each product's card stands apart from the page,
  in an outline as clear as quiet text, everywhere cards show (the Library, Downloads, sets, wishlists, Projects),
  in every style and theme.
- **Pause animated pictures:** animated product pictures (GIFs and the like) show as a still of their first
  frame. Turn it off and they move again.
- **Blur the pictures of products for adults (18+)** (on unless you turn it off): see
  [Products for adults](Library#products-for-adults). Off, their pictures show as any other's; the 18+ mark stays.
- **Reduce motion:** no sliding panels, lifting tiles or animated progress. Hoard also does this when your
  computer's own settings ask for less motion.
- **Coloured glow behind the page:** the stores' colours rising from the bottom of the window. Turn it off for a
  plain background. What's written where it shows (the sidebar, the footer, tiles' names) sits on the page's own
  colour, so it reads as clearly over the glow as without it, in every theme.
- **Store colours:** **Standard**; **Easier to tell apart (colour blindness)**, a set of colours chosen to stay
  distinct with the common kinds of colour blindness, clear on light and dark backgrounds; or **My own**, a colour
  for each store (and Local) that you pick. Choose **Standard** again to go back.

These apply to both views straight away.

## Features

![Features, in Settings, each with its switch](https://hoard.furryup.link/img/docs/settings-features-en.webp)

**Features** turns off the parts of Hoard you don't use, so they're out of your way. A part turned
off leaves the bar, the views' tabs, the Menu and the right-click menu, and what's its own leaves the lists. Nothing
it keeps is deleted: turned on again, it's all as you left it. The choice is kept. A link, or a file dropped on the
window, that needs a part that's off says so, and turns it on if you say so.

- **Local:** your own packages, textures and materials ([Your own packages](Your-Own-Packages)): Local's tab, its
  products in Downloads, **Add your own**, and the **Local sync folder** setting. The sync folder is left as it is, and
  Hoard doesn't look in it until Local is on again; **Add to Hoard** (in File Explorer, Finder or your file manager) adds nothing meanwhile. A set's
  placeholders stay: they aren't Local products.
- **Sets and Wishlists:** [Sets](Sets), with your wishlists: their tab, the **Sets** group in the right-click menu,
  a product's **Sets** in its details, and a product dragged onto another to make a set. **Wishlists** and **Prices**
  are part of it, so they're off with it.
- **Wishlists:** wishlists alone, so your sets stay. Hoard no longer reads wishlists from your stores, and a quick
  refresh reads only your libraries.
- **Prices:** wishlists' prices, their range and total, what got cheaper, and its notification.
- **Projects:** [Projects](Projects): its tab, and **Put in a project...** and **New project with these...** in the
  right-click menu.
- **Notifications:** your system's notifications and the news sent through Apprise, and the **Notifications** card.
- **Products for adults:** products marked 18+, in the Library, Downloads and sets, and in what you search for, a set
  holding one, and one that got cheaper in your notifications; **Mark as 18+** and the blur setting. A link to one
  asks to turn it back on.

## Hoard itself

![Hoard updates, in Settings](https://hoard.furryup.link/img/docs/settings-updates-en.webp)

1. **Check now** for a newer Hoard.

- **Closing the window minimizes Hoard to the taskbar** (in Hoard's own window; on unless you turn it off): the
  close button minimizes the window to the taskbar (the Dock on a Mac), and downloads, syncs and the routine check
  carry on. Click it there, or open Hoard again, to bring the window back. On a Linux desktop with Wayland, where a
  program can't bring back a window it minimized, the window is hidden instead: open Hoard again to bring it back. Turn it off and the close button quits
  (asking first while something's running). On a Mac, **Command-Q** always quits, as **Quit Hoard** does.
- **Updates:** **Check for updates automatically** (on unless you turn it off; a Hoard you had before
  keeps your choice): each time Hoard starts, and once a day while it's open, it asks GitHub in the background
  whether there's a newer version. **Check now** asks straight away, and **Update to** installs
  it (in the app installed with `Hoard-Setup`). See [Installing Hoard](Installing-Hoard#updating). While an
  update is waiting, the Hoard logo at the top glows (and shakes now and then, unless motion is
  reduced): choose it to come straight here.
  **Get beta updates** (off unless you turn it on) is for testers: betas of the next version count as updates
  too, and you're offered the finished version when it's out. Betas may have problems. A beta
  has a build for Macs when GitHub has a Mac free to make it on (from 6.0 beta 11); one that doesn't isn't offered on a Mac. **What's new in Hoard**
  shows the changelog, version by version, with the one you're running marked; tick **Include beta updates** there
  to see betas' changes too.
- **Anonymous counts:** **Share anonymous counts** (off unless you turn it on) lets Hoard send three numbers once a
  day for the website's [Hoard in numbers](https://hoard.furryup.link/stats.html) page: its version, the month it
  was installed, and how many assets it looks after, rounded to the nearest 10. There's no ID, name, store or product
  in it, so one day's can't be matched to the next, and Hoard's counter keeps only daily totals. **Show what's sent**
  shows exactly what would go, and where. Hoard asks once, in a small window the first time it opens after the
  update that brings it; **Don't share** or closing it leaves this off, and you can change it here any time. Only
  Hoard's own builds send them (and ask), never a copy run from source. The
  [privacy policy](https://github.com/Soloflighter1010/Hoard-Asset-Manager/blob/main/PRIVACY.md#anonymous-counts)
  has the details.

- **Backup**: **Make a backup** saves what you've set up in Hoard to one file in your Documents, in
  `Hoard backups`: your settings (the downloads folder and other library folders as places), tags, sets, archive and
  removed choices, and your library list without its download links. Hidden items, with the PIN and recovery words
  that hide them (as their slow hashes, never the words or PIN themselves), go in only while your hidden library is
  unlocked. It never holds your store sign-ins, your itch.io key, the key Hoard seals its records with, your sets'
  [short links](Sets#short-links) (a restore keeps this computer's), or anything you downloaded: on a new computer, copy the downloads folder yourself and sign in to your stores again. **Restore a
  backup...** asks what's in the file, saves a backup of how things are now first (marked "before restoring"), then
  puts the file's settings, tags, sets and choices in place, each checked as if you'd made it here. A folder that
  isn't on this computer is left as it is, and so is a downloads folder that's a whole drive, your home folder or
  Hoard's own app-data folder. The library list fills in only stores that have nothing listed yet.
  A backup with hidden items replaces yours only once your hidden library is unlocked. A backup made while it's
  locked names no hidden product anywhere, and restoring one leaves your hidden products' tags, sets
  and choices as they are.
- **Bring in from another tool**: **Bring in from KonoAsset...** brings in KonoAsset's library:
  what you own is matched by its BOOTH item, and the rest come in as Local products, left where they are, with their
  tags and memos. Nothing in KonoAsset's folder is changed. **Bring in from BB's Library Manager...** does the same
  with its library. See [Hoard compared with other tools](Hoard-and-Other-Tools).

![Backup, in Settings: Make a backup, and Restore a backup...](https://hoard.furryup.link/img/docs/settings-backup-en.webp)

## Help

- **Set up Hoard again:** the setup assistant, step by step. See [Getting started](Getting-Started).
- **Take the tour:** what Hoard can do, shown on your own library. See
  [Getting started](Getting-Started#the-tour).
- **Quit Hoard:** stops Hoard. While something is running (or waiting its turn), it asks first, as closing the
  window does: see [Closing Hoard while it's working](Downloads#closing-hoard-while-its-working).
- **Support Hoard**: **Tip on Ko-fi** opens Hoard's Ko-fi page in your browser, to leave a tip if Hoard is
  useful to you. Hoard itself sends nothing.
- **Acknowledgements**: everything Hoard uses or ships (the browser it drives, its fonts, the Python
  packages and what builds the apps), with each one's license. Choose one to read its license where Hoard has a
  copy; the others link to theirs. The website's
  [Acknowledgements](https://hoard.furryup.link/acknowledgements.html) page lists the same.

## Settings only in config.json

`config.json` is in Hoard's app-data folder: `%LOCALAPPDATA%\Hoard` on Windows,
`~/Library/Application Support/Hoard` on macOS, `~/.local/share/Hoard` on Linux. Quit Hoard before editing it,
and keep it valid JSON.

| Setting | Default | Meaning |
|---|---|---|
| `allow_unprotected_signins` | `false` | Linux without a keyring only: keep sign-ins protected by folder permissions alone |
| `automated_sign_in` | `false` | Sign in to stores in a window Hoard drives, as before 2.11, instead of the browser's own window. Google, Discord and X refuse to sign in there, so only use it if the browser's own window gives you trouble |
| `profile_dir` with `advanced_signin_location` | `""`, `false` | Keep sign-ins somewhere other than Hoard's private folder. Used only when `advanced_signin_location` is `true`, never on a network share; how well they're protected then depends on that drive |
| `routine_hours` | `null` | Hours between routine checks while Hoard is open: `0` (off), `6`, `12`, `24`, `168` or `720` (**Routine check** in Settings). `null` until you choose: then it's `auto_sync_hours` if you'd turned that on, else `0` (off) |
| `auto_sync_hours`, `integrity_check_days` | | Before 3.0: how often to sync by itself, and to check your downloads. `auto_sync_hours` is read only to set the routine check's first timing |
| `display.text_size` | `100` | Text size in percent: `100`, `115`, `130` or `150` (**Accessibility** in Settings) |
| `download_skip` | `[]` | Products to always skip when downloading, by tag key (**Always skip** in the list **Download new** shows; see [Downloads](Downloads)) |
| `display.font` | `"standard"` | `"standard"` or `"dyslexic"` (OpenDyslexic; **Font** in Settings, **Accessibility**) |
| `display.spacing` | `false` | More space between letters, words and lines (**Accessibility** in Settings) |
| `display.card_outlines` | `false` | Product cards with an outline and a faint background (**Accessibility** in Settings) |
| `display.glow` | `true` | The coloured glow behind the page (**Accessibility** in Settings) |
| `display.seasonal` | `true` | Seasonal Secrets, in the seasons' themes (**Appearance** in Settings) |
| `display.colours` | `"standard"` | Store colours: `"standard"`, `"colourblind"` or `"custom"` (**Store colours** in Settings) |
| `display.theme` | `"hoard"` | The theme: `hoard`, `dragonfire`, `frost`, `geode`, `moss`, `synthwave`, `neon`, `redline`, `catacomb`, `paws`, `sakura`, `midnight`, `contrast`, `spring`, `summer`, `spooky` (Fall Hoard, and Spooky Hoard in October) or `winter`, or one of your own (`my-` and its name) (**Appearance** in Settings) |
| `display.my_themes` | `{}` | Your own themes, by id: each a theme file's name, line and colours, checked again as it's read (**Import a theme...** in Settings) |
| `display.mode` | `"system"` | `"system"` (match your computer), `"light"` or `"dark"` (**Appearance** in Settings) |
| `display.style` | `"standard"` | The style: `"standard"`, `"treasure"` or `"workbench"` (**Appearance** in Settings) |
| `display.language` | `"system"` | `"system"` (match your computer), `"en"`, `"ja"`, `"ko"` or `"pt-BR"` (**Appearance** in Settings) |
| `display.custom_colours` | `{}` | Your own store colours, as `#rrggbb` by store (`booth`, `gumroad`, `jinxxy`, `payhip`, `itch`, `local`), used when `colours` is `"custom"` |
| `check_for_updates` | `true` | Ask GitHub, in the background each time Hoard starts and once a day while it's open, whether there's a newer version (the **Check for updates automatically** checkbox, under **Hoard updates** in Settings) |
| `beta_updates` | `false` | Count betas (pre-releases tagged `v<version>-beta.<n>`) as updates too (**Get beta updates** in Settings) |
| `share_counts` | `false` | Send Hoard's counter three numbers once a day for the website's **Hoard in numbers** page: the version, the month Hoard was installed, and how many assets it looks after, rounded to 10, with no ID (**Share anonymous counts**, under **Anonymous counts** in Settings). Only Hoard's own builds send them. See the [privacy policy](https://github.com/Soloflighter1010/Hoard-Asset-Manager/blob/main/PRIVACY.md#anonymous-counts) |
| `close_to_taskbar` | `true` | Closing Hoard's window minimizes it to the taskbar, and Hoard carries on (**Closing the window minimizes Hoard to the taskbar** in Settings) |
| `local_copy` | `false` | Whether **Add your own** offers to leave files where they are (`false`) or to copy them into Hoard (`true`). Set by your last choice |
| `edits_root` | `""` | Where **Make an editable copy** puts copies; empty means **Hoard Edits** beside your downloads folder. Never inside the downloads folder. See [Changing a download](Downloads#changing-a-download-make-an-editable-copy) |
| `request_delay` | `1.0` | Seconds between page loads on a store |
| `new_days` | `7` | Days something new in your library is marked **New**: `0` (never), `1`, `3`, `7`, `14` or `30` (**New in your library** in Settings) |
| `keep_previous` | `1` | How many previous versions of each file an update replaces are kept: `0`, `1`, `2`, `3` or `5` in Settings (**Previous versions**), up to `10` here |
| `download_retries` | `2` | How many more times a failed file download is tried: `0` to `3` in Settings (**Failed downloads**), up to `5` here |
| `payhip.bot_check_wait` | `180` | Seconds to wait for you to complete Payhip's bot check |
| `jinxxy.item_link_pattern` | | Which links on Jinxxy's inventory page are your items |
| `tags.min_count`, `tags.max_share` | `3`, `0.4` | When a word becomes a suggested tag: in at least this many names, and in no more than this share of them |
| `tags.blocklist` | `[]` | Words never to suggest (the Tags panel's **Hide** does the same) |

The command line's `--config <file>` uses a different settings file. See [Command line](Command-Line).
