**Hoard for Blender** brings what Hoard has downloaded into Blender, so you can import a model without hunting for it,
unpacking it or downloading it again. It's for Blender 4.0 and newer.

## What it does

In the 3D View, open the sidebar (press **N**) and choose the **Hoard** tab.

- **Find a product:** everything Hoard has downloaded, with its picture. Search by name, creator, store or tag, or show
  one store or one of your [sets](Sets). **Only what Blender may open** hides products with no model, `.blend` file or
  archive in them.
- **As big as you like.** Your products are big pictures, a page at a time. The magnifying glasses with **+** and **-** make
  them bigger and smaller. Once one is as wide as the sidebar, drag the sidebar's edge: it grows with it. **Pictures** and
  **List** beside them switch between pictures and a list, and Blender remembers how you like it.
- **See what's in it.** Choose a product, and Hoard lists the models, `.blend` files and images in its downloads, the
  ones inside a `.zip`, a `.unitypackage`, or a `.unitypackage` in a `.zip` too. Nothing is unpacked to look, and what's
  in an archive is remembered, so the next look is instant.
- **Import** a model: `.fbx`, `.obj`, `.glb`, `.gltf`, `.vrm`, `.stl`, `.ply`, `.usd` and `.abc` (and `.dae`, in Blenders
  that still open it), with Blender's own importers. Only the file you chose is taken out of its archive. It goes in a
  collection named after its product.
- **Several at once:** tick the models you want, or choose **Tick All**, and import them together. Drag down the boxes to
  tick many. Each goes in a collection of its own inside the product's, so you can hide one without the others.
- **With its textures.** A model from a Unity package comes in with the images its Unity materials use, its colour and
  its normal map, where Blender alone would bring it in grey. A model that names its textures gets the ones of the
  same name from its download. Untick **With its textures** for the model alone. Shader effects (lilToon's or
  Poiyomi's outlines, glitter and the like) are Unity's: they don't come with it.
- **From a `.blend` file,** choose which collections, and objects that are in none, to bring in, or **Link instead** to use them from your library
  without copying them into your file.
- **Images:** **Add image** puts one in your file, and **As a material** makes a material that shows it, on the object
  you've selected.
- **Credit the creators.** **In This File** lists the products your file uses, and **Copy Credits** copies that list, as a
  list, as Markdown or by creator, to paste where you share it. Each product's link is its public page, never a page of
  your own as its buyer. It also says when Hoard has downloaded a newer version since you imported it, or when there's an
  update waiting in Hoard.
- **Store Page** and **Folder** open the product's page on its store, and its folder in your library. **Open in Hoard** shows
  it in the Hoard app (6.0 or newer).

A big package takes a moment to read. The status bar says how far it's got, and **Esc** stops it: of several models, those
that are in already stay. One import runs at a time. An import can be undone like anything else in Blender, several models in
one step.

It's in English, Japanese and Korean, whichever Blender is in.

## What it needs

- Blender 4.0 or newer.
- The Hoard app, 2.3.1 or newer, with some downloads. Hoard doesn't need to be running.
- For `.vrm` avatars, the [VRM add-on](https://extensions.blender.org/add-ons/vrm/) is worth having: with it, Blender
  brings in their expressions, springs and materials too. Without it, you get the model, its bones and its textures.

## Installing

1. On [Hoard's website](https://hoard.furryup.link/#blender), choose **Get Hoard for Blender**. It downloads
   `hoard-for-blender-<version>.zip`. Don't unpack it.
2. **Blender 4.2 or newer:** drag the `.zip` into Blender's window, and choose **OK**.
   **Blender 4.0 or 4.1:** choose **Edit › Preferences › Add-ons › Install...**, choose the `.zip`, then tick **Hoard**.

**To get its updates in Blender** (4.2 or newer), drag the **Get Hoard for Blender** button itself from the website into
Blender's window. The first time, Blender asks about Hoard's repository: choose **Add Repository...**, then drag the button in
again and choose **OK**. Or add it yourself: in **Edit › Preferences › Get Extensions**, open **Repositories**, choose
**+ › Add Remote Repository...** and paste `https://hoard.furryup.link/blender/index.json`. Then install **Hoard** from the
list there, and Blender offers its updates with your other extensions'.

It finds your library the same way the app does. If yours is somewhere else, choose the folder in the add-on's
preferences.

## Safe by design

- **It only reads your Hoard library.** Nothing in it is changed, moved or deleted. What it takes out of an archive goes
  in Blender's own temporary folder and is deleted once it's imported. Images are kept in your `.blend` file, so it has them
  wherever you share it.
- **Scripts aren't run.** A `.blend` file can have scripts in it. The add-on says so, and never turns on Blender's **Auto
  Run Python Scripts**. It never brings in or runs the scripts in a Unity package.
- **It checks Hoard's seal.** Hoard seals its catalog. If something else has changed it, nothing is imported from it and
  store links are hidden until Hoard writes it again: choose **Sync** in Hoard, then **Reload** in Blender.
- **It checks every file it takes out:** names that lead outside the folder are refused, and so are packages that claim
  impossible sizes. It uses the same code as Hoard's own **Look inside**.
- **Your library stays yours.** Your `.blend` file holds the name, creator, store and public page of what you imported, for the
  credits, and not the rest of your library. When you import from a `.blend` file, or an animation from an `.abc` or `.usd` file,
  Blender itself notes where that file is on your computer, as it always does. The add-on contacts nobody.

## If the panel says...

- **"Nothing here yet":** choose your Hoard downloads folder (the one with `catalog.json` in it) with **Choose Folder...**,
  or download something with Hoard first.
- **"Something other than Hoard changed your catalog":** see the seal note above.
- **"It's locked with a password", or "an archive inside an archive":** unpack it yourself, and add what's in it to
  [Local](Your-Own-Packages) to have it in the list.
- **"This Blender can't open .vrm files"** (or another kind): Blender's importer for it is switched off or gone. Turn it on in
  **Edit › Preferences › Add-ons**.
- **A model came in grey:** its download may not say which textures it uses. Find them under **Images**, select the object
  and choose **As a material**.
