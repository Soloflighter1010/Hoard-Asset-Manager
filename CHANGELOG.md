# Changelog

## 6.0.0-beta.16

### New

- **Hoard in Brazilian Portuguese.** Choose **Português (Brasil)** in the setup assistant's first step or in **Settings**,
  under **Appearance**. **Match my computer** does it by itself on a computer in Portuguese. Hoard's pages, notifications
  and right-click menus, the installer and the browser extension are all in it, and so are the website, its docs and Try Hoard. It was
  made with AI help, as the Japanese and Korean were, so please tell us what reads wrong.
- **The website in Japanese and Korean.** Every page, and Try Hoard, as its docs were already, with screenshots of Hoard in
  the same language. The button in the website's bar lists all four languages, and each page opens at the same place in
  the one you choose.
- **Set up a sync folder from Local.** A sync folder is a folder on your computer that Hoard watches: what you put in it
  shows up in Local by itself. Local has a button for it now. With no sync folder yet, it explains how one works, suggests
  where to put it, and makes it once you say so. The same window adds **Add to Hoard** to your computer's right-click menu,
  to send any file or folder to Hoard from there.
- **Refresh sync folder**, once you have one: Hoard looks in it right away and says what it added, and what it couldn't add
  and why. Press the folder's name beside it to open it.
- **You don't need a store to use Hoard.** Pick none in the setup assistant and it leaves out the steps about stores, then
  opens Local, where your own files go. The empty Library and Downloads offer **Add your own** too.

### Better

- **Add your own is easier to find and to use.** It's the first button in Local. Choose a folder or a file, drop it on
  the window, or paste its path, and Hoard looks inside and suggests how to add it: as one product, or each folder inside it as
  its own. It lists what it would add first. The name, creator, note and folder are there if you want them.
- **Leave them where they are** comes first now, and **Copy them into Hoard** second. Hoard still remembers what you chose
  last time.
- Dropping a folder on Hoard's window opens the same window, with that folder in it.
- **Help opens the guides on Hoard's website**, in the language Hoard is in. They were a few very long pages. Each subject has
  a short page of its own now, with a menu beside it and a search.
- **Searches don't mind accents.** "cafe" finds "Café", and "configuracoes" finds "Configurações", in your products,
  projects and settings.
- **The privacy policy says what the website keeps in your browser**: a few of your choices there, such as a theme you made
  or sending its new mascot away. The pages don't send them anywhere.

## 6.0.0-beta.15

### New

