A set groups products you use together: an avatar, its outfits and hair, and the shaders and tools they need.
A set can hold anything in your library, downloaded or not, and products you don't own yet: a set
someone shared with you lists what it needs, and where to buy each.

## The Sets tab

**Sets and Wishlists** is a tab beside the stores, in the [Library](Library) and in
[Downloads](Downloads), with a colour and a heart of its own (and **Sets and Wishlists** in the bar at the top of every
page opens it in the Library). Each set is a big square tile: the picture you chose for it (see
[Its picture](#its-picture)), or four of its products' pictures, with how many products it has and how many are
downloaded, yours to download, or still to buy.

![The Sets and Wishlists tab, with three sets](https://hoard.furryup.link/img/docs/sets-en.webp)

1. **New set** makes an empty one.
2. **Add a shared set...** adds one from a link someone sent you.
3. **Mix and match...** picks an outfit from what you own.
4. A set: choose it to open it.
5. **Read my wishlists...** brings in your wishlists from the stores.

Sets are chosen as products are (**Select**, or Ctrl- or Shift-click). Right-click a set, or use the selection bar,
for **Open**, **Share...**, **Download the N not downloaded**, **New project with this set...** (Projects'
**New project**, with what's downloaded of the set already in it), **Choose a picture...**, **Rename** and **Delete**;
with several chosen, **Download** and **Delete** work on them all.

Open a set and it's a folder of its products. **Sets** above its name goes back to every set.

![An open set, with its products](https://hoard.furryup.link/img/docs/set-en.webp)

1. Back to every set.
2. **Share...** makes a link to it.
3. **Add products...** from your library.
4. Download what's in it that you haven't downloaded yet.

- **The ones on this page** are their usual tiles: open one for its details, or select several and use the
  selection bar or right-click as anywhere (**Sets**, **Take out of** this set, takes them out). In a set, these
  are all of its products here, whichever view (Library, Archive...) they're in.
- **The rest** come after them, each with its picture and where it is. In the Library: **Not yours yet**, with
  **Buy on** its store (opens the product's page in your browser), and **Your own packages (Local)**. In Downloads,
  also **In your library, not downloaded**, which opens it in the Library. **Remove** takes one out of the set (or off the wishlist), once you've said so. **Total** under **Not yours yet** says what they cost in all, and how many have no price.
  A set added from someone's link has no prices in it (a link never carries them), so Hoard reads them from each
  product's public page in the background when you open it, at most 30 products and once a day.

A set also has **Share...**, **Download the N not downloaded** (every product of it that's yours and not downloaded,
at once, as **Download** does in the Library), **New project with this set...**, **Choose a picture...**, **Rename** and **Delete** (deleting a set
leaves its products as they are), and under **Note and photos** (folded away while there's nothing in them) a **Note** (what it's for, or
how to put it together) and **Photos** (below). Once they're saved, they show as they're shared, with **Edit** to
change them: it opens the note's box and the photos' **×**, and nothing is sent until **Save** (**Cancel** leaves
them as they were).

An open set or wishlist reads like a product's details: its picture large beside its name, what's in
it and where it's from, **Share...** on its own, and the rest of what's done with it in a quieter row under it. Its
**Note and photos** are a card of their own, and a wishlist's **Find more to add** and price range are together in
another, just above its products.

### Finding sets and wishlists

Use **Find a set or wishlist** to filter tiles by name. The matching count updates
as you type. Clear the search to show all entries again. **Sort sets and wishlists**
can show names alphabetically or restore the saved order; it does not change the
contents of any set.

### In Hoard for Unity

Hoard for Unity's **Sets** pill lists your sets, and **Import set** imports the downloaded products in one go
(see [Hoard for Unity](Hoard-for-Unity)). Products a set has that aren't downloaded aren't in Unity yet:
**Download the N not downloaded** in the Sets tab brings them in, and buying the ones that aren't yours.

## Making a set

![Adding products to a set](https://hoard.furryup.link/img/docs/set-add-products-en.webp)

1. Find a product by name.
2. Tick the ones you want.
3. **Add** puts them in the set.

- **New set**, in the Sets tab, then add products to it.
- **Add products...**, in an open set (6.0): everything you own that isn't in it yet, with a box to find it by name or
  creator. Tick what you want, then **Add**.
- **Drag and drop**: drop a product on another to make a set of them, named as it's made (the
  products chosen with it go too), or on **Sets and Wishlists** (the tab above the tiles, or in the bar) to add it
  to a set you choose. What a drop will do shows on what's under the pointer as you drag, and a small copy of the
  product (with how many more go with it) follows the pointer; Escape cancels.
- Choose products in the **Library** or in **Downloads** (tick their boxes, Ctrl- or Shift-click, or **Select**
  on a touch screen), then **Sets** in the selection bar (or right-click): **New set from these...**, or **Add to
  another set...**: every set's tile to choose from, with a box to find one by its name, then a question
  before anything's added. Under **Add to a recent set** are the five you added to last (or the
  newest), to add to in one go. In a set, **Take out of** it comes first; these three stand out from the sets under
  them (6.0). In the Library that works whether they're downloaded or not.
- A product's details, in the Library or in Downloads, list its sets: **Add** puts it in another, **×** takes it
  out, and a set's name opens it in the Sets tab. Opened from inside a set, they have **Take out of** that set among
  their first buttons too (6.0).
- **Make a set** in **Projects** makes one of the products a Unity project uses.

A set remembers what each product is when it's added (its name, creator, store page and picture), so it can be
shown and shared whether or not the product is in your library now. Products are known by the same key tags use
(their store and name, without versions or labels), so a product stays in its set when it's updated or moved to
another library folder.

### Placeholder assets

Use **Add placeholder...** for an asset you plan to make, find or add locally.
Give it a short description. Once the real asset exists, add it to the set, choose
it in the placeholder's **Replace with a product in this set** list, and select
**Replace placeholder**. The real product takes the placeholder's position without
a duplicate entry. Remove works for placeholders too.

Placeholders are included in JSON exports. Like other Local entries, they stay
out of shared-set links and are not downloadable products.

### Set dependencies

Use **Edit** in a set's note and photos section to list **Set dependencies**, one
requirement per line (up to 30, each up to 120 characters). These requirements
apply to the whole set, such as a shader, tool or SDK. They are displayed together
in the set details and included in shared sets and JSON exports. They are
informational; listing a dependency does not install it in a project.

## Its picture

**Choose a picture...** in a set takes a picture from your computer for its tile: a PNG, JPEG, WebP or GIF, made at
most 640 pixels across. Hoard keeps it in `set-pictures` in its app-data folder; it isn't shared with the set (a
link holds no pictures) or kept in backups. **Take the picture off** goes back to its products' pictures. Your own
packages can have a picture of your choosing too: see [Your own packages](Your-Own-Packages#its-picture).

![A set, with its note and photos open](https://hoard.furryup.link/img/docs/set-note-photos-en.webp)

1. **Choose a picture...** for its tile.
2. **Add a photo link...** to a photo you've put online.
3. **Save** the note and the photos.

## Photos

A set can have up to 8 of your own photos of it (an avatar wearing the outfit, say), shown in the viewer with the
set. Hoard doesn't host pictures: put them on a photo site, then **Add a photo link...** with the link to the
picture, or to its page there, as the site's Share or Copy link gives it (`https://imgur.com/fOJAk3L`, a Bluesky
post, a Gyazo or ImgBB page): Hoard reads that page once for the picture it shows, and keeps the picture's own link.
Pictures from these sites are accepted: Imgur (`i.imgur.com`), Gyazo (`i.gyazo.com`), X (`pbs.twimg.com`),
Bluesky (`cdn.bsky.app`), Reddit (`i.redd.it`), Postimages (`i.postimg.cc`), ImgBB (`i.ibb.co`), Discord
(`cdn.discordapp.com`, `media.discordapp.net`), and the stores' own image hosts. The viewer shows pictures only
from those sites. Where a page's picture can't be found (an album, or a post with several), open the picture
itself and copy its own link (right-click it, **Copy image address**). Discord's links stop working after a while,
so for a set you'll share for long, use another site.

### What's in a photo, marked

Once a set's note and photos are saved, its page shows each photo as a small preview (**Show larger**
shows it across the page, **Show smaller** puts it back), with a numbered mark where each product marked on it is, and the same numbers listed beside it with each product's picture, name and store. Point at a mark
(or move to it with the keyboard) to see its product; choose it to open the product's details, or its store page
when it isn't on the page. The viewer shows them the same way to whoever opens the set. A set you added from
someone else's link shows its photos once you choose **Show the photos**: they're on sites that person chose, and
Hoard asks those sites for them only when you say so. While your hidden products are locked, saving what's marked
on a photo keeps their marks as they were.

**Mark products on it...** (or **Change what's marked...**) opens the photo with the set's products beside it.
Choose a product's **Place**, then click where it is on the photo; **Move** puts it somewhere else, and **Take off**
takes it off. By keyboard, **Place** puts the mark in the middle of the photo, the arrow keys move it (with Shift,
in bigger steps) and Delete takes it off. Nothing's kept until **Save**.

- A photo can have up to 30 products marked on it, each once.
- Each mark is kept as a share of the photo's width and height, so the marks line up at whatever size the photo is
  shown. A product taken out of the set, or a photo taken off, takes its marks with it.
- Hoard shows the photo by fetching it from its photo site once, and keeping it, as it does for product pictures.
- The marks are shared with the set, locked inside its short link with the rest. Your own products (**Local**)
  can be marked, but aren't shared, so their marks aren't either.

## Mix and match

**Mix and match...**, at the top of the Sets tab, picks an outfit at random from what you own: an avatar, then
one piece of **Clothing**, one **Hair** and one **Accessory** to go with it, for something new from what you have. It
goes by each product's [type](Tags#product-types): Hoard guesses most, and you can set one in a product's details.
Until you have an avatar and something to go with it, it says how to set them up.

![Mix and match, with an avatar, clothing, hair and an accessory picked](https://hoard.furryup.link/img/docs/mix-en.webp)

1. **Keep** holds on to a pick you like.
2. **Pick again** picks the rest again.
3. As a **List**, or as a **Slot machine**.

- **Keep** beside a pick keeps it; **Pick again** picks the rest again.
- **Only what shares a tag with the avatar** (on to begin with) picks what has one of the avatar's tags too, such as
  its name, so it's made for it. When nothing of a type does, that pick is from all of it, and Hoard says which.
- **Make a set of them** makes a new set of the avatar and its outfit.
- **Slot machine**, beside **List** at the top, shows the picks on a slot machine instead (6.0). Press **Spin**, pull
  the lever or press **Pick again**, and its reels run past what you own and land on the new picks, one after another.
  **Hold** under a reel (or the keys 1 to 4) keeps it still, as **Keep** does. Its lights flash for a prize: two or
  three picks by one creator, a jackpot when they all are, or a lucky fit when everything shares a tag with the avatar
  while **Only what shares a tag with the avatar** is off. Its sounds are made as it plays, and the speaker button
  mutes them. With **Reduce motion**, or your computer's own setting for less motion, the reels show where they land
  without running. Hoard remembers which of the two you chose.

## Sharing a set

**Share...** shares a set as a short link to the set viewer on Hoard's website, such as
`https://hoard.furryup.link/set.html#S1.Xq3vT9bKa2.Rk2Lw0pY7cHq-4nZsV1aEg`, about 70 characters, that works for 14
days: **Make a short link**, then **Copy the short link** or **Open it**. A short link is the only way to
share a set: the long link earlier versions made held the whole set, and was too long to pass around. Anyone who
opens the link sees the set's name, your note and photos, and each product with its picture and a link to its store
page. Pasting the link into **Add a shared set...** in their Sets tab adds the set to their Hoard: what they own
already shows as theirs, and what they don't says where to buy it. Sets added from a link show apart from your own,
under **Sets you added from a link** (ones added before then stay with yours).

![A shared set, open in the set viewer on Hoard's website](https://hoard.furryup.link/img/docs/site-set-en.webp)

1. **On Booth** (or whichever store it's from) opens the product's page there.
2. **Open in Hoard** adds the set to their own Hoard, once they say so.
3. **Copy the link**, or a message with the set's name and its link, to pass it on.
4. **Try it in Hoard's demo** adds the set to a Hoard that runs in the browser, for anyone who doesn't have Hoard yet.

While a set is being added, a card in the corner of the window shows what Hoard is doing: opening the short link,
then reading the set and adding its products. It then says how it went: how many products came in, how many
couldn't be read and were left out (a product from a store Hoard doesn't know, say), or why the set couldn't be
added. A card that went well goes by itself after a few seconds. One with something left out, or that failed, stays
until you close it.

A short link pasted in a chat shows only "A set shared from Hoard": the key that opens the set is after the link's
"#", which a link preview never gets, so the preview can't read the set's name. To say it anyway, Share has **Copy a
message for Discord** and **Copy a message**, and the set viewer on the website has both too. Each copies the set's
name, how many products it has, its link, and when the link stops working. The Discord one writes that time in
Discord's own way, so everyone sees it in their own time zone, with how long is left ("in 13 days"), and it keeps a
name with `*`, `_` or `@everyone` in it from turning into formatting or a mention. The other writes the date and time
out, with your time zone.

- **What's in it:** the set's name, note and photo links, and each product's store, name, creator, public store
  page and picture address; its price, when Hoard has read one (a wishlist's, or a set's prices), which the set
  viewer shows as what it cost when the set was shared; and its creator's own tags, from its store, at most 8. Not
  your library, your downloads, your own tags or anything else of yours.
- **Show product tags** (beside **Share...**, and on the set viewer when the set has any) shows each product's tags
  on its tile: yours and its creator's in Hoard, its creator's on the website. Off, the list is as compact as before.
- **Only public pages:** a product's store page in a shared set is its public page on the store (or, where Hoard
  doesn't know it, its creator's page), never one of yours, such as a Gumroad purchase's download page or your
  Jinxxy inventory. Gumroad products get their own page from your next refresh of the store. (Hoard
  4.2.0 put your Gumroad download pages in shared links: the viewer no longer shows them, but if you shared a set
  with Gumroad products from 4.2.0, delete those posts and share it again.)
- **What's never in one:** your own products (**Local**) and hidden products, whether the hidden library is
  locked or not. Sharing says how many were left out.
- **Pictures:** each product's picture loads from its store's own image host (Booth's, Gumroad's and so on), so
  Hoard hosts nothing; one without a picture shows its initials, as in Hoard. A Jinxxy product's picture
  isn't shared or shown, since Hoard no longer reaches Jinxxy: it shows its initials. Store pages are only links to
  the stores' own websites.
- **A long link from before 5.0** (`set.html#H1.…`, with the set itself after the `#`) still opens in the viewer,
  and in **Add a shared set...**, as does its code.
- **An Adult set**: a set with a product for adults in it (as its store, its tags or you say: see
  [Library](Library#products-for-adults)) is marked 18+, on its tile and its page, until the last of them is taken
  out; it can't be taken off by hand before then. Its viewer is asked whether they're 18 or older before anything
  is shown. Under 18, they see the set without its products for adults and without your photos. The answer is kept
  in a cookie in their own browser, for that page alone: 18 or older for a year, so they aren't asked each time,
  and under 18 until they close the browser, so they're asked again next time. A set shown without its
  products for adults says so in a box at the top, and **Change your answer** forgets the answer. Hoard never asks anyone for ID, and the answer is sent nowhere: see
  [Security and privacy](Security-and-Privacy).

### Short links

![Sharing a set as a short link](https://hoard.furryup.link/img/docs/set-share-en.webp)

1. **Make a short link**, then send it to anyone.

- **What's uploaded:** a locked copy of the set, kept on Hoard's share server (`hoard-share.furryup.link`) for 14
  days. Hoard locks it on your computer first (AES-GCM, with a new random key), and the key is only in the link,
  after the `#`, which a browser never sends anywhere. So the share server can't read the set, and neither can
  anyone who runs it: only someone with the link can.
- **Yours to keep going, or to change:** Hoard keeps a private token for each short link, which only it has.
  **Update the link** puts the set as it is now behind the same link and keeps it 14 days from today, so update
  it before it runs out to share the set for longer: Hoard doesn't do it by itself. The dialog says when the set
  has changed since. **Delete the short link** deletes it from the server at once, and deleting the set deletes
  its short link too. Whoever opens a deleted or run-out link is told it's gone.
- **How long it still works**: a set with a short link says on its tile how many days are left (in gold for
  the last two), and on its page until when. Once it has run out, it says so and when, until **Share...** makes a
  new one.
- **Opening one:** the viewer fetches the locked set from the share server by the link's id, and unlocks it in
  the page. **Add a shared set...** does the same.
- **Limits:** a short link holds a set of up to about 500 products (more or fewer, as their names and links are
  short or long). The share server can make a limited number a day: if it can't, or can't be reached, Hoard says
  so, and you can try again later.
- **Too big for one link** (a long wishlist, say): **Share...** says so, and offers **Split into N sets**. That
  makes new sets of its products, in its order, each as full as one short link holds: "Booth: Loved items (1 of
  2)", "(2 of 2)", and so on, each with the set's note and photos. Share each one. The set itself stays as it
  is, so a wishlist read from a store is still brought up to date when you read it again; its parts are
  wishlists of your own, as they were when you split it.

### Making a set on the website

You can make a set without Hoard on Hoard's website, at
[hoard.furryup.link/set.html#new](https://hoard.furryup.link/set.html#new). Give it a name and a note if
you like, paste products' links on Booth, Gumroad, Jinxxy, Payhip or itch.io, one a line, and choose **Add them**.
(The website only names a product from its link: it never reads a store's page.)

![Making a set on Hoard's website, with two products added](https://hoard.furryup.link/img/docs/site-make-en.webp)

1. The set's name.
2. Products' links, one a line.
3. **Add them** puts them in the set, below.
4. Each product's name and its creator, for you to type.
5. **18+**, for a product for adults.
6. **Share** makes the set's link.

- A web page can't read the stores' own pages, since they don't let other sites read them. So each product starts
  with what its link says (a Booth item's number, say, or the words in a Gumroad link), and you type its name and
  creator.
- Tick **18+** on a product for adults: whoever opens the set is asked their age first, as with a set shared from
  Hoard.
- **Share** makes the set's link. The set is in the link itself, after its `#`, which a browser never sends
  anywhere: nothing is stored on a server, and nothing about who made it.
- The set viewer opens the link, and so does **Add a shared set...** in Hoard, which keeps it under **Sets you
  added from a link**. When Hoard reads its prices, it fills in each product's picture and creator from its store
  where the set has none.
- It's a long link, not a short one: Hoard's share server only takes sets from Hoard itself.

### Hoard links

A `hoard://` link opens Hoard (or brings it to the front, if it's open) at what the link asks
for. The set viewer's and the set maker's **Open in Hoard** button is one.

| Link | What it opens |
|---|---|
| `hoard://set/<code>` | **Add a shared set...**, with the set's code in the box: a short link's `S1.…`, or a long `H1.…` |
| `hoard://add?link=<a product's page>` | a choice of wishlist (or a new one), then **Add products by link...** with that link in the box |
| `hoard://product/<store>/<id>` | that product's details in your library, or that it isn't in it |
| `hoard://downloaded/<Store>/<Creator>/<Product>` | a download's details, by its folder in your library (from 6.0: **Open in Hoard** in [Hoard for Blender](Hoard-for-Blender)) |
| `hoard://` | Hoard, in front |

- **Nothing is added until you say so:** a link only opens what you'd open yourself, with its part already in it.
  Any web page can try to open a `hoard://` link, so your browser asks you first, and Hoard checks each part of it
  as it checks a set's code or a store link you paste. A link it doesn't know, or a damaged one, is said and does
  nothing else. There are no links for files, downloads or settings.
- **Hoard never writes a link down**, in its log or anywhere else: a short link's key is in it. On Linux, other
  accounts on the same computer can see the link that started Hoard while it runs, as they can any program's
  arguments.
- **Where it works:** the Windows installer, the macOS app, and on Linux the .deb, the Flatpak and the AppImage
  (which tells your desktop each time it starts) say that Hoard opens `hoard://` links.
- **A long link:** a browser won't hand another program a link much longer than 2,000 characters, so a set made on
  the website with many products has no **Open in Hoard**. Copy its link and paste it into **Add a shared set...**.
- **Send to Hoard**, a bookmark for your usual browser, sends the page you're on as one of these links: on a product's
  page on Booth, Gumroad, Payhip or itch.io, `hoard://add?link=` with that page; on a set shared from Hoard,
  `hoard://set/` with it. Anywhere else it says what it works on. Get it from
  [its page](https://hoard.furryup.link/send-to-hoard.html), where you drag it to your bookmarks bar, or under a
  wishlist's **Find more to add**, where **copy it** copies it. It sends only the page's address.

## Wishlists

The Sets tab has your **Wishlists** too, below your sets: what you'd like from each store, with what each
product costs. A wishlist is a set (you can share it, give it a picture, a note and photos), and the products
already in your library show as yours.

![Two wishlists in the Sets tab](https://hoard.furryup.link/img/docs/wishlists-en.webp)

1. **Read my wishlists...** from the stores you're signed in to.
2. Or import wishlist pages you saved.
3. One of them. Press it to open it.

- **Read my wishlists...** reads them from the stores you choose (only those you're signed in to are offered; sign
  in to the others in **Stores** first), each in its own signed-in window, as a refresh reads your library: Booth's loved items (all of them as one wishlist, and each list of them you made as one more),
  each of your Gumroad wishlists, and the wishlists in each Payhip shop you've added. (Hoard no longer
  reads Jinxxy's: the ones it read before stay, as they were.) It runs as a task, in **Tasks**. A Payhip shop that shows its sign-in page instead of your
  wishlist is said, and its wishlist is kept as it was: sign in to Payhip on its row in **Stores**, or save
  that shop's wishlist page from your own browser and import it (below).
- **Import saved wishlist pages...** reads wishlist pages you saved from your own browser instead (press Ctrl+S and
  save as "Webpage, Single File"), on your computer, with nothing sent anywhere. A long wishlist saved a page at a
  time comes together as one. Save each Gumroad wishlist's own page, not the page listing them. (A saved Jinxxy
  page isn't read.)
- Each time a wishlist is read again, it holds what the store's list does now, and a product whose price changed
  shows the new price with the old one struck through; one that's cheaper than before is marked (an arrow down,
  in gold), and one that costs more has an arrow up, and **Tasks** lists the cheaper ones. A product a read finds
  cheaper is a **New deal** for a week, and the new deals come first among what isn't yours yet (the latest found
  first; the rest in the page's sort), in a wishlist and in a set whose prices Hoard reads. The same sale read again
  isn't a new deal again, and neither is a price in another currency. A name, note or picture you gave a wishlist stays.
- **Target**, on a product's tile in a wishlist: a target price for it, in its price's own currency. The button
  shows it, in gold once the product costs that or less. When a read finds it at that price or less, after it cost
  more, that's news, whichever price drops you chose to hear about ([Settings](Settings), **When the news comes**).
  Leave it empty to take it off. A target price stays in Hoard: a set you share never carries it.
- **Get the free ones** (6.0), on a wishlist with free Booth products you don't have yet (and **Get it free** on
  each one) adds them to your Booth library and lists them in Hoard, and downloads nothing, so they take no space on
  your disk. Download the ones you want from your library, whenever you like. Hoard asks first, then does what each
  product's **Free Download** button on Booth does, in its Booth sign-in, at Booth's own pace, without keeping the
  file, and reads your Booth library again. Getting a product means you accept its creator's terms of use, on its page.
  A product whose files you have already, but which your Booth library doesn't list, has **Add on Booth**, which does
  the same. When it's done, Hoard says whether your Booth library lists them. Products for adults are included only
  while they're shown.
- **Read it again** and **Quick refresh**, on a wishlist read from a store, read that store's lists again:
  **Read it again** all of them, and **Quick refresh** only the start of this one (its first 2 pages, or its first
  50 products, whichever is fewer), keeping what it doesn't reach, and leaving the store's other lists as they are.
  A list that isn't on the store any more says so.
- A product a Jinxxy list sends you to on a site that isn't one of the stores (the creator's own, say) shows **Buy
  on** that site, and opens its page there. It stays in Hoard: a shared set leaves that link out, as its
  page opens only the stores' own.
- **New wishlist** makes one of your own, which you add products to as you would to a set, or with **Add products by
  link...**.

### Adding to a wishlist

![Adding products to a wishlist by their links](https://hoard.furryup.link/img/docs/wishlist-add-links-en.webp)

1. Paste their links, one per line.
2. **Add them**. Hoard reads each one's page.

- **Add products by link...**, in an open wishlist (on wishlists only, as a set is made from
  what's in your library): paste products' links on Booth, Gumroad, Jinxxy, Payhip or itch.io, one a line, up to
  400 (6.0). A card says how far it's got, with **Stop**. Hoard reads each one's page as anyone sees it (no sign-in is
  sent), from the store's own site, one store's pages at that store's pace (a second apart, or your request delay if
  it's longer), for its name, creator, price and picture, and adds it, owned or not. A link that isn't a product's
  page, or whose page can't be read, is left out, and Hoard says why. Payhip's pages are behind Cloudflare, which
  often refuses that plain request, and so are Gumroad's once Cloudflare checks them (6.0): those are read together
  at the end, in Hoard's own browser for that store, as a task, and added when it's done. If Cloudflare shows
  a check in its window, complete it there.
- **A Jinxxy link** (6.0) is kept as its link: Hoard doesn't read Jinxxy's pages, so it's named from its
  address, with no price or picture, and nothing is sent to Jinxxy. Open it, then choose **Fill in...** on it to type
  its name, creator and price as its page shows them, and **Add its picture...** for a picture from your disk.
- **18+**, on a product in a wishlist that you don't own (6.0): marks it for adults, or not, as **Mark as 18+** does
  in the library.
- **Find more to add**, on an open wishlist: type what you're after, choose where (**Every store, on Nexyy**,
  a search across the stores, or **Booth**, **Gumroad**, **Jinxxy** or **itch.io**), then **Search** (or Enter): the
  search opens in your browser. Copy the link of a product you want there and add it with **Add products by
  link...** (a link from Nexyy works too); **How to add what you find**, under it, says so. Hoard doesn't read these
  searches itself.

### Looking through one

An open wishlist shows its products in two groups: **Not yours yet**, with what each costs and their
**Total** (one for each currency, or one estimate with **Convert prices to**; **Total of those shown** while a
search, filter or price range narrows them), and **Yours already**. Click a group's heading to fold it away; it stays folded next time. They're in the order
**Sort** says: **Name**, **Creator** (those with none last) or **Store**; **Recently added** keeps the wishlist's own
order, as the store lists it.

![An open wishlist, with what isn't yours yet and what is](https://hoard.furryup.link/img/docs/wishlist-en.webp)

1. **Add products by link...** to put more in it.
2. A price that has gone down since Hoard last looked.

The filters on the left are the wishlist's own (before, its tags were above it):

- **Suggested**: words several of its products' names share, with how many have each. Click some to show only the
  products whose names have them all.
- **Your tags**: the tags you gave those of its products that are in your library.
- **Creators**: who made its products, with how many each. Click one to show only theirs.

They start again when you open another wishlist, or leave it. Above the groups:

- **Price**: a range, from and to, in one of the wishlist's currencies (the one most of its prices are in, to begin
  with; choose another beside it). A product priced in another currency, or with no price, is left out while a range
  is set. **Clear** clears the range.

The search box at the top narrows it down too.

Hoard for Unity's **Sets** pill doesn't list wishlists: they're what you want, not what you use together.

### Wishlist currency estimates

Choose **Convert prices to** in a wishlist to show estimated prices beside the
original amounts. Choosing a currency requests public reference rates from
[Frankfurter](https://frankfurter.dev/v1/); no product names, prices or account
information are sent. Rates are cached for an hour during the app session. The
rate date is shown; if a later refresh fails, older cached rates are marked.
If no rate is available, the original price stays visible. **Original prices**
turns estimates off. Price-range filters still use the selected original currency.
Checkout prices, taxes and payment-provider fees can differ from these estimates.

## Where sets are kept

Sets and wishlists are in `sets.json` in Hoard's app-data folder (see [Where Hoard keeps things](Where-Hoard-Keeps-Things)), and in
backups (**Settings**, **Backup**). A backup made while your hidden library is locked leaves hidden products out
of every set.

## JSON files

Open a set or wishlist and choose **Export JSON** to save a portable file. Hoard writes it in **Exported sets**, in
the folder for editable copies (beside **Unity packages**), named after the set, and shows it there; a second export
gets a new name, so nothing is written over. Use
**Import JSON...** in Sets and Wishlists to load one, or drop the file anywhere on Hoard's window:
several at once each come in, and Hoard opens the last. Import always creates a new entry, leaving existing sets and
lists unchanged. The same card in the corner shows each file as it's read and imported, of how many, then what came
in and any file that didn't, with why.

Files preserve product order, local product entries, notes, photos, photo marks,
wishlist prices and the chosen cover picture. Short-link credentials are excluded;
an imported set can be shared with a new link. Hidden products are omitted while
the hidden library is locked. The JSON contains the exported notes and product
information, so review it before sending it to someone else. Asset files themselves
are not included.
