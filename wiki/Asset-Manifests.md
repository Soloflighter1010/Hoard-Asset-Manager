An asset manifest is one small file, `asset-manifest.json`, at the top of the folder or zip a creator sells. It says what
the product is: its name, creator, version, the avatars it fits and what it needs. Hoard reads it, so nobody has to type
any of that in, and any other tool can read the same file. The format is open:
[docs/ASSET-MANIFEST.md](https://github.com/Soloflighter1010/Hoard-Asset-Manager/blob/main/docs/ASSET-MANIFEST.md).

## Add something that has one

Hoard reads asset manifests from 6.0 on.

1. In **Local**, choose [**Add your own**](Your-Own-Packages#adding-something), then the product's folder or zip. (Dropping it on the window or putting it in your
   sync folder works too.)
2. Hoard fills in the name, the creator, the picture, the tags and the link to its store page from the manifest. Anything you
   type yourself wins.
3. Its details say **Hoard ready**, with its version and what it needs, and which of those you already have.

A manifest with a mistake in it is left aside and the product is added as usual. `hoard-server manifest <folder or zip>` says
what's wrong with it. Hoard reads the file on your computer and never opens the links in it.

## Make one

For something you sell or give away:

- **On the website:** [the manifest maker](https://hoard.furryup.link/manifest.html). Choose your folder or zip, fill in what
  it is, and save the file. It works in your browser and uploads nothing. There's an example product to start from.
- **In Hoard:** **Make an asset manifest…** in the **Menu**. It saves the file in the folder for you.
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

## The browser extension

For creators. It starts a manifest from your product's own page, so you don't type in what the page already says. Open the
page on Booth, Gumroad, Payhip or itch.io and click Hoard's button in the toolbar. A guide opens beside it with the name,
your name and the link filled in, and the version if the page gives one. You choose your files, check it over and save.

It reads only the page you click its button on, and sends nothing anywhere. It isn't in the Chrome Web Store or on Firefox's
add-ons site, so you add it yourself:

### Chrome, Edge, Brave, Opera and Vivaldi

1. [Download it for Chrome](https://hoard.furryup.link/extension/hoard-asset-manifest-chrome.zip) and extract the zip to a folder
   you'll keep.
2. Open `chrome://extensions` (in Edge, `edge://extensions`) and turn on **Developer mode**.
3. Choose **Load unpacked** and pick the folder.
4. Pin **Hoard asset manifest** from the toolbar's puzzle-piece menu.

### Firefox

1. [Download it for Firefox](https://hoard.furryup.link/extension/hoard-asset-manifest-firefox.zip) (version 128 or newer). Leave it zipped.
2. Open `about:debugging#/runtime/this-firefox`.
3. Choose **Load Temporary Add-on…** and pick the zip. Firefox keeps it until you close Firefox.
