**Hoard for Blender** brings what Hoard has downloaded into Blender, so you can import a model without hunting for it,
unpacking it or downloading it again. It's for Blender 4.0 and newer.

This page is a quick look. The [Hoard for Blender guide](Hoard-for-Blender-Guide) goes through everything it does, a part at a time, and
[what each version added](Hoard-for-Blender-Updates) has a page of its own.

## What it does

In the 3D View, open the sidebar (press **N**) and choose the **Hoard** tab.

![The Hoard tab beside the 3D View, with the mascot brought in](https://hoard.furryup.link/img/docs/blender-tab-en.webp)

1. What's listed: your downloads, or your Unity projects.
2. Search by name, creator, store or tag.
3. Big pictures or a list, and how big the pictures are.
4. Click a product's name to choose it.
5. Hides products with nothing for Blender in them.

- **[Find a product](Hoard-for-Blender-Guide#the-hoard-tab).** Everything Hoard has downloaded, with its picture. Search by name, creator, store or tag, or show one of
  your [sets](Sets).
- **[See what's in it](Hoard-for-Blender-Guide#looking-inside-a-download)** before you import: its avatars, models, materials and images, those inside a `.zip` or a
  `.unitypackage` too. Nothing is unpacked to look.
- **[Import a model](Hoard-for-Blender-Guide#importing-a-model)** with its textures, or [several at once](Hoard-for-Blender-Guide#several-models-at-once).
- **[Bring in a whole avatar](Hoard-for-Blender-Guide#prefabs)** as it is in Unity: every model, material and shape key, with its outfits on its own bones.
- **[Use its menu](Hoard-for-Blender-Guide#toggles):** the toggles and sliders it has in VRChat.
- **[Pose it](Hoard-for-Blender-Guide#pose-controls)** by its hands, feet, head, hips and tail (IK and FK).
- **[Make Unity materials Blender's](Hoard-for-Blender-Guide#unity-materials),** and [drag one onto a part](Hoard-for-Blender-Guide#dragging-a-material-onto-a-part).
- **[Play its particles](Hoard-for-Blender-Guide#particles),** and [bring in whole scenes](Hoard-for-Blender-Guide#scenes) lit as they were baked.
- **[Work with your Unity projects](Hoard-for-Blender-Guide#your-unity-projects):** import from them, or [send a model to one](Hoard-for-Blender-Guide#send-to-unity).
- **[Credit the creators](Hoard-for-Blender-Guide#in-this-file-and-your-credits)** of what your file uses.

It's in English, Japanese, Korean and Brazilian Portuguese, whichever Blender is in.

## What it needs

- Blender 4.0 or newer.
- The Hoard app, 2.3.1 or newer, with some downloads. Hoard doesn't need to be running.
- For `.vrm` avatars, the [VRM add-on](https://extensions.blender.org/add-ons/vrm/) is worth having: with it, Blender
  brings in their expressions, springs and materials too. Without it, you get the model, its bones and its textures.

## Installing

**Blender 4.2 or newer**, so that Blender offers its updates:

1. In **Edit › Preferences › Get Extensions**, open **Repositories**, choose **+ › Add Remote Repository...** and paste
   `https://hoard.furryup.link/blender/index.json`. (Or drag the **Get Hoard for Blender** button itself from
   [Hoard's website](https://hoard.furryup.link/#blender) into Blender's window: choose **Add Repository...**, then drag it in again and choose **OK**.)
2. Install **Hoard** from the list there. Blender asks to go online the first time: choose **Allow Online Access**.

Blender then offers each new version with your other extensions' updates. To look now, choose **Check for Updates** in
**Get Extensions**.

**Blender 4.0 or 4.1:** download `hoard-for-blender-<version>.zip` with **Get Hoard for Blender** (don't unpack it), choose
**Edit › Preferences › Add-ons › Install...**, choose the `.zip`, then tick **Hoard**. Install each new version the same way.

It finds your library the same way the app does. If yours is somewhere else, choose the folder in the add-on's
preferences.

## Safe by design

- **It only reads your Hoard library.** Nothing in it is changed, moved or deleted. The one thing it adds is a picture for
  [your own files](Hoard-for-Blender-Guide#pictures-of-your-own-files), in Hoard's folder for them. In a Unity project it writes only
  [a model you send there](Hoard-for-Blender-Guide#send-to-unity). What it takes out of an archive goes
  in Blender's own temporary folder and is deleted once it's imported. Images are kept in your `.blend` file, so it has them
  wherever you share it.
- **Scripts aren't run.** A `.blend` file can have scripts in it. The add-on says so, and never turns on Blender's **Auto
  Run Python Scripts**. It never brings in or runs the scripts in a Unity package. The one program it starts is Blender itself, to draw a
  picture, with scripts switched off there too.
- **It checks Hoard's seal.** Hoard seals its catalog. If something else has changed it, nothing is imported from it and
  store links are hidden until Hoard writes it again: choose **Sync** in Hoard, then **Reload** in Blender.
- **It checks every file it takes out:** names that lead outside the folder are refused, and so are packages that claim
  impossible sizes. It uses the same code as Hoard's own **Look inside**.
- **Your library stays yours.** Your `.blend` file holds the name, creator, store and public page of what you imported, for the
  credits, and not the rest of your library. When you import from a `.blend` file, or an animation from an `.abc` or `.usd` file,
  Blender itself notes where that file is on your computer, as it always does. The add-on contacts nobody.