- **When you last opened each project, on its tile** (#818): Projects' tiles say it now, as its rows do. Rest the pointer on
  it for the date.

### Fixed

- **New project from this backup no longer suggests the old project's folder** (#817): the folder it goes in is empty until
  you choose one, by typing it or with **Browse…**.

## 6.0.0-beta.14

### New

- **A secret behind the mascot.** Pet it enough times, quickly, and see what it does. Nothing in your library is changed
  by it, and with Reduce motion nothing shakes or falls.

## 6.0.0-beta.13

### Fixed

- **A repository a DNS filter blocks says so** (#814): NextDNS, Pi-hole, AdGuard and a VPN's own DNS (Tailscale's) answer
  0.0.0.0 for a site they block, and Hoard said that site "points at an address on this computer or your network". It now
  says a DNS filter blocks it, and to allow it there. Blocking free hosting sites blocks most VPM repositories, which are on
  GitHub Pages.

## 6.0.0-beta.12

### Fixed

- **VPM repositories shown as unreachable** (#802): Hoard checked a repository's secure connection against its own list of
  certificates alone, so repositories whose certificates that list no longer covers (many on GitHub Pages) failed on a
  computer that reaches them fine, while ALCOM and the Creator Companion did. It trusts the system's certificates too now.
  When a repository still can't be fetched, Hoard says why (its certificate, something on this computer blocking Hoard, no
  answer in time, an address that couldn't be looked up) instead of "is this computer online?" for all of them, and a
  project's automatic package updates name each repository that couldn't be refreshed.

### Better

- **Prefabs read more fully** for Hoard for Blender 0.7: VRChat's constraints, materials' matcaps and every shape key.

## 6.0.0-beta.11

### New

- **From Blender back to Unity** (#673): Hoard for Blender 0.6.0 sends a model to any of the Unity projects Hoard has, and keeps
  what you've imported in Blender's Asset Browser, to drag into any file. An avatar's toggles are switches in it now, and
  avatars whose models were unpacked in Unity come in as they should. It has
  [releases of its own](https://github.com/Soloflighter1010/Hoard-Asset-Manager/wiki/Hoard-for-Blender#installing).

### Better

- **Betas are for Macs again,** when GitHub has a Mac free to build them on (#750). A beta no longer waits for one that never
  comes: it goes out for Windows and Linux, and a Mac isn't offered it.

## 6.0.0-beta.10

This beta shows you what's inside a prefab, lists any number of folders in Local, and puts each Unity project's scene on its
tile. It also has 5.3.5's sign-in fixes. As with the last two, it's for Windows and Linux only.

### New

- **See inside a prefab** (#768): in **Look inside**, **What's in it** beside a `.prefab` lists its parts, the materials on each
  with their pictures, and what's hidden at first. It also says what the prefab uses that isn't in the download.
- **Your scene on a project's tile** (#775): with Hoard for Unity 0.13.0 in a project, **Projects** shows its scene as you
  last saw it, until you choose a picture of your own. It's kept in Hoard's own folder and never sent anywhere.
- **Remove from Local for several products at once** (#777): select them, then choose it in **More** or with a right-click.
  Hoard says first which files are deleted (its own copies) and which only leave the list.
- **Your Unity projects in Blender** (#774): Hoard for Blender 0.5.0 lists the projects Hoard has, to import from. Open
  **Projects** in Hoard once, so it knows them.

### Better

- **No limit for List it where it is.** Adding your own folders to Local stopped at 500. Past that, Hoard now says it could
  take a while, and you can stop it from **Tasks**. It's much faster too: 600 folders take a second, where they took 24.
- **Pictures of the images in a download** (#765): **Look inside** makes one for each image Unity kept none of, `.tga` and
  `.psd` too, as you scroll to it. Choose a picture to see it larger.
- **A material brings its images** (#766): taking a `.mat` out of a package takes out the images it uses, wherever they are
  in it. Hoard says how many first, and a tick turns that off.

### Fixed

- **A store you never signed in to no longer says it's signed in** (#769), and its row in Stores has **Sign in** again.
- **Stores in the Menu opens from Downloads and Local.** It did nothing there.
- **Setup reads only the stores you signed in to,** so the ones you left for later no longer say something went wrong.
- **A product's initials no longer show through its picture** (#754) on wishlists, and in sets with products that aren't
  yours yet.

## 6.0.0-beta.9

This beta says why Hoard's notifications aren't showing on Windows, Get the free ones no longer fills your disk, and Hoard
comes to Blender.

### New

- **Hoard for Blender** (#673): your library in Blender 4.0 and newer, as Hoard for Unity has it in Unity. Find a product,
  see the models in it (inside its `.zip` or `.unitypackage` too) and import just the one you want, with the textures
  its Unity materials use. It's an add-on with releases of its own: [how to get it](https://github.com/Soloflighter1010/Hoard-Asset-Manager/wiki/Hoard-for-Blender).

### Better

- **Get the free ones only adds them to your library.** On a Booth wishlist it used to download every free product's
  files as well, and not everyone has the room. It now adds them to your Booth library and lists them in Hoard, and
  downloads nothing: download the ones you want from your library.
- **A little surprise** for anyone with Hoard itself in their hoard, from its Booth or Gumroad page.

### Fixed

- **Settings says when Windows has notifications off.** With **Notifications** off in Windows' own Settings, Windows
  takes every app's notifications and shows none of them, so Hoard said "Shown. Check that it appeared." for a sample
  nobody could see. Settings now says that they're off, with **Open Windows' settings** to turn them on.
- **A sample your system refused says so**, on Windows, Linux and Macs, where it also said "Shown".

## 6.0.0-beta.8

**Mac support for betas is suspended until further notice.** From this one on, betas are for Windows and Linux only.
GitHub builds Hoard, and lately it has often had no Apple Silicon Mac free to build on, so one missing Mac kept a
finished beta from everyone. If you use a Mac:

- **Hoard 5.3.4, the current release, isn't affected.** This is only about betas.
- **Beta 4 is the last beta for Macs, and it keeps working.** Hoard may still offer you newer betas, but they won't
  install, so turn off **Get beta updates** (in Settings, under Updates) for now.

If you had beta 5, 6 or 7, beta 8 has everything they did, two new themes, and three fixes to Sets and Wishlists:

- **Opened from Downloads**, it shows your sets' pictures again (only their letters showed), and looks as it does from
  the Library.
- **Its opening screen** covers your sets at every text size (it sat beside them at any but 100%).
- **Get the free ones** asks Booth for each product the way Booth's own **Free Download** button does, so it joins your
  Booth library. Hoard left out the part of the link that says which product it is, so Booth sent the files and never
  added it. Any it got you before have **Add on Booth**, which adds them without downloading them again. Hoard now
  looks at your Booth library afterwards, and says so if one isn't there.

Betas 5 to 7 aren't on the releases page any more: they were missing files. This is everything new since beta 4.

Hoard 6.0 beta 8 is about waiting less: what you change shows at once, and one task no longer holds up another that has
nothing to do with it. We also went through the whole app the way a first-time user would, and put right what would
trip them up. Booth wishlists can get their free products, sets and wishlists look tidier, and Projects is ready for
VRChat's move to Unity 6. It's a beta like the others: only for those who chose **Get beta updates**, so if anything
looks or acts differently from 5.3.4, please report it.

### Faster

- **Changes show the moment you make them** (#655). Tags, types, notes, archiving, hiding, 18+, sets and deleting
  downloads used to wait while Hoard read your whole library again: up to 14 seconds for tagging 200 products in a
  large one. The page shows them at once now, and Hoard keeps them behind it. One that can't be kept is put back,
  saying why.
- **Reading a store or signing in to it runs beside a download from another store** (#655), and small tasks beside
  both. The Tasks tab shows each.
- **Hoard only looks again at what changed on disk** (#655), so Downloads opens and updates sooner after a change.
- **A long wishlist shows its pictures much sooner** (#658, #659). In a library of about 1,000 products, each picture
  took Hoard 117 ms to find; now it's 4 ms.
- **Opened from your phone or another computer, Hoard's page is a third of the size** (#660), so it opens sooner on a
  slow connection.
- **Started from source, Hoard starts in about half the time** (#661), from the second start on.

### New

- **Two new themes, each the other's opposite** (#674), in Settings' new **Opposites** tab. **Catacomb** is goth: cold
  greys, black lines that drip like run eyeliner, skulls for the ticks, gravestones in the rain, and a mascot with an
  emo fringe who has had enough. **Paws and Bows** is pink on pink on pink: lace, paw prints for the ticks, ears on
  your pictures, a cat and a dog looking over the footer, and a mascot with ears and a bow. Both have a light and a
  dark version, and all of it is drawn for Hoard. The website's theme builder can put either's drips or lace on a theme
  of your own.
- **Unity 6 for VRChat projects** (#664). VRChat's SDK for Unity 6 is an open beta. **New project** can make a project
  for it, and **Move to Unity 6...** on a Unity 2022 project's page moves one over: a copy, so yours stays as it is,
  or the project itself, backed up first. Hoard says what would change before it does anything. Once you've uploaded
  something with Unity 6, VRChat won't take it from Unity 2022 again, so test first. The wiki's Projects page says the
  rest.
- **Share anonymous counts** (#650), off unless you turn it on. Hoard asks once, in a small window; closing it, or
  **Don't share**, leaves it off. If you do share, Hoard sends three numbers once a day for the website's **Hoard in
  numbers** page: its version, the month it was installed, and how many assets it looks after, rounded to the nearest
  10. There's no ID, so one day's can't be matched to the next. **Show what's sent**, in Settings, shows it word for
  word.
- **Booth wishlists: Get the free ones** (#652). On Booth a free product joins your library when you download it, so a
  Booth wishlist has **Get the free ones**, and each free product **Get it free**. Hoard asks first, and never
  downloads a file again unless it's gone missing.
- **Add products... on a set's own page** (#655): everything you own that isn't in it yet, with a box to find it. A
  product opened inside a set has **Take out of** that set among its first buttons.
- **Sets and wishlists look tidier** (#654). A wishlist's search is one slim row, and the right-click menu puts **Take
  out of**, **New set from these...** and **Add to another set...** first, with a picture each.
- **Sets and wishlists open once their pictures have loaded** (#647), with the mascot meanwhile. A picture still
  loading shows its product's letters, on the website's shared sets too.

### Fixed

- **The Library knows what's downloaded straight away** (#655). It was one step behind: a product just downloaded
  still said "Not downloaded yet", and one just deleted still said "On disk".
- **Show in Downloads always opens the right product** (#655). After a deletion it could open another one.
- **Download on one product gets only that one** (#655). On Booth and itch.io, "Moe Hoodie" could also bring "Moe
  Hoodie Textures".
- **The Library tab takes you back to your library** (#655) from Archive and Hidden, and Back works between them.
- **Small windows** (#655): **Hide filters** hides them and nothing else, and the right-click menu scrolls to its end.
- **"Horns [Moe]" and "Horns [Manuka]" aren't stacked as copies** (#655) any more.
- **What Look inside takes out goes in a folder named for the product** (#655), not just "Unity".
- **The right-click menu stays open on a busy computer** (#655). It could close as it opened.
- **A task still waiting when you closed Hoard** (#655) no longer stops new ones from starting the next time.
- **A task that waited its turn always says how it went** (#666). If the page looked as its turn came, it could take
  the task for done and never tell you.
- **Back in Projects stays back** (#666). Chosen just as a task ended, it could put you in the project again.
- **Smaller things** (#655): a product's details open at the top, a store's empty tab says what your other stores
  have, Enter in the search goes to what it found, and **Take the tour** is in the Menu.
- **Hoard fits a phone's screen** (#666). Buttons that ran off the side or stood in a pile are in rows, a page no longer
  scrolls sideways in Japanese, and Settings has most of the screen instead of under half. Setup's steps
  fit and start at their top, and the tour shows what it's about above its card.
- **In Japanese and Korean, words left in English are translated** (#666): the notes above Archive and Removed, the
  labels of boxes to write in, and a few buttons that read wrongly, such as **Remove from Local**.
- **Sign out asks first and keeps a backup** (#648). Signing out of a store takes its products out of your list, and
  it used to do it straight away. To read a store with another browser, **Sign in again** is all you need.
- **When Cloudflare blocks Hoard's browser outright, Hoard says so** (#649) instead of waiting three minutes for a
  check that isn't there. Hoard doesn't try to get round the block.
- **The slot machine shows letters where a picture won't load** (#654).
- **Two downloads with nearly the same name are told apart** (#655) when you delete, move or copy one: "Hair Pack 1"
  and "Hair Pack 2" shared a key, and Hoard could take the wrong one.
- **A problem inside Hoard says so** (#655) instead of "Hoard isn't running", and it's in your support report.
- **An audit of the code since beta 4** (#655): what it found and how each was fixed is in `docs/audit-2026-12-24.md`.

Hoard still never contacts Jinxxy.

## 6.0.0-beta.7

Withdrawn: it was still waiting for a Mac to build on. Everything in it is in beta 8, above.

## 6.0.0-beta.6

Withdrawn: GitHub had no Apple Silicon Mac free to build it on, and a release no longer goes out with a file
missing. Everything in it is in beta 8, above.

## 6.0.0-beta.5

Withdrawn: it came out with only the Flatpak and the source zip, as GitHub had no Apple Silicon Mac free to build on
and the release didn't wait for the rest. Everything in it is in beta 8, above. If you have its Flatpak, it works as it
should; install beta 8's over it.

## 6.0.0-beta.4

Hoard 6.0 beta 4 brings the open asset manifest, so a creator can say what their product is and Hoard shows it; a
mascot with more to do; short links to themes; and fixes for what beta 3's testers found. It's a beta like the others:
only for those who chose **Get beta updates**, so if anything looks or acts differently from 5.3.4, please report it.

### New

- **The open asset manifest** (#485). A creator puts an `asset-manifest.json` at the top of the folder or zip they
  sell, saying its name, version, kind, the avatars it fits and what it needs. Hoard reads it when you add the product
  to Local and marks it **Hoard ready**. **Menu** has **Make an asset manifest...**, a product's details have
  **Asset manifest...**, and `hoard-server manifest` checks one.
- **The website's manifest maker goes step by step, with an example** (#642). Choose the folder or zip you sell, fill
  in the rest, check it as Hoard does, then **Try it in Hoard** opens the demo with your product in Local. The demo's
  **Add your own** does the same, and Hoard's example product (the mascot as a sticker for Unity) shows what a manifest
  looks like and where it goes. A Jinxxy product page counts as a store link: it's kept as a link and never read.
- **A browser extension for creators** (#489) starts a manifest from your product's store page.
- **Short links to themes** (#631). **Copy a link to it** in the website's theme builder copies a short link; the
  theme is kept locked on Hoard's share server for a year, and only the link holds its key.
- **The mascot does more** (#633, #639, #638). It waves hello, looks about, stretches, winks when you pet it, wears
  reading glasses or a headlamp while it works, dresses for the season, takes each theme's colours, and guides the tour
  and setup. It's in the press kit as animated GIFs for social sites (#632).
- **Wishlists keep Jinxxy links** (#643) as bookmarks: named from the link, with **Fill in...** for the name, creator
  and price you see on its page, and **Add its picture...**. Hoard never reads Jinxxy's page. A wishlist's products
  have **18+** on their tiles.
- **A signed store policy** (#486). If a store changes its rules after a release, official builds can follow a
  policy signed with Hoard's key, from Hoard's website, that switches off what the store no longer allows. It can only
  take away, and fetching it sends no account or ID.

### Fixed

- **Quit Hoard is in the Menu** when Hoard closes to the taskbar (#630).
- **The More menu says what each option does** (#630). **Remove** is now **Remove from library** and asks first:
  nothing is deleted, and you can restore it from Removed.
- **The slot machine fits large screens** and uses the dyslexia-friendly font when it's on (#630).
- **Adding a long list of links to a wishlist shows its progress**, with **Stop**, reads up to 400 links at each
  store's pace, and reads the pages a store refused in Hoard's own browser at the end (#630).
- **When Cloudflare's check doesn't let Hoard into Payhip, Hoard says so and what to do** (#629).
- **Settings: a newer choice isn't undone by an older change's save** (#641), and the keyboard stays on the page when
  **Turn off** hides an option (#628).
- **A set's Jinxxy products keep their links**, but their prices aren't read (#627).

Hoard still never contacts Jinxxy.

## 6.0.0-beta.3

Hoard 6.0 beta 3 adds your own themes and a theme builder, a slot machine for Mix and match, folders linked into Local
by dropping them, and a box mascot that shows what Hoard is doing. It's a beta like beta 1 and 2: only for those who
chose **Get beta updates**, so if anything looks or acts differently from 5.3.4, please report it.

### New

- **Your own themes** (#620). Settings, Appearance has **Import a theme...**, **Save this theme as a file** and
  **Remove this theme**. An imported theme goes in a new **Yours** tab; importing one with the same name updates it.
- **A theme builder on the website** (#622). Start from one of Hoard's themes or an accent and a tint, watch Hoard's
  pages redraw in it, fix any contrast check it misses, and save a `.hoardtheme` file for Settings to import. The
  website can wear the theme you're making.
- **Mix and match has a slot machine** (#621) beside List: the reels land on the same picks List would show, with
  Hold, lights, sounds you can mute, and still reels with Reduce motion.
- **Drop a folder on Hoard to link it into Local, where it is** (#624), as one product or one per folder inside it.
  Nothing is copied or moved, and Hoard reads linked folders again every five minutes.
- **A box mascot shows Hoard's status** (#625) beside the logo: reading, downloading, working, done, and red with a
  "!" when something goes wrong. Choosing it then lists what went wrong, with **Create a support report**.

### Safer on your disk

- **Hoard for Unity's old-file cleanup stays out of Assets, Packages and packages in use** (#594), and what it
  replaces goes to your backups folder instead of being deleted.
- **Moving one of Hoard's folders never deletes or takes what isn't Hoard's** (#595). A move that stops part way only
  cleans up what Hoard put there, and Hoard asks before bringing along files it didn't make.

Hoard still never contacts Jinxxy.

## 6.0.0-beta.2

Hoard 6.0 beta 2 fixes what a stress test with a real 1,000-product library and a hunt for bugs in beta 1 found. It's
a beta like beta 1: only for those who chose **Get beta updates**, so if anything looks or acts differently from
5.3.4, please report it.

- **Long sets and wishlists open faster** (#617). Their tiles are drawn as you scroll, as the Library's are, so an
  800-product wishlist no longer takes a second or more to open, sort or filter.
- **Restoring a backup keeps when each product was added** (#615), so Recently added and the sort by date added work
  as they did, and Stores keeps when each store was read. Backups are also about 14 KB smaller.
- **The search box's suggestions start with nothing marked** (#618). After you moved through them with the arrow keys
  and left the box, coming back showed the old one still marked, though Enter didn't choose it.
- **The keyboard stays where it was** (#618) when you press a filter chip with Enter or tick a file with Space,
  instead of going back to the top of the page.
- **Hoard's tests time a 1,000-product library and an 800-product wishlist** (#616), so pages that grow slow are
  caught before a release.

## 6.0.0-beta.1

Hoard 6.0 beta 1 draws its pages in Svelte, and fixes what a review of Hoard from end to end found: records that
recover, downloads that resume, Unity projects that keep what's yours, and words a first-time user can follow. The
pages should look and work as they did in 5.3.4, so if anything looks or acts differently, please report it.

### Pages in Svelte

- **The pages are drawn in Svelte** (#444; #602 to #610). Projects, Sets and Wishlists, Settings' own fields, the
  setup assistant and the tour, the Tasks window, a product's details, and the tiles, lists, selection and search of
  the Library and Downloads are Svelte parts now, drawn from plain data instead of put together as HTML text. Their
  ids, classes and clicks are the same as before.
- **What stays in plain script** (Hoard's own drawings and icons, What's new's notes, the saved print page and the
  last-resort "Hoard has stopped" line) is listed, with why, in `docs/APP-SHELL.md`.

### Records, tasks and downloads

- **A damaged records file no longer stops Hoard at start** (#597). Hoard rebuilds it from its copies, or says
  plainly what's wrong.
- **A command that changes your library waits while Hoard is open**, so the two don't change it at once.
- **A one-off task that fails stops**, instead of running again every minute.
- **A Booth download that breaks part way picks up where it stopped**, instead of going to the browser.
- **An itch.io download's checksum is checked before it replaces the copy you have.**
- **Local adds nothing when it can't copy every file**, for example on a full disk.
- **Long Japanese and Korean file names fit**, and every name Windows keeps for itself is caught.
- **Wishlist prices in euros, reais and other dollars read right**, not only those written the US way.

### Projects

- **Packages put into a new project keep their own files** (#596). They could overwrite each other's.
- **Delete with backup, and taking a product out of a project, stop when the backup is missing files**, and say
  which files.
- **Saving a project's packages keeps the manifest entries Hoard didn't change** or couldn't read.

### Setup, the tour and the screens

- **First-time setup lets you go on without the browser or a store** (#598), says why Hoard's browser didn't
  install, and gives a Linux hint that fits how you installed Hoard.
- **The tour fits the parts of Hoard you use**, shows every step, says when it goes on by itself, and its last step
  links to Hoard's wiki. The Menu has **Help**, which opens the wiki too.
- **The Library's progress keeps going** after one missed read. Its totals use the right plurals, and time left no
  longer reads 60 min.
- **Stores, Downloads, Disk space, Sets and Wishlists and Settings say what their buttons do.** Downloads says
  plainly not to change a download's files in place, Disk space keeps the sort you chose, and Settings names the
  browser Automatic really uses and says what Apprise is.
- **Hoard says four stores throughout.** Jinxxy is no longer offered for rules, links or setup.

### Website, wiki and demo

- **The README starts with what Hoard is and how to install it** (#599), and the install pages say what Windows' and
  macOS's warnings mean and how to go on. The privacy policy, FAQ and roadmap match what Hoard does.
- **The demo opens on what Hoard is**, with its own folders in Settings.

### Building Hoard

- **Release builds sign in a job of their own** (#600), and this is the first release built that way. Hoard 5.1's
  old build files are gone.

## 5.3.6

Hoard 5.3.6 adds Brazilian Portuguese.

### New

- **Hoard in Brazilian Portuguese.** Choose **Português (Brasil)** in the setup assistant's first step or in **Settings**,
  under **Appearance**. **Match my computer** does it by itself on a computer in Portuguese. Hoard's pages, notifications
  and right-click menus are all in it, and so is the installer. It was made with AI help, as the Japanese and Korean
  were, so please tell us what reads wrong.

### Better

- **Searches don't mind accents.** "cafe" finds "Café", and "configuracoes" finds "Configurações", in your products,
  projects and settings.
- **More of Hoard in Japanese and Korean.** What a check of your files found, the notes at the top of Archive, Removed
  and Hidden, some tasks' names and the examples in a few boxes were still in English.

## 5.3.5

Hoard 5.3.5 fixes signing in for new users: a store you haven't signed in to no longer says it's signed in, and Stores
opens from every page.

### Fixed

- **A store you never signed in to no longer says it's signed in** (#769). If you went through setup without signing in,
  Hoard still read your stores, and each one gave it a cookie, as it does to anyone who opens its page. Hoard took that
  for a sign-in, so Stores had only **Sign out**, beside "Not signed in. Choose Sign in". When a store asks Hoard to sign
  in, its row in Stores has **Sign in** again.
- **Stores in the Menu opens from Downloads and Local.** It did nothing there. Chosen while Stores was open already, it
  closed it, and with Hoard opened on Downloads its list was empty.
- **Setup reads only the stores you signed in to.** It read every store you picked, so the ones you'd left for later all
  said something had gone wrong.
- **Hoard on a Mac isn't offered a beta with nothing for Macs.** Betas are made for Windows and Linux only for now, so
  with **Get beta updates** on, a Mac was offered an update it couldn't install, and never this one.

## 5.3.4

Hoard 5.3.4 adds **Redline**, a red-and-blue theme, and shows Settings' themes in tabs by kind, each with a picture of
Hoard in its colours. Its words read more naturally in English, Japanese and Korean, and a store's problem report now
says what kind of error it was.

### Look and feel

- **Redline** (#545), a theme of Hoard's own in a city-on-the-night-shift style: red type and lines on blue-black,
  with cyan for what you can press and cut corners; by day, deep red on pale grey with blue. Like Neon Circuit, it
  works in all three styles.
- **Themes in tabs** (#545). Settings shows the themes in four tabs (Classic, Nature, Neon and Seasonal), and opens
  the one with your theme, marked with a dot. Each theme is a card with a small picture of Hoard in its colours, in
  light or dark as your mode is. Your theme is ticked, with its name and mood above. It's drawn in Svelte.

### Words

- **Text that reads naturally** (#546). Every message, button and hint was read through in English, Japanese and
  Korean. English says things in plain sentences. Japanese counts things as ファイル1個 or 商品3件 and uses one word
  for each thing (ほしい物リスト, ライブラリ, ブラウザー). Korean is in 해요체 throughout, including the messages
  about stores, background work, Git, exchange rates and project updates.
- **Tagging selected products says how many in your language.** It said "2 items" in English, inside a sentence in
  Japanese or Korean.

### Stores

- **A store's problem report says what kind of error it was** (#543, for #542). Stores keeps the error's kind (a name
  such as `TimeoutError`, and the browser's own code such as `ERR_TOO_MANY_REDIRECTS`), never its message. The
  report it opens on GitHub says it, and asks you to attach the support report that **Create report** makes.
- **Payhip's sign-in going round in a loop shows as a sign-in**, not as a page Hoard couldn't read, and a refresh
  doesn't open that page again to keep its layout.

### Security

- **serde_json 1.0.157** in the desktop shell (#544), for RUSTSEC-2026-0649, -0650 and -0659.

### Hoard for Unity 0.12.2

- **Plainer words** in the window's dialogs and notices: importing a set, taking a product out of a project (which
  now says it removes the files, plus any folders left empty), what a package's code is and whose, and a tool left
  out of an import because the project already has it.

## 5.3.3

Hoard 5.3.3 adds folder tiles to Local, a picture of your own for each project, larger limits for the Local sync
folder and a new theme, **Neon Circuit**. It also fixes a search box that could forget what you'd just typed, and the
message after adding a file dropped on the window.

### Local

- **Folder tiles** (#533). While all of Local is shown, with no search or filter, each of your folders is a tile at
  the start of the list, as in Projects, with its first products' pictures tucked into it. Click a tile to open the
  folder, drop products on it to put them in, or right-click it to rename it.
- **The sync folder takes bigger things** (#535). A file up to 800 MB, and a folder or compressed file (a .zip, a
  .unitypackage) up to 8 GB, is added (before, 100 MB and 1 GB). A file over 100 MB is copied in as a task of its own,
  shown in Tasks, and something still being copied into the folder waits until it's done. What was too big for the
  old limits is tried again.
- **Adding a dropped file says what it added** (#538). Dropping a second file on the window could end with Hoard
  naming the one added before, and the list showing the new one only later. It now waits for the add, wherever Hoard
  runs it, and says how it went.

### Projects

- **A picture for a project** (#534). Choose the picture at the top of a project's details to pick one from your
  computer, or drop or paste one there. It shows on the project's tile, in its details, and on its paper in its
  folder's tile. **Take the picture off** goes back to its letters. It's made smaller and kept in Hoard's own folder
  (`project-pictures`), never in the project, and it stays with the project when it's renamed.

### Look and feel

- **Neon Circuit** (#536), a theme of Hoard's own in a city-after-dark style: electric yellow on black with cyan
  lines, cut corners and capital letters on the top tabs (in English); yellow paper with a teal accent in Light. Its
  faint screen lines go with **Coloured glow behind the page** or when your computer asks for more contrast, and
  nothing in it moves. It works in all three styles.

### Search

- **The search box keeps what you type** (#537). A redraw just after typing (a task finishing, a refresh, a folder
  renamed) could put the search before back in the box: a search you'd cleared came back, or letters were lost.

## 5.3.2

Hoard 5.3.2 takes away a note that didn't belong. Everything else is as in 5.3.1.

- **No more "the last Hoard built this way" note.** The note under the bar about Hoard being built a new way (with
  Tauri and Nuitka), and uninstalling this one first, was meant only for the last Hoard built the old way (5.2.0
  beta 5). Every installed copy of the new Hoard showed it too, though it's built the new way already. It doesn't
  now, and there's nothing to uninstall: your Hoard updates as it is.

## 5.3.1

Hoard 5.3.1 fixes the layout of Projects when your projects are in folders. Everything else is as in 5.3.0.

### Projects

- **The list is beside the folders again.** 5.3.0 put Projects' folders in a sidebar at the list's left (#437), but
  with any folder made, the list (or the tiles) and a project's details started below the sidebar's last folder and
  well to its right, leaving a wide empty space. The list's new frame shared its name with a project row's own part,
  whose layout it took. It has a name of its own now: the list and the details start level with the sidebar, beside
  it, as tiles too, and a narrow window still shows the folders above the list.

## 5.3.0

Hoard 5.3.0 adds **At a glance** to Disk space, folders in Local, Mix and match by product type, notifications that
say what happened, two new seasonal themes, and a steadier window on Linux. Hoard's logo is now the stores it reads,
without Jinxxy's box.

### Disk space

- **At a glance**, above Disk space's downloads (#447):
  - **What takes the room**, by file type, store or creator. Each file type has a colour of its own, the same
    wherever it ranks.
  - **Each drive**, with Hoard's share of it.
  - **What could be freed**: the same file kept twice, products from more than one store, downloads in no Unity
    project, and archived products. Each has **Show them**.
  - **How it grew.**

  Every chart has its figures in a table under it, and **Hide** folds it all away. It's drawn in Svelte, with charts
  of Hoard's own and Bits UI's tabs (#465). See [Downloads](https://github.com/Soloflighter1010/Hoard-Asset-Manager/wiki/Downloads).

### Library, Local and Downloads

- **Folders in Local**, as Projects has (#479).
- **Drop files on Hoard's window** to add them to Local (#456).
- **Delete one downloaded file**, not only the whole download (#445).
- **About how long a sync or refresh has left** (#475). Short tasks show as done when they are, and do less (#476).
- **A sync stops reading a store that stops answering**, and keeps what it read before (#474). **Add products by
  link** keeps what it read when one page fails (#478).
- **18+:** the words that mark a product 18+ come from a list chosen from LDNOOBW (#449). **Hidden** can bring in all
  18+ products at once (#450).

### Projects

- **Add a folder of Unity projects** at once (#477).
- **Folders in a sidebar** at the list's left (#437).
- A product's packages you opened stay open as Projects is drawn again.

### Sets and wishlists

- **New deals first**, on wishlists and sets (#472).
- **Sets' and wishlists' pictures are kept for offline use** (#471).
- **Importing a set** shows how it's going, in a card (#470).
- **Copy a message to share a set**, with its name and when its link stops working: Discord's timestamps for
  Discord, and a written-out date for anything else (#467).
- Shared sets keep the **prices when shared**, and can **show product tags** (#468, #469).

### Mix and match

- **Picks by product type** (#440): an avatar, then one piece of Clothing, one Hair and one Accessory to go with it,
  each sharing a tag with the avatar if you choose.

### Notifications

- **Titles that say what happened** (#457), and Discord's price drops at a glance, with the product's picture.
- **Notifications on this device** (Windows, macOS and Linux), with no other address needed.
- **Counts only**, for lock screens and shared places, and samples to try each one.

### How Hoard looks

- **Spring Hoard** and **Summer Hoard**, new seasonal themes. **Spooky Hoard** is **Fall Hoard** until October
  (#441).
- **On/off settings are switches**, as Features' are (#480). The setup assistant has presets for its features (#439).
- **Hoard's logo** is the stores Hoard reads: Gumroad and Payhip under the gold box, then Booth, itch.io and Projects.
  Jinxxy's box left with Jinxxy's support. The apps' icons, the installer, the banners and the website are drawn
  again.

### Linux

- **The window draws without the graphics card once its page crashes** (#473). Some graphics drivers froze the
  AppImage's window on scrolling, then crashed its page. Hoard now loads the page again without the card, and keeps
  drawing that way on later starts. Start Hoard with `HOARD_PLAIN_DRAWING=0` to try the card again. Hoard's log says
  what the window draws with: WebKitGTK's version, the session and the graphics drivers. See
  [Troubleshooting](https://github.com/Soloflighter1010/Hoard-Asset-Manager/wiki/Troubleshooting).

### Website

- The download buttons link to their files again, and Linux offers the AppImage, the .deb and the Flatpak (#464).
- **Try Hoard** (the demo in your browser): its own link preview, the look you choose in every view, a shared set's
  pictures, **Start over**, the tour, and **Convert prices to** (#458 to #463).

## 5.2.2

Hoard 5.2.2 fixes 5.2.1 taking your Jinxxy products off your library list the next time it started, and can bring
them back from a backup. Everything else is as in 5.2.1.

### Jinxxy

- **5.2.1 removed your Jinxxy list when Hoard started again.** Its first start deleted Hoard's saved Jinxxy sign-in,
  as planned. On the next start, an older check (for a sign-in folder deleted by hand, issue #31) took that for a
  sign-out and removed every Jinxxy product from the library list, with the pictures Hoard had saved for them. Your
  downloaded files weren't touched. 5.2.2 never removes the list of a store Hoard no longer reaches.
- **Bring back from a backup…**, on Jinxxy's row in **Stores**: pick a Hoard backup made before, and Hoard puts its
  Jinxxy products back. It says how many there are and asks first. What's listed now stays as it is, and nothing else
  in the backup is used (your settings, tags and sets stay as they are). Each product you downloaded gets its picture
  from its folder in your downloads, since Hoard can't fetch pictures from Jinxxy. See
  [Jinxxy](https://github.com/Soloflighter1010/Hoard-Asset-Manager/wiki/Stores#jinxxy).

### Installing

- The Windows installer and the Mac's disk image show Hoard's license (MIT: as is, without warranty), and go on only
  once you accept it.
- The README says what changed for Jinxxy, how to get your list back, how to make and restore backups, and that Hoard's
  authors aren't liable for what a store does to your account ([TERMS.md](TERMS.md)).

## 5.2.1

Hoard 5.2.1 stops reaching Jinxxy altogether. Jinxxy doesn't allow apps to sign in to, read or download from its customers' accounts, so Hoard no longer does, in any way and with no setting to turn it back on. Everything else is as in 5.2.0.

### Jinxxy

- **What you already have from Jinxxy stays:** its products in your library, the files you downloaded, your tags,
  sets, projects and the pictures Hoard saved. Nothing is moved or deleted.
- **Hoard never contacts Jinxxy:** no sign-in, no inventory, gifts or wishlist reads, no update checks, no
  downloads, no product pages or pictures, in the app, the command line, the routine check or tasks left queued from
  before. Hoard's connections to Jinxxy's sites are refused before they're made, and Hoard never opens its browser
  for Jinxxy.
- **The Jinxxy sign-in Hoard kept is deleted** from your computer the first time 5.2.1 starts. Jinxxy isn't told,
  so sign out on its website too if you'd like that session ended.
- **Jinxxy shows as Managed by hand** in **Stores**, with **Open Jinxxy** to open your inventory in your own
  browser. To add something new: download it on jinxxy.com, then add its files to **Local** (**Add to Local**, or
  your Local sync folder). See [Jinxxy](https://github.com/Soloflighter1010/Hoard-Asset-Manager/wiki/Stores#jinxxy).
- **Saved Jinxxy pages aren't imported, and Add products by link and Send to Hoard turn Jinxxy links away**, since
  both read Jinxxy's pages. A shared set's Jinxxy products show their initials instead of a picture from Jinxxy.
- **`hoard-server probe jinxxy` is gone**, and `login`, `refresh`, `sync` and `debug` for Jinxxy say why they do
  nothing. Over every store, `refresh` and `sync` leave Jinxxy out.
- The website, the try-it demo and the wiki (English, Japanese and Korean) no longer describe Jinxxy as supported.

## 5.2.0

Hoard 5.2.0 brings a new desktop app, richer sets and wishlists, Git and managed assets for Unity projects, and better ways to organise, download and work with your library.

This is the stable release of the work in **5.2.0 beta 1 through beta 13**, with the fixes and additions made
since beta 13. The notes below collect those changes by feature; the
[individual beta releases](https://github.com/Soloflighter1010/Hoard-Asset-Manager/releases?q=5.2.0-beta&expanded=true)
retain their full chronological notes.

### Installing and updating

- **A new desktop app, built with Tauri and Nuitka.** If you're coming from **5.1 or 5.2.0 beta 5 or earlier**,
  uninstall that Hoard before installing 5.2.0; your library, settings, sign-ins and downloads stay. On Linux,
  the Flatpak installs over the old one. If you're already on beta 6 or later, use Hoard's update normally.
  [Installing Hoard](https://github.com/Soloflighter1010/Hoard-Asset-Manager/wiki/Installing-Hoard#moving-to-the-new-hoard)
  has the steps.
- **Installers for each system:** a Windows installer for your own account, without an administrator prompt;
  disk images for Apple silicon and Intel Macs; and an AppImage, Debian/Ubuntu package and Flatpak for Linux.
  Every program and library in the Windows build is signed, not only Hoard's own (#327).
- **Updates install from Hoard** on Windows, macOS, and Linux's AppImage and `.deb`: the download must carry
  Hoard's update signature, Hoard closes to install it, then opens again. The `.deb` asks for your password;
  update the Flatpak by installing the new `.flatpak`.
- **Command-line tools are in `hoard-server`**, in the `server` folder beside the window, replacing `hoard-cli`.
  The Flatpak's `flatpak run io.github.soloflighter1010.Hoard <command>` stays the same. See
  [Command line](https://github.com/Soloflighter1010/Hoard-Asset-Manager/wiki/Command-Line).
- **The Linux AppImage opens again after its window is closed**, including on Wayland. WebKit avoids the
  graphics-buffer path that crashed or blanked the page on some drivers; a stopped page reloads, and repeated
  failures say where the log is before Hoard quits (#423). Hoard also stops its tasks when the system shuts
  down or signs out, instead of holding that up (#205).

### Finding and organising your library

- **One bar, one Menu, and Back and Forward throughout Hoard.** Library, Downloads, Local, Sets and Wishlists,
  Tasks and Projects share the bar with search and the tools. Links move into Menu when space is tight, and
  the layout fits a phone-sized window. Mouse back/forward buttons and Alt+Left/Right retrace tabs, products,
  projects and panels. Library and Downloads keep their loaded data, theme and shared windows when you switch
  (#203, #211, #219, #236, #270, #315). Only the active tab is marked, and when tabs are clicked quickly the
  last one wins (#420, #435).
- **Search by what you mean:** `creator:` (`by:`), `tag:` (`#`), `store:` (`on:`), `type:` (`kind:`), `set:`
  (`in:`), `project:` (`pj:`) and `settings:` (`s:`), with examples and suggestions. Sets, projects and settings
  in the results take you there. `nexyy:`, `booth:`, `gumroad:`, `jinxxy:` and `itch:` open a search on that site
  in your browser (#220, #221, #271). Searching also closes panels that would hide its results (#249).
- **Product types** such as avatar, clothing, texture, shader and tool can be inferred from names and store
  tags, chosen in details, filtered or searched. **Creators' own tags** from Booth, Jinxxy and itch.io appear as
  suggestions without changing yours; Store tags in Settings turns them off (#206, #223).
- **Your own note on any product** is kept with its tags through refreshes, marked on its tile and shown in
  details in Library, Downloads and Hoard for Unity. Search finds its words, or use `note:` to search notes
  alone. A shared set leaves your private product notes out (#304).
- **Copies with similar names stack across stores.** Version labels, brackets and other extras no longer
  separate the same creator's product; meaningful numbers and avatar names still do. Details explain a match,
  and **Not a copy** separates it. Stacks count only the copies in the current view, leaving archived, removed
  or hidden copies out (#215, #217, #247). Hovering or focusing a tile names its stores, and Treasure's frame
  uses all their colours (#193, #251).
- **Drag products into sets and projects into folders.** Dropping a product on another makes a set; dropping
  it on Sets and Wishlists lets you choose one. Dropping a project on another makes a folder, or onto a folder
  moves it there. A preview follows the pointer, including with larger text, and Escape cancels. Products drag
  by their tiles, with a pointer-event fallback in the desktop app (#281, #313, #419, #436).
- **Pictures stay put and recover when a read fails.** Loaded pictures are reused when the library is redrawn;
  failed ones retry instead of becoming initials permanently. Video thumbnails, AVIF and pictures sent without
  a correct content type are recognised. The opened tile stays in place, glows while its details are open and
  is easy to find again (#212, #329, #406).
- **Seasonal touches:** Winter Hoard joins Spooky Hoard in light and dark; Seasonal sort brings the season's
  products forward; optional snow, ice, dust and cobwebs collect at the edges while Hoard is in the background.
  Reduce motion disables the moving effects (#191, #260, #261). Booth gifts come wrapped until you open them;
  Jinxxy gifts and their senders are shown too (#263, #275).
- **Clearer views and tiles:** Library, Archive, Removed, Hidden, Downloads, Asset updates, Problems and Disk
  space have their own icons. Workbench's list pictures are larger and respond to the tile-size slider.
  Product-card outlines, themed dropdowns, readable text over the glow and fewer overlapping marks improve
  every style (#222, #240, #241, #243, #257, #284, #418, #434, #448).
- **Removed, archived and hidden products follow their store IDs**, so a rename doesn't bring them back.
  Hidden locks after 15 minutes without use; background checks no longer keep it unlocked (#224, #248).

### Downloads, stores and tasks

- **Choose a product's files before downloading**, updating or choosing **Download more of it...**. Hoard reads
  the whole list first, shows the kinds of files, and remembers what you leave out. **Download everything**
  still works while a list waits its turn. **Files to leave out** applies rules by file kind or name, for one
  store or all, including command-line sync (#225, #401). PawPaint's `.pawpaint` files have their own kind
  (#425), and files you declined are no longer offered as asset updates (#446).
- **Deal with missing or changed downloads** from **See what it found**: download again with the old file kept
  in Previous versions, keep your edited file as it is, forget a missing file, or show it in its folder.
  Problems has a view of its own; changed files have a blue pencil mark distinct from an error, and details
  explain what to do. Removed products aren't checked, and missing files don't offer Show in folder
  (#231, #259, #334, #400).
- **See what code a package contains** in Look inside: scripts, DLLs and other plugins, which run in the
  Unity editor, and which belong to recognised tools. **Only code** filters the files, packages inside ZIPs
  are inspected too, and Downloads and Hoard for Unity mark code before import. This describes the contents;
  it doesn't certify a package as safe or upload it for inspection (#303).
- **Sync explains what it will do and asks before starting.** In Downloads, **Download new** goes straight to
  the products found by the routine check. The download panel tucks away after 10 seconds and can be reopened
  from the bar; problems bring it back when the download ends (#202, #214, #216, #402).
- **Quick refresh** reads only the beginning of each library and wishlist, keeping everything it hasn't
  reached. Use it for all stores, one store or one wishlist; a full refresh still finds removals. Jinxxy gifts,
  lists and product pages are read more efficiently, within its limit of 120 requests a minute
  (#262, #275, #276, #300, #331).
- **Independent tasks can run together** with their own progress, Pause, Stop and Force stop. Work using the
  same store or downloads still takes turns; settings wait only for the work they affect. Background product
  readers use different stores side by side, preserve each store's delay and resume from checkpoints
  (#315, #403). After a restart, safe reading, downloading and adding jobs can resume; destructive work,
  sign-ins, moves and project changes wait for you to ask again.
- **Use your preferred Chromium browser for store sign-ins:** Chrome and Edge, plus installed Brave, Vivaldi,
  Opera, Opera GX or another Chromium browser you choose. Each store remembers the browser that created its
  sign-in; choosing a different browser doesn't silently break existing sign-ins. Signing in again moves the
  store to the newly chosen browser, with Hoard's profiles kept apart from your everyday browsing.
- **Browser starts, stops and downloads recover more reliably.** Vivaldi's reading window uses plain Chromium
  mode on its existing profile. A browser that won't start is given up on after 90 seconds, Force stop reaches
  browsers still starting, and leftover processes no longer block sign-out. Slow-starting Booth downloads are
  waited for with a limit and retried; Booth file lists are also read from order pages when needed
  (#201, #267).
- **Public product links stay public.** Gumroad refreshes recover the product's own page; **Copy store link**,
  shared sets, backups and Unity credits never substitute a purchase's private download page. Pasted links are
  rebuilt from checked hosts and paths, and store-page parsing avoids pathological slowdowns (#232, #339).
- **Useful, private support reports for changed store pages.** When a store can't be read, Hoard can keep its
  page layout with words, numbers, addresses and values replaced. Create report includes that layout and shows
  a preview; nothing is uploaded automatically. Reports also explain blocked connections and include counts
  and status for metadata recovery without including your library (#196).

### Local products and your folders

- **Edit a Local product's name, creator, note and store page.** A public Booth, Gumroad, Jinxxy, Payhip or
  itch.io link can **Fill in from its page** with a name, creator, suggested tags, picture and 18+ mark.
  Renaming keeps its annotations and sets. Local has tabs by linked store, plus products without a page (#416).
- **Bring in from BB's Library Manager or KonoAsset** in Settings, with KonoAsset also offered at setup.
  Matching BOOTH products receive their tags; other products become Local entries where their files already
  are. KonoAsset's pictures, categories, supported avatars and memos come too, without replacing a note you
  wrote; repeating the import adds only new items, and Stop cancels the task. BB's pictures, pages and 18+
  marks are preserved too. Hoard only reads the other tool's folder (#305, #344, #416).
- **A Local sync folder** adds its contents automatically: folders are listed where they are, files copied in.
  The choice survives restarts. Files over 100 MB, folders over 1 GB and network/NAS locations aren't accepted
  as sync-folder inputs; Settings explains omissions. Removing an item from the folder marks its tile instead
  of silently removing it from Hoard (#388).
- **Add to Hoard from your file manager.** Windows File Explorer, macOS Finder and supported Linux file
  managers (GNOME Files, Nemo and Dolphin) have actions for adding files/folders, syncing and opening Hoard.
  The sync folder gets Hoard's icon where supported, without replacing a custom icon of yours. Windows 11
  places the actions under Show more options; Finder uses Quick Actions, and Linux uses each manager's scripts
  or actions. In the Flatpak, only Dolphin shows the folder icon (#410, #411).
- **Make an editable copy** lists and opens it in Local. **Make a Unity package** writes a `.unitypackage`
  without Unity, preserving existing `.meta` files, GUIDs and import settings (#328, #382). Local entries on
  an unavailable drive or NAS show **Drive not connected** without holding up the library, and keep their
  tags and sets until the drive returns (#368).
- **Change where Hoard keeps things** from Settings, with an explanation before each change. New downloads
  use the new folder while the old one remains a library folder; editable copies, backups and reports can
  move their existing files too. App data, logs and sign-ins move after restart, with copies checked before
  originals are removed. Sign-ins stay within your user folder, and the Creator Companion's folder is only
  pointed at, never moved (#385, #399).

### Sets, wishlists and sharing

- **Richer set and wishlist pages**, with a large cover, source and counts, Share on its own, editable notes
  and photos, and a find field and sort for the shelf. Sets added from others' links are grouped apart from
  your own. Add to another set shows searchable tiles; the right-click menu offers recent sets. Removing a
  product asks first (#195, #228, #242, #256, #258, #272).
- **Export and import JSON** preserves notes, photos and product marks, your own products, dependencies,
  wishlist prices and cover pictures, without short-link keys or locked hidden products. In the app, exports
  are saved safely under **Exported sets** in the editable-copies folder and shown there; dropping one or
  several set files onto Hoard imports them (#405, #417).
- **Dependencies and placeholders:** a set can list what its products need as a whole. Add a placeholder for
  something missing, yours or not yet made, then Replace it with the real product without duplicating its
  place. Dependencies travel through JSON, short links and sets split into parts.
- **Mark products on a set's photos** with numbered marks and a matching list. Marks work by pointer or
  keyboard, open the product, and travel with the shared set. Photos appear as previews with Show larger;
  editing marks shows them large. Shared photos wait for **Show the photos**, come only from supported photo
  sites, and locked hidden products' marks are preserved (#255, #346, #404).
- **See link expiry** on a shared set's tile and page (#333). **New project with this set...** starts a Unity
  project with the downloaded products already selected (#195).
- **Find products for wishlists** with Nexyy, Booth, Gumroad, Jinxxy or itch.io, then add their links, including
  Nexyy links. Payhip links are read through Hoard's Payhip browser when Cloudflare needs it. Read my wishlists
  offers signed-in stores and keeps a Payhip wishlist intact if the shop sends a sign-in page instead
  (#187, #208, #213, #245, #372, #387).
- **Prices are easier to compare:** drops and rises show the old and new prices, wishlists and sets total what
  you don't own, and **Convert prices to** estimates one currency from Frankfurter reference rates. Your
  chosen currency is the main badge, with the store's original price beside it. Totals follow the current
  filters and say how many products have no price (#381, #451). Shared sets can fill missing prices, pictures
  and creators from public pages in the background, up to 30 products and once a day (#384).
- **Make a set on the website without installing Hoard**, with links, names, creators and 18+ marks; its share
  link carries the set without storing it on a server (#379). **Send to Hoard**, a browser bookmark, opens
  products in a wishlist or shared sets in Hoard, asking before adding anything (#413).
- **`hoard://` links** open a shared set, a product to add or a product in your library. The website's set
  viewer and maker offer **Open in Hoard**; no link adds anything without your confirmation (#396).

### Products for adults

- **18+ marks and blurred pictures** use the store's rating, tags and name, with **Mark as 18+** and
  **It isn't for adults** in details, right-click and selection actions. Your choice wins, including in
  shared sets, and shows immediately in the tiles and details. Pictures reveal when clicked in details;
  blurring can be changed in Settings (#311, #337, #338, #443).
- **Background reading fills in missing ratings**, prioritising shared sets, without waiting for repeated
  refreshes. Jinxxy's Suggestive and Explicit ratings count as adult; General Mature Themes alone doesn't.
  After a set's ratings change, update its shared link so the viewer gets the current marks (#311).
- **Shared adult sets ask the viewer's age.** An under-18 answer hides adult products and the sharer's photos
  until the browser session ends; an adult answer is remembered for a year in that browser. The viewer says
  when products are hidden and offers Change your answer. No answer is sent anywhere, and no ID is requested
  (#337).

### Unity projects and Git

- **Projects have folders, tags, list or tile views and full details.** See where a project is, its size,
  kind, last-opened time, packages, backups, products from your library and what takes its disk space. Package
  updates and asset updates are counted separately. Folders look like folders and preview their projects;
  **Rename...** keeps the project's favourite, folder, tags and asset history (#190, #198, #199, #246, #250,
  #253, #282, #283, #290, #294, #424).
- **Add Assets in steps:** choose a product's Unity packages with sizes and PC/Quest marks, then dependencies.
  A new project's selected products are tiles with Leave out; Add packages lists those used most across your
  projects first. Package changes show before/after versions and are checked against the saved result,
  including dependency-only changes; each package continues to show its own version (#199, #335, #375,
  #376, #398).
- **Take out...** previews the files Hoard put in a project, keeps your changes unless you choose otherwise,
  backs up first and waits for Unity to close. **Keep this project up to date** is opt-in for its assets,
  repository packages or both: hourly checks download updates before applying them while Unity is closed,
  with interrupted changes journaled and conflicts left for you. See
  [Managed assets](https://github.com/Soloflighter1010/Hoard-Asset-Manager/blob/main/docs/MANAGED-ASSETS.md)
  for its limits (#378).
- **New project from this...** restores a backup as a new project, including its Git branch/history and
  packages, as a task you can stop (#386). Backup and deletion actions make clear what can't be restored
  (#197, #252).
- **Git source control inside Projects**, using your installed Git: set up Unity/VRChat ignore rules after
  reviewing them, stage and unstage changes, inspect diffs, commit, browse history, manage remotes, fetch,
  pull, push and create, switch or delete branches. See ahead/behind counts, conflicts, Abort the merge and
  missing Git LFS. Clone a project from a Git address, open your Git app, or include Git history in backups
  (#296, #297, #298, #299).
- **Git keeps its own authentication** through Git Credential Manager or SSH; Hoard stores no Git passwords
  and refuses credential-bearing addresses. Project hooks and filters that run programs require your trust
  before Git is used there; switching branches and pulling wait for Unity to close. The Git tab also has an
  introduction to source control.

### Settings, notifications and help

- **Settings in searchable cards:** Folders, Stores, How Hoard downloads, Notifications, Look and feel,
  Features, Hoard itself and Help, with a side index and **Find a setting**. Wide windows use two columns;
  scrolling stays inside Settings (#264, #421, #433).
- **Turn off features you don't use:** Local, Sets and Wishlists, Wishlists alone, Prices, Projects,
  Notifications and Products for adults. Their controls and background work are removed while disabled;
  your data stays. A link or imported file needing a disabled feature explains it and offers Turn it on
  (#422).
- **Notifications through Apprise** can send selected news to Discord, Telegram, ntfy, email and many other
  services: store updates, cheaper wishlist products, completed/failed tasks, routine checks and other news.
  Each destination has Send a test, Change and Remove, and an address builder helps with common services.
  Tokens stay in protected credential storage; errors explain why a service refused a message, and logs
  remove the addresses (#230, #237, #238, #239, #285, #286, #287, #288).
- **Messages fit their destination**, including Discord cards with Hoard's name, colours and icon. Cheaper
  wishlist products include their name, old/new price, link and picture, while finished tasks report counts.
  Notifications are also offered in setup where Apprise is available (#330, #342).
- **Consistent pop-ups throughout Hoard**, with searchable set pickers and tag chips. Japanese and Korean
  text entry doesn't accidentally submit a button, questions translate as a whole, and a browser's
  translation doesn't alter paths, filenames or package IDs. The tour gives each step time to be seen,
  loading splashes show progress, and short What's new hints point out features once (#200, #244, #265).
- **Setup finishes before reading every store**, instead of doing a full refresh after each sign-in. It
  offers installed browsers, accessible controls and a gentle reminder if left waiting, and no longer has
  the obsolete Hoard 1.x step (#345, #373, #374, #383).
- **Acknowledgements and support** list bundled dependencies and licenses, plus the tools Hoard works with,
  in the app and on the website. Support Hoard links to Ko-fi; GitHub, Discord and help are easy to find
  (#204, #226, #227, #343, #380, #438). Windows Memory integrity and Smart App Control can remain enabled;
  support reports record their state (#229).

### Data, reliability and development

- **Private metadata now uses sealed SQLite by default** (#320, #348). Existing settings, library, tags and
  related documents migrate together, with original `.pre-sqlite-v1` recovery copies retained and current
  JSON mirrors kept for older releases. Distinct products keep separate identities even when their names
  match. Public downloads metadata and Unity exports keep their JSON formats. Close one release before
  running another; after a crash, reopen this release to finish pending mirrors before returning to an older
  one. See [Storage](https://github.com/Soloflighter1010/Hoard-Asset-Manager/blob/main/docs/STORAGE.md).
- **Recovery preserves the original database** when a recognised database loses its seal/key. Recovered
  library links and pictures stay untrusted until refreshed, automatic work stays off, and Hoard explains
  what happened. Unknown or structurally invalid databases aren't silently replaced. Installed-app checks
  exercise migration, interrupted writes, older-release compatibility and key loss on Windows, both Mac
  architectures and Linux.
- **A shared app shell, store adapters and task scheduler** reduce repeated reads and work. HTTP routes have
  a generated reference, public data has versioned schemas shared with Unity, and JavaScript/Svelte syntax
  parsing finds translation keys. Tests use isolated homes and parallel, shuffled shards (#315).
- **Reliability fixes throughout:** project tags retain focus and typed text during redraws, Windows page
  requests share connections instead of exhausting them, malformed store-health records don't block the
  library, deleted downloads clear stale error marks, and background reads don't hold up unrelated saves.
  OAuthlib was updated for an upstream security fix; Hoard's notification use wasn't affected.
- **Development documentation** covers the architecture, a sync from start to finish, store readers,
  contributions and troubleshooting. Module, function and class comments are checked by the tests
  (#194, #209, #210). macOS Developer ID signing and notarization remain deferred.

### Website and Hoard for Unity

- **The Heap, Hoard's new logo**, appears across the app, desktop icons, website and Unity window, with boxes
  for the stores you use and Projects, and motion that respects Reduce motion (#277, #278, #279, #280).
- **Try Hoard on the website** uses Hoard's own pages with real example products and a pretend sign-in, so
  you can explore without installing or sharing credentials. It fits phones, keeps shared-set photos behind
  Show the photos, and explains which actions need the installed app (#394).
- **Updated screenshots, comparisons, help and media** show the current app and Unity projects. The
  website/wiki compare Hoard with the Creator Companion, ALCOM and KonoAsset, and include English, Japanese
  and Korean help videos, promos, posters and a press kit with creators credited (#210, #273, #274, #291,
  #292, #293, #312, #336).
- **Companion updates released during this beta series:** Hoard for Unity 0.10.0 through 0.12.1 improve
  detection of products actually in a project and preview removal to the trash without removing shared
  files (#188, #189); keep pictures at a useful size, retry failures and use Hoard's PNG/JPEG copies of WebP
  or AVIF (#407); omit bundled lilToon, Poiyomi Toon, Modular Avatar or VRCFury when the project already has
  that tool at the same or a newer version, while preserving creator files (#414); and include Local
  products' public store pages in credits (#416). These are separate
  [Hoard for Unity releases](https://github.com/Soloflighter1010/Hoard-Asset-Manager/releases?q=unity-v&expanded=true).

## 5.2.0-beta.13

### Settings

- **A new look for Settings** (#421). Settings is in cards: **Folders**, **Stores**, **How Hoard downloads**,
  **Notifications**, **Look and feel**, **Features**, **Hoard itself** and **Help**, each with a line saying what
  it's for, listed down the side to jump to. Each setting is a row with its name, what it does, and its control.
  **Find a setting**, above the list, shows only the settings with the words you type.
- **Turn off the parts of Hoard you don't use** (#422). The **Features** card has a switch for **Local**, **Sets and
  Wishlists**, **Wishlists** alone, **Prices**, **Projects**, **Notifications** and **Products for adults**. A part turned off goes from the
  bar, the tabs, the right-click menu, search and Settings, and the server stops what it would send or read for it
  (no notifications, no wishlists read). Nothing is deleted: turned on again, it's all back. Something that needs a
  part that's off (a `hoard://` link, a set's file dropped on the window) says so, with **Turn it on**.

### Local

- **A Local product's page on a store, and Edit...** (#416). **Edit...** in a Local product's details changes its
  name, who made it, its note, and its page on a store: a product's public page on Booth, Gumroad, Jinxxy, Payhip
  or itch.io, such as a free BOOTH item you downloaded yourself. Renamed, its tags, note, 18+ mark and places in
  your sets go with it. Its details then open its page.
- **Fill in from its page** reads that page as anyone can see it, and fills in the product's name, creator, its
  creator's tags (as suggestions), its picture and its 18+ mark.
- **Local's tabs by store**: once a Local product has a page, Local has a tab for each store, and one for those with
  no page.
- **Bring in from BB's Library Manager...** in Settings brings its library in: products whose BOOTH item is in your
  library get its tags, and the rest become Local products listed where they are, with their pictures, pages, tags
  and 18+ marks. Hoard only reads its folder.

### Library, sets and Projects

- **One tab marked in the bar** (#420). Going to Downloads left Sets and Wishlists marked, and Projects marked on top.
- **The Update mark is clear of a tile's selection box** (#418), in Downloads' column of marks, as the Library's are.
- **A set's file dropped on Hoard's window comes in** (#417), as **Import JSON...** brings it, in the Library or
  Downloads; several at once each come in.
- **What's dragged follows the pointer** (#419): a small copy of the product's tile (its picture and name, and how
  many more go with it) or the project's.
- **A folder of projects looks like a folder** (#424): in Hoard's gold, single wide, with its first projects tucked
  into it and how many it holds. It opens a little as a project is dragged over it.
- **PawPaint projects** (#425): `.pawpaint` files are a kind of their own, in what a product contains, in the files
  to choose before downloading, and in **Files to leave out**.

### Hoard for Unity

- **A Local product's page in its credits** (#416, Hoard for Unity 0.12.1). Hoard for Unity reads a Local
  product's page on a store from catalog.json, so a project's credits link it, as they do a store product's.

### Linux

- **The AppImage opens every time** (#423). On Wayland, closing the window (Hoard carries on) minimized it where
  it couldn't be brought back, so every later start handed over to a Hoard you couldn't see. It's hidden now, and
  starting Hoard again brings it back. The AppImage's WebKit no longer draws through the graphics card's buffers,
  which crashed the page or left it blank on some drivers, and a page that stops loads again; if it keeps stopping,
  Hoard says so, with where its log is, and quits.

## 5.2.0-beta.12

### Local and File Explorer

- **The Local sync folder in Windows' File Explorer** (#410). The sync folder has Hoard's own icon, a gold folder
  with the Heap in its corner, and a tip saying what it's for. The right-click menu has **Add to Hoard** on any file
  or folder (a file is copied into the sync folder, a folder is listed in Local where it is), and **Sync with Hoard
  now** and **Open in Hoard** on the sync folder. On Windows 11 they're under **Show more options**. Settings has
  **Show it in File Explorer** under the Local sync folder, and uninstalling Hoard takes the icon and the menu away.
  macOS and Linux are #411.

### Sets and wishlists

- **Send to Hoard, a bookmark for your browser** (#413). On a product's page on Booth, Gumroad, Jinxxy, Payhip or
  itch.io it opens Hoard to add the product to a wishlist; on a set shared from Hoard's website it opens **Add a
  shared set...** with the set in it. Get it from its page on the website, or copy it from a wishlist's **Find more
  to add**. It reads only the page's address, and Hoard adds nothing until you say so. Jinxxy's own pages (your
  wishlist, the market) are no longer taken for products' pages when added by link.

### Hoard for Unity

- **A tool the project has already is left out of an import** (#414, Hoard for Unity 0.12.0). Many products carry
  their own copy of lilToon, Poiyomi Toon, Modular Avatar or VRCFury. When the project has that tool at the same
  version or a newer one, through the VCC or in Assets, the product's copy is left out, so Unity and the tool no
  longer warn about an older copy, and the window says what was left out. A creator's own files in the tool's folder
  still come in. **Take it out of this project...** keeps a tool's folder unless you choose **Take it out, with**
  the tool.

## 5.2.0-beta.11

### Tasks and downloads

- **Tasks run side by side when they don't get in each other's way** (#403). A small task (reading a product's
  list of files, adding to Local, rescanning or taking out, bringing in from KonoAsset, deleting downloaded files,
  checking downloads) runs beside a download or a store read when they share nothing, with its own progress, Stop
  and Force stop in Tasks. Two that use the same store, or the downloads, still take turns. A setting waits only for
  a task that uses it (turning off a store a download isn't from changes at once), and a set's prices are read
  beside whatever runs.
- **Downloading a product waits for its whole list of files, and opens it** (#401), so you choose from all of it,
  every file ticked to begin with. When reading the list waits its turn behind another task, **Download
  everything** works meanwhile and waits its turn too.
- **The Local sync folder is kept when Hoard starts again** (#388). It was never saved with Hoard's other
  settings, so Hoard forgot it each time it was closed.
- **The download panel tucks itself away 10 seconds after a download starts** (#402), so **Stop** isn't always
  under your hand. What's downloading stays in the bar, and choosing it there brings the panel back. A download
  with problems shows it again when it ends.

### Library and pictures

- **Pictures don't flicker or go blank** (#406). A picture that has loaded is put back as it was when the library is
  drawn again (each refresh used to redraw every picture), one that didn't load is asked for again a moment later
  instead of becoming its initials for good, and a tile waiting for its picture is its placeholder's colour. A
  picture a store sends without saying it's one is known by its bytes, and an AVIF picture shows in Downloads.
- **A changed file has its own mark** (#400): a blue circle with a pencil, where an error has the red triangle. A
  file changed after it was downloaded is often your own edit, and the advice says what **Keep it as it is** and
  **Download again** do.

### Sets and wishlists

- **hoard:// links open Hoard at a shared set, a product to add, or a product in your library** (#396):
  `hoard://set/<code>` opens **Add a shared set...** with the set in it, `hoard://add?link=<a product's page>` a
  wishlist to add it to, and `hoard://product/<store>/<id>` its details. Nothing is added until you say so. The
  website's set viewer and set maker have **Open in Hoard**.
- **Export JSON works in the app** (#405). Hoard's window turned away the page's download, so nothing was saved.
  Hoard now writes the file itself, in **Exported sets** in the folder for editable copies, named after the set and
  never over another file, and shows it there.
- **A set's photos are small previews on its page** (#404), with **Show larger** to see one across the page.
  Marking products on a photo still shows it large.

### Hoard for Unity

- **Pictures that don't flicker or go blank** (#407, Hoard for Unity 0.11.1): kept at the size they're drawn (a
  store's can be thousands of pixels across, and only a few fitted in memory), never let go while on screen, and
  tried again when one couldn't be read.
- **A store's WebP or AVIF picture shows**: Unity can't read those, so Hoard saves a PNG or JPEG copy beside it the
  first time Downloads shows it, and the window shows that the next time it reads Hoard's library.

### Fixes

- **A package in Projects shows its own version again** (#398). After a page refresh, every package read Hoard's
  version.
- **Clearer words** (#399): changing where a folder is, the editable copies folder, and a download check's changed
  files.

## 5.2.0-beta.10

### Sets and wishlists

- **Sets and wishlists go out and come back as JSON files.** **Export JSON** saves a set or wishlist as a file, with
  its note, photos and the marks on them, your own products, a wishlist's prices and its cover picture; **Import
  JSON** makes new sets from one. A short link's keys and hidden products (while Hidden is locked) never go in one.
- **A set can list its dependencies as a whole**: what everything in it needs (a base avatar, a shader), as a list of
  its own under a small heading. They travel with the set, in a JSON file, a short link and a set split in parts.
- **Placeholders** stand in for a product you don't have yet, one of your own that isn't found, or one that isn't
  made yet: **Add placeholder...** puts one in a set, with a dashed picture and a group of its own. **Replace**
  swaps in the real product later, in its place, without making a second.
- **Find a set or wishlist, and sort the shelf**, from a find field and a **Sort** dropdown above them.
- **Convert prices to** shows a wishlist's prices as an estimate in one currency, beside each price as the store
  shows it, from the day's reference rates (Frankfurter, at most once an hour; nothing else is sent). The price
  range still filters by each product's own price.
- **What isn't yours yet has a Total**, on a wishlist and in a set: per currency, or one estimate with Convert prices
  to; of what's shown while you narrow it; and how many have no price (#381).
- **A set added from someone's link shows prices.** A shared set carries none, so Hoard reads each product's public
  page in the background for what isn't yours, at most 30 products and once a day (#384). It fills in a product's
  picture and creator from the same page when the set came without them.
- **Read my wishlists offers only the stores you're signed in to**, and says which aren't (#372).
- **Payhip products can be added by their link.** Payhip's pages are behind Cloudflare, which refuses Hoard's
  request for them, so **Add products by link...** reads those in Hoard's own browser for Payhip instead, as a task,
  and adds them when it's done. If Cloudflare shows a check in its window, complete it there (#387).
- **A Payhip shop that shows its sign-in page instead of your wishlist is said**, and its wishlist is kept as it was,
  where it used to be read as empty: sign in to Payhip in Stores, or save the shop's wishlist page and import it
  (#387).
- **Make a set on the website, without Hoard**, at hoard.furryup.link/set.html#new: a name, a note, and products
  by their links on Booth, Gumroad, Jinxxy, Payhip or itch.io, with their names and creators typed, and 18+ ticked
  on a product for adults. **Share** puts the whole set in the link, so nothing is sent or kept; Hoard's **Add a
  shared set...** opens it as any other (#379).

### Projects

- **Keep this project up to date**, off unless you choose it: its products from your library, its repository
  packages, or both. Hoard checks every hour, downloads what's new first, then puts it in while Unity is closed.
  Only files Hoard put in, and that you haven't changed since, are replaced, each journaled so an interrupted
  update is finished or undone the next time; a conflict waits for you. docs/MANAGED-ASSETS.md says what it does
  and doesn't do.
- **Used most in your projects** comes first in **Add packages**: the packages your projects ask for most, with how
  many ask for each (#375).
- **A new project's products from your library are tiles**, each with **Leave out**, and a × on each package of a
  product with several (#376).
- **Take out...** on a product's tile in a project takes it out again: only the files Hoard put in for it, and the
  folders that leaves empty. It says what would go first, keeps files you've changed unless you say, backs up
  first and never runs while Unity has the project open (#378).
- **New project from this...** on a backup makes a project from it, with its Git history back on the branch it was
  on and its packages installed, as a task you can stop (#386).
- **The Git tab explains source control** for someone new to it, in a fold you can open from the tab.
- **A package change that's only a dependency is checked** after it's saved, so it's no longer said to be done when
  it wasn't (#335).

### Settings and Local

- **Change... beside each of Hoard's folders** puts it somewhere else, after saying what that does (#385):
  - **Downloads folder:** new downloads go in the new one; the old one stays as a library folder, so nothing large is
    copied.
  - **Editable copies, Backups, Support reports:** used from now on, and what's in the old one moved too if you
    tick it.
  - **Hoard's own folder, its logs and store sign-ins:** in use while Hoard runs, so they move the next time it
    starts: copied, checked, then deleted where they were. Quit Hoard and open it again to move them. Never onto a
    network drive; sign-ins only within your own user folder.
  - **The Creator Companion's folder** is only pointed at, never moved.
- **A Local sync folder**: a folder on this computer whose contents are added to Local by themselves, each a tile of
  its own (folders listed where they are, files copied in). A file over 100 MB or a folder over 1 GB isn't added,
  and Settings says which. Something taken out of the folder is marked on its tile and stays until you remove it.
  Network drives and NAS can't be one (#388).
- **Make a Unity package** on a Local item writes a .unitypackage without Unity, keeping each file's own .meta (its
  GUID and import settings) where it has one, in Unity packages in the editable copies folder (#382).
- **Local products on a drive or NAS that doesn't answer no longer stop the library loading.** Hoard looks at each
  such folder first, a few seconds at most; one that's away is marked **Drive not connected**, keeps its tags and
  places in sets, and is read again once it's back (#368).

### Stores and setup

- **A Gumroad product links to its own page**, not its creator's: a refresh reads each purchase's download page for
  its product's address, at most 150 a refresh. A set you share, Hoard for Unity's credits and Copy store link
  use it. A backup never keeps a purchase's download page as its link, and support reports scrub them.
- **A sign-in from the setup assistant no longer reads the whole store** once its window closes, so setup isn't
  held up; **Finish** reads every store (#373).
- **The setup assistant's browser choice is the size of its words** (#374), and so are Sets' Sort, a wishlist's
  prices and a placeholder's product.
- **Next gives a small shake** when the setup assistant has been left for three minutes (a ring for a moment with
  Reduce motion) (#383).
- **Star us on GitHub**, in the app's bar and Menu and on the website (#380).
- **Buttons, not underlined words**, for the actions that were links.

### Under the hood

- **SQLite metadata (opt-in) recovers itself**: each document sealed, a JSON copy kept beside it, and a damaged or
  foreign one set aside and rebuilt; products with the same name keep their own tags, marks and sets. It's still
  off unless you turn it on.
- **Each store's own rules are behind its adapter**, and the test suite runs in parallel in a third of the time.

## 5.2.0-beta.9

- **Hoard can read your stores with Vivaldi.** Signing in with Vivaldi worked, but reading a store then waited 3
  minutes, or until Force stop: Vivaldi's own interface doesn't start when another program drives it, so it never
  opened its first tab.
  Hoard now starts it for reading with `--disable-vivaldi`, as the plain Chromium window, on the same profile and its
  sign-ins. Signing in still opens Vivaldi as you know it.
- **A browser that doesn't finish starting is given up on after 90 seconds**, with what to do (choose another browser
  in Settings), where Hoard used to wait 3 minutes. That's any browser Hoard starts by its program: Brave, Vivaldi,
  Opera, Opera GX and one you chose.
- **A task you Force stop says it was stopped.** Force stop while a store's browser was starting said "Vivaldi
  couldn't be started for Hoard (Connection closed while reading from the driver)", as if the browser had failed.

## 5.2.0-beta.8

- **A report about a store that couldn't be read has the page Hoard saw.** When a store's library page isn't what
  Hoard's reader knows, or a read comes back empty, Hoard opens the page again straight away and keeps its layout:
  every tag, and the store's own names for its parts, with every word, number, address and value replaced (letters
  with x, digits with 0), so nothing in it says what you bought or who you are. **Create report** puts it in the
  report, and the report's preview shows how it begins. Before, a report said a store's read had failed but not
  what the store showed, which is what a fix needs when a store changes its page. The layout is kept on your
  computer until that store reads fine again or you sign out of it, and nothing is uploaded.
- **Changing the browser no longer breaks the stores you're signed in to.** A store's sign-in is kept by the browser
  that made it, and another browser can't always use it: on a Mac and on Linux each browser keeps its own key to
  its sign-ins, Chrome on Windows ties its sign-ins to itself, and a browser on an older Chromium may refuse a
  folder a newer one has used. So each store now keeps the browser it was signed in with. Hoard reads it, and signs
  out of it, with that browser while it's installed. Signing in to the store again moves it to the browser you've
  chosen: Hoard signs out with the old one first, so the new one starts afresh. Before, Hoard opened every store
  with the browser chosen now, which might not be able to read the sign-in. A store would then say it wasn't signed
  in, and signing out said the store had confirmed it when it hadn't been told. A sign-in made with a browser
  that has since been uninstalled can't be read, so signing out of it says the store wasn't told, rather than
  that it confirmed.
- **Signing out works when a browser was left open on the store.** A browser still on a store's sign-in (one that
  didn't quit when Hoard let go of it) is ended first, and deleting the sign-in is tried again for a few seconds
  while Windows still holds its files. Before, signing out could fail with the folder still there.
- **Force stop ends a browser that's still starting.** Playwright hands Hoard a browser only once its first tab is
  open, and Force stop only reached browsers that had been handed over. A browser that stopped answering as it
  started kept the task waiting for up to 3 minutes, and Force stop did nothing. It's ended now. On a Mac and on
  Linux, a browser that doesn't quit when Hoard lets go of it is ended too.
- **A browser that won't open a tab when Hoard asks has one opened from a tab that's open**, as a link opening in a
  new tab would. Vivaldi was seen to refuse ("Failed to open a new tab"), and reading the library then failed. If
  that doesn't work either, Hoard says to choose another browser in Settings.

## 5.2.0-beta.7

- **Bring in from KonoAsset... is in Settings only**, under Bring in from another tool (and, the first time, in the
  setup assistant's last step): the Menu keeps to Tags, Stores, Rescan and Settings.
- **Every pop-up looks like the rest of Hoard.** A question, a name, a tag, a folder and the set picker are now one
  card like a product's details: an icon, the question as its title in Hoard's own lettering and what follows under
  it, a close button, and the buttons under a line. Adding a tag offers your tags as chips (the counts beside them,
  a New tag chip for one you haven't used), where it used to be the browser's own list; Add to which set? lists each
  set with its picture and counts, found as you type. Projects' (choosing packages, a package's version, what a
  change does, deleting a project), Git's, backups', reading wishlists, adding by link, Mix and match, Share and
  marking a photo are the same card too, steps and all; a long package name breaks at its dots. They're built in
  Svelte, as Look inside is. In Japanese and Korean, a question is translated whole and then titled; a tag typed
  with its `#` is your tag; taking a tag off offers only the tags the products have; Enter that finishes a word
  being typed in Japanese or Korean (in the Mac and Linux apps too) never presses the button; and a project's path,
  a file's name and a package's id are never changed by a browser's translation.
- **Hoard can sign in to your stores with the browser you like**, if it's built on Chromium: Settings, under
  **Browser for store sign-ins**, now has **Brave**, **Vivaldi**, **Opera** and **Opera GX** where they're
  installed, and **Another Chromium browser…**, chosen by its program (Arc or Thorium, say: its `.exe`, or a Mac's
  `.app`). The setup assistant offers the ones on your computer. Firefox and Safari can't be it, as they aren't
  Chromium. It still keeps its own sign-ins, apart from the browser you browse with.
- **The set viewer asks again after "I'm under 18".** That answer is kept only until the browser is closed, so a
  browser that once gave it (someone trying the page, say) is asked again next time; "I'm 18 or older" is still
  kept for a year. A set shown without its products for adults says so in a box at the top, with **Change your
  answer**, where before it was one small line that was easy to miss.
- **A browser download that's slow to start is waited for.** A Booth download the browser took more than 5 seconds
  to start writing was taken for one it had given up on, and saving it then waited with no time limit and no way for
  Stop to reach it. Hoard now asks the browser whether it has finished with a download; one whose file hasn't
  appeared after 2 minutes is stopped and tried again, as a stalled one is, and the time before its file appears is
  never counted as nothing coming in.

## 5.2.0-beta.6

- **Hoard is built a new way, and installs as a new app.** Its window is a [Tauri](https://tauri.app) app instead of
  pywebview, and its server is compiled by [Nuitka](https://nuitka.net) instead of packed by PyInstaller: the same
  Hoard, from new files. Uninstall the Hoard you have first (5.2.0 beta 5 and 5.1 say how, under the bar), then
  install this one; on Linux, the Flatpak installs over the old one, with nothing to uninstall. Your library,
  settings, sign-ins and downloads stay. [Installing Hoard](https://github.com/Soloflighter1010/Hoard-Asset-Manager/wiki/Installing-Hoard#moving-to-the-new-hoard)
  has the steps.
- **The files:** for Windows, `Hoard-5.2.0-beta.6-windows-setup.exe` (it installs for you alone, with no
  administrator prompt); for a Mac, a `.dmg` for Apple silicon or for Intel (drag Hoard to Applications); for Linux,
  an AppImage, a `.deb` for Debian and Ubuntu, or the Flatpak. Every program and library in Windows' build is signed,
  not only Hoard's own ([#327](https://github.com/Soloflighter1010/Hoard-Asset-Manager/issues/327)).
- **Hoard updates itself on Windows, macOS, and Linux's AppImage and .deb.** When you update from Settings (or the
  bar), the new version is downloaded, kept only if it carries the signature of Hoard's own key, and installed once
  Hoard has closed, then Hoard opens again. The .deb asks for your password to install it. The Flatpak is updated
  by installing the next one's `.flatpak`, as before.
- **Hoard's commands** (`sync`, `verify`, `import` and the rest) are `hoard-server`'s now, in the `server` folder
  beside Hoard's window (`hoard-cli` is no more): see [Command line](https://github.com/Soloflighter1010/Hoard-Asset-Manager/wiki/Command-Line).
  In the Flatpak, `flatpak run io.github.soloflighter1010.Hoard <command>`, as before.
- **Products for adults are known, and blurred, without waiting for refreshes** ([#311](https://github.com/Soloflighter1010/Hoard-Asset-Manager/issues/311)). Booth and
  Jinxxy say a product is for adults only on its own page, which Hoard read 40 at a time with each refresh: after
  updating to beta 5, most of a large library wasn't blurred yet (often only the first of a set's), and a set shared
  with them in it didn't ask its viewer's age. After a refresh, the rest are now read in the background
  (**Reading products' pages** in Tasks, with Pause and Stop), products in a set you've shared first, then those in
  your other sets. A set's link says it's for adults once they're read: update its link (**Share**) for the set
  viewer to ask.
- **Products' pages are read faster**, with the same pause for each store as before (`request_delay`, a second):
  Booth, Jinxxy and itch.io side by side (they're different sites), the pause counted from the start of the last
  page rather than its end, one connection to each store kept open from one page to the next, and pages sent
  compressed (a quarter of the data from Jinxxy). The background reader carries on while a task of yours runs, leaving only the
  stores that task uses until it's done; Jinxxy's pages count towards its limit of 120 requests a minute.
- **Jinxxy's own ratings.** Jinxxy rates a product with content warnings, not a flag Hoard looked for, so its own
  word was missed and only a product's tags or name could say it's for adults. A product Jinxxy rates **Suggestive**
  or **Explicit** is now for adults; **General Mature Themes** alone (horror, intense scenes) isn't. Where Jinxxy's
  data sends the ratings to its inventory, a refresh knows them without reading the products' pages.
- **Mark as 18+ and It isn't for adults on a right-click**, and in the selection bar's **More**, for all the products
  you've chosen, on Library and Downloads: each offered when it would change one of them.
- **The tile you open glows** ([#329](https://github.com/Soloflighter1010/Hoard-Asset-Manager/issues/329)). The grid
  makes room for a product's details, so the tile you clicked moves: it now pulses as they open and glows while
  they're open, and pulses again where it is as they close. With Reduce motion it glows without pulsing.
- **The mark on a product with a problem is bigger** ([#334](https://github.com/Soloflighter1010/Hoard-Asset-Manager/issues/334)), easier to see on a tile.
- **Downloads keeps your theme and style.** Switching from the Library to Downloads showed Hoard's own colours instead.
- **A product for adults' store and its 18+ mark** no longer overlap: pointed at, its store's name is shown above the
  mark.

## 5.2.0-beta.5

- **The last Hoard built this way.** From the next version, Hoard is built with Tauri and Nuitka, and installs as a
  new app: this one can't update itself to it. When it's out, uninstall this Hoard first, then install the new one;
  your library, settings, sign-ins and downloads stay. Hoard says so under its bar, with how for your computer, and
  [Installing Hoard](https://github.com/Soloflighter1010/Hoard-Asset-Manager/wiki/Installing-Hoard#moving-to-the-new-hoard)
  has the steps.
- **Products for adults** ([#311](https://github.com/Soloflighter1010/Hoard-Asset-Manager/issues/311), [#337](https://github.com/Soloflighter1010/Hoard-Asset-Manager/issues/337), [#338](https://github.com/Soloflighter1010/Hoard-Asset-Manager/issues/338)). A product its store, its tags or its name say is for
  adults (R-18, NSFW, 18+ and the like), or that you mark **Mark as 18+**, has an 18+ mark on its tile and its
  picture blurred until you click it in its details. **It isn't for adults** says otherwise, and your word wins. A
  set with one in it is an Adult set, marked 18+, until the last is taken out. **Blur the pictures of products
  for adults (18+)** is in Settings, under Accessibility (on to begin with).
- **The set viewer asks an Adult set's viewer their age** ([#337](https://github.com/Soloflighter1010/Hoard-Asset-Manager/issues/337)). Under 18, it shows the set without its
  products for adults or the sharer's photos. The answer is kept in a cookie in the viewer's own browser for a year,
  and sent nowhere: see [the privacy policy](https://github.com/Soloflighter1010/Hoard-Asset-Manager/blob/main/PRIVACY.md). Hoard never asks anyone for ID.
- **What's in a set's photo, marked** ([#346](https://github.com/Soloflighter1010/Hoard-Asset-Manager/issues/346)). On a set's page, each photo is shown with a numbered mark where
  each product is, and the same numbers listed beside it with each product's picture and name; a mark opens its
  product. **Mark products on it...** places them: choose a product, then click where it is (or, by keyboard,
  **Place**, then the arrow keys). The marks are shared with the set, and the set viewer shows them the same way.
- **How long a set's link still works** ([#333](https://github.com/Soloflighter1010/Hoard-Asset-Manager/issues/333)), on its tile and its page, and when it has run out.
- **An error mark on a product that has something wrong** ([#334](https://github.com/Soloflighter1010/Hoard-Asset-Manager/issues/334)): files missing on disk, files the check of
  your downloads found changed, a download that didn't finish, or a Local product's folder that's gone. What's wrong
  is said on hover and to a screen reader; its details say what to do; Downloads has a **Problems** view.
- **Quick refresh of one store, or one wishlist** ([#331](https://github.com/Soloflighter1010/Hoard-Asset-Manager/issues/331)): beside each store's **Refresh** in Stores, and beside
  **Read it again** on a wishlist's page.
- **Make an editable copy** lists the copy in Local where it is, and opens it there ([#328](https://github.com/Soloflighter1010/Hoard-Asset-Manager/issues/328)).
- **Notifications** ([#330](https://github.com/Soloflighter1010/Hoard-Asset-Manager/issues/330), [#342](https://github.com/Soloflighter1010/Hoard-Asset-Manager/issues/342)): on Discord, a cheaper product's picture is inside the card, not a file
  after it; a finished task says how many (products added, lists read, files moved...).
- **A package change in Projects says what it does, and checks it was done** ([#335](https://github.com/Soloflighter1010/Hoard-Asset-Manager/issues/335)): each package's version
  now and the one it gets, in Projects' log and the done message; a change the project doesn't show afterwards
  (Unity putting a package back while it had the project open, say) fails, naming it, rather than ending as done.
- **What's new, pointed out** ([#244](https://github.com/Soloflighter1010/Hoard-Asset-Manager/issues/244)): after the update, a short note beside each of this beta's easy-to-miss
  features (the error marks and Problems, the 18+ mark, marking a photo, Quick refresh for one store), once each;
  **Got it** puts it away.
- **Small things** ([#329](https://github.com/Soloflighter1010/Hoard-Asset-Manager/issues/329), [#339](https://github.com/Soloflighter1010/Hoard-Asset-Manager/issues/339), [#340](https://github.com/Soloflighter1010/Hoard-Asset-Manager/issues/340), [#341](https://github.com/Soloflighter1010/Hoard-Asset-Manager/issues/341), [#344](https://github.com/Soloflighter1010/Hoard-Asset-Manager/issues/344), [#345](https://github.com/Soloflighter1010/Hoard-Asset-Manager/issues/345)): a product's tile stays where it
  was when its details open or close; **Copy store link** in a product's details on both pages; in Hoard's window,
  right-clicking empty space no longer opens the web view's own menu; a chosen suggested tag reads as chosen; **Bring
  in from KonoAsset...** is in Settings too; the setup assistant has no step for Hoard 1.x any more.
- **Drag and drop**: a product is dragged by its tile, never by its picture ([#313](https://github.com/Soloflighter1010/Hoard-Asset-Manager/issues/313)).
- **The website**: its videos fit the window ([#312](https://github.com/Soloflighter1010/Hoard-Asset-Manager/issues/312)); the page for stores says how Hoard works with them now
  ([#336](https://github.com/Soloflighter1010/Hoard-Asset-Manager/issues/336)); the acknowledgements credit every npm tool the Look inside component is built with ([#343](https://github.com/Soloflighter1010/Hoard-Asset-Manager/issues/343)).
- **Fixes:**
  - **Copy store link** copies a product's public page, never the purchase's own link (a Gumroad purchase's is its
    download page, which opens its files for whoever has it); with no public page, there's nothing to copy.
  - Tasks still waiting when Hoard closed start again when it opens only if they read, download or add. One that
    deletes or takes something out, signs in or out, moves your library or changes a project is listed in Tasks as
    not started again, so it's done only when you ask again.
  - A set you added from someone else's link shows its photos once you choose **Show the photos**. Set photos come
    only from the photo sites a set may use, a redirect included.
  - **It isn't for adults** wins in a shared set's link too, over what the set remembered when the product was added.
  - Saving what's marked on a photo while hidden products are locked keeps their marks.
  - Deleting a product's downloaded files clears the mark saying its last download didn't finish.
  - A quick refresh of one Jinxxy list finds it however far down your lists it is.
  - Putting products in a project notes them even when the packages they need couldn't all be made.
  - A damaged record of how the stores went no longer stops the Library opening, and a record that can't be
    written never costs a store read its result.
  - A tag typed while Projects is saving a change is added however long that takes, and the tag box keeps where
    you are when the list is drawn again, even before you've typed anything.
  - On Windows, a page that asks Hoard for things often (Projects, a large library's pictures) no longer runs out
    of connections: a change saved just then failed with **Hoard isn't running** (`ERR_NO_BUFFER_SPACE`). The
    page's requests now share their connections.
  - A photo mark for a product of your own can be reached by keyboard. On Downloads, a mark for a product that's
    also in your library opens its tile.
  - Less waiting and writing: reading a large data file no longer holds up other saves, short-lived tasks no longer
    rewrite scheduler.json, and Refresh and the Library read their data once rather than copying it.
- **Under the hood** (the architecture roadmap, [#315](https://github.com/Soloflighter1010/Hoard-Asset-Manager/issues/315)):
  - Library and Downloads share one app shell, product tiles and details. Switching views keeps the loaded data
    and common windows; Back and Forward keep working. Look inside has a bounded Svelte component trial.
  - Your settings, library, tags and the rest stay the files they were. (A sealed database for them is written but
    held back until an older Hoard can still open your data and a lost key can be recovered from: docs/STORAGE.md.)
    The files in your downloads folder keep their formats, now with versioned schemas shared by Python and Unity.
  - Store readers, downloads and wishlist parsing live in one adapter per store. Stores show safe reading-health
    messages. Background readers and jobs share a priority scheduler with Pause, Stop and restart checkpoints.
  - Product and project dragging can use pointer events when the desktop engine does not start native dragging.
  - HTTP routes have a shared registration and generated reference. Translation keys use JavaScript/Svelte syntax
    parsing. Tests use isolated homes and balanced CI shards, with two shuffled runs per interpreter.
  - See [the roadmap implementation record](https://github.com/Soloflighter1010/Hoard-Asset-Manager/blob/main/docs/ROADMAP-315.md) for compatibility details and remaining native
    desktop measurements. macOS signing and notarization remain deferred.
  - oauthlib 4.0.1, for a security fix in the part of it that runs a sign-in server (Hoard's notifications use
    only the other part, so Hoard wasn't affected).
- **A note on a product** ([#304](https://github.com/Soloflighter1010/Hoard-Asset-Manager/issues/304)), in its details in the Library and in Downloads. It's kept with
  your tags, so a refresh never clears it, and a shared set leaves it out. The search finds its words (`note:`
  searches notes alone), a product with a note has a small mark on its tile, and Hoard for Unity 0.11.0 shows it in
  the product's details.
- **Bring in a KonoAsset library** ([#305](https://github.com/Soloflighter1010/Hoard-Asset-Manager/issues/305)): **Bring in from KonoAsset...** in the Menu and in Settings,
  and offered at the end of the setup assistant. Hoard only reads KonoAsset's folder and never writes to it. An asset
  whose BOOTH item is in your library is matched to that product; the rest become Local products where they are, with
  KonoAsset's picture. Its tags, category and the avatars a wearable fits become your tags, and its memo the
  product's note (a note you wrote stays). Bringing it in again adds only what's new; it's a task in Tasks, and
  **Stop** stops it.
- **What code a package holds** ([#303](https://github.com/Soloflighter1010/Hoard-Asset-Manager/issues/303)). Look inside says it above a package's files: its scripts and its
  DLLs and other plugins, which of them run in the Unity editor, and which are from a tool Hoard knows. **Only code**
  lists just them, and in a .zip it's said for each package in it. In Downloads, a file with code has a Code mark,
  and Hoard for Unity says so in its warning before importing. It's information, not a verdict: Hoard never calls a
  package safe or unsafe, or sends it anywhere to be checked.

## 5.2.0-beta.4

- **The top bar** ([#270](https://github.com/Soloflighter1010/Hoard-Asset-Manager/issues/270)). The logo, then the pages (Library, Downloads, Local, Sets and Wishlists, Tasks,
  Projects), the search, then Hoard's version, GitHub, Discord, **Hoard updates** and **Report a problem**, before
  **Menu** and **Sync**. Without room for them, those links go in the Menu, with **Update to ...**. The footer keeps
  Privacy, Terms, Made with AI and the license. **Hoard updates** (new versions of Hoard) and **Asset updates** (newer
  files for your downloads: the Downloads view that was Updates) are named apart.
- **Search other sites from the search box** ([#271](https://github.com/Soloflighter1010/Hoard-Asset-Manager/issues/271)). `nexyy:`, `booth:`, `gumroad:`, `jinxxy:` and `itch:` search
  that site for what you type after them, in your browser, under a heading of their own in the search box's list.
  They never filter your own products.
- **Source control with Git, for projects** ([#296](https://github.com/Soloflighter1010/Hoard-Asset-Manager/issues/296), [#297](https://github.com/Soloflighter1010/Hoard-Asset-Manager/issues/297), [#298](https://github.com/Soloflighter1010/Hoard-Asset-Manager/issues/298), [#299](https://github.com/Soloflighter1010/Hoard-Asset-Manager/issues/299)). Hoard runs the Git you have installed.
  - **Set up Git...** shows first what it writes: the ignore rules for Unity and for VRChat's packages (your
    project's own files kept, Unity's cache and packages it can restore left out). An ignore file that's there is
    only added to.
  - **Changes:** staged, not staged, new, renamed and in conflict, each staged or unstaged by you; a file's changes
    line by line; **Commit**, asking for your name and email the first time; the history, and each commit's files and
    changes.
  - **Remotes**, with **Fetch**, **Pull** and **Push** as tasks you can stop, how far ahead and behind you are, and
    branches made, switched to and deleted. Switching and pulling wait until Unity is closed.
  - Conflicts listed, with **Abort the merge**; Git LFS said when it's missing; your Git app; **Get from a Git
    address...** (a clone, then on the list); backups leave `.git` out and can put the history in as a Git bundle; a
    project's details say its branch and its changes.
  - Signing in to a remote is Git's own (Git Credential Manager or SSH): Hoard keeps no Git passwords, and refuses an
    address with one in it.
  - A project's own Git settings that run a program (a filter, a hook) are shown before Git runs there, and Git isn't
    used in it until you trust them: a project made by someone else can't run a program of theirs through Git.
- **Rename a project** ([#290](https://github.com/Soloflighter1010/Hoard-Asset-Manager/issues/290)). **Rename...** in a project's details renames its folder where it is, and its
  favourite, folder, tags and what went in from your library follow it. Not while Unity has it open.
- **Projects** ([#282](https://github.com/Soloflighter1010/Hoard-Asset-Manager/issues/282), [#283](https://github.com/Soloflighter1010/Hoard-Asset-Manager/issues/283), [#294](https://github.com/Soloflighter1010/Hoard-Asset-Manager/issues/294)). **Add Assets** (it was "Put in products from your library"); a project with
  nothing from your library reads like an empty Library; the project you opened last says **Last opened**, on its row,
  its tile and in its details.
- **Drag and drop** ([#281](https://github.com/Soloflighter1010/Hoard-Asset-Manager/issues/281)). A product dropped on another makes a set of them (the products chosen with it go too);
  dropped on Sets and Wishlists, it goes in a set you choose. A project dropped on another makes a folder of them;
  dropped on a folder, it moves in. What a drop will do shows as you drag, and Escape stops it.
- **A set's or wishlist's page, laid out like a product's details** ([#272](https://github.com/Soloflighter1010/Hoard-Asset-Manager/issues/272)): its picture large beside its name,
  what's in it and where it's from, **Share** on its own and the rest in a quieter row; its note and photos a card of
  their own; a wishlist's **Find more to add** and price range together, just above its products.
- **Notifications through Apprise** ([#285](https://github.com/Soloflighter1010/Hoard-Asset-Manager/issues/285), [#286](https://github.com/Soloflighter1010/Hoard-Asset-Manager/issues/286), [#287](https://github.com/Soloflighter1010/Hoard-Asset-Manager/issues/287), [#288](https://github.com/Soloflighter1010/Hoard-Asset-Manager/issues/288)).
  - Each address on its own in Settings, by its service and what tells it apart (never its token), with **Send a
    test**, **Change...** and **Remove**.
  - Messages read well where they land: on Discord, a card in Hoard's gold with its name, icon and a link; bold and
    links where a service shows formatting. Wishlist products that got cheaper are named, with the old price struck
    out, the new one, a link and a picture.
  - The setup assistant has a notifications step, where Apprise is installed.
  - Links go to Apprise's new documentation site (appriseit.com), and the address builder links each service's own
    page.
- **Quick refresh** ([#300](https://github.com/Soloflighter1010/Hoard-Asset-Manager/issues/300)). Beside **Refresh all stores** in **Stores**, it reads only the start of each library
  and list (its first 2 pages, or its first 50 products, whichever is fewer), then the start of the wishlists you keep.
  What it doesn't reach is kept, so it never takes anything out: a full refresh does that.
- **Jinxxy** ([#275](https://github.com/Soloflighter1010/Hoard-Asset-Manager/issues/275), [#276](https://github.com/Soloflighter1010/Hoard-Asset-Manager/issues/276)). Gifts are marked as gifts, and say who sent them; the Gifts tab is read too. A refresh
  is much faster: products' pages come from what Jinxxy's own page loaded, so it no longer opens every item.
- **The Heap: Hoard's new logo** ([#277](https://github.com/Soloflighter1010/Hoard-Asset-Manager/issues/277), [#278](https://github.com/Soloflighter1010/Hoard-Asset-Manager/issues/278), [#279](https://github.com/Soloflighter1010/Hoard-Asset-Manager/issues/279), [#280](https://github.com/Soloflighter1010/Hoard-Asset-Manager/issues/280)). The gold box with its sparkle on a heap of boxes, one in
  each store's colour, and the Projects box with a cube on it. In the app it's yours: a box for each store you use,
  and Projects always. Point at it and its boxes fall over and build themselves up again (it stays still with Reduce
  motion); poke it five times for more. It's in the app's bar, splashes, footer and tab, the apps' icons, the website,
  the press kit and Hoard for Unity's window (its package 0.10.1).
- **Tiles' names over the glow** ([#284](https://github.com/Soloflighter1010/Hoard-Asset-Manager/issues/284)) keep a drop shadow instead of a box.
- **Hoard and other tools** ([#293](https://github.com/Soloflighter1010/Hoard-Asset-Manager/issues/293)): a page comparing Hoard with the Creator Companion, ALCOM and KonoAsset, on the
  website and in the wiki, in English, Japanese and Korean, with a **Compare** tab on the website.
- **Videos and music** ([#273](https://github.com/Soloflighter1010/Hoard-Asset-Manager/issues/273), [#274](https://github.com/Soloflighter1010/Hoard-Asset-Manager/issues/274), [#291](https://github.com/Soloflighter1010/Hoard-Asset-Manager/issues/291)), made in code from Hoard's own screens, with no
  diffusion: promos, a short and a long one, landscape and portrait, in English, Japanese and Korean, opening on the
  stores, your projects and your own files turning into the Heap's boxes; help videos, one for each problem the
  wiki's Troubleshooting page explains most, in Hoard's light theme, with each step clicked through, and played on
  that page and the FAQ in each language (on the website's docs; the GitHub wiki shows each one's thumbnail, opening it);
  the promos on the website's front page, in each language; a thumbnail for each, for YouTube, drawn the same way; square posters, for
  VRChat's poster frames and social sites ([#292](https://github.com/Soloflighter1010/Hoard-Asset-Manager/issues/292)), one for Hoard and one for each of six of its parts; and a looping
  music track, written out note by note. Only the products given are shown, with their own pictures, and the credits name
  their creators. They go on a release of their own, `media`; `promo/` in the repository makes them all.
- **The website, the README and the press kit** say what Hoard is now: your VRChat assets, and the Unity projects you
  make with them. Every screenshot is new, of every part of Hoard (Projects, a project's details, its packages and its
  Git too), showing real products whose creators are credited, and each opens bigger when clicked, with the arrow keys
  going through them. How Hoard works has a step for projects, and the Flatpak's summary and the privacy policy say
  what Projects and Git talk to.
- **Fixes.** Add to Local's **Folder...** and **File...** show in Hoard's window however soon it's opened as the
  window loads (they could stay hidden); a tag being typed in a project's details stays as Projects is drawn again
  (its updates coming in emptied it); on Windows, the repository a project is inside of is named with its own
  backslashes; and the patterns reading a remote's address, a notification server's name and a store page's data each
  take no longer than the text is long.

## 5.2.0-beta.3

- **A project's details, as a product's** ([#246](https://github.com/Soloflighter1010/Hoard-Asset-Manager/issues/246)). Choose a project and its details open beside the list as
  a product's open beside the Library, as tall as the window: its letters in its kind's colour, where it is, its size
  on disk, when it was last opened and made, how many packages and backups it has, and what's new. Then **Open in
  Unity**, **Manage** and **Show in folder**; **Organise** (the favourite, **Back up...** and **Take off the list**);
  its folder and tags, changed right there (**New folder...** names one); what takes its room (its assets, its
  packages, Unity's cache, which a backup leaves out, and everything else); its packages, each with any newer version;
  what Hoard put in it from your library; and its backups, with **Back up...** and **See backups**.
- **Wider project tiles** ([#250](https://github.com/Soloflighter1010/Hoard-Asset-Manager/issues/250)). As tiles, a project's tile and a folder's are twice as wide as they're tall.
- **The search in the middle of a wide window** ([#236](https://github.com/Soloflighter1010/Hoard-Asset-Manager/issues/236)). With room for it, the search sits in the middle of
  the bar, the pages and tools on one side and the logo on the other; a narrower window keeps it beside the logo.
- **One box under a tile's picture** ([#240](https://github.com/Soloflighter1010/Hoard-Asset-Manager/issues/240), [#257](https://github.com/Soloflighter1010/Hoard-Asset-Manager/issues/257)). A product's name and creator share one box,
  the picture's width, where the glow shows, instead of a box each.

## 5.2.0-beta.2

- **The search beside the logo** ([#236](https://github.com/Soloflighter1010/Hoard-Asset-Manager/issues/236)). The top bar reads the logo and the search, then on the other side
  Library, Downloads, Local, Sets and Wishlists, Tasks and Projects, then **Menu** and **Sync**. A narrow window
  still puts the search on a row of its own, under the logo.
- **Projects** ([#246](https://github.com/Soloflighter1010/Hoard-Asset-Manager/issues/246), [#250](https://github.com/Soloflighter1010/Hoard-Asset-Manager/issues/250), [#253](https://github.com/Soloflighter1010/Hoard-Asset-Manager/issues/253)).
  - **A project's details:** choose a project and its details open beside the list: where it is, its folder and
    tags, what's new for it, and **Open in Unity**, **Manage**, **Show in folder**, **Folder and tags...** and the
    favourite. The row keeps only what you need at a glance.
  - **List or tiles:** show projects as a list or as tiles, as ALCOM's and the Creator Companion's grid view do;
    Hoard remembers which. As tiles, a folder of projects is one folder tile that opens to them.
  - **What's new, two ways apart:** a project says how many of its VPM packages have newer versions (outlined), and,
    apart from that, how many products from your library in it have updates (filled). Its details lead to each.
- **Sets** ([#242](https://github.com/Soloflighter1010/Hoard-Asset-Manager/issues/242), [#256](https://github.com/Soloflighter1010/Hoard-Asset-Manager/issues/256), [#258](https://github.com/Soloflighter1010/Hoard-Asset-Manager/issues/258)).
  - **Add to another set...** shows every set's tile to choose from (yours, the ones you added from a link, your
    wishlists), with a box to find one by its name, then asks before anything's added.
  - A set's note and photos, once saved, show as they're shared, with **Edit**: nothing changes by accident, and
    nothing's sent until **Save**.
  - Sets you added from someone's link show apart from your own, under **Sets you added from a link**.
  - A set's photos hint says in a line what they're for and every site they can come from ([#255](https://github.com/Soloflighter1010/Hoard-Asset-Manager/issues/255)).
- **A Seasonal sort** ([#261](https://github.com/Soloflighter1010/Hoard-Asset-Manager/issues/261)): the season's products first, by their names and tags (Christmas's and winter's
  from November until early January, Halloween's the rest of the year), then the rest as Recently added.
- **Seasonal Secrets** ([#260](https://github.com/Soloflighter1010/Hoard-Asset-Manager/issues/260)). While Hoard is in the background, Spooky Hoard gathers dust and cobwebs round
  the page's edges, and Winter Hoard snow and ice. Move the mouse about to clear it away, or switch tabs to clear
  it at once. It keeps to the edges and never gets in the way of a click; it's off with Reduce motion, and Settings,
  Accessibility, turns it off.
- **Gifts come wrapped** ([#263](https://github.com/Soloflighter1010/Hoard-Asset-Manager/issues/263)). A gift someone sent you on Booth is wrapped in its store's colours, with a
  ribbon and a bow, until you first open its details. Hoard remembers the ones you've opened.
- **A tile names its stores** ([#251](https://github.com/Soloflighter1010/Hoard-Asset-Manager/issues/251)). Point at a tile, or move to it with the keyboard, and its picture names
  every store you own it on. Treasure's copies count is small again.
- **What's new, pointed out once** ([#244](https://github.com/Soloflighter1010/Hoard-Asset-Manager/issues/244)). After an update, something new that's easy to miss has a short note
  beside it the first time you open Hoard (this time **Product type**, in the filters). **Got it** puts it away for
  good. A new install has none: the tour shows everything.
- **Every dropdown in the theme's colours** ([#243](https://github.com/Soloflighter1010/Hoard-Asset-Manager/issues/243), [#241](https://github.com/Soloflighter1010/Hoard-Asset-Manager/issues/241)), on both pages and in every window, the tag
  manager's kind dropdown included, with its open list too where the system allows it.
- **Readable over the glow** ([#240](https://github.com/Soloflighter1010/Hoard-Asset-Manager/issues/240), [#257](https://github.com/Soloflighter1010/Hoard-Asset-Manager/issues/257)). What's written where the glow shows (the sidebar, the footer,
  tiles' names) sits on the page's own colour, so it reads at 4.5:1 or more over the brightest glow, in every theme,
  Winter Hoard's included. The footer is a card of its own.
- **Notifications through Apprise** ([#237](https://github.com/Soloflighter1010/Hoard-Asset-Manager/issues/237), [#238](https://github.com/Soloflighter1010/Hoard-Asset-Manager/issues/238), [#239](https://github.com/Soloflighter1010/Hoard-Asset-Manager/issues/239)).
  - **Send a test** works in the apps: Apprise couldn't find its services there, so nothing was sent. A service
    that doesn't take a notification now says what it answered (a wrong token, an address that isn't there).
  - Hoard's log notes each notification: what it was for, which services took it, and why one didn't, with every
    address taken out.
  - **Build an address:** choose a service (Discord, Telegram, ntfy, email, Pushover, Slack, Matrix, Gotify or a
    webhook), fill in what it gives you, and it goes in the box. Nothing goes anywhere until you keep it.
- **Jinxxy's limit** ([#262](https://github.com/Soloflighter1010/Hoard-Asset-Manager/issues/262)). Hoard never sends Jinxxy more than 120 requests a minute, the limit Jinxxy's API
  sets for creators, counting its pages' own requests too. When a minute's are used up, it waits, and says so.
- **The hidden library locks itself again** ([#248](https://github.com/Soloflighter1010/Hoard-Asset-Manager/issues/248)). The page checking for news kept it unlocked for as long as it
  was open; now only using it does, and after 15 minutes left alone it locks, and the page shows it locked.
- **The tour takes its time** ([#265](https://github.com/Soloflighter1010/Hoard-Asset-Manager/issues/265)). Between steps the ring moves to what's next, and the card follows a moment
  later, so you can see where to look. With Reduce motion, both at once.
- Put right: Booth's files couldn't be seen to choose from, and downloads stalled ([#267](https://github.com/Soloflighter1010/Hoard-Asset-Manager/issues/267)). Hoard reads a product's
  files however Booth names its buttons, and from a purchase's order page when the library shows none.
- Put right: a product shown with its copies wasn't stacked with them when a filter, or a store's tab, left them out
  ([#247](https://github.com/Soloflighter1010/Hoard-Asset-Manager/issues/247)). A stack counts its copies in the view whatever you've filtered by; a copy you've archived, removed or
  hidden isn't one, and then its details don't say so.
- Put right: typing a search left Settings or Projects over the results ([#249](https://github.com/Soloflighter1010/Hoard-Asset-Manager/issues/249)), and Settings' scroll carried on
  into the page behind it ([#264](https://github.com/Soloflighter1010/Hoard-Asset-Manager/issues/264)).
- Put right: the check of your downloads offered **Show in folder** for a missing file, and checked products you'd
  removed ([#259](https://github.com/Soloflighter1010/Hoard-Asset-Manager/issues/259)).
- Put right: a wishlist's search on Jinxxy used the wrong address ([#245](https://github.com/Soloflighter1010/Hoard-Asset-Manager/issues/245)).
- Fewer words: lines that only said what was already in front of you are gone ([#254](https://github.com/Soloflighter1010/Hoard-Asset-Manager/issues/254)), and project backups'
  buttons read **Delete Selected** and **Move Selected** ([#252](https://github.com/Soloflighter1010/Hoard-Asset-Manager/issues/252)).

## 5.2.0-beta.1

- **A new top bar** ([#203](https://github.com/Soloflighter1010/Hoard-Asset-Manager/issues/203),
  [#219](https://github.com/Soloflighter1010/Hoard-Asset-Manager/issues/219)). The search box is in the middle of
  the bar, with Library, Downloads and Local to its left, and Sets and Wishlists, Tasks, Projects and the tools to
  its right. When the window is too narrow, the search goes on a row of its own: nothing hides or overlaps at any
  width, text size or style. Tags, Stores and Settings (Tags, Rescan and Settings in Downloads) are in one **Menu**,
  which works with the keyboard and carries Stores' warning dot.
- **Sync asks first, and only in the Library** ([#214](https://github.com/Soloflighter1010/Hoard-Asset-Manager/issues/214),
  [#216](https://github.com/Soloflighter1010/Hoard-Asset-Manager/issues/216)). **Sync** says what it does, and on
  which stores, and starts when you choose **Start**. In Downloads, **Download new** is the gold button.
- **Search for one kind of thing** ([#220](https://github.com/Soloflighter1010/Hoard-Asset-Manager/issues/220),
  [#221](https://github.com/Soloflighter1010/Hoard-Asset-Manager/issues/221)). The search takes `creator:` (`by:`),
  `tag:` (`#`), `store:` (`on:`), `type:` (`kind:`), `set:` (`in:`), `project:` (`pj:`) and `settings:` (`s:`).
  Click into the empty box and it lists them, each with an example. Choose one and what it could be is offered
  underneath. Sets, projects and settings found there are places to go: `settings:language` opens Settings at
  **Language**.
- **Back and Forward everywhere** ([#211](https://github.com/Soloflighter1010/Hoard-Asset-Manager/issues/211)).
  Each place you go is a step: a store's tab, a set or wishlist, a view of Downloads, a product's details, Settings,
  Tasks, Projects (and a project), Stores and Tags. Your mouse's back and forward buttons, and Alt+Left and
  Alt+Right, go through them, so Back closes a panel before it leaves the page.
- **Choose which files to save** ([#225](https://github.com/Soloflighter1010/Hoard-Asset-Manager/issues/225)).
  Before a product downloads (**Download**, **Update**, and the new **Download more of it...**), Hoard asks "What
  files do you want to save?" It says what the product contains ("2 Unity packages, 1 Substance Painter project,
  and 3 compressed files"), then **Download everything** or **Choose files**. Where a store doesn't list a product's
  files in advance, Hoard reads its download page first, without downloading anything. What you leave out is
  remembered for next time. Settings has **Files to leave out**: rules by kind of file or by words in a file's name,
  for every store or just one, and a switch to stop Hoard asking. The command line's sync follows the same rules.
- **Notifications through Apprise** ([#230](https://github.com/Soloflighter1010/Hoard-Asset-Manager/issues/230)).
  Settings can send the news you choose to Discord, Telegram, ntfy, email and the many other services
  [Apprise](https://github.com/caronc/apprise) reaches: new products and updates the routine check finds, wishlist
  products that got cheaper, tasks that finish or fail, the routine check when it's done, and other news (a new
  version of Hoard, files the check of your downloads found changed or missing). Nothing is sent unless you tick
  it, and a message says how many, never a product's name. The addresses hold their services' tokens, so they're
  kept as your API keys are (Windows' protected storage, the Keychain or the keyring), never in `config.json`.
  **Send a test** checks them.
- **Deal with what the check of your downloads finds** ([#231](https://github.com/Soloflighter1010/Hoard-Asset-Manager/issues/231)).
  **See what it found**, under the last check in the Downloads sidebar, lists the files found changed or missing,
  product by product, each with **Download again** (a changed file is kept in `_Previous versions` first), **Keep
  it as it is** (it counts as fine from then on), **Forget it** (a missing file, which is then left out of its
  product's downloads) and **Show in folder**.
- **Wishlists** ([#187](https://github.com/Soloflighter1010/Hoard-Asset-Manager/issues/187),
  [#208](https://github.com/Soloflighter1010/Hoard-Asset-Manager/issues/208),
  [#213](https://github.com/Soloflighter1010/Hoard-Asset-Manager/issues/213)).
  - **Find more to add:** type some words, then search [Nexyy](https://nexyy.com) (a search across the stores),
    Booth, Gumroad, Jinxxy or itch.io in your browser. Copy a product's link from there into **Add products by
    link...**, which takes Nexyy's links too.
  - A product's price is a badge: a drop is ringed in gold with an arrow down, and a rise is in the warning colour
    with an arrow up, the old price struck out beside it.
  - Each product has a **Remove** button, and taking a product off a wishlist (or out of a set) asks first.
  - **Add products by link...** is on wishlists only: a set is made from your library.
- **Sets** ([#195](https://github.com/Soloflighter1010/Hoard-Asset-Manager/issues/195),
  [#228](https://github.com/Soloflighter1010/Hoard-Asset-Manager/issues/228)). A set's menu has **New project
  with this set...**, which starts a project with what's downloaded of the set already in it. The right-click
  menu lists the five sets you added to last, and **Add to another set...** finds any other by name, instead of
  every set in a menu taller than the window.
- **What a product is** ([#223](https://github.com/Soloflighter1010/Hoard-Asset-Manager/issues/223)). Each product
  has a type (avatar, clothing, accessory, hair, texture, shader, gimmick, script, tool, animation, world, other).
  Hoard guesses it from the product's name and its store's tags, or from a tag's kind. Set it yourself in the
  product's details, filter by it beside the grid, or search `type:avatar`.
- **Creators' own tags** ([#206](https://github.com/Soloflighter1010/Hoard-Asset-Manager/issues/206)). The tags
  creators give their products on Booth (and its category), Jinxxy and itch.io are read from each product's public
  page, a few each time a store is read. They show in a product's details, to add as your own, and join the
  suggested tags. They never change your tags; Settings, **Store tags**, turns them off.
- **Copies with names alike stack** ([#217](https://github.com/Soloflighter1010/Hoard-Asset-Manager/issues/217),
  [#215](https://github.com/Soloflighter1010/Hoard-Asset-Manager/issues/215)). One creator's listings of a product
  on two stores now stack when their names are alike once the extras around a name are left out (labels in
  brackets, versions, "for VRChat", emoji). Numbers, and the avatar a product is for, still tell products apart.
  A product's details say why it's with its copies, with **Not a copy** to take it out for good. **Stack copies**
  is a button that stays pressed while it's on.
- **Projects** ([#190](https://github.com/Soloflighter1010/Hoard-Asset-Manager/issues/190),
  [#198](https://github.com/Soloflighter1010/Hoard-Asset-Manager/issues/198),
  [#199](https://github.com/Soloflighter1010/Hoard-Asset-Manager/issues/199)).
  - **Folders and tags:** each project has **Folder and tags...** to put it in a folder of your own and give it
    tags. The folders show above the list, so you can see one folder at a time, and a project's tag shows the
    others that have it.
  - **In the Library's colours:** the logo's colours rise from the bottom of the window, each tab has a coloured
    dot, and each kind of project has a colour of its own down its row and on its chip, beside its Unity version.
    Products from your library show as the Library's own tiles.
  - **Packages in steps:** putting a product in a project first asks which of its packages (each with its size,
    and PC or Quest marked, with **Select all** and **Select none**), then, last, the packages they need.
- **The splash counts as it loads** ([#200](https://github.com/Soloflighter1010/Hoard-Asset-Manager/issues/200)).
  While the Library, Downloads or Projects first loads, the splash shows a few friendly words, and how far Hoard has
  got: the products read so far, what's downloaded, or the projects.
- **Winter Hoard** ([#191](https://github.com/Soloflighter1010/Hoard-Asset-Manager/issues/191)) joins Spooky Hoard
  as a seasonal theme: snow and night skies, with holly red as its accent, in dark and light.
- **Outline product cards** ([#222](https://github.com/Soloflighter1010/Hoard-Asset-Manager/issues/222)). Settings,
  Accessibility (and the setup assistant) can give every card an outline and a faint background of its own, clear
  against the page in every theme and style.
- **In Settings:** **Acknowledgements** ([#227](https://github.com/Soloflighter1010/Hoard-Asset-Manager/issues/227))
  lists everything Hoard uses or ships, with each one's license, and shows the license texts Hoard has; the website
  has the same list. **Support Hoard** ([#226](https://github.com/Soloflighter1010/Hoard-Asset-Manager/issues/226))
  has **Tip on Ko-fi**. The side of Settings now lists Notifications, Support Hoard and Acknowledgements too.
- **Hoard's Discord** ([#204](https://github.com/Soloflighter1010/Hoard-Asset-Manager/issues/204)) is in the footer
  of Hoard's pages, the website and the wiki.
- **Windows' own protections** ([#229](https://github.com/Soloflighter1010/Hoard-Asset-Manager/issues/229)).
  Memory integrity and Smart App Control can stay on, and no TPM is needed: the wiki's Troubleshooting and Security
  and Privacy pages explain why. A support report says whether Smart App Control and Memory integrity are on.
- Put right: a removed product came back into the Library when its store renamed it, or Hoard read its name a
  little differently ([#224](https://github.com/Soloflighter1010/Hoard-Asset-Manager/issues/224)). Archived,
  removed and hidden products are now also remembered by the store's own id.
- Put right: **Stop** and **Force stop** could take a long time, while a task waited between a store's pages, before
  trying a download again, or on a store that had gone quiet
  ([#201](https://github.com/Soloflighter1010/Hoard-Asset-Manager/issues/201)). They end it at once now; a picture
  cut short isn't kept.
- Put right: downloading everything the routine check (or **Download new**) found looked through every product on
  every store, as a whole sync does ([#202](https://github.com/Soloflighter1010/Hoard-Asset-Manager/issues/202)).
  It goes straight to each product now.
- Put right: Hoard could hold up shutting down, restarting or signing out of Windows ("Hoard is preventing
  shutdown"), and logging out of a Mac while a task ran
  ([#205](https://github.com/Soloflighter1010/Hoard-Asset-Manager/issues/205)). It quits, stopping what's running.
- Put right: saving an itch.io API key could fail with "Connection aborted, PermissionError(13)"
  ([#196](https://github.com/Soloflighter1010/Hoard-Asset-Manager/issues/196)). That's security software, a firewall
  or a VPN on this computer refusing the connection: Hoard now says so, and what to check, there and wherever a
  store couldn't be reached that way.
- Put right: a product whose first picture is a video (Jinxxy's, say) showed no picture
  ([#212](https://github.com/Soloflighter1010/Hoard-Asset-Manager/issues/212)). Hoard takes the video's still, or the
  picture on the product's public page.
- Put right: in the Treasure style, something you own on two stores had a band of stripes across its picture. Its
  frame is now striped in both stores' colours all the way round
  ([#193](https://github.com/Soloflighter1010/Hoard-Asset-Manager/issues/193)).
- Put right: the Library's **Add it to a set** was the system's grey dropdown; it's in the theme's colours now
  ([#218](https://github.com/Soloflighter1010/Hoard-Asset-Manager/issues/218)). The tab is called **Sets and
  Wishlists** everywhere ([#207](https://github.com/Soloflighter1010/Hoard-Asset-Manager/issues/207)), and deleting a
  project or a backup says "it can't be restored" ([#197](https://github.com/Soloflighter1010/Hoard-Asset-Manager/issues/197)).
- Safer: a product link you paste is rebuilt from its checked host and path before Hoard requests it, and reading a
  saved Gumroad page can no longer be slowed to a crawl by a page built to do it
  ([#232](https://github.com/Soloflighter1010/Hoard-Asset-Manager/issues/232)).
- **For people helping with Hoard:** a guide to how Hoard works, with a sync walked through end to end and a part
  for stores ([#194](https://github.com/Soloflighter1010/Hoard-Asset-Manager/issues/194)), a CONTRIBUTING guide,
  the FAQ and Troubleshooting brought up to date ([#210](https://github.com/Soloflighter1010/Hoard-Asset-Manager/issues/210)),
  and a comment on every module, function and class, kept by a test
  ([#209](https://github.com/Soloflighter1010/Hoard-Asset-Manager/issues/209)).
- **Hoard for Unity 0.10.0** ([#188](https://github.com/Soloflighter1010/Hoard-Asset-Manager/issues/188),
  [#189](https://github.com/Soloflighter1010/Hoard-Asset-Manager/issues/189)): a stray file or two no longer marks a
  product as in the project, and **Take it out of this project...** removes what a product's packages put in
  `Assets` (to the trash), but never a file another product in the project uses. It lists what goes and asks first.

## 5.1.4

- **The last Hoard built this way.** From the next version, Hoard is built with Tauri and Nuitka, and installs as a
  new app: this one can't update itself to it. When it's out, uninstall this Hoard first, then install the new one;
  your library, settings, sign-ins and downloads stay. Hoard says so under its bar, with how for your computer, and
  [Installing Hoard](https://github.com/Soloflighter1010/Hoard-Asset-Manager/wiki/Installing-Hoard#moving-to-the-new-hoard)
  has the steps. Nothing else changes from 5.1.3.
- With beta updates on, Hoard can still update itself to 5.2.0 beta 5, the last beta built this way.

## 5.1.3

- **Projects opens with Hoard's splash,** the logo and "Opening your projects", while it reads your projects, as
  the Library does while it opens. The first time you open Projects it shows for a moment; after that, only when
  reading your projects takes a while.
- **Put in products from your library** (a project's, and New project's) opens Downloads in **Select** mode for
  that project, instead of a long list in a window: tick what goes in, then **Add to project**, the only other thing
  to do there being **Cancel**. Either way you're back at the project.
- **Logs in Projects,** as ALCOM and the Creator Companion have: what Hoard did to your projects, packages and
  repositories, and what went wrong, each with its time and level (Info, Warning, Error). Find entries by their words,
  show only some levels, and watch new ones come in. Each time Hoard starts, they're written to a log of their own in
  the logs folder (**Open logs folder**).
- Put right: putting products in a project offered what they need even when the project already had it, and could
  add a repository you already had (VRCFury's, say, added in ALCOM or the Creator Companion with its address spelled
  another way) a second time. What the project has is now only said, a repository that already gives a package is
  used for it, and a repository already there, at any spelling of its address or another address for the same
  listing, is never added again.
- **Add packages** shows packages in groups by the repository they come from (VRChat's own first), each folding away.
- A project's **Packages** has its columns named (Package, Installed, Update, Comes from), and says which repository
  each package comes from.
- In a project, **From your library** and **What Hoard for Unity found** show products as their library tiles, with
  the files that went in (or how each is in the project) beneath. Choose one to see it in your library.
- **Settings is a page of its own,** the whole window below the bar as Projects is, with its parts listed down the
  side to jump to. A new part, **Hoard's folders**, lists every folder Hoard uses (your downloads and library
  folders, editable copies, Hoard's own folder, logs, backups, support reports, store sign-ins, and Projects'),
  what each is for and where it is, each with **Open**.

## 5.1.2

- Put right: a set or wishlist of about 370 to 500 products was called too big for one short link, so it couldn't
  be shared, and a link it had couldn't be updated to keep it going. Hoard now measures a set as the share server
  does, and these share, and keep their links going, again.
- Put right: Look inside and **Extract** opened a hidden product's file while your hidden library was locked. They
  ask you to unlock it first, as **Make an editable copy** does.
- **Extract takes files out more carefully.**
  - With Unity's .meta files, a folder's `.meta` comes out too, and each file's `.meta` is always beside it under
    the name Unity looks for, even when the file was renamed " (2)" because its name was taken.
  - Nothing already there is ever written over.
  - A file that can't be written (a path too long for your system, say) is left out, and Hoard says which and why;
    the rest still come out. If nothing could be, it says why instead of opening an empty folder.
  - A Unity package in a zip goes in its own folder, where it is in the zip, so two of the same name stay apart.
  - Files get the permissions any new file does, and taking a few files out of a large package is quicker.
- Put right: closing Look inside while it was taking files out showed an error, and ticking a box meanwhile could
  start a second extraction.
- Put right: a wishlist's tags and creators could show nothing after you'd set a price range on another wishlist,
  and a tag chosen on a set could carry over into a wishlist.
- Put right: **Split into sets** could make a part a little too big for its short link when the set's name was
  long and in a script such as Japanese, and could leave out a product added just before splitting. Share... and
  Split are also quicker on long sets.
- Put right: **Share...** gave no answer for a set holding a product too big for a short link on its own.
- Put right: a product a Jinxxy list sends you to on a site that isn't one of the stores (the creator's own, say)
  showed **No store link**. It shows **Buy on** that site, and opens its page there. A shared set leaves such links
  out, as its page opens only the stores' own.

## 5.1.1

- **A set too big for one short link can be split.** A short link holds about 500 products, and a longer set or
  wishlist (Booth's Loved items can run to hundreds) couldn't be shared at all. **Share...** now says when a set is
  too big, and **Split into N sets** makes new sets of its products, in its order, each as full as one short link
  holds: "Booth: Loved items (1 of 2)", "(2 of 2)", each with the set's note and photos. Share each one. The set
  itself stays as it is, and a wishlist read from a store is still brought up to date when you read it again.
- **Projects uses the whole window**, not a column down its middle.
- **A press kit**, on Hoard's website: what Hoard is, the facts, its logo and colours, and its screenshots, to download
  in one go. Every page of the site links it.
- **Look inside takes files out.** Tick the files and folders you want in a Unity package or a zip (a folder brings
  everything in it) and choose **Extract the N chosen files**, or **Extract everything**. They go in a new folder,
  named after the file, in **Extracted** beside your editable copies, in the folders their paths say, with Unity's
  `.meta` files too if you like, and the folder opens. Nothing is written outside it, whatever a package's paths say.
- **A wishlist's tags and creators are in the filters beside it**, as everything else's are: its suggested tags,
  your tags on what you have of it, and who made its products, each with how many. **Sort** orders it too: by name,
  creator or store, or as the store lists it (Recently added).
- Put right: a wishlist you'd filtered stayed on show below the list of sets after you went back to it.

## 5.1.0

- **Projects takes the whole window**, with its views as tabs along its top: Projects, Repositories, Backups, and Unity
  and folders. A project has tabs of its own: its Packages, **Add packages** (a tab now, not a window over the page:
  tick the packages you want, choose a version if you like, then **Add the chosen packages**), From your library, and
  what Hoard for Unity found in it. Rows alternate in colour, and the one under the pointer is outlined.
- **Projects' tasks run on their own**, beside the rest of Hoard's: a project's change never waits behind a sync or a
  download, and they never wait behind it. What Projects is doing shows at its top, with **Stop** (what it was
  changing is put back as it was), as well as in **Tasks**.
- **Add a project...** opens your computer's own folder picker (in Hoard's window), in your projects folder.
  **Repositories** puts **Add a repository** first, above the list.
- **Delete from this computer...**, in a project: its folder deleted, backed up into your backups folder first unless
  you untick that, once you've typed its name. Never a project that holds Hoard's own folders, or one Unity has open.
- **Hoard for Unity in every new project**, unless you leave it out; its repository is added for you if you haven't
  got it.
- **Sets and wishlists** is the Sets tab's name now, with a colour and a heart of its own beside the stores.
- **Wishlists, easier to go through.** What isn't yours yet and what is are two groups, each folding away (and
  staying folded). **Suggested tags**, from words its products' names share, narrow it down, and so does a **price
  range**, in one of its currencies.
- **Add products by link...**, in any set or wishlist: paste products' links on Booth, Gumroad, Jinxxy, Payhip or
  itch.io, and Hoard reads each one's page (as anyone sees it, without your sign-in) for its name, creator, price and
  picture. A wishlist of your own can hold what you don't own yet.
- **Check for updates automatically** checks in the background each time Hoard starts, and once a day while it's
  open (it was at most once a day). It's on to begin with in a new Hoard; one you have already keeps your choice, so
  turn it on in **Settings**, **Updates**, if it's off.
- Put right: a wishlist read again shows as it is now straight away (it showed as it was until you made a new list),
  and taking a product out of a list no longer leaves the products after it with the wrong pictures.

## 5.0.1

- **Projects is now a project manager, with your library in it.** **Projects** (at the top of either page) is your
  Unity projects, the same list as [ALCOM](https://vrc-get.anatawa12.com/en/alcom/)'s and the VRChat Creator
  Companion's. A project added in any of the three shows in all of them, and Hoard keeps the Creator Companion's
  other settings as they are. Hoard works as ALCOM does, from its own code (it doesn't need ALCOM or the Creator
  Companion installed), and only reads the Creator Companion's own database, never writing to it. See
  [Projects](https://github.com/Soloflighter1010/Hoard-Asset-Manager/wiki/Projects) in the wiki.
- **A new project, ready to use.** **New project** makes one from VRChat's avatar or world template (Unity
  2022.3.22f1, the VRChat SDK's own, or 2022.3.6f1 or 2019.4.31f1), a blank one, or an ALCOM template, with the VPM
  packages you choose, and with products from your library already in it: a .unitypackage is put straight in
  (each file of one with several variants chosen with a tick), and a VPM package in a .zip goes into `Packages`, with
  what it needs. What your products need (lilToon, Poiyomi, Modular Avatar, VRCFury, NDMF, Avatar Optimizer, the
  VRChat SDK) is offered with a tick, its repository added for you. Put in a whole set at once with **Put in a set**.
- **Presets.** **Save as a preset** keeps a project to start from again: its template, Unity, packages and products
  ("my avatar base"). **Save it for ALCOM too** writes it as an ALCOM template, so ALCOM makes the same project
  (leaving out any package inside a .zip, which ALCOM can't open).
- **A project's packages.** **Manage** lists them, with each one's update; add packages from your repositories,
  update one or all, remove one (with what only it needed), or **Put it right** when they aren't installed the way
  the project says. A package's version is a button
  ([#160](https://github.com/Soloflighter1010/Hoard-Asset-Manager/issues/160)): it lists every version that works in
  the project's Unity, newest first (prereleases too when **Offer prerelease versions of packages** is on), and
  installs the one you choose, an older one included, with what it needs changed to match. **Add packages** can
  choose a version too. Every change is shown before it's made, and made as a task, so it shows in **Tasks** and
  **Stop** puts everything back as it was. Hoard chooses versions exactly as ALCOM does (its own tests are among
  Hoard's), and checks each download against the SHA-256 its repository gives.
- **Your library in your projects.** Choose products in the Library or Downloads (or right-click one), then
  **Projects**: **Put in a project...** puts them in one of your projects, and **New project with these...** starts a
  new one with them already in it; **Manage** puts more in later. Nothing already in the project is replaced (by its
  asset ID or its path).
- **What went into a project, and where**
  ([#155](https://github.com/Soloflighter1010/Hoard-Asset-Manager/issues/155)). Each time Hoard puts products in a
  project, it adds them to `Hoard imports.md`, beside the project's `Assets`: each product, its file, when, and the
  folders it added (or its package), and what was left as it was. They're added to Hoard for Unity's own list of
  imports too (`ProjectSettings/Hoard/imports.json`). **Manage** lists the folders each one added, and Hoard for
  Unity 0.9.0 shows them under each product (**Put in by Hoard**, with **Select** to select them).
- **Open in Unity**, with the Unity version the project needs (found as ALCOM finds them, through Unity Hub), or
  another one you choose. **Back up** zips a project, without what Unity makes again by itself, into your backups
  folder.
- **Old project backups, kept in hand.** **Backups**, in Projects, lists every project backup with its size, marks
  the old ones (past the newest 3 of a project, and older than a month, unless you choose otherwise), and deletes
  them, or moves them to a folder on another drive, copied and checked before they go. When the drive your backups
  are on is low on room, Projects says so, with how much the old ones take.
- **Repositories** and **Unity and folders** have views of their own: add a repository (with headers for a private
  one, sent only to its own address), refresh them all, and choose where new projects and backups go, kept in the
  Creator Companion's settings.
- **What Hoard for Unity reports** about a project shows with it, as before: what it uses, which has updates, and
  its credits. A project it reported that isn't on the list shows below the list, with **Add to the list**.
- **Three styles: Standard, Treasure and Workbench**
  ([#159](https://github.com/Soloflighter1010/Hoard-Asset-Manager/issues/159)). Choose how Hoard lays everything
  out, in the setup assistant or in Settings, under **Appearance**. **Standard** is Hoard as it has always looked.
  **Treasure** shows bigger pictures, each in a frame of its store's colour with the store's name on it, round
  buttons and tabs, and a product's details with its picture large and a row of what it is. **Workbench** makes the
  Library, Downloads and sets close-set lists, each product a row with a small picture, its store, whether it's
  downloaded and when it came, in your computer's own font, with lower bars and closer-set panels and tables. A
  style shows as you choose it, on both pages and from the first moment a page opens, and it's kept with your other
  settings, so it stays when Hoard starts again or updates, and in a backup. Every theme, Light or Dark, and the
  accessibility settings work with all three, in English, Japanese and Korean.
- **Kinds of tags** ([#157](https://github.com/Soloflighter1010/Hoard-Asset-Manager/issues/157)). A tag can say
  what it's about: Avatar, World, Clothing, Gimmick, Script, Texture or Other, chosen beside it in **Tags**. Your
  tags in the filters are grouped by kind, and the downloads folder's `tags.json` says each tag's kind, for other
  programs.
- **Mix and match** ([#156](https://github.com/Soloflighter1010/Hoard-Asset-Manager/issues/156)). In the Sets tab,
  **Mix and match...** picks an avatar and an outfit at random from what you own, one product from each of your
  Clothing tags, and only clothes tagged for that avatar if you like. Keep the picks you like, pick the rest again,
  and make a set of them.
- **Sets are shared by short link only** ([#162](https://github.com/Soloflighter1010/Hoard-Asset-Manager/issues/162)).
  **Share...** makes a short link (about 70 characters, for 14 days) instead of the long link that held the whole
  set, which was too long to pass around. **Update the link** keeps it 14 days from today, so a set can stay shared
  for as long as you like; Hoard doesn't renew it by itself. Long links shared from earlier versions still open, in
  the viewer and in **Add a shared set...**.
- **Your sort stays.** The sort you choose (**Sort**, beside the store tabs) is kept when you go between the Library
  and Downloads, and next time Hoard starts. Downloads can sort by store too, as the Library does; **Largest** is
  only in Downloads, so the Library sorts by name while it's chosen. A link with its own sort still shows that one.
- **Booth wishlists: every loved item.** Reading your loved items on Booth stopped at the first 20; Hoard now turns
  every page. Each item's link opens its page for everyone (`booth.pm/en/items/...`); links kept from before, in a
  wishlist or a set, do too.
- Smaller things put right: in Projects, what you've typed in **Repositories** or **Unity and folders** and not saved
  stays when a task ends, and a save that's refused keeps it to put right. **Mix and match** never picks a product
  you kept for one slot again for another. A backup made into a folder inside the project leaves that folder out. A
  tag's remove button and a suggestion's "in N names" are translated, and backups show their date in your language.
  Workbench's list keeps its words whole (in OpenDyslexic too), and its rows fit the space the list has. A page
  whose request to Hoard couldn't be sent for a moment tries again, rather than saying Hoard isn't running.
- Faster with a large library: a product's contents are read once for each version of its file, products are found
  by key from one map, and the backups folder without listing every project.
- Secure connections are checked against the newest list of trusted certificate authorities (certifi
  2026.10.19).
- For anyone working on Hoard's pages: **the style guide**, at `/styleguide` on a running Hoard, shows every part of
  the pages with its markup, in any page, style, theme, font and text size.

## 4.4.0

- **Wishlists** ([#158](https://github.com/Soloflighter1010/Hoard-Asset-Manager/issues/158)). The Sets tab now has
  your wishlists too, each product with what it costs, and those already in your library shown as yours:
  - **Read my wishlists...** reads them from Booth (your loved items, and each list of them you made), Gumroad (each
    of your wishlists), Jinxxy (your wishlist, likes and lists) and Payhip (each shop's wishlists), in each store's
    own signed-in window, as a refresh reads your library. It runs as a task.
  - **Import saved wishlist pages...** reads pages you saved from your own browser instead, on your computer.
  - Read again, a wishlist holds what the store's list does now, and a price that changed shows the old one struck
    through. A product that's cheaper than before is marked, and the task lists them.
  - **New wishlist** makes one of your own. A wishlist can be shared, like any set; Hoard for Unity doesn't list them.
  - The privacy policy (version 1.6.0) says so: Hoard reads your wishlists from the stores only when you choose to,
    and keeps them in `sets.json` with their prices.
- **The wiki in Japanese and Korean.** Every page of the wiki for using Hoard is in Japanese and Korean too, naming
  each button and setting as the app does in that language, on GitHub's wiki (linked from the sidebar) and on the
  website, at `docs/ja/` and `docs/ko/`, where each docs page links the same page in the other languages. They were
  translated with AI's help: where one says something different, the English page is right, and
  [Translation fix](https://github.com/Soloflighter1010/Hoard-Asset-Manager/issues/new?template=translation.yml)
  is how to say so. The pages for working on Hoard itself (Development and Releasing) stay in English. The wiki's home page
  also lists Sets and Your own packages now.
- **File lists keep their names readable with OpenDyslexic.** A downloaded product's files showed one letter a line
  with the dyslexic font, its wider letters leaving no room beside the size and buttons. The buttons now go below
  the name when they don't fit.

## 4.3.7

- **Payhip shops whose sign-in check goes round in a loop now say so, and what to do.** A tester's refresh failed on
  four shops every time: two on their own addresses ("the website kept redirecting in a loop, which is usually a
  passing problem") and two on payhip.com (": : Navigation to ... is interrupted by another navigation to
  chrome-error://chromewebdata/"). A shop on its own address sends every visit to Payhip's sign-in check on
  payhip.com and back, and when that check never finds you signed in to Payhip itself, the two go round until the
  browser gives up. That isn't a passing problem, so Payhip's row now says "Payhip kept sending the page back and
  forth between the shop and its sign-in check on payhip.com", and tells you to sign in to Payhip itself.
- **Signing in to Payhip opens payhip.com's own sign-in page first,** then a tab for each of your shops. Before, it
  opened only the shops, so you were never asked to sign in on payhip.com, which shops on their own addresses rely on.
- **A page that doesn't load says why, in the browser's own words.** When a page fails partway through its redirects,
  the browser shows its own error page, and all Hoard could say was that the navigation "is interrupted by another
  navigation to chrome-error://chromewebdata/". Hoard now reads the reason from that error page, and its log lists each
  address the page went through (without anything after a "?", which can carry sign-in tokens), so a support report
  shows where a loop goes. The stray ": :" before such messages is gone.

## 4.3.6

- **One Payhip shop that can't be read no longer stops the rest.** A shop on its own address that Payhip sent round
  in a loop of redirects (during an outage at Payhip) failed the whole Payhip refresh, with "Couldn't read the
  library: Page.goto: net::ERR_TOO_MANY_REDIRECTS ..." and nothing read from your other shops. Now Hoard reads every
  other shop, and says on Payhip's row in **Stores** which shop it couldn't read and why. Only when no shop can be
  read does the refresh fail.
- **A Payhip refresh that couldn't read every shop keeps what it had from those shops.** A shop you weren't signed in
  to had its purchases dropped from your library until the next full refresh. Now they stay.
- **Why a page didn't load, in plain words.** A store's row said what the browser said, with its log of each step.
  Now it says what happened ("the website kept redirecting in a loop", "the website didn't answer in time").
- **Why some Payhip purchases have no Open on Payhip.** Hoard only opens the links of the Payhip shops in your list,
  so a purchase from a shop on its own address you haven't added had no link, and nothing said why. Its details now
  say so, with **Add this shop**; refresh Payhip after to get its links. **Settings** explains that a shop on
  payhip.com usually lists everything you bought on Payhip, but only the shops listed there have their links opened.
- **The Windows portable zip isn't published any more.** Antivirus engines kept flagging it (never the installer),
  so each release waited on a false positive. Use **Hoard-Setup**: if you used the portable zip, run it once. Your
  settings, library and downloads carry over, and from then on Hoard updates itself. A copy from the portable zip
  now says so when there's an update. `Hoard-<version>.zip`, to run Hoard with Python from any folder, is still
  published.

## 4.3.5

- **Reading a photo site's page stays on that site.** When you add a set's photo by its page link, Hoard reads the
  page once for the picture it shows. It already went only to addresses on the public internet, never to your
  computer or your network. Now the address it reads is put back together from Hoard's own list of photo sites,
  rather than taken as pasted, and a redirect is followed only to another page on those sites, over HTTPS. GitHub's
  code scanning had flagged that the address came straight from what was pasted.

## 4.3.4

- **The Save for Hoard bookmark can be added again.** Hoard asked you to drag it from its window to your browser's
  bookmarks bar, but a link can't be dragged out of Hoard's own window into another browser. Now **get it from its
  page** (in **Stores**, under **Import saved pages**) opens the bookmark's own page on Hoard's website in your usual
  browser, where you drag it to the bookmarks bar. **Copy it** still copies it, to paste as a new bookmark's
  address. It's the same bookmark, for saving every page of your library on a Payhip shop as one file to import.

## 4.3.3

- **Credits lists link each product's public page.** Hoard for Unity's **Create Credits List**, and the credits list
  in **Projects**, linked each product with the link Hoard keeps for you as its buyer. For Jinxxy that's your own
  inventory, which nobody else can open. For Gumroad it can be your download page, which lets whoever has the link
  download the files. Now they link the product's public page on its store, the one anyone can open to see and buy
  it, else the creator's shop page, else nothing. Hoard's catalog lists that page for Hoard for Unity, which uses it
  from 0.8.3, and a refresh now updates the catalog too, so pages a refresh finds reach Unity straight away. A list
  you've already copied or saved keeps its old links: refresh your library, make the list again, and paste the new
  one where the old one is.

## 4.3.2

- **A set's photos can be added by their page link.** **Add a photo link...** took only the picture's own address
  (`https://i.imgur.com/fOJAk3L.jpeg`), not the link a photo site's Share or Copy button gives
  (`https://imgur.com/fOJAk3L`). Now it takes either: for a page on Imgur, Gyazo, ImgBB, Postimages, Bluesky, Reddit
  or X, Hoard reads the page once for the picture it shows and keeps that picture's own link (Imgur's in full, not
  its link-preview crop). Where a page's picture can't be found, it says to copy the picture's own link.
  [PRIVACY.md](PRIVACY.md), the website and the wiki list the photo site among what Hoard talks to.

## 4.3.1

- **Shared sets link each product's own page on every store.** A set links each product to its store, and for
  Gumroad and Jinxxy that was often the creator's shop rather than the product. Gumroad products now get their own
  page from your next Gumroad refresh, from every name Gumroad gives it (and Gumroad's own address for a creator on
  a domain of their own). Jinxxy's inventory only links the creator, so a refresh now opens each item's own page
  once to find its product page, then keeps it, so only new items are opened later (at most 150 in one refresh,
  with the usual pause). A page found once is kept across refreshes, for every store. Share a set again, or
  **Update the link** of its short link, after refreshing.
- **A product with no picture shows its initials in the set viewer,** on a colour from its creator's name, as
  Hoard's own tiles do, and every product there has its store's colour along its foot.

## 4.3.0

- **Short links for shared sets.** A set's link holds the set itself, so a big set's is thousands of characters
  long. **Make a short link**, in **Share...**, makes one of about 70 characters that works for 14 days. Hoard
  locks the set on your computer (AES-GCM, with a new random key) and sends only the locked copy to Hoard's share
  server, `hoard-share.furryup.link`; the key is only in the link, after its `#`, which a browser never sends
  anywhere, so the server can't read the set. **Update the link** puts the set as it is now behind the same link,
  for 14 days from then (the dialog says when the set has changed since), and **Delete the short link** deletes it
  from the server at once, as deleting the set does. The set viewer opens short links, and says when one has run
  out or been deleted; **Add a shared set...** takes them too. Nothing is uploaded unless you make a short link:
  the long link works as before. The share server is `share/` in the repository (a Cloudflare Worker, with its own
  tests); `PRIVACY.md` says what it keeps, and `TERMS.md` has a section on using it.

## 4.2.1

- **Fixed: a shared set could include your own Gumroad download pages.** A set links each product to its page on its
  store, and for Gumroad, Hoard used your purchase's own link: its download page (`gumroad.com/d/...`), which opens
  the files for whoever has it. For Jinxxy it was your inventory page. A set now links only a product's public page
  on its store, or its creator's page, never one of yours, and the set viewer on Hoard's website shows no other, so
  links shared from 4.2.0 don't show them either. A link already shared still holds what was in it, so if you shared
  a set with Gumroad products, delete those posts and share the set again. Gumroad products get their own page from
  your next Gumroad refresh (until then, their creator's page).
- **Fixed: Jinxxy products had no pictures in shared sets.** Their pictures are on Jinxxy's image host,
  `jinxxy-c.jinxxy-cdn.com`, which a set now takes, and the viewer shows.
- **Sets:**
  - The tiles are square.
  - Sets are chosen as products are, with **Select**, Ctrl or Shift. Right-click one for **Open**, **Share...**,
    **Download the N not downloaded**, **Choose a picture...**, **Rename** and **Delete**. With several chosen, you
    can download what's not downloaded, or delete them.
  - **Select** stays on the right in a set, **Note and photos** is open to begin with, and the share dialog's buttons
    wrap at large text sizes instead of running off its edge. The wording is plainer throughout.
- **The set viewer** shows a set's products as tiles, in as many columns as fit.

## 4.2.0

- **Sets, reworked: any products, downloaded or not, in a tab like a store's.** **Sets** is a tab beside the stores,
  in the Library and in Downloads (and in the bar at the top of every page). Each set is a big tile, with its own
  picture or four of its products'; open one and it's a folder of its products: the ones there as their usual tiles
  (to open, select and right-click as anywhere), then the rest, yours but not downloaded (**Download the N not
  downloaded** gets them all) or not yours yet (with **Buy on** its store). Make a set there, or choose products in
  the Library as well as in Downloads and use **Sets** in the selection bar or right-click (**Take out of** the set
  that's open, too): a set no longer needs its products downloaded. A set remembers what each product is (its name,
  creator, store page and picture), and has a **Note** and up to 8 **Photos**. Downloads' Sets list in the sidebar is
  now the tab.
- **Your own pictures for sets and Local items.** **Choose a picture...** on a set, or in a Local item's details,
  takes a picture from your computer for its tile (made at most 640 pixels across). A set's is kept in Hoard's
  app-data folder; a Local item's in Hoard's own folder for it, as its `_thumbnail`, so Hoard for Unity shows it too,
  and nothing in a folder of yours listed where it is is written. **Take the picture off** goes back to its own.
- **Share a set as a link.** **Share...** makes a link to the set viewer on Hoard's website, which shows the set's
  products with their pictures and a link to buy each, your note and your photos. The set is in the link itself,
  after its `#`, which a browser never sends anywhere: nothing is uploaded, and Hoard keeps no copy. Each picture
  loads from its store's own image host, and your photos from the photo site they're on (Imgur, Gyazo, X,
  Bluesky, Reddit, Postimages, ImgBB or Discord), so Hoard hosts nothing. Your own products (Local) and hidden ones
  are never in a link. **Add a shared set...** pastes one in: what you own already shows as yours, and the rest
  says where to buy it.
- **Fixed: Enter in the name box (New set, Rename set) cancelled instead of saving.** Enter now confirms (and
  waits while a Japanese or Korean input method is still putting a word together).

Fixes from an audit of everything since 4.0 (docs/audit-2026-10-14.md):

- **Fixed: Disk space's From more than one store could delete the copy you chose to keep.** A copy is removed by its
  product key, which leaves numbers and (labels) out, so Booth's "Hair Pack 1" and "Hair Pack 2" share one; and
  Downloads stacked them together, though the Library keeps them apart. With Gumroad's "Hair Pack 1" too, keeping
  Booth's removed and deleted all three. Downloads now stacks each download as its own product, and a copy is offered
  for removal only when nothing you keep, and no other product, shares its key. Where one store has two copies in a
  product, each says its name.
- **Fixed: a backup made while the hidden library was locked named the hidden products.** It left their hidden mark
  out, but listed them in the library list (name, creator, link), the archive and removed choices, tags and sets.
  They're left out of all of it now, and restoring a backup made while locked leaves the hidden products' tags, sets
  and choices here as they are.
- **Fixed: previous versions of a file in a subfolder** (a Gumroad product's "Textures/body.png", say) weren't listed,
  so they couldn't be restored, and stayed behind when the product was deleted or moved to another library folder.
  They're listed, restored, deleted and moved like the rest.
- **Fixed: support reports could still name your products.** A log's names were hidden only in a few kinds of line
  (a store's "creator / product" line, "saved:", the summary a sync ends with). Moving, restoring and deleting a
  product, an editable copy, the integrity check's paths, Local, a task's name and a path in another library folder
  went in as written, and products the library list doesn't have (Local's, for one) weren't known by name at all.
  Every name Hoard knows, products, creators and downloaded files, from the library list and every library folder, is
  now hidden wherever it is in a report, the same name always with the same placeholder. What's left in a path in a
  library folder (a product deleted since, say) is hidden too, and other library folders show as `<LIBRARY_1>`.
- **Fixed: Look inside had no limit on the previews it keeps.** A small, made-up package could fill the disk with them
  (a 1 MB one left a GB). A file's previews are kept up to 64 MB (past that, its other files show their kind), and
  the cache to 512 MB in all.

## 4.1.1

- **Fixed: menus and the tour could open off the screen** with a larger **Text size** (Settings, Accessibility).
  Text size enlarges the whole page, and the right-click menu, the selection bar's menus and the tour's card and ring
  were placed by the window's own measurements, which the larger page scales again: at 130% a menu opened near the
  window's edge, or the tour's card for Sync, landed partly or wholly past it. They're placed in the page's own scale
  now, at every text size, and the tour's card is sized to the window too.
- **Fixed: the selection tick covered the Library's downloaded mark** when pointing at a tile. The mark moves beside
  the tick whenever the tick shows, as it does when you choose something.
- **Fixed: right-clicking a tile near the end of the grid could open no menu.** Choosing the tile brings up the
  selection bar, which can move the page a little, and that closed the menu as it opened. Only scrolling you do
  closes it now.

## 4.1.0

- **Easier reading, from the start.** **Font: OpenDyslexic** (Settings, Accessibility), a typeface many people with
  dyslexia find easier to read, bundled so it works offline (Latin letters; Japanese and Korean keep their fonts),
  and **More space between letters, words and lines**. The page is served with them, so it never shows in the
  other font first.
- **Setup asks what makes Hoard easier to use**, right after the language: text size, font, light or dark, store
  colours for colour blindness, more spacing, reduce motion and pause animated pictures. Each shows as you choose
  it, and is saved at once.
- **A tour of Hoard, on your own library.** Hoard does a lot more than download, and a short tour now shows it, one
  thing at a time: a ring round the part of the page it's about, and a card beside it. It uses your own things (it
  asks you to search for a word from one of your items, open it, choose two, look inside its package, tag it), and
  each step that asks you to try something goes on by itself once you have. It goes from the Library on to
  Downloads: stores, search, details, choosing several, Archive and the rest, Sync, Look inside, What it needs, tags,
  sets, updates, Disk space, Local, Projects, Tasks and Settings. A step about something you don't have yet (nothing
  downloaded, say) is passed by. The Library offers it once, after setup or after updating, and **Settings** has
  **Take the tour** any time.
- **Choosing several items, reworked** (Library and Downloads):
  - **Without a mode:** tick a tile's box (it shows when you point at the tile), Ctrl-click (Cmd-click on a Mac), or
    Shift-click to take in everything from the last one. **Ctrl+A** chooses everything shown, **Esc** lets go, and a
    plain click still opens an item. **Select** stays, for touch screens: then every tap chooses.
  - **A compact bar:** the count, the main thing to do (**Download** in the Library), then menus: **Tags** (add or
    take off a tag), **Sets** (a new set of them, or add them to one), **Move** (to another library folder) and
    **More** (archive, hide, remove, delete their downloaded files), with **Select all shown** and **Done**. It stays
    on one line, where it used to run to two.
  - **Right-click** a tile (or press the menu key) for the same, in one menu. Right-clicking one you haven't chosen
    chooses just it.
- **Duplicates across stores** (Downloads, Disk space, **From more than one store**): products you have from several
  stores, each downloaded. Choose which store's copy to keep, for each or for all at once (**Keep the copy from**
  Booth, say, **In every one**), then **Remove** the others: they leave your library, so syncing never downloads them
  again unless you **Restore** them (Library, Removed), and their downloaded files are deleted.

## 4.0.4

- **Make a set from a project.** Each project in **Projects** has **Make a set**: a set of the products it uses (all of
  them or partly; not ones imported once and gone since), named for the project, so you can import them together in
  another project with Hoard for Unity's **Import set**.
- **Fixed: What it needs could show what it said before your downloads changed**, until Hoard was restarted: what
  it had worked out was kept by where the list of downloads was in memory, which a new list can be given.

## 4.0.3

- **What it needs no longer names other products.** Telling the product another one really needs (an outfit's base
  avatar) from files creators share and reuse across their products wasn't reliable enough, so for now it lists the
  shaders and tools a product uses, and says when it also uses files from other products, without naming them. Hoard
  for Unity's warning before importing lists the shaders and tools only, and **Import set** imports a set in name
  order.

## 4.0.2

- **What it needs names fewer products that aren't needs.** Products that only carry files many of your products
  share (a creator's free extras, each with the same files), or a few files of another product by the same creator
  (most often their own textures or materials used again), are counted with what Hoard doesn't know instead of being
  listed. Hoard for Unity's warning before importing follows.
- **The box for naming a set** (New set, Rename set) has Hoard's look rather than the browser's own grey box.

## 4.0.1

- **New set, in Select.** Making a set of the products you've selected was the last choice in the **Choose a set**
  list, easy to miss. **Select** now has a **New set** button of its own; **Add to set** shows once you have sets.
- **The set list in a product's details** looks like Hoard's other lists, at the height of **Add** beside it.
- **Fixed: a task's progress jumped back to the top with every new line**, in Tasks. It stays where you've scrolled
  to, and while you're at the end it follows the newest lines.
- **Hoard for Unity 0.8.1** leaves Poiyomi's `OptimizedShaders` folders out of how much of a product is in a
  project, and works that out again only when a change in the project can alter it.

## 4.0.0

- **Look inside a download.** In Downloads, each `.unitypackage` and `.zip` in a product's files has **Look inside**:
  every file a Unity package holds, in its folders, with its size and the preview picture Unity keeps for it, and
  **Search in it** to find one wherever it is. A `.zip` lists its files, and what each Unity package in it holds.
  Nothing is extracted or imported, and a second look is instant.
- **Hoard for Unity 0.8: packages that came in a .zip.** Many products, on Booth especially, come as a `.zip` with
  the `.unitypackage` inside. Hoard for Unity now lists each such package under its `.zip`, counts it towards
  **In this project**, and **Import** unpacks just that package (into the project's `Library` folder, checked as it's
  unpacked) and opens Unity's import dialog as usual.
- **What it needs.** A product's details in Downloads list what its packages use that isn't in them: shaders and
  tools (lilToon, Poiyomi Toon with the version its materials were made with, Modular Avatar, VRCFury, NDMF, Avatar
  Optimizer, the VRChat SDK) with **Get it**, other products you've downloaded, such as the base avatar an outfit is
  made for, with **View**, and a count of anything else. Hoard reads each package once, in the background while
  nothing else is running: the IDs its materials and prefabs name, less its own, are what it needs from elsewhere.
  It knows the tools' IDs from their own published releases. Hoard for Unity 0.8 says what's missing from the
  project, and asks before importing without it.
- **Backup and restore.** **Make a backup** (in Settings) saves what you've set up in one file, in Documents ›
  Hoard backups: your settings, tags, sets, archive choices and library list (without its download links), and
  your hidden items with their PIN while they're unlocked. Never your sign-ins, keys or downloads. **Restore a
  backup...** checks everything in it as Settings would, saves how things are now first so you can go back, and
  puts it in place: on a new computer, sign in to your stores and copy your downloads folder, and the rest is back.
- **Sets.** Group products you use together, such as an avatar, its outfits and hair, and the shaders they need: in
  Downloads, **Sets** in the sidebar (**New set**), **Add to set** for the products you've selected, or a product's
  details. Choose a set to see just its products. In Hoard for Unity 0.8, the **Sets** pill shows one, and **Import
  set** imports its packages one after another through Unity's import dialog, what's needed first (an outfit's
  avatar before the outfit), leaving out packages already all in the project and saying which tools it still needs.
- **Previous versions.** When an update replaces a file, the old one is kept in `_Previous versions` in the product's
  folder, and a product's details in Downloads list it with **Restore**, which puts it back (and keeps the one it
  replaces, so you can change your mind). Hoard keeps the last one of each file; choose none, or up to 5, in
  Settings (**Previous versions**). Deleting a product's downloaded files deletes them too, and moving it takes
  them along.
- **Easier to get around.**
  - A product's picture in its details is shorter, so its name and buttons show without scrolling; click it to
    see it full size.
  - In Downloads, a product's files come straight after what you can do with them.
  - Settings has a row of its parts at the top (Folders, Stores, Downloading, Look, Sign-ins, Updates, Backup,
    Troubleshooting), to jump to one.
  - A longer message stays up long enough to read.
- **Fixed: Japanese and Korean were missing from the portable download** (`Hoard-<version>.zip`, for macOS and Linux
  without the installer) since 3.3.0, so it was always in English. Every build is now checked for all of Hoard's files.

## 3.3.2

- **Notifications are in Hoard's language.** When the routine check finds something while Hoard runs in the
  background, the notification from your system is in Japanese or Korean too, not only English.
- **Fixed: in Japanese and Korean, a message Hoard has no translation for could come out half translated**, with
  words swapped for marks ("All 12 files / 3 downloads…"). It now stays whole, in English, until it's translated.
- **Fixed: products with no name to go by** (one that's only marks, such as "★★") **stacked into one tile** with
  every other such product by the same creator.
- **"1 file", not "1 files"**, when moving a product, rescanning or adding to Local.
- **The links to Hoard's website** (in the READMEs, the Hoard for Unity README and the site's own link previews) go
  to https://hoard.furryup.link/ directly; the old address forwarded without HTTPS.

## 3.3.1

- **Fixed: in Japanese and Korean, the Stores panel said how your sign-ins are kept in English** ("encrypted by
  your Windows account", or your Mac's Keychain, Linux keyring or folder), in the middle of the translated
  sentence. It's translated now.

## 3.3.0

- **Hoard in Japanese and Korean (日本語, 한국어).** Settings, Appearance has a new **Language** choice: **Match my
  computer** (the language your system or browser asks for, English if it's neither), **English**, **日本語** or
  **한국어**. Both pages, Settings, the panels and dialogs, and Hoard's own messages on the page are translated.
  Product names, creators, tags and files stay as they are. Korean uses Malgun Gothic, Apple SD Gothic Neo or Noto
  Sans KR when you have them, and breaks lines between words. The translations were made with AI help, and
  Hoard says so beside the Language setting and in setup: if something reads oddly, there's a new **Translation
  fix** issue form for telling us. The task log, Hoard for Unity and the website are still in English for now.
- **The setup assistant starts by asking your language**, with the question written in all three, so you can
  set Hoard up in yours from the first screen.
- **The README in Japanese and Korean** ([README.ja.md](README.ja.md), [README.ko.md](README.ko.md)), linked from
  the top of the English one.
- **Fixed: Updates, in Downloads, showed "undefined"** when nothing needed updating. It says **Nothing to update**.

## 3.2.0

- **Themes, and Light or Dark.** Settings has a new **Appearance** section: choose **Match my computer**, **Light**
  or **Dark**, and one of ten themes, each with a light and a dark version: **Hoard** (as before), **Dragonfire**,
  **Frost Cave**, **Geode**, **Mossy Ruins**, **Synthwave**, **Sakura**, **Midnight & Paper** (true black for OLED
  screens, and white), **High contrast** and **Spooky Hoard**. The pages open in your theme from the first moment.
  Every theme keeps text easy to read, at the same contrast as Hoard's own colours. Where a theme's accent is close
  to a store's colour, that store's colour shifts a little so the two can't be mistaken for each other.
- **Text on gold buttons is darker in the light theme**, so **Sync**, **Download** and the like are easier to read.
  Warnings in the light theme are a little darker too.

## 3.1.1

- **The logo glows while an update to Hoard is waiting**, and gives a little shake now and then. Choose it to open
  Updates in Settings. With reduced motion (Settings, or your system's), it only glows.
- **There are a few things to find in Hoard.**
- **Fixed: a stacked tile with a tall picture grew to the picture's height** instead of staying square.

## 3.1.0

- **Disk space, in Downloads.** A new view lists your downloads biggest first, with how much they take, and two
  ways to narrow it down:
  - **Same file kept twice**: files you have more than once, in two products (a bundle and the product also sold
    on its own, the same package bought from two stores) or in two library folders, with how much you'd free.
    Open one to see where else its files are. It's worked out from the fingerprints Hoard's download check
    already keeps, so it reads nothing; files the check hasn't seen yet are counted, with **Check now**.
  - **Not in any Unity project**: downloads none of your projects use (as Hoard for Unity reports them).
  Choose **Select** to move several to another library folder, archive them, or delete their downloaded files.
- **Select in Downloads can archive, and delete downloaded files, for several at once**, in any view.
- **A notification when the routine check finds something.** With Hoard open in the background, your system
  tells you how many new products and updates the routine check found (never their names), once: the same again
  isn't news. Turn it off in Settings, under **Routine check**. On Linux it needs `notify-send` or `gdbus`; the
  Flatpak asks to talk to the notification service for it.
- **Copies on two stores stack.** A product you have on two stores is one tile now, in the Library and in
  Downloads (which stacks copies too, with **Stack copies** beside Sort): by the same name and creator, or, when a
  creator's shops have different names, by the same name and a picture that looks the same, though each store
  saved it its own way. The page works out how pictures look once, and Hoard keeps it (`picture-looks.json`).
  Pictures several creators use stack names that are nearly the same, too. Names still need the same numbers and
  (variants), so "Hair Pack 1" and "Hair Pack (Pink)" stay apart.
- **The setup assistant asks what closing Hoard's window does**: keep Hoard running, minimized to the taskbar
  (the Dock on a Mac), or quit it. It's the same choice as **Closing Hoard** in Settings.
- **Hoard for Unity 0.6.0**: right-click files in the Project window and choose **Hoard › Which Product Is This
  From?**, and products in your project with a newer download are marked, to import the update. See its
  changelog.

## 3.0.3

- **Fixed: in Hoard's window, Settings' Add a folder... filled the whole row**, pushing the box for a folder's path
  and its **Add** button out of the panel (a sliver of them showed at the edge). It's as wide as its label now, with
  the box and **Add** beside it. **Install update**, in Settings' Updates, had the same problem when an update was
  waiting.

## 3.0.2

- **Downloads only shows the store tabs you have something in.** A store with nothing downloaded in the view
  you're in has no tab, as in the Library; Local's tab still shows when you open Local with nothing in it yet.
- **The store tabs in Downloads show how many things are in each**, as the Library's tabs do.
- **Downloads can unlock your hidden items.** Choosing **Hidden** in Downloads asks for your PIN there, as the
  Library does, instead of sending you to the Library first; **Lock now** locks them again from Downloads too.
  Setting, changing and resetting the PIN stay in the Library.
- **Sync is the last button in the header on both pages.** In Downloads, **Download new** sat after the gold
  **Sync**; it's now before it, so Sync is in the same place on every page.
- **Projects' Credits dropdown looks like the others**: the same arrow, height and text size as Sort and the
  dropdowns in Settings, instead of the system's own.
- **Settings and Add to Local start with the same size of text as Stores and Tags.**

## 3.0.1

- **Fixed: the store tabs' counts went to 0 after a while.** The tabs (Everything, Booth, Gumroad...) count what's
  in the view you're in: the Library, Archive, Removed or Hidden. They were only redrawn when your library was read
  again, so if that happened while you were looking at another view (when a routine check or a task finished,
  say), they kept counting that view: every tab read 0 back in the Library, while the heading still said how many
  things you have. They now follow the view you're in.

## 3.0.0

Hoard 3.0 is the biggest update since Hoard began. It's an app on **Windows, macOS and Linux** now, with a new look
built around your stores' colours. Signing in works with Google, Discord or X. Downloads queue up, retry
themselves, show their speed and time left, and can't hang; you choose what downloads, down to each file, and any
task can be force stopped. One routine check keeps your library up to date and asks before downloading anything.
And Hoard can keep working in the background while its window is closed.

Coming from 2.8.4, everything carries over by itself: your library, tags, sign-ins, settings and downloads. See
**Upgrading from 2.8** at the end.

### Hoard on every computer

- **Hoard for macOS.** `Hoard-3.0.0-macos-apple-silicon.pkg` (M-series Macs) and `Hoard-3.0.0-macos-intel.pkg`
  install **Hoard** in Applications, opening in its own window like the Windows app. macOS 11 or newer. They
  aren't signed by Apple yet, so macOS won't open them at first: choose **Done**, then **System Settings ›
  Privacy & Security › Open Anyway**.
- **Hoard for Linux, as a Flatpak.** `Hoard-3.0.0-linux-x86_64.flatpak` installs from your software centre or with
  `flatpak install --user`, on the GNOME runtime from Flathub. Its sandbox allows the network, its window, your
  keyring (for sign-ins) and your home folder and drives (for your downloads), and nothing else. It uses the same
  `~/.local/share/Hoard` as Hoard run from source, so your library carries over and Hoard for Unity finds it.
- **Updates say which file to get.** On the Mac and in the Flatpak, **Settings › Updates** names the new version's
  package for your computer. The Windows app still updates itself.
- **Betas, for testers.** Betas of the next version now come out here, as pre-releases ("Hoard 3.1.0 beta 1").
  Turn on **Get beta updates** in **Settings › Updates** to be offered each one, and the finished version when
  it's out. Everyone else only ever sees releases.
- **Hoard always installs into `%LOCALAPPDATA%\Programs\Hoard` on Windows** (issue #21): a folder only your account
  can change, which Hoard's sign-in protection counts on. A Hoard installed somewhere else by an older setup moves
  there when it updates; you can delete the old folder afterwards.

### Signing in, your way

- **Sign in with Google, Discord or X** (issue #21). Those sign-in services refuse a browser that a program is
  driving, which Hoard's sign-in window was. Now signing in opens your chosen browser as itself (Edge, Chrome or
  Hoard's own) on that store's own sign-in folder, so you sign in however you normally do: a password, a passkey,
  or Google, Discord or X. Close the window when you're done (on a Mac, quit the browser with Command-Q), and
  Hoard reads the store as before. Your sign-in is saved and protected exactly as it was. A link from a sign-in
  email still opens in that window when you paste it into Hoard. If you need the old window,
  `"automated_sign_in": true` in `config.json` brings it back.
- **Signing in installs Hoard's browser if it needs to,** showing its progress, then opens the sign-in window.
  Signing in to Payhip before you've added your shops says it's done, and to add them (a shop's address is in your
  purchase email) or import their saved pages.
- **Save a whole Payhip shop in one go.** Importing Payhip meant saving every page of every shop's library by
  hand. The **Save for Hoard** bookmark (in Stores, under Import saved pages: drag it to your browser's bookmarks
  bar) reads every page of a shop's library in your usual browser, as you, and saves them as one file to import.
  It reads only that shop's own library pages, and sends nothing anywhere. Run it on each shop, then import the
  files together.
- **Sign-ins on a Mac work in the background too.** Store reads now use the same full Chromium as the sign-in
  window, so they can read sign-ins that the Keychain protects.
- **Setup is sturdier.** On Windows, a browser holding its sign-ins open no longer makes the setup assistant's
  status fail, and the Library takes over the store counts if you close the assistant while signing in.
  Settings, sign-in messages, logs and support reports all say which browser Hoard is really using, including when
  it falls back to its own.
- **The first setup goes through to the end** (issue #21). The first time Hoard opens, the setup assistant can't be
  skipped or closed half-way: a step that isn't done yet keeps you on it (Hoard's browser not installed, say, or
  no store picked), and going on without signing in to any store, or without a Payhip shop, asks first. Run again
  from Settings, it can still be left at any step.

### A new look

- **Folder tabs and the glow.** The store tabs are folder tabs: the one you're looking at is raised, and the page
  glows up from the bottom in its store's colour. On **Everything**, the colours of the stores you use drift
  slowly through the glow (and stay still when you ask your system for less motion).
- **One panel for Tags, Stores, Settings and Tasks** (issue #84). Each opens in a panel over the middle of the
  page, one at a time: choosing another swaps it in, and the buttons along the top stay in reach. **×**, Escape or
  a click on the page around it closes it.
- **Browse for folders.** Choosing the downloads folder (in setup and Settings) and adding your own packages have a
  **Browse** button that opens your system's own folder or file picker, instead of typing a full path.
- **Stores offers Sign in or Sign out, whichever applies,** instead of both for every store, and the panels use more
  of the window's width.
- **Panels work from the keyboard.** A panel takes the keyboard when it opens, Tab goes round inside it instead of
  wandering through the dimmed page, and closing it hands the keyboard back to the button you opened it with.
- **Questions in Hoard's own dialog.** "Delete its downloaded files too?" and the like ask in a dialog that matches
  the rest of Hoard, with buttons that say what they do, instead of the browser's plain pop-up.
- **Store tabs stay in sight.** In a smaller window, or at a larger text size, Sort and the tile size go up a row
  of their own instead of covering the later store tabs. In a very narrow window the tabs scroll, and fade at the
  edge where there are more.
- **Local is a place of its own** in the top bar: choosing it highlights Local, not Downloads.
- **Easier to read in the light theme:** gold links and buttons are a darker gold, at least 4.5:1 against the
  background.
- **The download panel sits beside an asset's details** (issue #85) instead of over them, so you can keep using
  them while it shows. In a narrow window the details end above it.
- **Settings save as you change them.** There's no **Save** button any more: a box or a list is saved straight
  away, and a folder or the Payhip shops when you leave the field. While a job runs, only the settings it depends
  on (where files go, the browser, the stores and the Payhip shops) wait for it to finish.
- **A sidebar that folds.** **Hide filters** folds it to a thin strip, and each section (your tags, suggestions,
  Show, creators) folds by its heading. Hoard remembers both.
- **Tasks**, next to Library and Downloads, shows what's running with its progress, what's waiting, and what
  finished: how it went, how long it took, any problems, and its full progress. It keeps the last 60, between
  runs too.
- **A splash while your library opens,** with the Hoard logo and "Opening your hoard", so the page never shows
  half-loaded. It doesn't animate when you ask for less motion.
- **The window remembers its size and place,** and whether it was maximised. A window that would open off-screen
  comes back to the middle.
- **Large text fits.** With **Largest** text, panels sized to the window no longer run off its edge: Settings,
  Stores, the sidebar, details, the selection bar, dialogs, the setup card and the download panel.
- Sort, tile size and what's running sit up beside the tabs, out of the way.
- **Buttons line up.** Every button is one of two heights, gold and plain alike, with its text centred; the bar's
  buttons stay on one row with the search box down to narrower windows; tickboxes are gold everywhere.
- **What's new, in Hoard.** **Settings › Updates › What's new in Hoard** shows every change, version by version,
  with the version you're running marked; betas too when you tick **Include beta updates**.

### Accessibility

- **Store colours you can tell apart** (issue #112). Settings, under **Accessibility**, has **Store colours**:
  **Standard**, **Easier to tell apart (colour blindness)**, a set chosen to stay distinct with the common kinds of
  colour blindness and clear on light and dark backgrounds, or **My own**, a colour you pick for each store.
- **The glow can be turned off** (issue #112): untick **Coloured glow behind the page** for a plain background.

### Your library

- **See what you've downloaded.** Downloaded products have a small download mark on their pictures (with a label
  for screen readers), and **Downloaded** under **Show** filters to **Downloaded** or **Not downloaded yet**, with
  live counts.
- **New, and Recently added** (issue #18). Anything that appears in your library after a refresh has a **New**
  badge for a week (change it in Settings, under **New in your library**: a day to a month, or never), and **New**
  under **Show** filters to them. **Recently added** sorts the newest first. What was already there when Hoard
  first read a store isn't counted as new.
- **Check for updates to what you've downloaded.** In Downloads, **Check for updates** (under **Updates**) reads
  your stores without downloading anything and lists every download whose store has newer files: files the
  creator added or changed since you downloaded it. **Update all**, or **Update** one from its details, which can
  also check just that one. In the Library, such products say **Update available**.
- **Downloads has Archive, Removed and Hidden views,** with the sidebar's counts following the view you're in.
- **Payhip products are credited to the right creator** (issue #25). If you sell on Payhip too, your own shop's
  library page lists everything you've bought anywhere on Payhip, without saying who made each one, and Hoard
  credited them all to you. Now they show as **Unknown creator**, and a product a shop's page lists from a
  different shop is credited to the shop it's from. Products from shops at `payhip.com/<name>` keep their creator and link even when your own
  shop is at payhip.com too (issue #97).
- While your hidden library is locked, hidden products' names stay out of job progress and the Tasks list, and
  locking it closes any hidden product's details you had open.
- **Remove a download completely** (issue #81). Removing something you've downloaded asks whether to delete its
  downloaded files too, so it no longer lingers in Downloads. **Delete downloaded files** is in every download's
  details, in the Library and in Downloads, and for a selection: a product still in your library stays there, to
  download again. Only the files Hoard downloaded go; anything of your own in the folder stays.
- **Local: your own packages** (issue #80). Packages you make, to move textures and materials between projects or
  to hand to commissioners, live beside what you bought: **Add your own** takes a folder or file on this computer,
  with who it's for. You choose each time whether Hoard copies it in (checked like a download) or lists it where
  it is (never written to; **Rescan** picks up changes). Tagged, searched and imported into Unity like the rest.
- **Add a folder of folders to Local** (issue #109). In **Add your own**, **Folders inside it** makes each folder
  one, two or three levels down a package of its own, named for its folder; from two levels down, the folder above
  is who made it. Hoard lists what it would add first, and adding the same folder again only adds what's new.
- **Clearer buttons in an item's details** (issue #108). There's one thing to do, in gold: **Download** when you
  don't have a copy yet, **Show in Downloads** when you do (with **See the update** when there's one), or **Open on
  Payhip** for Payhip's. The store's own pages are named for the store (**Open on Gumroad**, **Store page**), and
  **Archive**, **Hide** and **Remove** sit under **Organise**.
- **Copies stack** (issue #111). Copies of the same product on one store (bought more than once, or in several
  versions) show as one tile marked ×3, say. Hoard knows them by their picture: the same image, byte for byte, not
  the same name, so "Hair Pack 1" and "Hair Pack 2" stay apart. A picture several creators share (a store's default
  banner) stacks nothing. Choose a stack to see every copy. Untick **Stack copies**, beside **Sort**, to show each
  on its own.
- **Projects** (issue #86). Every Unity project you open Hoard's window in (Hoard for Unity 0.4.0) shows up under
  **Projects**: each product it uses, all of it or part, which have updates waiting, and its credits list (the
  same one the Unity window makes, with your changes there), ready to copy in any style. Downloads says which
  projects use each product.

### Downloads you can leave running

- **Choose what downloads** (issue #107). **Download new**, **Download everything new**, a store's **Download** and
  **Update all** first list what they'd get: what's in your library with nothing on disk yet, and the updates the
  last check found. Untick anything you don't want this time. Where Hoard knows a product's files before
  downloading (an update's new and changed files, and a Booth product's files), **Choose files** lets you untick
  them one by one. Only the stores switched on in Settings are included.
- **Always skip** (issue #107) leaves a product out of every download and sync, automatic ones included, until you
  choose **Stop skipping**. Choosing it by name still downloads it.
- **Download several at once** (issue #106): select products in the Library and choose **Download**. They download
  as one job, across stores.
- **Jobs wait their turn** (issue #49). Start a sync, download, refresh or sign-in while something is running, and
  it joins the queue instead of being refused with "Hoard is busy". So does taking something out of Local,
  rescanning it, or deleting a removed product's downloaded files. Take one off the queue in Tasks.
- **Failed downloads are tried again** (issue #19): twice, after a short wait, before they count as failed (change
  it in Settings, under **Failed downloads**). A store saying a file isn't there, or isn't yours, isn't retried.
- **Progress, speed and time left.** While a file downloads, the download panel and Tasks show a progress bar, how
  much has come in of how much, how fast it's coming, and how long is left. (Files that come through the browser,
  from Jinxxy and sometimes Booth, show how much and how fast; the browser doesn't say how big they are.)
- **Nothing can hang a sync any more:**
  - A download that stops coming in, without the store hanging up, is given up on after 2 minutes and tried
    again, whichever way it comes.
  - When a store's browser closes by itself part way through (Jinxxy, or Booth through the browser), Hoard opens
    it again and carries on. Before, every product after it failed at once: 258 in one sync. If it keeps closing,
    the rest of that store waits for next time, with one message saying so.
  - A browser that stops answering is ended 20 seconds after you choose **Stop**, so the job finishes. A job with
    no progress for 5 minutes says so, and the log notes where it was waiting.
- **Stop is quick and sure:** it works part way through a file, within a few seconds, and always reaches the
  download it's meant to end.
- **Force stop, for any task.** The running task in **Tasks** has **Force stop** beside it, whatever it is: a
  refresh, a sign-in, installing the browser, as well as downloads and syncs. It closes the store's browser (or the
  sign-in window, or the browser download) at once, so the task ends straight away. What finished is kept, and a
  file part way through resumes next time where it can. It asks first.
- **Your tasks go first** (issue #110). Start something while an automatic one runs and it stops safely to make way
  (Tasks says so), then carries on after yours.
- **Jinxxy files download straight from Jinxxy,** with your sign-in, the way Booth's do, so a download that's
  interrupted picks up where it stopped and progress shows its size and speed. If Jinxxy turns that away, Hoard
  downloads through the browser instead.
- **A resumed download is never joined onto a different file:** if the creator uploaded a new file under the same
  name since, it starts again from the beginning.
- **One product goes straight to its download.** **Download a copy** (Library) and **Update** (Downloads) open just
  that product's page on Jinxxy, and just that purchase's download page on Gumroad, instead of reading through
  the whole store to find it.
- **Booth's free items download.** Booth lists them without their files, so Hoard now opens each one's page and
  downloads from its buttons.
- **Gumroad products that are only pictures download.** Some download pages have no files, just pictures in the
  page (a set of PNG textures, say). Hoard saves those into a **Page images** folder, in page order.
- **Jinxxy downloads into OneDrive work:** OneDrive's cloud files are no longer mistaken for shortcuts.
- **A download you delete completely leaves Downloads** on the next rescan and can be downloaded again. One with
  only some files missing stays, marked.
- Removing a browser store's sign-in folder while Hoard is closed clears that store's list from the Library at the
  next start, without touching your downloads or imported pages.
- **Make an editable copy** (issue #82). Want to change a texture? Open a download and make an editable copy: its
  files go to a folder of their own (**Hoard Edits**, beside your downloads), which Hoard never checks or replaces,
  so a sync can't undo your edits. Only files that still match what Hoard downloaded are copied, and a read-me in
  the copy says what it is.
- **Library folders on other drives.** When your downloads drive fills up, add a folder on another drive (an
  external disk, say) in Settings, under **Library folders**: **Add a folder…** picks it and adds it. Hoard reads
  it as part of your library, and Downloads gives each folder a tab of its own, with how many downloads it holds.
  Downloads, Hoard for Unity, the routine checks and syncing all cover it. New downloads still go to your downloads
  folder, and a product already in another folder is updated where it is. To move a product, open its details and
  choose **Move here** (or select several and move them together): Hoard copies its files, checks every one, and only then deletes them where they were. When
  a folder's drive isn't connected, its products are left alone, not downloaded again; removing a folder in
  Settings only stops Hoard reading it.
- **One routine check, which asks before downloading** (issues #83 and #113). Every 6 or 12 hours, once a day, a
  week or a month (or off, until you choose), while Hoard is open it reads your stores (not Payhip), checks your
  downloads are there and unchanged (by size and SHA-256 fingerprint, reading only files that changed since the last
  check), and checks for updates. When it finds something new, it asks: **Choose what to download** shows the list
  **Download new** does, or **Not now**. It never downloads by itself. If you'd turned on **Sync automatically**,
  it keeps that timing. Downloads shows when your downloads were last checked and what was found, with **Check
  now**; Tasks names any changed or missing files.

### Working in the background, and closing safely

- **Closing the window minimizes Hoard to the taskbar** (the Dock on a Mac), and downloads, syncs and automatic
  syncs carry on; click it there to bring the window back. **Quit Hoard** in Settings stops it. It's on unless you
  turn it off in Settings, and then the close button quits.
- **Quitting while Hoard is working asks first:** **Stop it, then close** (Hoard closes once what's running has
  stopped), **Minimize, and keep working**, or **Close now**, which ends everything at once. Before, closing
  gave a download 5 seconds to stop.

### Logs and support reports

- **A log for each time Hoard starts,** kept for 30 days (and the newest 10 however old), instead of one log that
  grew for ever. **Open logs folder**, in Settings under Troubleshooting, shows them, and a support report
  includes this run's log and the one before.
- **Support reports give away even less.** Product and creator names in the summary at the end of a sync are now
  hidden like the rest; Windows paths written with doubled separators and downloaded file names in progress lines
  are replaced too, with the same placeholder everywhere in the report. A name with "secret" or "token" in it is
  no longer mangled as if it were a password. `PRIVACY.md` says where reports really go: `Hoard\Support Reports`
  in your Documents folder.

### Security

- **The September 2026 code-scanning findings are fixed.** None is known to have been exploitable (Hoard's server
  already needed each run's own access key, and imported pages were already opened with scripts off), but every
  guard is now one the scanner can follow, with a test for each:
  - Imported store pages are cleaned with an HTML parser instead of patterns, so no way of writing a script tag or
    an event handler slips through, and a `<style>` inside an SVG can't carry markup.
  - The pages' Content-Security-Policy hashes are found the same way.
  - Pictures from your downloads folder are served only from checked paths inside it, as a fixed list of types;
    fonts only from Hoard's own.
  - No response header can carry a line break.
  - Jinxxy links are recognised by their address's host, over https, not by "jinxxy.com" appearing anywhere in
    it.
  - Support reports hide names without patterns that could take very long on an unusual line.
- **Safer releases.** Every file on a release is built on GitHub from this project's code, with signed build
  provenance and a checksum file, and is scanned by VirusTotal before the release is published. The release notes
  link each file's report.
- **Signed for Windows.** `Hoard.exe`, `hoard-cli.exe` and the installer are code-signed, so Windows and Defender
  know they're Hoard's. See `CODE_SIGNING.md`.

### Fixed

- **Store pictures didn't load in the Mac app** (2.10, issue #93): every tile showed its initials. The app's Python looked
  for the system's trusted certificates where they were on the computer that built it, so every picture's secure
  connection failed, without a word. Hoard now always trusts the same certificate bundle its downloads use, still
  checking every certificate, and notes in its log, once, why a picture couldn't be fetched. The build's own check
  of each app now makes sure it has certificates to trust, and on a Mac that its window's parts are there.
- **The Library no longer asks your keyring on every load.** Whether there's an itch.io key, and how sign-ins are
  protected, were looked up each time the page loaded: on Linux that started gdbus and secret-tool every time,
  on a Mac the Keychain's security tool, and a locked keyring could ask to be unlocked again and again. Hoard now
  remembers the answers, and updates them when you add or remove the key.
- **Command-Q quits Hoard on a Mac** (and Quit in its menu or the Dock), asking first only while something is
  running. It went through the same step as the window's close button, so with the window going to the Dock on
  close, Hoard couldn't be quit that way.
- Downloads' tiles no longer crowd the heading above them, which they cut into when no filter was chosen.
- **A sync that read none of your stores said Done,** in green. It now fails and says which stores it couldn't read
  (each store's row in Stores says why), and doesn't try to download. A sync that read only some is **Partly done**,
  and so is a download where some files failed.
- The download panel could cover the last tiles. The page now has room to scroll them clear of it, and after a job
  that went well it closes by itself a few seconds later (Tasks keeps the result).
- The top bar could stay two rows tall after the window was made wider again, and differed between Library and
  Downloads. It now fits its contents, and is laid out the same on both pages.
- The setup assistant ticked every store, so someone who'd never used Payhip was asked for Payhip shops. The first
  time, only the stores you already have items from are ticked.
- A library with many products of the same name (on different stores or by different creators) was slow to open:
  finding each product's copies on other stores took time that grew with the square of how many shared the name.
  It's now worked out once per store.
- Your own folders listed where they are now have a picture: a copy of one of their images, kept in Hoard's
  `Local` folder (made again on **Rescan**).
- Sign-ins kept on another drive (`advanced_signin_location`) that wasn't plugged in when Hoard started made every
  store's list vanish, as if you'd signed out. Hoard now leaves the lists alone when that whole folder is missing.
- "Hoard is busy" just after starting: checking the catalog's seal no longer holds up the first thing you choose.
- The store tabs no longer make the page bounce as the pointer moves along them.
- The pages' scripts run in strict mode again.
- A PIN test could fail when its digits happened to appear inside a random hash.
- **One itch.io project's revoked download key** no longer counts as your API key being refused, which stopped every
  itch.io download and asked you to sign in again.
- **Booth:** one dropped connection no longer sends every later file through the browser (the file resumes
  instead), and a new file in a product you have counts as new, not updated.
- **Jinxxy:** pictures several products share are kept instead of being deleted (and downloaded again) every sync,
  and a file whose button moves on the page is still the file downloaded.
- A product both hidden and removed stays hidden while the hidden library is locked; reading your Jinxxy inventory
  only follows Jinxxy's own pages.
- Adding a folder with your downloads folder inside it (your whole Documents folder, say) to Local is refused, and
  one file name your system can't take no longer stops a copy part way.
- A Gumroad product downloaded from the Library gets its picture; removing one product no longer deletes a picture
  another uses.
- Requests Hoard can't make sense of get a clear error instead of a dropped connection, and the pages run faster:
  your hidden, archived and removed choices are read once until they change.

### Hoard for Unity 0.3.0 to 0.5.2

Released alongside, through VCC (Hoard's listing:
https://soloflighter1010.github.io/Hoard-Asset-Manager/index.json):

- **Create Credits List** (issues #51 and #79). The **Create Credits List** button lists the creators of the
  Hoard assets fully in your project, ready to paste where you share your avatar or world: as a list with store
  links, as Markdown, or grouped by creator. Untick any you don't want credited and add others by hand; **Copy** or **Save as...**. Your changes travel with
  the project.
- **Animated pictures play** in the list and the details. Unity can't read GIFs, so the window decodes them itself.
- **A picture for more products:** when a product's saved picture is a kind Unity can't show (WebP or AVIF), the
  window uses one of the product's own images instead.
- **Your own packages** from Hoard's Local are listed and imported, with who they're for (0.4.0).
- **Projects in Hoard** (issue #86): the window tells Hoard what each project uses (0.4.0).
- **Library folders on other drives**: products kept in another of Hoard's library folders are listed and
  imported like any other (0.5.0).
- **Only what's in Assets counts as in your project** (issue #114, 0.5.1): a package's own copy of something VCC
  installs under `Packages/` (Poiyomi, VRCFury, the VRChat SDK) no longer makes a product look imported, and only
  files count, not the folders a creator's products share (0.5.2).
- **Nothing is cut off in a narrow window** (0.5.1): long names end in "…", and the toolbar's buttons move to a
  second row instead of off its edge.
- **Importing a package with scripts is remembered** (0.5.2), a damaged `imports.json` is kept aside rather than
  written over, a library folder that's a whole drive works, and "Checking packages" no longer gets stuck.

### A website, and thanks

- **Hoard has a website:** https://soloflighter1010.github.io/Hoard-Asset-Manager/ with downloads for your
  computer, Hoard for Unity, and a **What's new** page that follows this changelog. VCC's listing address hasn't
  changed.
- **Thank you to the testers** who tried every beta of 3.0 on their own libraries and told us what broke:
  puzzlella, dx_nacca, kyrmeso, xionite02, vixendavali, djfin, loafevr, doctorlucymoth, surfur, hallowokin,
  cheapthrill, petra.synth and xkittygoddessx.

### Upgrading from 2.8

- **On Windows,** update from **Settings › Updates** as usual, or install `Hoard-Setup-3.0.0.exe` over your copy.
  If your Hoard was installed somewhere other than `%LOCALAPPDATA%\Programs\Hoard`, the update installs it there;
  you can delete the old folder afterwards. Your settings, library, sign-ins and downloads stay where they are.
- **Settings has no Save button:** changes save as you make them.
- **Logs:** each start of Hoard has its own log now. Use **Open logs folder** in Settings to find them.
- **Payhip sellers:** after your next refresh, products bought from other creators show as **Unknown creator**
  instead of your own shop's name.
- **Signing in with Google, Discord or X:** sign in to that store again, choosing it on the store's own sign-in
  page.

## 2.11.1

- **Fixed: Payhip products bought from other creators were credited to you** (issue #25). If you sell on Payhip
  too, your own shop's library page lists everything you've bought on Payhip, from every shop, and doesn't say
  who made each one. Hoard credited them all to the shop whose page it was: yours. Now they show as Unknown
  creator. And a product another shop's library page lists from a different shop is now credited to the shop it's
  from (its link says which), not to the shop whose page it was.
- **The release's VirusTotal check no longer looks stuck.** It waited for each file's scan in turn, without a word,
  which with several new files could run for most of an hour. Now it sends every file first, waits for all the
  scans together, and says how they're getting on. It gives up after 40 minutes, naming the files still being
  scanned, and running it again picks up where VirusTotal got to.

## 2.11.0

Sign in with Google, Discord or X.

- **Sign in with Google, Discord or X works** (issue #21). Google and the others refuse to sign in from a browser
  a program is driving, which Hoard's sign-in window was. Now signing in opens your chosen browser as itself (Edge,
  Chrome or Hoard's own), on that store's own sign-in folder, so you can sign in however you normally do. Close the
  window when you're done (on a Mac, quit the browser with Command-Q) and Hoard reads the store, as before. Your
  sign-in is saved and protected exactly as it was. A link from a sign-in email still opens in that window when
  you paste it into Hoard. `"automated_sign_in": true` in `config.json` brings back the old window if you need it.
- **Fixed: Stop could miss the download it was meant to end.** Stop was acted on by whichever part of Hoard wrote
  to the log next, which wasn't always the download. Only the download itself acts on it now.
- **Every release is scanned by VirusTotal before it's published.** The release notes link each file's report.

## 2.10.0

Hoard is now an app on macOS and Linux too: a package for the Mac, and a Flatpak for Linux, each opening in Hoard's
own window, like the Windows app.

- **Hoard for macOS.** `Hoard-2.10.0-macos-apple-silicon.pkg` (M-series Macs) and
  `Hoard-2.10.0-macos-intel.pkg` install **Hoard** in Applications. macOS 11 or newer. They aren't signed by
  Apple yet, so macOS won't open them at first: choose **Done**, then **System Settings › Privacy & Security ›
  Open Anyway**.
- **Hoard for Linux, as a Flatpak.** `Hoard-2.10.0-linux-x86_64.flatpak` installs from your software centre or
  with `flatpak install --user`, on the GNOME runtime from Flathub. Its sandbox allows the network, its window,
  your keyring (for sign-ins), and your home folder and drives (for your downloads folder), and nothing else. It
  uses the same `~/.local/share/Hoard` as Hoard run from source, so your library carries over and Hoard for
  Unity finds it. The manifest follows Flathub's rules, ready to submit there.
- **Updates say which file to get.** On the Mac and in the Flatpak, **Settings › Updates** names the new
  version's package for your computer (the Windows app still updates itself).
- Every file on a release has signed build provenance and a checksum file, and every pull request builds the
  Mac app and the Flatpak, with their self-tests, as a release would.

## 2.9.2

The downloader fix: a store browser that closes or stops answering no longer fails, or holds up, a whole sync.
Downloading one product goes straight to it. And Hoard can carry on in the background, and close safely while
it's working.

- **Fixed: a Jinxxy sync failed every product after the browser closed.** When Hoard's browser for a store
  closed by itself part way through (Jinxxy, or Booth through the browser), every product after it failed at once
  ("Target page, context or browser has been closed"): 258 of them in one sync. Now Hoard opens the browser again
  and tries that product once more, then carries on; if it keeps closing, the rest of that store is left for next
  time with one message saying so.
- **Fixed: a sync could stop moving, and Stop couldn't end it.** Some of what Hoard asks a store's browser has no
  time limit, so a browser that stopped answering held the job, and every job after it, until Hoard was closed.
  Now Stop ends such a browser after 20 seconds, so the job finishes; and a job with no progress for 5 minutes
  says so. Either way, Hoard's log notes where it was waiting, so the cause can be found.
- **Downloading one product goes straight to it.** **Download a copy** (Library) and **Update** (Downloads) used
  to read through the whole store to find the product: on Jinxxy, opening every item's page, one after another,
  until the name matched. Now they open just that item's page on Jinxxy, and just that purchase's download page on
  Gumroad. (Booth's files are only on its library pages, and itch.io is read through its API, as before.)
- **Keep Hoard running in the background.** A new setting, **Keep Hoard running when its window is closed**:
  closing the window hides it, and downloads, syncs and automatic syncs carry on. Open Hoard again to bring the
  window back; **Quit Hoard** in Settings stops it.
- **Fixed: Booth's free items weren't downloaded.** Booth lists your free downloads without their files ("no
  files listed in your library"); Hoard now opens each such item's page and downloads from its buttons there.
- **Fixed: a Gumroad product that is only pictures downloaded nothing.** Some download pages list no files: the
  product is pictures in the page itself (a set of PNG textures, say). Hoard now saves those into a **Page
  images** folder, in page order, each typed by what it is. Pictures beside real files (previews, instructions)
  still aren't downloaded.
- **A log for each time Hoard starts,** kept for 30 days (the newest 10 however old), instead of one log that
  every run added to. **Open logs folder** in Settings (Troubleshooting) opens where they are, and a support
  report includes this run's log and the one before.
- **Closing Hoard while it's working asks first:** **Stop it, then close** (Hoard closes once what's running has
  stopped), **Keep working in the background**, or **Close now**, which closes at once, ending any store browser,
  for when stopping takes too long. **Quit Hoard** in Settings asks the same. Before, closing gave a download 5
  seconds to stop.
- **The first setup goes through to the end (#21).** The first time Hoard opens, the setup assistant can't be
  skipped or closed; a step that isn't done yet (Hoard's browser not installed, no store picked) keeps you on it,
  and going on without signing in to any store, or without a Payhip shop, asks first. Run again from Settings, it
  can still be left at any step.
- **Hoard always installs into `%LOCALAPPDATA%\Programs\Hoard` (#21),** a folder only your account can change,
  which Hoard's sign-in protection counts on. The installer no longer offers another folder, and a Hoard installed
  elsewhere by an older setup is installed there when it updates (the old folder can then be deleted).

## 2.9.1

- **Fixed: the page bounced when the pointer went along the store tabs.** A tab rising under the pointer made the
  whole row of tabs taller, so everything below it moved down and back. Only the tab moves now.

## 2.9.0

Folder tabs, floating windows, and jobs that wait their turn; downloads that can't stall.

- **The store tabs are folder tabs:** the one you're looking at is raised, and the page glows up from the bottom in
  its store's colour. On **Everything**, the colours of the stores you're signed in to drift slowly through the
  glow (still, when motion is reduced). Sort, tile size and what's running moved up beside the tabs.
- **Tags, Stores and Settings are windows** that float over the page: move one by its title bar, resize it from
  its corner, keep several open side by side. A click elsewhere no longer closes them; **×** or Escape does
  (the one in front). Each opens where you left it.
- **Settings save as you change them.** No more **Save**: a box or a list is saved straight away, a folder or the
  Payhip shops when you leave the field. While a job runs, only where files go, the browser, the stores and the
  Payhip shops wait for it to finish; everything else changes at once.
- **The sidebar folds.** **Hide filters** folds it to a thin strip, and each section (your tags, suggestions,
  Show, creators) folds by its heading. Both are remembered.
- **Tasks** (next to Library and Downloads) shows what's running with its progress, what's waiting, and what
  finished, with how it went, how long it took, any problems and its full progress (the last 60, kept between
  runs).
- **Jobs wait their turn (#49).** Start a sync, download, refresh or sign-in while something is running, and it's
  queued instead of refused ("Hoard is busy"); it starts when its turn comes. Take one off the queue in Tasks.
- **Failed downloads are tried again (#19),** twice unless you choose otherwise in Settings (**Failed downloads**),
  after a short wait, before they count as failed. A store saying the file isn't there, or isn't yours, isn't
  tried again.
- **New, and Recently added (#18).** Something that appears in your library after a refresh has a **New** badge for
  a week (**New in your library** in Settings: a day to a month, or never), and **New** under **Show** filters to
  them. **Recently added** sorts the newest first. What was already there when Hoard first read a store isn't new.
- While your hidden library is locked, hidden products' names are left out of job progress and the Tasks list.
- **Downloads that stall no longer hang Hoard.** A file the store stopped sending part way through, without hanging
  up, used to wait for ever when it came through the browser (Jinxxy, and Booth when it turns direct downloads
  away): the download never finished, its item stayed busy, and every job after it waited, with **Stop** unable to
  reach it. Now a download with nothing new for 2 minutes is given up on and tried again, whichever way it comes.
- **Stop works part way through a file,** within a few seconds.
- **Download progress, speed and time left.** While a file downloads, the download panel and Tasks show it with a
  progress bar, how much has come in of how much, how fast it's coming (smoothed over the last few seconds) and
  how long is left. A file coming through the browser (Jinxxy, and Booth when it turns direct downloads away)
  shows how much and how fast; the browser doesn't say how big it is, so there's no time left for those.

### Fixed since 2.8.6

- **Fixed: support reports showed product and creator names from the end of a sync.** The list of what was
  updated, skipped and failed that ends each sync in `hoard.log` went into reports as it was. Those names are now
  hidden like the rest, and a name with "secret" or "token" in it is no longer mangled as if it were a password.
- **Fixed: sign-ins kept on another drive** (`advanced_signin_location`) that wasn't plugged in when Hoard
  started made every store's list disappear, as if you'd signed out. Hoard now leaves the lists alone when that
  whole folder is missing.
- **Fixed: "Hoard is busy" just after starting.** The check of the catalog's seal no longer holds up the first
  thing you choose when there's nothing to reseal.
- The pages' script runs in strict mode again (the splash's code had been put before `"use strict"`, which
  switched it off), and `PRIVACY.md` says where support reports really go: `Hoard\Support Reports` in your
  Documents folder.

## 2.8.6
UI Improvements
A UI and usability update focused on knowing what's downloaded, smoother startup, better window behavior and accessibility.

- Downloaded status in the Library. Downloaded assets now show a small download indicator on their thumbnails, with an accessible label for screen readers. A new Downloaded filter provides `Downloaded` and `Not downloaded yet` options with live counts. Filters work with the existing filter system, can be cleared normally, survive reloads through the URL, and stay in sync with the item's actual on-disk status.

- Splash screen while the Library loads. The Library and Downloads pages now show a full-window Hoard splash with the logo and "Opening your hoard" while the initial library is being read. The splash stays visible for at least 1.2 seconds, appears immediately on the first page, only fades in on later page loads when loading takes longer, and is removed after loading finishes, an error, or a 20-second safety timeout. Reduced-motion settings disable the animation.

- Remember window size and position. Hoard now remembers the window's size, position and maximized state between launches. Invalid or damaged saved settings are ignored safely, off-screen windows are repositioned to the center, and the previous normal size and position are preserved when maximizing or minimizing.

- Improved large-text layouts. Fixed an accessibility issue where the Largest text setting could cause panels sized relative to the window to extend beyond the visible area. Window-based sizing now accounts for the active zoom level across Settings, Stores, the sidebar, details panel, selection bar, dialogs, setup card and download panel.

- **Check for updates to what you've downloaded.** In Downloads, **Check for updates** (under **Updates**) reads
  your stores without downloading anything, and lists each download whose store has newer files: files the
  creator added or changed since you downloaded it. **Update all**, or **Update** one from its details (which also
  have **Check for updates** for just that one). In the Library, such items say **Update available**.

## 2.8.5

- **Security: the September 2026 code-scanning findings.** Nothing here is known to have been exploitable (the
  server already needed this run's access key, and imported pages were already opened with scripts off), but each
  guard is now one CodeQL can follow, with tests for each:
  - Imported store pages are cleaned with an HTML parser instead of patterns, so no way of writing a script tag
    (`<SCRIPT>`, `</script >`, a tag split over lines) or an event handler slips through, and `<style>` inside SVG
    can't carry markup.
  - The page scripts' Content-Security-Policy hashes are found the same way, however the tags are written.
  - Images from the downloads folder are served from a path rebuilt from a checked path inside the folder, with a
    type from a fixed list; fonts from Hoard's own list of names.
  - No response header can carry a line break.
  - Jinxxy links are recognised by their host (`jinxxy.com` or a subdomain, over https), not by the text
    "jinxxy.com" somewhere in the address.
  - Support reports hide asset and creator names without patterns that could take very long on an unusual line.

- **Store sign-ins and setup.** On macOS, background store reads now use the same full Chromium as the sign-in window so Keychain-encrypted cookies can be read. On Windows, an open browser's locked cookie database no longer makes setup status fail; the Library takes over count updates if the setup assistant is closed during sign-in. Settings, sign-in messages, logs and support reports now show which browser Hoard actually uses, including fallback to its own browser.
- **Downloads and library.** Jinxxy browser downloads now accept OneDrive cloud files without treating them as symlinks. Fully deleted downloads leave Downloads on rescan and can be downloaded again; partially missing ones remain marked. Downloads gains Archive, Removed and Hidden views, with sidebar counts following the current view. Removing a browser store's sign-in folder while Hoard is closed clears that store's refreshed Library list at startup without deleting downloaded files or imported lists.
- **Privacy and interface.** Support reports now redact Windows user paths with doubled separators and downloaded filenames in progress lines, using consistent placeholders throughout the ZIP. Locking Hidden clears any open hidden-item details. Downloads Settings now includes the update controls. A PIN test no longer fails if its digits happen to occur inside a random hash.

## 2.8.4

- **Local support reports.** Settings, store errors and failed downloads can now create a sanitized support ZIP without using the command line. The report is built locally, keeps raw diagnostics and tracebacks private, replaces local paths, credentials, tokens, purchase names and creator names with placeholders, and is never uploaded automatically.

## 2.8.3

Faster with large libraries, in both pages and behind them. (There's no 2.8.2: a release by that name was
published by mistake without its files.)

- **Only the cards near the screen are drawn.** Both pages drew every card on each filter click or search
  keystroke; now they draw the first 120 and add more as you scroll.
- **Tags that match a word are found through a word index,** instead of trying every such tag on every name:
  20,000 names with 300 matching tags take about 0.1 s instead of 28 s, every time the library loads.
- **The Downloads index is rebuilt without holding anything up.** A sync no longer pauses after each download while
  the Downloads page asks for the index, and the Library page never waits for it.
- **The library and downloads lists are gzipped** when they're large: 28 times smaller, which helps when Hoard is
  opened from another device.

## 2.8.1

- **Hoard for Unity loads large libraries quickly,** and recognises your own catalog: see its 0.2.0 changelog.
- **The catalog is sealed again when Hoard starts,** if it isn't sealed with this computer's key. The Unity window
  reads `catalog.json`, and one sealed by a Hoard with a different key (Hoard on another computer, an earlier
  install, or Hoard run on Microsoft Store Python) showed there as "made on another computer" until the next
  download. Hoard rebuilds it in the background, and not while a job is running (that job rebuilds it anyway).
- **Fixed: a blank page from files with Windows line endings.** Browsers check a page's script against Hoard's
  security policy after turning CRLF line endings into LF, and Hoard didn't, so a page file saved with CRLF (a
  checkout whose git settings override `.gitattributes`) had its script refused.
- **Microsoft Store Python:** when Hoard runs on it, the log and `verify` say so. Windows keeps a Store app's
  AppData separately, so that Hoard's settings, sign-ins and sealing key aren't the installed app's.

## 2.8.0

- **Sync automatically.** In **Settings**, choose every 6 or 12 hours, once a day or once a week (it's off unless
  you do). While Hoard is open, it syncs by itself that often, counting from your last sync, whoever started
  it: it reads your stores and downloads anything new or updated. Payhip is left out, since it needs you there
  for its bot check. It waits for any other job, and when you're offline it tries again 15 minutes later
  instead of marking every store as unreachable. An open page shows its progress, and **Stop** stops it.
- **The open item stays marked.** While an item's details are open, its tile is outlined in gold, in both
  views, and screen readers hear it as the current item.
- **Owned twice, striped.** Something you own on more than one store has a spine striped in both stores'
  colours, and its label says where else you own it.
- **Accessibility settings,** in **Settings**, for both views:
  - **Text size:** Normal, Larger, Large or Largest.
  - **Pause animated pictures:** animated product pictures show as a still of their first frame.
  - **Reduce motion:** no sliding panels, lifting tiles or animated progress, as when your computer asks for
    less motion (which Hoard already followed).

## 2.7.0

- **Hoard updates itself.** **Settings** has a new **Updates** section. **Check now** asks GitHub whether there's
  a newer version. In the Windows app installed with `Hoard-Setup`, **Update to** then downloads the new
  installer, checks it, closes Hoard, installs it and opens Hoard again. Your settings, library, sign-ins and
  downloads stay as they are. Hoard only runs an installer whose SHA-256 matches both the release's
  `SHA256SUMS-windows.txt` and the checksum GitHub lists for the file, and it won't update in the middle of a
  refresh or download. The portable zip and Hoard run with Python say there's a newer version and link to it.
- **Check for updates automatically,** off unless you turn it on: Hoard asks GitHub once a day, when it starts,
  and shows **Update to** at the bottom of the page when there's a new version. A check sends GitHub nothing but
  the request itself (GitHub sees your IP address, as with any website). The privacy notes say so.

## 2.6.0

- **itch.io signs in with an API key.** Its website shows automated browsers a Cloudflare check that never lets
  them through, so signing in to itch.io in Hoard's window couldn't work. Now **Add API key** on itch.io's row
  in **Stores** shows where to make a key on itch.io, checks it with itch.io, and keeps it protected by your
  operating system (your Windows account, your Mac's Keychain or your Linux keyring), never in `config.json`.
  Hoard reads your itch.io library and downloads your files through itch.io's API, as itch.io's own app does:
  no browser, downloads that resume, and each file checked against itch.io's checksum. The key is only ever
  sent to itch.io's API. **Sign out** deletes it. From the command line: `login itch`.
- itch.io items are known by itch.io's own project number, so a page you import and the API agree.

## 2.5.2

- **Hoard's own browser, in the Windows app:** installing it now works. The app looked for the browser inside its
  own program folder, while installing put it in your user account's usual folder
  (`%LOCALAPPDATA%\ms-playwright`), so setup went on saying it "isn't installed". Both now use that folder: a
  browser you'd already downloaded is found straight away, and updating Hoard never removes it.

## 2.5.1

- **Hoard's own browser:** when **Settings** names Microsoft Edge or Google Chrome and it isn't installed, Hoard
  now uses its own browser instead. Setup offered to install it for that case, but afterwards still said the
  chosen browser "isn't installed", and signing in failed. Installing it is now also written to `hoard.log`.

## 2.5.0

Payhip becomes a library Hoard reads, saved pages can be imported in bulk, and itch.io joins.

- **Payhip is listed, not downloaded.** Payhip's check for automated browsers made downloading from it
  unreliable, so Hoard now lists everything you bought there, with each product's download page, and you
  download the files from Payhip yourself. **Sync**, **Download** and **Download everything new** leave Payhip
  out. Files Hoard downloaded from Payhip before stay where they are, in Downloads and in the catalog.
  `sync --payhip-page` is gone, with the page Hoard used to write listing Payhip products to download yourself.
  Refreshing Payhip with no shops listed no longer opens a window just to say so: it suggests importing.
- **Import saved pages in bulk.** A store's library often spans several pages, and Payhip keeps one per shop,
  so one saved page couldn't hold everything. **Import pages** (in **Stores**) now takes any number of saved
  pages at once, **Import a folder** takes a whole folder of them, and files or folders can be dropped on the
  window. They're read together, offline, and each page gets its own result, shown at the end: one that can't
  be read doesn't stop the rest. Pages from Payhip shops you haven't added are asked about once, together. On
  the command line, `import` takes several files and folders, and `--trust-shop` can be given more than once.
- **itch.io,** a new store. Sign in, and Hoard reads your itch.io library (what you bought, and what you
  claimed from bundles or "name your own price" pages) and downloads each project's files from its download
  page. If you set Hoard up before this version, turn itch.io on in **Settings** first: Hoard keeps the stores
  you chose. Game builds (files the creator marked for Windows, macOS, Linux or Android) are skipped unless you
  turn off **Skip game builds** in **Settings**, so a library with games in it doesn't fill your drive. A download
  page's address holds a key that opens it for anyone, so it's kept like a sign-in: only in Hoard's private
  library list, and taken out of troubleshooting files. If Hoard reads your itch.io library wrong, `debug itch`
  saves what it read (scrubbed of your details) for a report.
- **Hoard for Unity 0.1.3** shows itch.io's assets too. It's a separate release: see its own changelog.

## 2.4.2

Fixes from an outside review of 2.3.1. What was found and what changed, finding by finding, is in
`docs/security-review-2.3.1-response.md`.

- **Only Hoard's own window can use Hoard:** every request for your library, your downloads, their pictures or
  an action now needs a key that's new each time Hoard starts, even from your own computer. Other programs,
  and other people's accounts on a shared computer, could reach Hoard's address and, for example, point its
  downloads folder somewhere else. Hoard opens its window with a one-time link that the page trades for the
  key. Started as a server from the command line (`--no-open`, `--port` or `--host`), Hoard prints an
  address that includes it.
- **Payhip:** when Payhip blocks the automated browser, the page listing products for you to download yourself
  only links to Payhip and your own shops, whatever a product's record says (a record could have held a
  `javascript:` link), and it's written the same careful way as every other file.
- **Resumed downloads:** a half-finished file is only continued with the part that follows it, and only counts
  as finished when the store says the file ends there. Otherwise it's downloaded again from the start rather
  than stitched together from two different versions, and a file is only put in place once it's as long as
  the store said.
- **An emptied downloads folder:** `catalog.json` and `tags.json` no longer go on listing products that aren't
  there any more (the Unity window showed them).
- **Stop:** the file that had just finished downloading when you pressed Stop is recorded, instead of being
  downloaded again next time.
- **Faster with large libraries:** product pictures are found without going through the whole library
  (1,000 pictures in a 100,000-item library: 10 seconds before, 0.05 now); opening the Library no longer copies
  the whole list through JSON (0.7 seconds to 3 milliseconds at 100,000 items); and during a sync each store's
  record is saved at most every 10 seconds, instead of after every product and file (a 5,000-product sync
  with nothing new rewrote a 1.4 MB file 5,000 times).
- The list of files Hoard has sealed never drops an entry (past 20,000 it could, in principle).
- **Hoard for Unity 0.1.2:** a `.unitypackage` whose headers claim impossible sizes is refused before anything
  is set aside for it. It's a separate release: see its own changelog.

## 2.4.1

The 2.4.0 Windows app, released again: 2.4.0's release couldn't take the installer, and its version number can't
be reused. Nothing else changed: what's new is under 2.4.0 in CHANGELOG.md.

## 2.4.0

Hoard is a Windows app now: no command prompt, no Python to install.

- **An installer:** `Hoard-Setup-<version>.exe` installs Hoard for you only (no administrator prompt), with a
  Start menu entry, an optional desktop icon and an uninstaller. Updating is running the newer setup. Your
  data is never touched by installing, updating or uninstalling. A portable zip of the same app is there too.
- **Its own window,** using Microsoft Edge WebView2 (part of Windows). Closing it quits Hoard cleanly: a download
  in progress stops (and resumes next time), and store browsers close. Links to store pages open in your web
  browser. Without WebView2, Hoard says so and opens in your browser, with **Quit Hoard** in Settings.
- **One copy at a time:** opening Hoard again brings its window to the front.
- **No console:** anything Hoard would print goes to `logs\hoard.log` in its app-data folder, handy when
  reporting a problem.
- **The command line** is `hoard-cli.exe` in Hoard's folder (`hoard-cli sync`, `hoard-cli verify`, ...). New:
  `self-test`, which checks a copy of Hoard has everything it needs.
- From source, `Hoard.bat` also starts Hoard without leaving a console open.
- Built on GitHub for every release from hash-locked dependencies (`requirements-app.txt`), checked with the
  self-test, with signed build provenance.

## 2.3.1

- **Sync button:** next to Stores and Settings (and in Downloads). It reads what you own from each store
  you use, then downloads anything new, as one job with progress and **Stop**.
- **Fixed: Gumroad downloads failed.** Since 2.1.1, every download that redirects to a file host, which
  is every Gumroad file, was refused. The checked download path counted redirects it wasn't even
  following. Booth hid the problem by falling back to its browser route. Hoard's tests now cover the
  real HTTPS path, which would have caught it.
- **Fixed: Jinxxy downloads could look like they never finished,** which also kept **Sign out** and
  other jobs waiting. Visible download buttons get a normal click again, with the patience they had
  before 2.2.0, and waiting for a download to start now shows progress and can be stopped. A second
  download started by the same click is cancelled, and a button's class names no longer count when
  deciding which buttons never to click.
- **Fixed: an old version number after updating over an old install** (and, worse, possibly old code in
  any file whose size hadn't changed). Python reused compiled copies because every release's files had
  the same date. Release files now carry the release's own date, the launchers always start from the
  files, and Hoard notices and clears stale copies itself.
- **Fixed:** the filter chips overlapped the first row of the grid, and the heading counted archived
  items in the main library.

## 2.3.0

- **Recovery words for a forgotten PIN.** When you set your hidden library's PIN, Hoard shows 6 recovery
  words, once, and asks you to type two of them back. If you forget your PIN, choose **Forgot your
  PIN?** and enter the words to set a new one; your hidden items stay hidden. Capitals, numbering and
  the first four letters of each word are all fine, and a misspelt word is pointed out. The words
  are kept only as a slow, salted hash, and wrong ones count toward the same waits as wrong PINs.
- Already have a PIN? Unlock **Hidden** and choose **Create a recovery phrase**. **New recovery phrase**
  replaces an old one.
- The words come from the standard BIP-39 list, but they only unlock Hoard's hidden library. They
  aren't a crypto wallet phrase, and Hoard never asks for a wallet's recovery words.

## 2.2.0

Tidy your library, and keep some of it private.

- **Remove:** open an item (or choose several with **Select**) and remove it. Removed items stay out of
  your library even after a refresh, and aren't downloaded. Restore them from **Removed**, or delete
  them from Hoard for good. That's also how to clean up a library page imported by mistake.
- **Archive:** put older products that may no longer work into **Archive**, out of your main library.
  Gumroad's own archived purchases start there too. **Unarchive** moves them back.
- **Hidden library:** **Hide** things you'd rather not see by default, such as NSFW assets, behind a
  PIN. Hidden items are left out of everything (library, Downloads, counts, tags, search) until you
  unlock them in that browser, for 15 minutes past your last use. Wrong guesses wait longer each time.
  A forgotten PIN can only be cleared by deleting the hidden items, never by showing them. It's a
  privacy screen, not encryption: the files on your disk are ordinary files.
- **Payhip, large libraries:** refreshing Payhip now opens a window and waits while you complete
  Payhip's automated-browser check, instead of giving up. Libraries of up to 3,000 products are read
  page by page.
- **Payhip, one shop for everything:** a shop on payhip.com lists your purchases from every shop, so
  adding one is often enough. Shops on their own domains that turn up are offered in **Stores** to
  review and add, never trusted automatically.
- **Payhip downloads:** Hoard uses each file's own download button, names files from the name Payhip
  shows, includes files on a product's other content pages, and never touches **Reset download
  credits** (or any other reset, credit, limit or delete control, on any store).

## 2.1.1

A security release answering the independent audit of 2.1.0. Every finding is fixed; the details are in
docs/security-audit-2.1.0-response.md.

- **Downloads take one checked path.** Downloads of your files went through a different, less careful
  route than product pictures, which would have followed a redirect to your own computer or network.
  Now every store request and download goes through one path. Redirects are followed one hop at a
  time, and each hop must be https to a public internet address. Store cookies only go to the store's
  own sites; the servers hosting its files get none.
- **Store traffic is https only.**
- **Files can't be redirected on disk.** Downloads are created exclusively without following links, and
  only moved into place if they're still the file that was written. Pictures are served the same way.
- **Imported pages run nothing:** scripts are off, and event handlers are stripped too.
- **Shops from imported pages need your say-so.** Hoard shows the exact address and asks before
  adding it. Internationalised look-alike names are refused.
- **No more overwriting** when two products' or files' names clean up alike.
- **Troubleshooting files are scrubbed by default:** no email addresses, license keys, tokens, signed
  links or screenshots, and a summary instead of your purchases. `--raw` saves everything, marked
  sensitive.
- Also: time limits and a connection cap for Hoard's server; manifests are read with size and type
  checks everywhere; a custom sign-in folder needs an explicit advanced setting and can't be on a
  network share; the import picker accepts the same file again after you decline.

## 2.1.0

A setup assistant, so nobody needs a command line or has to guess what to do first.

- **The setup assistant** opens the first time you start Hoard, and any time from Settings. It covers
  the browser Hoard signs in with, which stores you use, your Payhip shops, signing in to each store,
  where downloads go, and bringing over Hoard 1.x.
- **No more `playwright install`:** if Hoard needs its own browser, one button installs it, with
  progress. On Windows, Hoard uses Microsoft Edge, which is already there. If a store is ever read
  without the browser installed, the message says what to do instead of showing Playwright's error.
- **Signing in without your saved passwords:** Hoard's window is its own browser, so it doesn't have
  what your usual browser saved. The assistant shows where to copy your password from (Chrome, Edge,
  Firefox, Safari, password managers) and other ways in: password reset, Google or Discord sign-in, and
  passkeys on Windows Hello or your phone.
- **Links from emails:** when a store emails a sign-in or "is this you?" link, paste it into the
  assistant and it opens in Hoard's window, rather than signing in your usual browser. Only links on
  that store's own site are accepted.
- **Stores you don't use are hidden**, from the tabs, the Stores panel, the grid and **Refresh all**.
- New `install-browser` command, for the command line.

## 2.0.2

Fixes from real Booth and Payhip library pages.

- **Booth downloads:** nothing downloaded, because Booth now draws its download buttons with a script. The
  addresses sit in placeholders, not links, so every item looked like it had no files. Hoard now reads
  them; the "Open in Browser" and Booth Library Manager variants of each file are skipped.
- **Booth's free downloads** are now included, with a switch in Settings.
- **Payhip shops:** Payhip keeps your purchases in each shop you bought from, on the shop's own address,
  with no single library. Add your shops in Settings under **Payhip shops**, and Hoard reads each one's
  library page and downloads from it. Signing in to Payhip opens a tab per shop. Importing a shop's
  saved page adds that shop for you.
- Only the shops you list count as Payhip's own sites, for links and downloads alike. Any other address
  is still refused.

## 2.0.1

Fixes for new testers' reports.

- **Jinxxy, new accounts:** items showed as "Navigation", by your own account name. With only one item in
  the inventory, the reader took the whole page as that item's card, sidebar and all. Cards now stop
  before the page's menus and sidebars, your own "Profile" link is never read as a creator, and page
  headings such as "Navigation" or "Product Details" are never read as names.
- **Jinxxy, pictures:** downloaded items got Jinxxy's default site banner as their picture, because it
  came from the page's share image. Hoard now takes the product's own picture beside its title. Copies of
  the banner saved by earlier versions are removed on the next sync and replaced with the real pictures.
- **Booth downloads:** when Booth turns away Hoard's direct download, as sites often do with anything
  that isn't a real browser, Hoard now downloads through the signed-in browser instead, as if you'd
  clicked the download button. The direct route is still tried first, since it's faster and resumes
  where it stopped.
- **Signing out** of a store now also removes that store's items and their cached pictures from your
  library, so whoever signs in next never sees them. Your downloaded files stay where they are.
- Store readers are now tested in a real browser, against pages copied from the layouts that broke, on
  every change.

## 2.0.0

Hoard and Hoard Downloader are now one app, and nothing needs a command prompt or a settings file.

### One app
- **Library** and **Downloads** are two views of the same app, with one set of sign-ins, tags and settings.
- Download from the page: **Download** on each store, **Download everything new**, or **Download a copy**
  on a single item. Progress shows as it goes, and **Stop** pauses safely; it carries on next time.
- Items you already have say **On disk**, with a link straight to them in Downloads.
- A **Settings** panel: the downloads folder, which stores to include (and Booth gifts, archived Gumroad
  purchases), saving images for offline use, and the browser used for store sign-ins.
- On Windows, store sign-ins use Microsoft Edge, which every PC has and Windows Update keeps patched, so
  setup no longer downloads a separate 150 MB browser. Hoard's own browser is used only if Edge is missing.

### Where things live
- Settings, the library list and cached images moved into Hoard's app-data folder, next to your sign-ins
  and tags. Downloads go to a `Hoard` folder in Documents unless you choose another in Settings.
- Coming from 1.x: sign-ins and tags carry over by themselves. `Hoard.bat migrate <old folder>` brings
  over the library list and downloads folder.
- One release zip, `Hoard-<version>.zip`, replaces the three. Start it with `Hoard.bat` (or `./run.sh`).

### Command line
- Every command from both tools, as `Hoard.bat <command>` (or `./run.sh <command>`): `sync`, `verify`,
  `login`, `refresh` and the rest. See docs/COMMAND-LINE.md. `browse` is gone: that's the Downloads view.

### Under the hood
- The code is one package, `hoard/`, with each piece in exactly one place. The security code used to be
  copied into two or three files, kept identical by tests; now there's one copy, and a test checks it.
- Fixed: recognising which store a saved library page came from only worked for pages saved from the exact
  library address, because a second definition silently replaced the first.

## 1.6.2

Stops edited links from sending you anywhere but the store.

- Links you can open (**Open on Booth**, **Open download page**, a creator's page) must now be https
  addresses on the item's own store, checked when data is read, when it's written, and in the pages. Before,
  any https address was accepted, so a program editing a record could point a button at a lookalike
  sign-in page. Downloads never came from stored links, and still don't.
- Data files (manifests, `catalog.json`, `tags.json`, `asset.json` and Hoard's library list) are sealed with a
  keyed signature. When something else edits one, the tools tell you, keep a copy, and don't use its links
  until the store is read again.
- New `verify` command in Hoard Downloader: checks every data file and rebuilds the catalog files.
- The catalog files are now format version 3 (docs/DATA-FORMATS.md). Using one download folder from two
  computers? Copy `integrity.key` between them (see the README).

## 1.6.1

Hardens tags and the downloader's data files. docs/security-review-2026-09.md lists each finding.

- Paths read from `_manifest.json` must stay inside their folder, through symlinks too, so a tampered
  manifest can't make a sync write anywhere else. Records that don't are ignored.
- File, folder and item names no longer carry invisible characters such as right-to-left overrides,
  which could make one kind of file look like another.
- Data files are written through a temporary file and swapped in, so a planted symlink can't redirect a
  write and nothing reads half a file.
- Data files are read with size limits and checked entry by entry. A damaged manifest, library list or
  tag file is kept aside under a new name and the tool carries on, instead of stopping.
- Tags may only use letters, digits, spaces and `- _ . + & '`. Existing tags that used anything else are
  converted, not lost. The tag file is private to your account and has size limits.
- `catalog.json`, `tags.json` and `asset.json` now carry `format` and `version`, and each entry is
  checked against the promises in the new docs/DATA-FORMATS.md before it's written.
- Requests to the tools are limited in size, and malformed ones are refused.
- Fixed: on Linux without a keyring, Hoard's page stopped updating after the first refresh.

## 1.6.0

Security release, answering two independent reviews. docs/security-review-2026-09.md lists every finding
and what was done.

### Your sign-ins
- Each store's sign-in is now kept separately. Existing sign-ins are split between stores automatically on
  first run, keeping only each store's own cookies.
- On Linux, sign-ins are only saved when a keyring can encrypt them, and Hoard checks after you sign in that
  they really were. Computers without a desktop can opt out with `"allow_unprotected_signins": true`.
- Sign out now asks the store to end the session where it can, deletes that store's sign-in, checks nothing
  is left, and tells you what it did.
- A copied Gumroad session cookie in `config.json` or `HOARD_GUMROAD_SESSION` is no longer read. Sign in
  with `login gumroad` instead.

### Network and pages
- Product images are fetched over a connection that goes only to the public address that was checked, so
  DNS rebinding can't point it at your network. Store download links are only followed on the store's own
  website.
- Only raster images are kept (no SVG), and everything the tools serve apart from the page is sandboxed.
- Using the tools from other devices now needs HTTPS (`--tls-cert`, `--tls-key`), or `--plain-http` to
  say the connection is already encrypted, such as over Tailscale.

### Installation and releases
- Setup limits who can change the program folder to your account.
- Every Python package is pinned to an exact version and checked against its hash when installed.
  `requests` is now at least 2.32.4.
- GitHub Actions are pinned to exact commits with minimal permissions, and release zips carry signed
  build provenance once the repository is public (`gh attestation verify`).
- Security tests run on every change. SECURITY.md now explains what Hoard protects against and what no
  desktop app can.

## 1.5.0

Tag manager.

### Both tools
- Your own tags, alongside the suggested ones. Tag an item from its details, or many items at once with
  **Select** (including **Select all shown** after filtering).
- A **Tags** panel to create, rename, merge and delete tags, and to keep or hide suggestions. Keeping a
  suggestion makes it your tag on every item whose name has that word, including ones you buy later, and
  any tag can match names that way.
- Hoard and Hoard Downloader share your tags, so tagging in one shows in the other. Tags added to a
  product apply to every copy you own on other stores.
- The sidebar lists your tags first, then suggestions.

### Hoard Downloader
- `asset.json` and `catalog.json` include your tags (`tags`) next to the suggestions (`suggested_tags`),
  and `tags.json` now lists your tags under `tags` and suggestions under `suggested`.

## 1.4.0

Works offline.

### Both tools
- The typefaces are bundled, so the pages look right without an internet connection, and they no longer
  load anything from Google Fonts. Nothing is fetched from outside your computer just to show a page.
- A notice appears when you're offline, saying what still works.
- A store that can't be reached is now reported as "couldn't reach", with your saved data left
  unchanged, instead of a raw browser error.

### Hoard
- After each refresh, every product image is saved, so your whole library shows its images offline.
  Turn this off with `"offline_images": false` in `config.json`.
- Refresh and Sign in say you're offline instead of trying. Signing out still works offline.

### Hoard Downloader
- Stores that can't be reached are skipped with a clear message, and the rest still sync.

## 1.3.0

Ready for a public release: safer pages, clear policies and documented code.

### Both tools
- A footer with the version and links to the project on GitHub, updates, problem reports, the privacy
  policy, the terms of use and the AI disclosure.
- Links from store pages and imported pages only open when they're ordinary web addresses. A crafted
  listing can't turn a link into a script.
- Product images are only fetched from public internet addresses, never from your home network or from
  files on your computer.
- The pages are sent with a strict Content-Security-Policy and headers that stop other websites from
  embedding them or reading their responses.
- With `--host 0.0.0.0`, other devices on your network need the access key the tool prints when it
  starts. Actions still only work from the computer running the tool.
- Outbound links no longer tell the store which page you came from.

### Project
- New documents: privacy policy, terms of use, copyright and credits, security policy and AI disclosure.
  Each release zip includes them.
- A developer guide in `docs/ARCHITECTURE.md`, and every function in the code now has a docstring.
- Dependency versions are capped at their current major versions.

## 1.2.1

Maintenance release; Hoard and Hoard Downloader work the same as in 1.2.0.
- Release builds no longer depend on a third-party GitHub Action, and the release for an existing
  version can be built again from the Actions tab.

## 1.2.0

Safer sign-ins, in both tools.
- Sign-ins moved out of the program folder into your user account's private app-data folder, so sharing,
  syncing or committing the program folder can't carry them. The first run moves existing sign-ins
  automatically and removes the old copy. Both tools now share one set of sign-ins.
- Saved sign-ins are encrypted by the operating system on every platform. On Linux and macOS the
  browser previously used a fixed, publicly known key, which made them readable to anything that could
  read the files. macOS users need to sign in again once.
- The two tools can no longer use the sign-ins at the same moment, which could damage them.
- Sign out of a store, or of every store, from the Hoard Downloader menu, Hoard's Stores panel, or the
  `logout` command.
- A Gumroad session cookie for headless use now comes from the `HOARD_GUMROAD_SESSION` environment
  variable. Keeping it in `config.json` still works but shows a warning.

## 1.1.0

### Hoard Downloader
- Downloads Booth purchases and gifts. Files come straight from Booth, interrupted downloads resume,
  and new versions a creator uploads are downloaded and listed as updated.
- Downloads Payhip purchases in a visible browser window, waiting while you complete Payhip's bot check.
  If Payhip won't let it in, it can read your library from a page you saved, and lists the rest in
  `Payhip/_download-yourself.html`; files you save there are recorded on the next sync.
- Stores you haven't signed in to are skipped instead of reported as failures.
- The menu has a single **Sign in to a store** entry covering all four stores.
- The downloads browser shows Booth and Payhip.

### Hoard
- No changes; version raised to match Hoard Downloader.

## 1.0.0

First release.

### Hoard
- One searchable page for everything you own on Booth, Gumroad, Jinxxy and Payhip, with store,
  tag and creator filters and links to each item's download page.
- Sign in and refresh each store from the page. A failed refresh keeps that store's previous list.
- Products you own on more than one store are pointed out, with a view of every copy.
- Booth items list their files with direct download links; Booth gifts and archived Gumroad
  purchases are labelled.
- Import a library page saved from your own browser, for stores that block automated browsers
  (Payhip today).

### Hoard Downloader
- Downloads everything you own on Gumroad and Jinxxy into one folder per product, with a separate
  manifest per store so nothing is fetched twice. Interrupted Gumroad downloads resume.
- Re-running only fetches new or changed files, and the summary lists files a creator has updated.
- Suggests tags from words shared across asset names.
- Includes a read-only library browser with thumbnails, search, filters, and buttons to open folders.
