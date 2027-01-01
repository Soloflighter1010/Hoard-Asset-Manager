# Privacy Policy

Last updated: 1 January 2027 (version 1.11.0)

**The short version:** Hoard runs entirely on your own computer, and sends nothing to me or to anyone else unless
you choose to. There are no accounts, no tracking and no ads, and no analytics unless you turn on **Share anonymous
counts**: then, once a day, Hoard sends three numbers (its version, the month it was installed, and how many assets
it looks after, rounded to the nearest 10) with no ID, and only their totals are kept, for the website's **Hoard in
numbers** page (see [Anonymous counts](#anonymous-counts)). The other exception is a short link for a set, if you
choose to make one: then a copy of that set, locked so that only someone with the link can read it, is kept on
Hoard's share server for 14 days, or until you delete it.

## Who this is from

Hoard is an open-source project maintained by Soloflighter1010 ("I" below). The servers I run for Hoard are its
share server, for short links (see below), which can't read what it keeps, and its counter, which keeps only daily
totals of the anonymous counts that Hoards with **Share anonymous counts** turned on send. I never receive any of
your information.

## What Hoard keeps on your computer

| What | Why | Where |
|---|---|---|
| Your store sign-ins (the cookies and site data a store sets when you sign in in Hoard's browser window, one folder per store; never your passwords) | To read your purchase list and download your files without asking you to sign in every time | Hoard's private sign-in folder: `%LOCALAPPDATA%\Hoard\sign-ins` on Windows, `~/Library/Application Support/Hoard/sign-ins` on macOS, `~/.local/share/Hoard/sign-ins` on Linux. Encrypted by your operating system where it can be. |
| Your library list: names, creators, links and image links for the items you own | To show your library | `library.json` in Hoard's app-data folder |
| Product images, saved after each refresh (turn off in Settings) | So the library loads quickly and works offline | `cache/thumbs` in Hoard's app-data folder |
| Pictures you choose for your sets' and your own packages' tiles (4.2.0) | To show them on those tiles | `set-pictures` and `local-pictures` in Hoard's app-data folder, and a copy of a package's beside it in `Local`. Never in a set's shared link |
| Your wishlists, if you read or import them (4.4.0): each store list's products, with their store pages, pictures and prices when they were last read (and the price before, if it changed) | So you can see what you'd like, what it costs, and when a price changes | `sets.json` in Hoard's app-data folder |
| Each set's short link, if you made one (4.3.0): its address, the key that unlocks it, and a token that lets your Hoard update or delete it | So Hoard can show the link again, update it or delete it | `sets.json` in Hoard's app-data folder, until the link runs out or you delete it |
| Downloaded files and their records (`_manifest.json`, `catalog.json`, `tags.json`, `asset.json`) | So nothing is downloaded twice, and for search and tags | The download folder you choose |
| Your tags | So you can sort and find things your way, in Hoard | `tags.json` in the same private `Hoard` folder as your sign-ins |
| What Hoard would print: which stores it read, what it downloaded, and any errors (no passwords, cookies or page contents) | So there's something to look at if Hoard misbehaves | `logs\\hoard-<date>_<time>.log` in Hoard's app-data folder, one for each time Hoard starts, each deleted after 30 days (the newest 10 are kept) |
| The window's own storage (its layout choices) | So the window remembers how you left it | `window` in Hoard's app-data folder |
| What you've archived, hidden or removed, and your hidden library's PIN (only as a salted, slow hash, never the PIN itself) | So those choices last, even after refreshing | `marks.json` in the same private `Hoard` folder |
| Your settings | So Hoard remembers your choices | `config.json` in Hoard's app-data folder |
| The Apprise addresses you give Hoard (5.2.0), which hold your notification services' tokens | To send the news you choose to those services | Kept as API keys are: encrypted for your Windows account in `keys` in Hoard's app-data folder, in your Keychain on macOS, in your keyring on Linux. Never in `config.json` |
| The last 60 finished jobs (refreshes, syncs, downloads): what each did, how it went, and its progress, which names products and creators | So the Tasks window can show them after Hoard restarts | `tasks.json` in Hoard's app-data folder (Clear in Tasks empties it) |
| Troubleshooting files, only when you run `debug` or `probe` | So you can see why a store isn't being read | `debug` in Hoard's app-data folder |
| Backups you make (4.0): your settings, tags, sets, choices and library list, without sign-ins, keys or download links; hidden items only if you made it while they were unlocked | So you can keep what you've set up, or move it to another computer | `Documents/Hoard backups`, only when you choose **Make a backup** (or restore one, which saves how things were first) |
| Projects (5.0): your Unity projects' list, the repositories you added, and the folders for new projects and backups, shared with ALCOM and the VRChat Creator Companion; Hoard's own notes on each project (favourites, when you opened it, which of your products you put in it) and your presets | So Hoard, ALCOM and the Creator Companion keep one list, and Hoard remembers what you did | The Creator Companion's folder (`settings.json`, and packages downloaded in `Repos`); `vpm-projects.json` and `vpm-presets.json` in Hoard's app-data folder |
| Local error history and support reports | So errors can be investigated and a sanitized report can be shared by you | `diagnostics/incidents.jsonl` in app-data; reports you create go to `Documents\\Hoard\\Support Reports` (see below) |

None of this leaves your computer unless you share it yourself.

## Hoard for Unity

The Unity package reads Hoard's `catalog.json`, its seal key and your downloaded files, all on your own
computer, and contacts nobody. It keeps a list of what you imported through it in the Unity project
(`ProjectSettings/Hoard/imports.json`) and a cache of package contents in the project's `Library` folder.

## Hoard for Blender

The Blender add-on reads the same files, on your own computer, and contacts nobody. It keeps a list of what's in each
archive it has looked in, in Blender's own folder for the add-on. A `.blend` file you import into holds the name, creator,
store and public page of the products you imported, the file's name, their folder's name in your library and when, for the
credits list: never a page of your own as their buyer, or the rest of your library. The pictures you import are kept in it, with no
folder of your computer. Blender itself notes one in two cases: when you import from a `.blend` file, it keeps where that file
was, as its own Append and Link do, and an animation in an `.abc` or `.usd` file is read from where that file is. Such a
path can have your account's name on your computer in it.

## Who Hoard talks to

- **Hoard's own website, for its store policy (official builds that carry its key):** a plain request for two
  public files, `hoard.furryup.link/api/policy.json` and its signature, as Hoard starts and every 6 hours, saying
  which store tasks Hoard may do now (a store can change its rules after a release). Nothing about you is sent: no
  account, ID, cookie or query. See [docs/CAPABILITY-POLICY.md](docs/CAPABILITY-POLICY.md). Builds from source
  don't make it.
- **The stores you sign in to:** Booth (and pixiv, which Booth uses for sign-in), Gumroad, Payhip
  and itch.io. (Since 5.2.1 Hoard never contacts Jinxxy, its image server included: a Jinxxy sign-in Hoard kept is
  deleted from your computer without telling Jinxxy, and what you have from it stays in your library.) Hoard reads your purchases there (and your wishlists, when you choose **Read my wishlists**) and downloads
  your files (from every store but Payhip, which it only reads), as your own browser would, and each store handles those visits under its own privacy
  policy. For itch.io that's its API (`api.itch.io`), with the API key you gave Hoard, and the file hosts its
  downloads come from. Pages you import instead are read on your computer, and nothing is sent anywhere for them.
  With the **routine check** turned on in **Settings** (it's off unless you do, or had **Sync automatically** on),
  Hoard does this by itself while it's open, as often as you chose, to see what's new or updated. It downloads
  nothing without you.
- **The image hosts those stores use,** to fetch product images.
- **The notification services you give Hoard addresses for, only if you do** (5.2.0: **Notifications through
  Apprise** in **Settings**, for Discord, Telegram, ntfy, email and many more). Hoard sends them only the news you
  tick. News about your library says how many (3 new products, a task done) and never names a product. News that a
  product on one of your wishlists got cheaper names it, with its picture, its store page and its old and new prices,
  unless you tick **Counts only** in **Settings**, which leaves out every name, price, link and picture. Each service
  handles it under its own privacy policy.
- **Hoard's share server, only when you share a set** (**Make a short link** in **Share...**, in the Sets tab: from
  5.0 a set is shared only by a short link to the set viewer on Hoard's website, `hoard.furryup.link`), and when
  you or someone else opens one. A shared set holds its name, note and photo links, and each product's store, name,
  creator, store page and picture address; your own products (Local) and hidden ones are never in one. Whoever
  opens it loads each picture from its store's image host, and the photos from the photo sites they're on, as any
  page with those pictures would. Hoard locks the set on your computer first (AES-GCM,
  with a new random key) and sends only the locked copy to `hoard-share.furryup.link`. The key is only in the
  link, after its `#`, which a browser never sends anywhere, so the server can't read the set, and neither can I.
  The server keeps the locked copy, when it runs out, and a fingerprint (SHA-256) of the token your Hoard keeps to
  update or delete it, for 14 days from when you make or last update the link, and nothing else. It keeps no logs.
  So that no one can make too many short links at once, Cloudflare's rate limiting counts, a minute at a time, how
  many short links each IP address makes, updates or deletes, and turns away more than 10; the server itself never
  stores the address.
  **Delete the short link** (or deleting the set) deletes it from the server straight away. I may delete a short
  link that's reported for abuse, by its id, without being able to read it (see [TERMS.md](TERMS.md)). Opening a short link
  (in the set viewer, or in **Add a shared set**) fetches the locked copy by its id. The server runs on
  Cloudflare, which sees the IP address of whoever makes or opens a short link, as with any website, under
  [Cloudflare's privacy policy](https://www.cloudflare.com/privacypolicy/). A long link from Hoard before 5.0
  holds the set itself, after its `#`, which a browser never sends, so opening one never involves the server. A
  set made on the website itself (`set.html#new`, 5.2.0) is such a long link too: the page packs it in your
  browser, and nothing about it, or about who made it, is sent anywhere. **Open in Hoard** (5.2.0 beta 11) hands
  the set's code to Hoard on your computer as a `hoard://` link; Hoard sends it nowhere and doesn't keep the link,
  and nothing is added until you say so. On Linux, other accounts on the same computer can see the link that
  started Hoard while it runs, as they can any program's arguments.
- **A photo site, when you add a photo to a set by its page link** (an Imgur, Gyazo, ImgBB, Postimages, Bluesky,
  Reddit or X page rather than the picture itself): Hoard reads that page once, as a browser would, for the
  picture it shows, and keeps only the picture's link. It reads it from that site only, following no redirect to
  anywhere else. The site sees your IP address, as with any website.
- **VPM package repositories, when you use Projects** (5.0): VRChat's (`packages.vrchat.com`, which sends Hoard on
  to `vrchat.github.io`) and the ones you add, yourself or with a click when a product needs a tool (lilToon's or
  Modular Avatar's, say). Hoard fetches each one's list of packages when you add it or choose **Refresh them all**, or
  the first time a project needs it, and downloads a package from the address its repository gives when you add it
  to a project. Each sees your IP address, and that it's Hoard asking (its version, with a link to its page), as with
  any website. Headers you give a private repository go to its own address only. Nothing about your library or your
  projects is sent.
- **The Git remotes you add to a project, only when you use them** (5.2.0: **Git**, in a project's details). Hoard
  runs the Git you have installed, which talks to a remote (GitHub, say, or your own server) when you choose
  **Fetch**, **Pull** or **Push**, or **Get from a Git address...**, under that remote's own privacy policy.
  Signing in to it is Git's own, and Hoard keeps no Git passwords. The name and email you give for your commits
  are kept in that project's own Git settings, and go with your commits to wherever you push them (an email that
  isn't real, such as `you@example.com`, is fine). **Set up Git...** writes ignore rules that come with Hoard,
  and fetches nothing.
- **Frankfurter, only when you convert a wishlist's prices** (5.2.0: **Convert prices to**, on a wishlist). Hoard
  asks `api.frankfurter.dev` for the day's reference exchange rates, at most once an hour, and keeps them in memory
  only. Nothing else is sent: no product, price, wishlist or account. Frankfurter sees your IP address, as with any
  website.
- **Hoard's counter, only if you turn on Share anonymous counts** (in **Settings**, under **Anonymous counts**: it's
  off unless you do): see [Anonymous counts](#anonymous-counts).
- **GitHub,** where Hoard is published: when you open a link in Hoard's footer or in the documentation, and
  when Hoard checks for a newer version. It checks when you choose **Check now** in **Settings**, and each time
  it starts and once a day while it's open, unless you turn off **Check for updates automatically** (on unless you
  do). A check asks GitHub's API (`api.github.com`) for the list of Hoard's releases; GitHub sees your IP address and
  that it's Hoard (and which version) asking, as with any website, and nothing else is sent. Updating
  downloads the new installer from GitHub.

That's all. The pages' typefaces come with Hoard, so showing a page never contacts anyone. Hoard
has no telemetry beyond the anonymous counts you can turn on, and no automatic crash reporting: errors and crash details stay on your computer until you choose to share a sanitized report, and it works offline except for refreshing, signing in, downloading,
checking for updates, short links, Projects' packages, Git's remotes and converting a wishlist's prices.

## Anonymous counts

**Share anonymous counts**, in **Settings** under **Anonymous counts**, is off unless you turn it on. Hoard asks
you once, in a small window the first time it opens after the update that brings it (or after the tour, on a new
install): **Share counts** turns it on, and **Don't share** or closing the window leaves it off. It never asks again,
it never turns it on for you, and a backup doesn't carry it to another computer. With it on, once a day at most, Hoard's own
builds (not a copy run from source) send this, and nothing else, to Hoard's counter at `hoard-stats.furryup.link`:

    {"v": "6.0.0-beta.4", "since": "2026-11", "assets": 120}

- `v`: the version of Hoard.
- `since`: the month Hoard was first set up on your computer (worked out from when its folder was made, and kept in
  `usage.json` in Hoard's app-data folder, with the last day it sent this).
- `assets`: how many products Hoard looks after (your stores' and Local's, not hidden or removed ones), rounded to
  the nearest 10.

**Show what's sent**, beside the setting, shows exactly what Hoard would send now, and where to.

There's no ID, name, account, store, product, setting, folder or computer name in it, so one day's can't be matched
to another's, or to you. The counter never keeps what's sent: it adds one to that day's count of Hoards, adds the
assets to that day's total, and adds one to that version's, that month's and that library size's tallies, each on
its own, so what it keeps can't say which version went with which month or size. When the version is one GitHub
shows as released, it does the same again in that day's verified totals (for the website's **Verified Hoards only**),
which is how it tells real versions from test copies and made-up ones. It never keeps your IP address.
So that no one can send too many, Cloudflare's rate limiting counts how many each IP address sends a minute and turns
away more than 5; the counter itself never stores the address. It keeps nothing in logs, and deletes each day's
totals after 400 days.

The website's **Hoard in numbers** page (`hoard.furryup.link/stats.html`) shows those totals, updated every 12
hours. A version or month that fewer than 3 Hoards had on a day is shown as "Other" there, and a library size with
fewer than 3 as none, so no one stands out. Alongside them it shows GitHub's own count of how often each release has
been downloaded, which involves nothing from you. The counter runs on Cloudflare, which sees the IP address that a
count comes from, as with any website, under [Cloudflare's privacy policy](https://www.cloudflare.com/privacypolicy/).
The counter's code is in [`stats/`](stats/).

Turning it off stops it at once: nothing more is sent, and what was sent before is only part of the totals.

## The set viewer's age question

A set with a product for adults in it is an Adult set. When someone opens an Adult set's link on Hoard's website
(`hoard.furryup.link/set.html`), the page asks whether they are 18 or older before it shows the set. Under 18, it
shows the set without its products for adults and without the sharer's photos.

- **What is kept:** the answer, as one of two words (`adult` or `minor`), in a cookie named `hoard_age`. Not an
  age, not a date of birth, not a name, and nothing about the set.
- **Where:** in the viewer's own browser, for that page only: `adult` for one year, so they aren't asked each time,
  and `minor` only until the browser is closed, so they're asked again next time. **Change your answer** on the
  page deletes it, and so does clearing the browser's cookies.
- **Who sees it:** a browser sends a site's cookies back to that site with each request for the page, so the
  website's host (GitHub Pages) receives the word with requests for `set.html`. Hoard has no code there that reads
  it, and I never receive it. The page's own script reads it in the browser, to decide what to show.
- **Hoard never asks for ID.** The question is a question: there is no document, account or third-party check, in
  the viewer or in the app.

In the app, which products are for adults is worked out on your computer (from what each store, its tags and you
say) and kept with your library and your choices. A shared set's link carries a mark on each product for adults, so
the viewer knows to ask.

## What the website keeps in your browser

Hoard's website (`hoard.furryup.link`) has no analytics and no accounts. Its pages remember a few of your choices in your own
browser, and the pages don't send them anywhere: a theme you made in the theme builder and whether the website wears it, whether you
sent the mascot away, that you closed the line offering the page in your language, whether a shared set shows its tags, and
which numbers **Hoard in numbers** shows. Until you close the tab, **Try Hoard** also keeps what you changed in it, and the mascot
what it has already said and where it stood. Clearing the site's data in your browser removes all of it.

## Using Hoard on your network

If you start a tool with `--host 0.0.0.0`, other devices on your network can view your library, but only
over HTTPS (or a VPN you've said is encrypted) and only with the access key the tool prints when it
starts. Those devices can't sign in, refresh, sign out, change tags or open folders; only the computer
running the tool can.

## Sharing troubleshooting files

The normal way to report a problem is **Settings → Create support report** (or **Create report** next to a failed store or download). Hoard builds the ZIP locally and sanitizes it before saving it to `Hoard\\Support Reports` in your Documents folder, so it's easy to find and attach. If your Documents folder is synced (OneDrive, iCloud and the like), the reports are synced with it, as anything else there would be. Hoard never uploads them itself. It includes technical details, error information and sanitized logs, but not your sign-ins, library file, downloaded files, passwords, cookies or API keys. Review the preview and the ZIP before attaching it to a public GitHub issue.

The command-line `debug` and `probe` files are still available for deeper troubleshooting. They can contain purchase details and should be reviewed carefully before sharing them.

## Deleting your information

- **Sign-ins and library list:** choose **Sign out of every store** in the Stores panel. It also removes every store's items from your library.
- **Short links:** **Delete the short link** in a set's **Share...**, or delete the set. Any you don't delete are
  deleted from the share server 14 days after you made or last updated them.
- **Everything else:** delete the Hoard program folder, your downloads folder, and the `Hoard` folder in your
  app-data folder (see the table above).

## Changes to this policy

Any change is recorded in this file's history on GitHub and mentioned in `CHANGELOG.md`.

## Contact

Open an issue on GitHub (don't include personal information), or for security matters follow
[SECURITY.md](SECURITY.md).
