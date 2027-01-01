This is the whole of [Hoard for Blender](Hoard-for-Blender), a part at a time: every button, every setting, what each import
does to your file, and what the messages mean. For a quick look at what it does, the [Hoard for Blender](Hoard-for-Blender) page
is shorter.

What's new is marked with the version it came in: **New in 0.14.0**, or **New in 0.13.0**.

## On this page

- [What's new in 0.20.0](#whats-new-in-0200)
- [What's new in 0.19.0](#whats-new-in-0190)
- [What's new in 0.18.0](#whats-new-in-0180)
- [What's new in 0.17.0](#whats-new-in-0170)
- [What's new in 0.16.0](#whats-new-in-0160)
- [What's new in 0.15.0](#whats-new-in-0150)
- [What's new in 0.14.0](#whats-new-in-0140)
- [What's new in 0.13.0](#whats-new-in-0130)
- [What's new in 0.12.0](#whats-new-in-0120)
- [What's new in 0.11.0](#whats-new-in-0110)
- [What's new in 0.10.0](#whats-new-in-0100)
- [What's new in 0.9.0](#whats-new-in-090)
- [What's new in 0.8.0](#whats-new-in-080)
- [What you need](#what-you-need)
- [Installing and updating](#installing-and-updating)
- [Finding your library](#finding-your-library)
- [The Hoard tab](#the-hoard-tab)
- [The chosen product](#the-chosen-product)
- [Looking inside a download](#looking-inside-a-download)
- [Importing a model](#importing-a-model)
- [Several models at once](#several-models-at-once)
- [Blend files](#blend-files)
- [Images](#images)
- [Unity materials](#unity-materials)
- [Dragging a material onto a part](#dragging-a-material-onto-a-part)
- [Prefabs](#prefabs)
- [Outfits on your avatar](#outfits-on-your-avatar)
- [Toggles](#toggles)
- [Pose controls](#pose-controls)
- [Particles](#particles)
- [Constraints](#constraints)
- [Shape keys](#shape-keys)
- [Scenes](#scenes)
- [Import settings](#import-settings)
- [Your Unity projects](#your-unity-projects)
- [Send to Unity](#send-to-unity)
- [In This File and your credits](#in-this-file-and-your-credits)
- [The Asset Browser](#the-asset-browser)
- [Pictures of your own files](#pictures-of-your-own-files)
- [The add-on's preferences](#the-add-ons-preferences)
- [What it reads, writes and runs](#what-it-reads-writes-and-runs)
- [Where it keeps things](#where-it-keeps-things)
- [What the import message means](#what-the-import-message-means)
- [Troubleshooting](#troubleshooting)
- [FAQ](#faq)

## What's new in 0.20.0

- **The tab is in sections** that fold, with **Pose Controls** above **Toggles**. See [The Hoard tab](#the-hoard-tab).
- **Only the pose controls show while you pose.** An avatar's other bones are out of the way until you ask for them. See
  [What shows while you pose](#what-shows-while-you-pose).
- **Work on a mesh without its Mask modifiers,** and no toggle adds them again. See [Working on its meshes](#working-on-its-meshes).
- **Pick a Control, Hair, Ears and Clothes, and Keyframes and IK/FK are gone:** they made the tab hard to use. An avatar that has controls for its hair
  keeps them until you take them away. See [About all of them](#about-all-of-them).

## What's new in 0.19.0

- **Eyes that look at something.** Move a ball in front of the face, and both eyes follow it, the head too if you like. See [Eyes](#eyes).
- **One control curls a tail,** and a tail can stay where it is as the hips move. See [Tails](#tails).
- **Turn the body round its middle,** for a flip or a fall, in place of its hips. See [The body](#the-body).
- **The same pose on the other side,** as in a mirror, with Blender's own **Paste Pose Flipped**. See
  [The same pose on the other side](#the-same-pose-on-the-other-side).

## What's new in 0.18.0

- **A hand that stays where you put it.** Choose what a hand, a foot, an elbow, a knee or the head goes with: the hips, the chest, the floor or
  nothing. See [What a control goes with](#what-a-control-goes-with).
- **The ring at the chest turns too.** See [The body](#the-body).
- **Circles in place of bones** for what you turn (FK), so they're easy to tell from the rings you move (IK).

## What's new in 0.17.0

- **Fingers.** Close a hand with a slider, curl one finger by itself, or choose one of six hand poses. See [Hands](#hands).
- **Feet that roll.** One control at the heel lifts a foot over its toes, or sets it down on its heel. The toes have controls too. See
  [Feet](#feet).
- **Shoulders go along.** Raise a hand, and its shoulder goes up a little. See [How much goes along](#how-much-goes-along).

## What's new in 0.16.0

- **The neck, the chest and the forearms go along.** Turn the head, and the neck takes half of it. Twist a hand, and its forearm twists too.
  How much is up to you. See [How much goes along](#how-much-goes-along).
- **A circle on the floor** moves and turns the whole avatar, its hands and feet too. See [The body](#the-body).
- **Posing is smoother.** The rings stay under your mouse, and Blender keeps up with Hoard's tab open.
- **Brazilian Portuguese,** when Blender is in it.

## What's new in 0.15.0

- **A control for the head and one for the hips.** Move the ring round the head, and the neck follows. Move the square round the hips, and
  the whole body goes along. See [The body](#the-body).
- **Blender's Auto IK works** on an avatar's arms, legs, back, head and tail. See [Auto IK](#auto-ik).
- **IK, FK and Off** for each arm, leg and tail. See [Arms and legs](#arms-and-legs).
- **Toggles that swap a material** put on the other one with its pictures, where the part could turn blank.
- **Materials of a shader Hoard doesn't know** come in by what their pictures and colours are called, not white. See
  [Unity materials](#unity-materials).

## What's new in 0.14.0

- **The mascot shows how far an import has got.** It's built as an avatar while you wait, in place of a bar. See
  [Importing a model](#importing-a-model).
- **All of an avatar's menus, folded away.** Each menu opens and closes, there's a search, a star is on what's on by default, and what was
  missing from some menus is there. See [Finding your way in its menus](#finding-your-way-in-its-menus).
- **Decals.** Poiyomi's decals, and lilToon's second and third colours, come in with the material. See
  [Unity materials](#unity-materials).
- **An avatar with a lot of materials** no longer freezes Blender, or has it closed. See
  [Avatars with a lot of materials](#avatars-with-a-lot-of-materials).
- **Particles are right at any frame,** and still face you once a file is saved and opened again. See [Particles](#particles).

## What's new in 0.13.0

- **An avatar's whole menu.** Its toggles and sliders work out together, as in VRChat, and also resize, move and turn bones, and change a
  material's colours, glow and transparency. See [Toggles](#toggles).
- **Bend the back by the chest.** Move the ring at an avatar's chest, and its back bends from the hips up. See [The body](#the-body).
- **Twist bones are yours to pose.** A bone that one of the avatar's constraints turns can be posed by hand too. See
  [Constraints](#constraints).

## What's new in 0.12.0

- **Pose controls that join up.** An avatar's body gets bones that go from joint to joint, from its hips to its head, with a line to each
  shoulder, leg and tail. See [Pose controls](#pose-controls).
- **Tails.** Move the tip of a tail, and the tail follows (IK), or turn it bone by bone (FK). See [Tails](#tails).
- **Particles are Blender's own.** Unity's particle systems become Blender's particle emitters rather than geometry nodes, so Blender's
  **Particles** settings work on them, they're lighter, and they go nearer to where Unity's do. See [Particles](#particles).

## What's new in 0.11.0

- **A scene's baked lighting.** A Unity scene comes in lit as it was baked in Unity. Hoard's tab turns that off and on, and sets how strong
  it is. See [Baked lighting](#baked-lighting).

## What's new in 0.10.0

- **Particle systems.** The fire, sparks, smoke and rain of a prefab or a scene come in too, and play with the timeline. Hoard's tab lists
  them, to show or hide. See [Particles](#particles).

## What's new in 0.9.0

- **Avatars have a list of their own,** apart from outfits and props, in a download and in your Unity projects. See
  [Looking inside a download](#looking-inside-a-download).
- **A bar you can't miss** says how far an import has got. See [Importing a model](#importing-a-model).
- **Pose controls.** Move an avatar's hand or foot, and its arm or leg follows. See [Pose controls](#pose-controls).

## What's new in 0.8.0

- **Scenes.** Import a whole Unity scene, with every model and prefab in it where the scene has it. See [Scenes](#scenes).
- **Install it so updates come.** Add Hoard's repository to Blender, and install from there. A copy installed by dragging the `.zip` in
  never updates. See [Installing and updating](#installing-and-updating).
- **Packages, `.zip`s and Assets stand out** in the folders, each with its own icon. See [Folders](#folders).
- **Drag a material by its picture,** as well as by its name. See [Dragging a material onto a part](#dragging-a-material-onto-a-part).
- **Big prefabs no longer stop with "Singular matrix".** See [Prefabs](#prefabs).
- **Shape keys a prefab sets come in as it sets them,** where some came in at 0. See [Shape keys](#shape-keys).
- **Your Unity projects are listed with any Hoard,** not only Hoard 6.0 beta 10 and newer, and a project the Creator Companion or ALCOM
  wrote with `/` or a slash at the end is no longer left out. See [Your Unity projects](#your-unity-projects).
- **Settings before each import:** how big it comes in, where, and what comes with it, kept from one import to the next. See
  [Import settings](#import-settings).

## What you need

- **Blender 4.0 or newer.** One download works in all of them: as an add-on in Blender 4.0 and 4.1, and as an extension from 4.2.
- **The Hoard app,** 2.3.1 or newer, with some downloads. Hoard doesn't need to be running while you use Blender. **Open in Hoard**
  needs Hoard 6.0 or newer.
- **For `.vrm` avatars,** the [VRM add-on](https://extensions.blender.org/add-ons/vrm/) is worth having. With it, Blender brings in a
  `.vrm`'s expressions, springs and materials too. Without it, Blender's own glTF importer brings in the model, its bones and its
  textures.
- **No graphics card is needed.** The pictures it draws are drawn on the processor.
- **Blender's own FBX add-on** has to be switched on to bring in prefabs and scenes, and to send a model to Unity. It's on unless
  you've switched it off.

## Installing and updating

### Blender 4.2 or newer

Install it from Hoard's repository, so that Blender offers you each new version:

1. In **Edit › Preferences › Get Extensions**, open **Repositories**, choose **+ › Add Remote Repository...** and paste
   `https://hoard.furryup.link/blender/index.json`. Or drag the **Get Hoard for Blender** button itself from
   [Hoard's website](https://hoard.furryup.link/#blender) into Blender's window: choose **Add Repository...**, then drag it in again and
   choose **OK**.
2. Install **Hoard** from the list there. The first time, Blender asks to go online: choose **Allow Online Access**.

From then on, Blender offers each new version with your other extensions' updates. To look for one now, choose **Check for Updates**
in **Get Extensions**.

### Blender 4.0 or 4.1

Blender 4.0 and 4.1 have no extension repositories. Download `hoard-for-blender-<version>.zip` with **Get Hoard for Blender** on
[Hoard's website](https://hoard.furryup.link/#blender), and don't unpack it. Choose **Edit › Preferences › Add-ons › Install...**,
choose the `.zip`, then tick **Hoard**. Install each new version the same way.

### Why a `.zip` dragged in doesn't update

When you drag the `.zip` into Blender 4.2 or newer, Blender keeps that copy in its own **Local** repository. **Local** has nowhere to
get updates from, so Blender never offers one, even once Hoard's repository is added. **New in 0.8.0:** the website, this wiki and
every release's notes give the repository first.

To move a copy you installed from the `.zip`:

1. Add Hoard's repository, as above.
2. Remove **Hoard** where it says **Local** (in **Get Extensions**, or **Add-ons**).
3. Install **Hoard** from Hoard's repository.
4. If you had chosen your library's folder in its preferences, choose it again.

### Switching it off

Untick **Hoard** in **Add-ons**, or remove it in **Get Extensions**. Whatever it was reading stops, and its tab goes. What you
imported stays in your files.

## Finding your library

Hoard for Blender reads your library where Hoard keeps it: the downloads folder chosen in Hoard's **Settings**, or Hoard's own
default when you haven't chosen one. You don't need to tell it anything.

If your library is somewhere else (on another drive, say, from another computer), open the add-on's preferences and choose
**Hoard's downloads folder**: the folder with `catalog.json` in it. Leave it empty to go back to the folder chosen in Hoard. When the
panel can't find a library, it shows **Choose Folder...** for the same thing.

**Reload**, the round arrow beside the search, reads your library again. Choose it after Hoard has downloaded something, or after a
**Sync**.

### Hoard's seal

Hoard seals its catalog, so that Blender can tell it was Hoard that wrote it. If something other than Hoard has changed it, the
panel says so, nothing is imported from it, and store links are hidden. Choose **Sync** in Hoard, which writes it again, then
**Reload** in Blender.

A product is also left out when its entry breaks one of Hoard's promises: text that isn't plain, a path that leads outside your
library, or a link to some other site than its store.

## The Hoard tab

In the 3D View, press **N** to open the sidebar, and choose the **Hoard** tab.

It's in sections (0.20.0). Click one's name to open or close it, and drag it by the dots at its right to put it somewhere else. All but **Library** are closed at first:

- **Library:** your products, to import from. The one you choose is in it, under **Chosen Product**. See [The chosen product](#the-chosen-product).
- **Pose Controls:** rings and other controls to pose the avatar you've selected. See [Pose controls](#pose-controls).
- **Toggles:** the toggles of the avatar you've selected, once you've imported one that has some. See [Toggles](#toggles).
- **Materials and Effects:** materials that were left plain, particles and a scene's baked lighting, when there are any. See
  [Avatars with a lot of materials](#avatars-with-a-lot-of-materials), [Particles](#particles) and [Baked lighting](#baked-lighting).
- **Send to Unity:** sending a model to a Unity project. It's there when Hoard has a project to send to. See [Send to Unity](#send-to-unity).
- **In This File:** what your `.blend` file uses, with the credits list. See [In This File and your credits](#in-this-file-and-your-credits).

![The Hoard tab: the library open, and a closed section for each of the rest](https://hoard.furryup.link/img/docs/blender-tab-en.webp)

1. What's listed: your downloads, or your Unity projects.
2. Search by name, creator, store or tag.
3. Big pictures or a list, and how big the pictures are.
4. Click a product's name to choose it.
5. Hides products with nothing for Blender in them.

More in **Library**:

- **Downloads** and **Unity projects** choose what's listed: what Hoard has downloaded (with your own files in **Local**), or the
  [Unity projects](#your-unity-projects) Hoard has.
- **Search** finds a product by any word in its name, creator, store or tags. Every word you type has to match. In **Unity
  projects**, it searches their names.
- **Reload** reads your library again.
- **All stores** shows one store's products.
- **All sets** shows the products in one of the [sets](Sets) you've made in Hoard. It's there once you have one.
- **Pictures** and **List** show your products as big pictures, a page at a time, or as a list with each one's creator. Blender
  remembers which you like, in every file.
- The magnifying glasses with **-** and **+** put more pictures side by side, or fewer. Once one picture is as wide as the sidebar,
  drag the sidebar's edge to make both bigger. Hover over one to see the product's whole name and its creator.
- The arrows below the pictures turn to the next page or the one before, and say which you're seeing.
- **Only what Blender may open** (on at first) hides products with no model, `.blend` file or archive in their downloads. The number
  beside it is how many are listed.

The tab is in English, Japanese, Korean and Brazilian Portuguese, whichever Blender is set to.

## The chosen product

Choose a product, by its picture's name or its line in the list, and **Chosen Product** shows:

- **Its name,** and its creator and store. For one of your Unity projects, where the project is.
- **Its note, and yours,** each in a box: what its store says about it, and the note you wrote for it in Hoard.
- **Make Its Picture,** for something in **Local**. See [Pictures of your own files](#pictures-of-your-own-files).
- **Store Page** opens its page on its store in your browser.
- **Folder** opens its folder in your library.
- **Open in Hoard** shows it in the Hoard app (6.0 or newer), at its details: its updates, tags and note.
- **What's in it,** once its downloads have been read. A big package takes a moment the first time: **Looking inside...** says how
  far it's got.

## Looking inside a download

Hoard for Blender reads what's in each download without unpacking it: a `.zip`, a `.unitypackage`, or a `.unitypackage` inside a
`.zip`. What's in each archive is remembered, so the next look is instant, and read again when the archive changes.

The buttons above the files are the kinds it found, each with how many:

| Button | What it lists |
|---|---|
| **Avatars** | Unity prefabs (`.prefab`) with VRChat's Avatar Descriptor, and those made from one (its variants). **New in 0.9.0.** See [Prefabs](#prefabs) |
| **Prefabs** | Every other Unity prefab: an outfit or a prop as it's set up in Unity, with its materials. See [Prefabs](#prefabs) |
| **Scenes** | Unity scenes (`.unity`). **New in 0.8.0.** See [Scenes](#scenes) |
| **Models** | `.fbx`, `.obj`, `.glb`, `.gltf`, `.vrm`, `.stl`, `.ply`, `.usd` (`.usda`, `.usdc`, `.usdz`), `.abc` and `.dae` |
| **Blend files** | Blender's own `.blend` files |
| **Materials** | Unity materials (`.mat`), made into Blender's |
| **Images** | `.png`, `.jpg`, `.tga`, `.tif`, `.bmp`, `.psd`, `.exr`, `.hdr` and `.webp` |

Prefabs, scenes and materials are listed from Unity packages and your Unity projects, where Unity keeps what they need to be read.

### Search

When a product has more than 12 files, a search box is above them. Type words from a file's name, or from the name of a folder
it's in. It looks in every folder, and the numbers on the buttons above show how many of each kind match.

### Folders

When there are more than 12 files, you see them in the folders they're in, a folder at a time, with how many files are in each.
Click a folder to open it, and the line above them to go back out. A folder that holds nothing but one other is opened straight
through. The folder button beside the search turns this off, for one long list.

**New in 0.8.0:** where the files came from has its own icon. A Unity package has a box, a `.zip` a zip, and the **Assets** and
**Packages** that a project or a package keeps its files in a drive, with each package in a project's **Packages** a box too. The
folder they're all in is in a frame at the top, and hovering over one says what it is.

### Pictures of the files

Each file has a picture: the one Unity keeps of it in its package. An image Unity kept none of, or one in a `.zip`, has a picture
made from it as you scroll to it. The small copies are kept in the add-on's own folder, so the next look is quicker. In a Unity
project, prefabs, models and materials are drawn for you (see [Your Unity projects](#your-unity-projects)). A file with no picture
has its kind's icon.

**Pictures** and **List** above the files work as they do for your products: big pictures, a page at a time, or a line for each, with
the chosen one's picture below its **Import**. The magnifying glasses make the pictures bigger and smaller, up to the sidebar's
whole width. Unity's own pictures are 128 pixels across, so an image drawn bigger than that is read from the download itself to be
sharp. Models, materials and prefabs have only Unity's.

In the pictures, click a file's name to choose it. Once a picture is big enough, the button beside its name imports it straight
away. Hover over a name to see the whole of it, and where the file is.

### What couldn't be read

An archive that couldn't be read is named below the files, with why: damaged, locked with a password, packed in a way Blender
can't read, or an archive inside an archive. See [Troubleshooting](#troubleshooting).

## Importing a model

Choose a model and **Import**. Hoard for Blender:

1. Takes just that file out of its archive, into Blender's own temporary folder. A file that isn't in an archive is read where it is.
2. Imports it with Blender's own importer for its kind: for `.fbx`, Blender 4.5's faster one where it's there, else the classic one.
3. Puts it in a collection named after its product, made once in your scene and used for everything else you import from that product.
4. Deletes what it took out.

Its [import settings](#import-settings), which **Import** shows first, are:

- **With its textures** (on at first) gives the model the textures in its download. For a model from a Unity package, that's the
  images its Unity materials use: their picture, colour and normal map, where Blender alone would bring it in grey. For any model,
  it's the pictures it names, found by name nearest to it in the download. A `.gltf` or `.obj` in a `.zip` gets the files it names
  beside it (its `.bin`, its pictures, its `.mtl`). Shader effects such as lilToon's or Poiyomi's outlines and glitter are Unity's: they
  don't come with it.
- **Keep shape keys in range** (for an `.fbx`, on at first). See [Shape keys](#shape-keys).
- **Scale** and **At the 3D cursor:** how big it comes in, and where. See [Import settings](#import-settings).

Some kinds need more:

- **`.vrm`:** with the VRM add-on, its expressions, springs and materials come too. Without it, the panel says what you'd get with it.
- **`.abc` and `.usd` with animation:** Blender reads the animation from the file as it plays. That file is kept until Blender
  closes, and then the animation is gone. To keep it, unpack the download yourself and import it from there.
- **`.dae`:** only in Blenders that still have Collada.
- **A kind your Blender can't open:** the panel says **This Blender can't open .x files.** Its importer is switched off, or gone.
  Turn it on in **Edit › Preferences › Add-ons**.

The images are packed into your `.blend` file, so it has them wherever you take it. A picture two models use is in your file once.

**New in 0.14.0:** Hoard's mascot shows how far an import has got, near the bottom of every 3D View. It begins hollow and grey, gets its
armature bone by bone, and then its colours from its feet up. Once everything is in, it opens its eyes, hops and waves, and goes. Beside
it are what's coming in, what Hoard is doing now, and how much of all of it is done, from reading it to its last texture. The mascot is
at the top of the Hoard tab too, with an **X** to stop the import. **Esc** stops it too. Once Blender has begun to bring something in, the **X** waits, and **Esc** is what stops it.

One import runs at a time: while one is under way, another waits for it. An import is undone like anything else in Blender, in one step.

## Several models at once

When a product has more than one model, each has a tick box.

- Tick the ones you want, or choose **Tick All** for every model shown that your Blender can open. **Untick All** clears them.
- Drag down the boxes to tick many.
- What you tick stays ticked as you open other folders, or search.
- Below them, it says how many are ticked and how big they are, and **Import 3 Models** brings them all in, with one look at the
  [import settings](#import-settings) for all of them.

Each goes in a collection of its own inside the product's, named after the model, so you can hide one without the others. The
archive is read once for all of them. Beside the mascot it says which it's on, and **Esc** stops between two of them: those already in stay.
One that's damaged doesn't stop the rest; the message says which didn't come in. It's all one step to undo.

## Blend files

Choose a `.blend` file and **Choose what to import...**. A window lists its collections that have something in them, and the objects
that are in no collection, all ticked. Untick what you don't want, and **Import**. A file with more than 40 of them shows the first 40,
and brings in the rest too.

- **Link instead** uses what you chose from your library, without copying it into your file. It can't be edited in your file, and
  it's lost if Hoard moves or replaces the download. It's there only for a `.blend` file that isn't inside an archive, as a file taken
  out of one is deleted afterwards.
- **Scripts aren't run.** When the file has scripts or text in it, the window says how many. Hoard for Blender never turns on
  **Auto Run Python Scripts**.
- What you bring in gets its missing textures from the download too, as a model does, unless it's linked.

## Images

Choose an image:

- **Add image** puts it in your file. Nothing uses it yet, so Blender keeps it for you: find it wherever Blender asks for an image,
  such as an Image Texture node.
- **As a material** makes a material that shows it, and puts it on the object you've selected, in its chosen material slot. With
  nothing selected, the material is made and kept in your file for you to use.

## Unity materials

Choose a material and **Import** (its [import settings](#import-settings) are **With matcaps** and **With glow**) to make a Blender material that looks like the Unity one, with its textures. It goes on the object
you've selected, in its chosen material slot. With nothing selected, it's made and kept in your file.

It reads materials made for Unity's own Standard shader, URP's Lit, lilToon and Poiyomi. The Blender material is a Principled BSDF
with:

- the main picture and its colour, repeated and moved as the material says;
- its see-through parts, when they matter;
- its normal map;
- how metallic and how rough it is;
- what glows, and how strongly;
- its matcaps: Poiyomi's four and lilToon's two, with their masks, colours and how they're blended. Each is in a frame with its name
  in the Shader Editor;
- its decals (**new in 0.14.0**): Poiyomi's four, and lilToon's second and third colours. Each is where its shader puts it, with its size,
  turn, mirroring, UV map, masks, colour, blending and glow, in a frame of its own in the Shader Editor. A decal that moves by itself
  keeps still.

**A shader Hoard doesn't know** (**new in 0.15.0**) says nothing about what its settings are for, so Hoard goes by what they're called: the
likeliest picture or colour is the main one. Layers that each have a switch, a picture and a colour come in one over the other. It may
look plainer than in Unity.

Outlines, glitter, dissolves and other shader effects stay in Unity. A material that's a variant of another takes what it doesn't set
itself from that one. When a picture it uses isn't in the download, the message says how many couldn't be found.

## Dragging a material onto a part

You can put a material straight onto the part of something where you want it.

1. Press on the material's name, or **new in 0.8.0**, on its picture.
2. Move the pointer, out of Hoard's tab and into the 3D View. A card with its picture and name goes along with the pointer.
3. The faces it would go on light up as you pass over them, and the card says which part that is.
4. Let go, and it's imported onto that part: into the material slot of the face you let go over. It comes in with the
   [import settings](#import-settings) as they are, without asking.

**Esc**, or a right click, stops it. A press that doesn't move just chooses the material.

## Prefabs

A Unity package's prefabs are its avatars and outfits as their maker, or you, set them up. Choose **Avatars** or
**Prefabs** in a product's list, choose one, and **Import**. Hoard for Blender puts it together as it is in Unity: every model it uses, each part where Unity has
it, with its Unity materials and its shape keys as they're set.

### What's in It

**What's in It**, below **Import**, lists a prefab's parts without importing it: what's in what, each part's materials, and which are
hidden at first. It says whether it's a whole avatar, how many parts it has, and how many files it uses that aren't in the download.
With more than 12 parts, you can search them, by a part's name or its material's. It shows up to 60 parts.

### Its import settings

**Import** shows these first (see [Import settings](#import-settings) for how):

| Setting | On at first | What it does |
|---|---|---|
| **Merge armatures** | Yes | An outfit's bones become the avatar's own, as they do when the avatar is built in Unity. Off, each outfit keeps its own armature, which moves where the avatar does but not as it's posed |
| **Put it on the avatar** | Yes | An outfit's own prefab goes on the avatar that's in your file already. See [Outfits on your avatar](#outfits-on-your-avatar). Only with **Merge armatures** on |
| **With its constraints** | Yes | VRChat's constraints, and Unity's own, become Blender's. See [Constraints](#constraints) |
| **Keep shape keys in range** | Yes | No shape key is set further than Unity shows it. See [Shape keys](#shape-keys) |
| **Hide what Unity hides** | Yes | What's switched off in Unity is hidden here too. Off, it's shown |
| **Set up its toggles** | Yes | Its toggles go under [Toggles](#toggles). Off, none are kept |
| **With its particle systems** | Yes | Unity's particle systems become Blender's. See [Particles](#particles) |
| **With Unity's materials** | Yes | Each part gets its Unity materials, made into Blender's. Off, each keeps the ones its model came with, and their main textures |
| **With matcaps** | Yes | The matcaps of its Unity materials. Only with **With Unity's materials** on |
| **With glow** | Yes | What glows in its Unity materials. Only with **With Unity's materials** on |
| **Scale** | 1 | How big it comes in, from Unity's size |
| **At the 3D cursor** | No | It comes in where the 3D cursor is |

An outfit put on an avatar that's in your file stays the avatar's size, on the avatar, whatever **Scale** and **At the 3D cursor** say.

### It starts as the avatar does in the game

A prefab can hold ten outfits, all switched on in Unity, that the avatar begins without. Hoard for Blender works out how the avatar
begins, from its own animator, from VRCFury and from Modular Avatar, with every setting at its default.

- **What starts off is in your file, but hidden.** Switch it on under [Toggles](#toggles), or click its eye in the Outliner. To have it
  all shown, untick **Hide what Unity hides** in the [import settings](#import-settings).
- **Parts a shader doesn't draw** (Poiyomi's and lilToon's UV tile discard) are left out by a **Mask** modifier called **Hidden in
  Unity**. To see them, switch it off or remove it. See [Working on its meshes](#working-on-its-meshes).
- **Clothes by themselves are shown,** even when their toggle begins off.

### Bones and materials

- **Bone collections.** The avatar's bones are in one bone collection for each armature it's made of, called what it's called in Unity.
- **Materials** for Unity's own shaders, lilToon and Poiyomi become Blender's, as for a [Unity material](#unity-materials). A part
  that Unity gives none of its own keeps its model's material, with the textures found for it.
- **Unity's own meshes,** cubes, spheres and planes, come in the size Unity has them.

### Not brought in

PhysBones, contacts, lights, sounds and animations stay in Unity. The avatar's animator is read only to work out how it
begins.

### When it uses files from elsewhere

A prefab made with files from another download (an avatar set up in your own project, say) comes in without them, and the message
says how many it couldn't find. If you export a prefab from Unity yourself, keep **Include dependencies** ticked, so that all it uses
is in the package.

### Big prefabs

A prefab with many parts takes a while. Beside the mascot it says which model it's on, and **Esc** stops it. A prefab is all or nothing:
stopped partway, or when one of its models won't open, nothing of it stays in your file.

**New in 0.8.0:** a big prefab no longer stops with "Singular matrix". That happened when the first bone an outfit's mesh is on was
scaled to nothing in Unity, as parts that are switched off often are. Now those points are fitted on the other bones they're on, or
as near as Hoard can, the rest comes in as before, and the message names the parts.

### Avatars with a lot of materials

**New in 0.14.0.** A picture takes many times its file's size once Blender shows it, in your computer's memory and on its graphics card. An
avatar with a lot of materials could freeze Blender for minutes, or have it closed.

- **One material at a time.** In a 3D View that shows materials, those with a lot of pictures are loaded one at a time, beside the
  mascot. **Esc** stops there, and the rest stay one plain colour.
- **Only what there's room for.** Hoard adds up what its pictures will take, and leaves the materials there's no room for plain, those on
  hidden parts first. The import message says how many.
- **Load them when you want.** **Materials Left Plain**, in Hoard's tab, shows when there are some. **Load on What's Selected** loads those
  on the objects you've selected, and **Load Them All** goes on until memory runs low, or you press **Esc**.
- **A toggle that brings out a hidden part** loads that part's materials, when there's room.
- **Nothing is lost.** A plain material still has all its textures and settings in the Shader Editor.
- **If memory runs low while a prefab comes in,** Hoard stops it before Windows or Linux would close Blender, takes it back, and says so, as
  it does for scenes.

To have less to load, untick **With matcaps**, or **With Unity's materials**, in the [import settings](#import-settings).

## Outfits on your avatar

An outfit goes on an avatar's own bones, so posing the avatar moves its clothes too.

- **In one prefab:** when an avatar's prefab has its outfits in it, they go on its bones as it's put together. VRCFury's and Modular
  Avatar's settings say which bone each goes on. For an outfit with neither, the bones' names do, even when its maker put something
  before or after every one ("Hips_Jacket").
- **An outfit's own prefab** goes on the avatar that's in your file already: the one you've selected (or whose mesh you've
  selected), or the only one there is. It doesn't matter if you've moved, scaled or posed the avatar since, or brought it in another
  way: the outfit is laid over it by where the bones they share are. Untick **Put it on the avatar** to bring it in by itself.
- **Bones the avatar hasn't got** (a skirt's, a tail's, a jacket's strings) are added to it.
- **Something with no bones of its own,** a hat or glasses, goes on the bone it's for, such as the head.
- **Shape keys that follow the body.** Where an outfit's shape keys follow the body's in Unity (VRCFury's Blendshape Link), they do in
  Blender: each has a driver, so moving the body's moves the outfit's. **New in 0.8.0:** a shape key the outfit's own prefab sets
  otherwise is kept as it sets it, and doesn't follow.
- **A whole character isn't put on another.** Something with eyes that move or a mouth that speaks is someone, not something to wear.

When there's no avatar to put it on, or no telling which, it comes in by itself. The message says **Put Jacket on Avatar** when it
went on one.

## Toggles

Select an avatar you've imported, or any part of it, and open **Toggles**. Its toggles are listed, under the menus they're in: the toggles
and buttons of its own menu in VRChat, worked out from its animators, and those made with VRCFury or Modular Avatar.

![An avatar's toggles in Hoard's tab: its party hat on, and its bow off](https://hoard.furryup.link/img/docs/blender-toggles-en.webp)

1. Blue is on: the party hat shows.
2. Grey is off: the bow is hidden. Click one to change it.
3. Effects can have toggles too, such as these sparkles.

- Each one shows or hides what it does in VRChat, and sets the same shape keys, so the body under a jacket is hidden with the jacket
  on.
- What two toggles set is as the last one that's on has it, and as it was before any when none is.
- The toggles of an outfit picker, that share one of the avatar's settings, turn each other off, as they do in VRChat.
- Turning one off puts its shape keys back as they were when it came in.
- They're kept in your `.blend` file, on the avatar, so they work without the download, and after you rename things.
- An outfit you put on the avatar adds its own.
- A toggle is undone like anything else.

A radial puppet in its menu is a slider, with buttons for 0, 25, 50, 75 and 100. The avatar's animators are kept with it, so the toggles
and sliders of its menu work out together, as they do in VRChat: what one does can depend on another, and one that only does
something with another on is listed too. A two-axis puppet is a slider for each way it moves, from -100 to 100.

### Finding your way in its menus

**New in 0.14.0.** An avatar's menus are as they are in VRChat, each in the menu it's in.

- **Click a menu's name** to open or close it. Beside it is how many of its toggles are on, such as 2 / 9. **Shift**-click does the same with
  the menus in it. An avatar with more than 14 toggles begins with its menus closed.
- **Search** with the box at the top: part of a toggle's name, or a menu's.
- **A star** is beside each toggle that's on by default.
- **Reset Toggles,** the arrow that turns back, puts every toggle and slider back to how the avatar has it by default.
- **The ghost** lists what only works in VRChat too, greyed out, so you can see that nothing is missing.
- Up to 120 are shown at once. Search for one that isn't among them.

An avatar that came in with an earlier version has the menus and the search. Import it again for the stars, and for the toggles that were
missing.

### What toggles and sliders change

**New in 0.13.0**, but for the first row:

| They change | How it goes in Blender |
|---|---|
| What's shown, and shape keys | As in VRChat |
| The size, place and turn of a bone or a part | On top of your own pose: turn a tail yourself, and a slider that moves it goes on from there. Clear the bone's pose, and it's as the slider has it from the next press |
| A material's colours, glow, matcaps, transparency, and how far it's dissolved | The part gets a copy of its material, called "(toggled)", while it isn't as it began. Its own comes back as you've changed it. If you've put another material on the part yourself, it stays |
| Which material a part has | The other one, made as the avatar came in |
| Which tiles of its UV map a Poiyomi or lilToon material leaves out | By a **Mask** modifier, as a clothing toggle on one mesh does |

- **Bones begin as the avatar's animators have them,** not as they lie in its model: a tail may already be up.
- **A walking or sitting avatar's own bones** (arms, legs, spine, head) are only resized, as in VRChat its walking decides how they turn.
- **More in its VRChat menu that Hoard can't show in Blender** counts the rest, which the ghost lists: sounds, effects that only a camera or a screen shows, or what
  only switches a headset's face tracking on. The shape keys of face tracking are on the mesh, for you to set. An avatar whose animators are
  too large to keep in your file has only the toggles that show, hide or set shape keys, and the others are counted here too.
- Untick **With Unity's materials** in the [import settings](#import-settings), and toggles leave materials alone.

### Working on its meshes

**New in 0.20.0.** A toggle that leaves out part of a mesh, such as the body under a jacket, does so with a **Mask** modifier called **Hidden in Unity**. To work on
the mesh without it:

- **Press Mask Modifiers** in **Toggles** to remove them from all of the avatar's meshes. Its toggles don't add them again until you press it once more,
  and go on doing everything else. The button is there when a toggle leaves out part of a mesh.
- **Or remove one yourself,** as any modifier. It stays off, and **Add Them Back**, below that button, brings it back.
- **Without them, all of the mesh shows,** and all of it goes to Unity with [Send to Unity](#send-to-unity).

## Pose controls

**New in 0.9.0.** Select an avatar you've imported, or any part of it, and open **Pose Controls**. **Add IK and FK Controls** gives it
these, and leaves you in Pose Mode:

- **A ring** at each hand and foot. Move it, and the limb follows. Turn it, and the hand or foot turns.
- **A small ball** behind each elbow, and in front of each knee. It's where the elbow or knee points.
- **A ball** at the tip of its tail, if it has one (**new in 0.12.0**). Move it, and the tail bends to it.
- **A square at its hips** (**new in 0.15.0**). Move or turn it, and the whole body goes along.
- **A ring at its chest** (**new in 0.13.0**). Move it, and the back bends. Turn it, and the chest turns (**new in 0.18.0**).
- **A ring round its head** (**new in 0.15.0**). Turn it, and the head turns. Move it, and the neck follows.
- **A circle on the floor** (**new in 0.16.0**). Move or turn it, and the avatar goes with its hands and feet.
- **Bones that join up** from its hips to its head, and to its shoulders (**new in 0.12.0**). Turn them to turn the body. Each is a thin circle with
  a line through it (0.18.0).
- **A pin over each finger** (**new in 0.17.0**) that curls it, and a bone for each of its joints. See [Hands](#hands).
- **An arc behind each heel** (**new in 0.17.0**) that rolls the foot, and one in front of its toes. See [Feet](#feet).
- **A ball in front of its face** (**new in 0.19.0**) that its eyes look at. See [Eyes](#eyes).

Only what can be moved shows. The thin lines show where a limb, the neck or a tail goes, and can't be selected.

Orange is the avatar's left, blue its right, and yellow its middle. Adding them doesn't change the pose, except that an elbow or a knee
that was bent slightly the wrong way goes to its usual side.

![An avatar with pose controls, its left hand raised by its ring](https://hoard.furryup.link/img/docs/blender-pose-en.webp)

1. The ring at a hand: move it, and the arm follows.
2. The ring at a foot, for the leg. The arc behind the heel [rolls the foot](#feet).
3. The body: the square at its hips moves all of it, the ring at its chest bends its back, and the one round its head turns that. You can
   turn the thin circles between them too.
4. The circle on the floor takes all of it along.
5. Whether the body follows its controls.
6. How much each part follows its control. An avatar with a tail has a row for it too.
7. **IK** and **FK**, and **Off** for each limb.
8. Blender's own [Auto IK](#auto-ik).
9. Show or hide [the avatar's other bones](#what-shows-while-you-pose).
10. Takes the controls away.
11. [What the selected ring goes with](#what-a-control-goes-with).
12. [How much goes along](#how-much-goes-along) with it.

### What shows while you pose

**New in 0.20.0.** An avatar can have hundreds of bones. Once it has controls, only those show: the bones of its hair and its clothes, its twist bones and all its
others are hidden.

- **Other Bones**, at the bottom of **Pose Controls**, shows them again, and hides them when you're done. They also show again once you take the controls away.
- **Where a part has no controls, or they're off,** the avatar's own bones show there, for you to turn. Its eyes' always do.
- **To hide some of the controls,** open **Bone Collections** in the armature's properties: they're in **Pose Controls: Arms** and the like.
- **To see plain bones in place of the circles,** untick **Shapes** in the armature's **Viewport Display**. A control you give a shape of your own keeps it.
- **An avatar that had its controls before 0.20.0** still shows all its bones. Press **Other Bones** once to hide them.

### Arms and legs

| For each limb | What it does |
|---|---|
| **IK** | It follows its ring. Move the hips, and the feet stay where they are |
| **FK** | You turn it bone by bone. The bones you turn join up (**new in 0.15.0**), and the avatar's own turn as they do |
| **Off** (**new in 0.15.0**) | You turn each of its own bones, as without controls |
| The slider | Anything between IK and the other one, 1 being IK. Right-click it to keyframe it |

- **It keeps the pose it's in** when you go from one to another, how far it's twisted too (0.15.0).
- With Blender's **Auto Keying** on, changing between them is keyframed too: it changes at that frame, and every frame before stays as it was.
- On **FK**, a limb turns with the body. Select the first of its circles and lower **Turn with the Body**, and it goes on pointing where it did
  (**new in 0.18.0**).
- An arm or a leg that's already animated starts **Off**, so its animation goes on as it is.

### What a control goes with

**New in 0.18.0.** Move the hips, and a hand on IK stays where it is: that's how you keep a hand on a wall. To keep it on a hip, select its ring
and choose **Hips** under **Goes With** in **Selected Control**, below the rest of **Pose Controls**.

| Control | What it can go with | At first |
|---|---|---|
| The ring at a hand | **Nothing**, **Floor Circle**, **Hips**, **Chest** or **Head** | **Floor Circle** |
| The ring at a foot | **Nothing**, **Floor Circle** or **Hips** | **Floor Circle** |
| The ball at an elbow | As its hand's, but for **Head**; or **Hand** | **Floor Circle** |
| The ball at a knee | As its foot's; or **Foot** | **Floor Circle** |
| The ring round the head | **Floor Circle** or **Chest** | **Chest** |
| The ball at the tip of a tail (**new in 0.19.0**) | **Nothing**, **Floor Circle** or **Hips** | **Hips** |
| The ball the eyes look at (**new in 0.19.0**) | **Nothing**, **Floor Circle**, **Hips**, **Chest** or **Head** | **Head** |

- **Nothing moves when you choose.** Several controls can be changed at once: select them all first.
- **It can change partway through an animation:** the hand picks up a cup, and goes with the head from then on. If the control is animated, or
  Blender's **Auto Keying** is on, it changes at the frame you're on. What comes before stays as it was, and on each of its keyframes after that
  it's where it was.
- **Goes With** is also a number in Blender's sidebar, under **Item**, **Properties**. Change it there, and the control jumps: use the buttons.

### Hands

**New in 0.17.0.** An avatar whose fingers Hoard knows has **Hands** under **Pose Controls**, with a column for each hand:

| In each column | What it does |
|---|---|
| **Fingers** | **On**, they follow their controls. **Off**, you turn the avatar's own bones there. They keep the pose they're in |
| **Fist** | Closes the four fingers. At 1 their tips, or their claws, are at the palm and not in it, which Hoard measures on your avatar |
| **Thumb** | Closes the thumb over them |
| **Spread** | Above 0 the fingers go apart, and below 0 they close up side by side |

- **Open Hand, Relaxed, Fist, Point, Peace** and **Thumbs Up** pose the hands chosen above them: the left, the right or both. With Blender's
  **Auto Keying** on, they're keyframed.
- **The pin over a finger** curls only that one: select it and press **R**, **X**, **X**. It turns round Z too, to the side.
- **Each joint** has a bone of its own to turn, on top of the sliders and the pin.
- **Add to the Pose Library** saves the six as pose assets in this file. Blender's own pose library can then put one on part of the way, or on
  one hand. They go when you remove the controls, unless you've used one.
- Fingers that are already animated start with them **Off**.

### Feet

**New in 0.17.0.** Each foot has an arc behind its heel. Select it and press **R**, **X**, **X**, and the foot rolls, while its ring stays where
it is:

- **One way,** the heel comes up over the ball of the foot, and the toes stay flat on the floor. Past 45° it goes on over the tips of the toes.
- **The other way,** the toes come up, and the foot goes back on its heel, as a step lands.
- **The arc in front of the toes** bends them all. When there's more than one, each has a bone to turn as well.

Hoard finds the heel and the tips of the toes on the avatar's own meshes. The foot rolls while its leg is on **IK**; the toes' controls work
on **FK** too. A foot whose toes are already animated keeps that, and has neither.

### The body

**New in 0.12.0.** An avatar's own hips, spine, chest, neck and head often end short of each other, or point another way: Unity has no use
for where a bone ends. The yellow bones go exactly from joint to joint instead, with a line to each shoulder, leg and tail, and the
avatar's own turn as they do.

- **Turn them** to turn the body.
- **Move or turn the square at the hips** (**new in 0.15.0**), and all of it goes along: the feet stay where they are, and so do the hands,
  while they're on IK. The circle at the hips, turned by itself, turns only them and what's on them.
- **The square can turn the body round its middle** (**new in 0.19.0**), for a flip, a fall or a lean. Select it, and under **Turns Round** choose
  **Body's Middle** in place of **Hips**. Nothing moves as you choose, and it can change partway through an animation, as
  [Goes With](#what-a-control-goes-with) does.
- **Move or turn the circle on the floor** (**new in 0.16.0**) to take the avatar somewhere else, its hands and feet too. The triangle on it
  points the way the avatar faces.
- **Move the ring at the chest** (**new in 0.13.0**), and the back bends from the hips up. The head and shoulders go with it, and the hips stay
  where they are. To straighten it, clear the ring's place (**Alt+G**).
- **Turn the ring at the chest** (**new in 0.18.0**), and the chest turns as far, each part of the back an equal share of it. The ring stays round
  the chest as you move it, and goes on with your mouse past where the back reaches. Clear its turn with **Alt+R**.
- **Both work together** with the circles of the spine and the chest: turn those on top of it, whichever way the back is bent.
- **Move the ring round the head** (**new in 0.15.0**), and the neck follows. Turn it, and the head turns. The neck and the chest
  [go along](#how-much-goes-along) a little.
- **Back** and **Head** have IK and FK too. On FK their ring is hidden, and you turn each bone. A head on IK shows its ring instead of the
  bones of the neck and head.
- The avatar's own bones there are hidden meanwhile, as they'd be in the way. Its bones show in front of its meshes, as the controls are
  inside it.
- **Body** has two buttons, **On** and **Off**. Off, the yellow bones are hidden and you turn the avatar's own. It keeps the pose it's in, and
  is keyframed as a limb is. The head's ring is off with it (0.16.0).
- A body that's already animated begins with it off.

### Eyes

**New in 0.19.0.** An avatar whose eye bones Hoard knows has a ball in front of its face. Move it, and both eyes look at it.

| Slider, with the ball selected | What it does |
|---|---|
| **Eyes Look Here** | How far the eyes follow the ball: all the way at first. At 0 you turn the avatar's own eye bones |
| **Head Turns Here** | How far the head turns to it as well: not at all at first |

- The eyes turn up to 25° to a side and 15° up or down, and the head up to 70° and 45°, so a ball behind the avatar doesn't turn its eyes inside out.
- **It goes with the head** at first. Choose **Floor Circle** or **Nothing** under **Goes With**, and the eyes stay on one spot as the avatar moves.
- Eyes that are already animated go on as they are, until you raise **Eyes Look Here**.
- Many avatars' eyes are moved by shape keys as well, or only by those. [Shape keys](#shape-keys) has them.

### How much goes along

**New in 0.16.0.** Turn your head, and your neck turns too. So it does here. Select the ring of a hand, a foot or the head, and its sliders
are in **Selected Control**, below the rest of **Pose Controls**:

| Slider | On the ring of | What it does |
|---|---|---|
| **Forearm Twist** | a hand | How much of the hand's twist its forearm takes: half at first, as in Unity |
| **Shin Twist** | a foot | The same for its shin: a quarter at first, as more of it turns the knee outwards |
| **Shoulder Share** (**new in 0.17.0**) | a hand | How far the shoulder goes with the hand: up as you raise it, and forward as it reaches out. Half at first |
| **Neck Share** | the head | How much of the head's turn the neck takes: half at first |
| **Chest Lean** | the head | How far the chest leans to where you move the head: a quarter at first |
| **Turn with the Body** | the head | At 1 the head turns with the body. At 0 it goes on facing where it did |

- At 0, nothing goes along. Right-click a slider to keyframe it.
- **Pose Controls** says so when the neck or the head is bent more than 40°, further than most necks go. Turn the chest as well for a more
  natural look.

### Tails

**New in 0.12.0.** Each tail on an avatar's hips gets a ball at its tip.

- **IK:** move the ball, and the tail bends to it. The ball goes along when you move or turn the hips.
- **FK:** you turn it bone by bone, with bones that join up. **Off** has you turn the tail's own. It keeps the pose it's in when you go from
  one to another, and in IK it bends from that shape: to curl a tail your way, turn its bones in FK, choose IK, then move the ball.
- **The arc at its base** (**new in 0.19.0**) curls all of it on FK: select it and press **R**, **X**, **X**. Each bone takes an equal share, and its
  tip turns twice as far as the arc. Turn the bones one by one on top of that.
- **It can stay as the hips move** (**new in 0.19.0**). On IK, select the ball and choose **Floor Circle** or **Nothing** under
  [Goes With](#what-a-control-goes-with). On FK, select its first circle and lower **Turn with the Body**.
- An avatar with several tails has a ball and a row for each: **Tail 1**, **Tail 2** and so on.
- A tail is found by its bones' names: **Tail**, **tail_01**, **しっぽ**, **꼬리** and the like. A ponytail isn't one, and nor are a coat's
  tails. It needs two bones or more.

### Keyframes

Select the controls you've moved and press **I**, as for any bone.

To keyframe all of them, with whether each follows on IK or FK and what it goes with:

1. Under **Keying** in the Timeline, choose **Whole Character (Selected Bones Only)** as the keying set. It's Blender's own.
2. Press **A** over the 3D View to select every control that shows.
3. Press **I**.

Turn on Blender's **Auto Keying** before you go from IK to FK in an animation, or back. It then changes at that frame. Otherwise it changes little by little from
one keyframe to the next, and the arm or leg drifts.

### The same pose on the other side

**New in 0.19.0.** Blender can turn a pose round, as in a mirror: what the left hand did, the right one does. Select every control with **A**, press
**Ctrl+C**, then **Ctrl+Shift+V** (**Paste Pose Flipped** in Blender's **Pose** menu), here or on another frame. It works on IK and on FK, and for the
fingers, the head, the tail and the eyes too. Only what you can see is pasted, so change each part to IK or FK first.

If an older version of Hoard gave the avatar its controls, take them away with **Remove Controls** and add them again first.

### Auto IK

**New in 0.15.0.** Blender has an IK of its own, that needs no controls: with **Auto IK** on, pull a bone, and those before it bend. It only
goes through bones that join up, which an avatar's own seldom do. The ones you turn on **FK** do, so it works on all of them.

1. Choose **FK** for the limb or the tail, or for **Head**. The back works either way.
2. Press **Auto IK**, at the bottom of **Pose Controls**. It's Blender's own switch, that's also in **Tool** in the sidebar.
3. Select one of those circles and press **G**. An arm or a leg bends from its shoulder or hip to the bone you pull, and the head, the neck and the back bend
   from the hips up. What's nearest the bone you pull bends the most (0.16.0). **Page Up** and **Page Down** say how many bones go along.

- **A finger** bends to where you pull its tip, whichever its arm is on (0.17.0).
- **The first bone** of an arm, a leg or a tail only turns: there's nothing before it to bend.
- **The square and the bone at the hips** are moved, as without it.

### About all of them

- **The avatar's own bones stay as they are:** their names, where they rest, and what its meshes are on. The added ones are in bone collections of
  their own, **Pose Controls: Body** and the like, and **Pose Controls (workings)**, which is hidden. They aren't sent with
  [Send to Unity](#send-to-unity).
- **Remove Controls** takes all of it away. The avatar keeps the pose it's in.
- **Controls from an earlier version** go on as they are. **Add the Rest of Its Controls** adds what's new since: the body's and the tail's
  (0.12.0), the ring at the chest (0.13.0), the head's, the hips' and the FK bones of the limbs (0.15.0), the circle on the floor and what
  goes along (0.16.0), the fingers', the feet's and the shoulders' (0.17.0), a chest ring that turns and what each control goes with
  (0.18.0), and the eyes' ball, a tail's arc and what the square at the hips turns round (0.19.0). It keeps its pose, and what's animated goes on as it is:
  nothing goes along with an animated ring until you move its sliders, and on an animated body, no shoulder goes along with its hand until
  then either. The same button puts back the controls of an arm, a leg or the body that you've deleted some of.
- It works on any armature whose body, arms or legs Hoard knows, not only a prefab's: by Unity's own settings for the avatar, or by the
  bones' names (**UpperArm_L**, **Left elbow**, **thigh.L** and the like). A limb it doesn't know has no controls.
- Twist bones have none: show them with [Other Bones](#what-shows-while-you-pose), and turn those.
- **Hair, ears and clothes could have controls in 0.19.0.** An avatar that has them goes on moving by them, and **Remove Controls** takes them away with the rest. To
  pose hair or a skirt now, show its bones with **Other Bones** and turn those.

## Particles

**New in 0.10.0.** With **With its particle systems** ticked, Unity's particle systems come in with their prefab or scene. Play the
timeline to see them.

- **They're where Unity has them.** One on an avatar goes with the bone it's on. One that's switched off in Unity begins hidden, and the
  avatar's own [toggles](#toggles) show and hide its particles too.
- **They're Blender's own** (**new in 0.12.0**). Each is an object with a particle system, so what you know of Blender's particles works on
  them.
- **Flat particles face you** as you turn the view. In a render they face the scene's camera.

### Play them, or bake them

**New in 0.14.0:** they're where they should be at any frame you go to. Hoard has Blender work them out for the whole timeline when they come
in. Move or pose what they're on, or change one of their settings, and that's done again once you've left it alone for a moment.

Blender by itself works them out one frame after another, and forgets them when a file is closed. So bake them for a Blender that hasn't got
Hoard for Blender, or that renders with no window:

- **Before you render from the command line, or on a render farm,** choose **Bake All Physics** in **Particles**, in Hoard's tab, and save.
  Then every frame is right there too, in any order.
- The **X** beside it lets the baking go again. Do that before you change a system.
- **Bake All Physics** is Blender's own, and bakes everything in the scene that can be: cloth and the like too.
- **A scene that starts at frame 0 or 1** has smoke and rain in the air from the start, as Blender can work out what came before. In one that
  starts later, they begin with the scene.
- **In a timeline of more than 3,000 frames,** or of fewer with a lot of particles, Hoard does the first part, and the rest is right as you
  play it.

### Showing and hiding them

**Particles**, in Hoard's tab, lists the particle systems of the avatar you've selected, or all of those in the scene:

![Confetti and sparkles round the mascot, and Particles in Hoard's tab](https://hoard.furryup.link/img/docs/blender-particles-en.webp)

1. Show them all, or hide them all.
2. Show or hide one.
3. Play one that plays only once, from the frame you're on.
4. Bake them, or let the baking go.

- **Show All** and **Hide All** switch all that are listed, in the viewport and in renders.
- Each one's own button shows or hides it.
- One that plays only once, such as an explosion, has a play button beside it: it begins at the frame you're on. It also begins when one of
  the avatar's toggles switches it on. If it was baked, bake again.

### Changing one

Select it, and open the **Particles** tab of Blender's Properties. How many there are is **Number** under **Emission**, how long they last
**Lifetime**, how fast they go **Normal** under **Velocity**, and how big they are **Scale** under **Render**. Its material is on the pictures
it shows, in the collection named under **Render**.

A system with several kinds of particle, or with trails, has several particle systems in that tab.

**Fit Them to the Scene** shows when the scene has become longer than when they came in, starts at another frame, or has another frame rate. It
works them out again, as they are in Unity, so anything you've changed in their settings goes.

**Particles that came in with 0.12 or 0.13** no longer turn sideways to you once their file is opened again: Hoard puts that right as it
opens.

**Particles that came in before 0.12.0** stay as they are, with their **Geometry Nodes** modifier, and still work. Import their prefab again to
have Blender's own.

### What's as Unity has it

| Comes in | Doesn't |
|---|---|
| How many there are, where they come from, how fast they go and how long they last | Particles that other particles give off. The message says how many of those systems were left out |
| Gravity, forces, drag, and curves for speed, size, colour and turning | Bouncing off things, and light that particles give |
| Pictures with several frames, meshes as particles, stretched ones, and trails that bend | Particles that go along when what they're on moves: those that have come out stay where they are |
| Ribbons, as a streak from each particle to the next | A ribbon that's one smooth band |
| The material's picture, colour, light and how it blends | What only its shader does, such as bending what's behind it |

- **Where each goes** is worked out as Unity does it, and Blender's speed, gravity and drag are set to what comes nearest. Most end up within a
  few hundredths of the way they went. Those that go round in circles go straight on instead.
- **Turbulence** (Unity's Noise) is part of each one's own way, and of Blender's random movement. It's alike, not the same.
- The import message says what a system does in Unity that Blender's particles don't.
- Unity picks its random numbers itself, so no single particle is where Unity had it. The effect as a whole is the same.
- At most 5,000 particles of one system are there at once, and fewer when each is a detailed mesh. Over the whole scene it's 100,000: in a
  very long scene, a dense system gives off fewer at a time.
- Unity's Visual Effect Graph isn't brought in.
- They're made for Blender, so [Send to Unity](#send-to-unity) leaves them out: your Unity project has the real ones.

### They're black in a Cycles render

Cycles looks through only so many see-through things, one behind another, and draws black after that. Blender allows 8, and smoke or fire
often has more. The **Particles** panel then shows Blender's setting for it. Set it to 32 or more.

## Constraints

With **With its constraints** ticked, VRChat's constraints, and Unity's own older ones, become Blender's on the same bones and
parts: parent, position, rotation, scale, aim and look at.

- Nothing moves as it comes in. From then on, it goes as it does in Unity.
- What they follow is in a hidden bone collection called **Constraints**: a bone for each source, standing where the held part is
  now.
- **You can still pose a bone that's held** (**new in 0.13.0**), such as a twist bone: turn, move or size it by hand, and that goes on top of
  what its constraint does. The bone's own constraint is called **Held**: lower its **Influence** to have less of it. An avatar you imported
  before 0.13.0 has to come in again for this.
- One that Blender has no match for isn't set, and the message says how many there were.

Untick **With its constraints** to leave them all out.

## Shape keys

- **They come in as Unity has them.** Blender's importers name shape keys after another part of the file than Unity does, and Blender
  4.4 and older could lose every shape key after a certain one. Hoard for Blender checks each model's shape keys against its file,
  and makes them again, with the names Unity shows, where they aren't what Unity has.
- **As they're set.** A prefab's shape keys are set as the prefab sets them, and as its toggles begin.
- **Keep shape keys in range** (on at first). A file can say a shape key is only all there at 1000, ten times what Blender takes it
  for. With this on, none is set further than Unity shows it, and the message says how many were kept there. Off, they're as far as
  they're set.

**New in 0.8.0:** a shape key you set on a prefab in Unity comes in as you set it, in three cases where it came in at 0:

- **An outfit linked to the body.** It's kept as the outfit's prefab sets it, and its other shape keys still follow the body's.
- **The avatar's animator.** One that begins a shape key at another value, such as a slider in its menu that starts at 0, no longer
  changes one the prefab sets. VRCFury's and Modular Avatar's toggles still do.
- **A part Hoard couldn't find.** The setting goes on the model's skinned mesh, when it has only one.

The message says when it kept a shape key as the prefab sets it, or couldn't put one on. Blender's System Console (**Window ›
Toggle System Console** on Windows) lists each, with why.

## Scenes

**New in 0.8.0.** A Unity scene (a `.unity` file) is a whole place: a world, a showroom, a photo set. Choose **Scenes** in a product's
list, or in one of your [Unity projects](#your-unity-projects), choose one, and **Import**.

- **Everything that's a model comes in where the scene has it:** each model and prefab, and Unity's own cubes, spheres and planes,
  with their Unity materials and shape keys. What's switched off in Unity, or only for the editor, is in your file but hidden.
- **In collections.** The scene gets a collection inside the product's. Each of its top objects that comes to more than one part gets
  a collection of its own inside that, called what it's called in Unity. One that's a single part goes straight in the scene's.
- **An avatar in a scene** is put together as its prefab would be: its outfits on its own bones, its toggles under
  [Toggles](#toggles), and its constraints, unless you untick **With its constraints**. Nothing in a scene goes on an avatar that's in
  your file already.
- **The same model many times** (a hundred rocks, say) shares one mesh in Blender, so a big scene stays light. Edit one, and they
  all change. Choose **Object › Relations › Make Single User** first to change only one.
- **Not brought in:** lights, cameras, terrain, reflection and light probes, sounds, sprites, lines and trails, 3D text,
  UI, videos, wind zones, scripts and the scene's sky and fog. The message says how many of each it left out, and
  **What's in It** says so before you import.
- **Meshes Unity made** (with ProBuilder, say, or a script) aren't in any model file, so they can't come in. The message names the
  parts it couldn't put in.
- **Big scenes** take a while. The mascot shows how far it's got, and **Esc** stops it and leaves nothing of it behind. A scene in
  a project is only read, where it is.
- **If memory runs low** (0.8.1), Hoard stops the scene before Windows or Linux would close Blender, takes it back, and says so, with
  room to spare for Blender's undo step of it. Close other programs, untick **With Unity's materials** in **Import Settings**, or import
  the scene's prefabs one at a time.

Its [import settings](#import-settings) are a prefab's, but for **Merge armatures** and **Put it on the avatar**, and with one of its own:
**With its baked lighting**.

### Baked lighting

**New in 0.11.0.** Most worlds have their light worked out in Unity ahead of time, and kept in pictures called lightmaps. With **With its baked
lighting** ticked, each part of a scene gets its own piece of that light, so the scene is lit with no lights in Blender.

![The mascot in a room lit by the light Unity baked for it](https://hoard.furryup.link/img/docs/blender-lighting-en.webp)

1. Turns the baked light off and on.
2. How strong it is.

- **What's read:** what Unity's own lightmapper keeps with a scene, and what Bakery keeps.
- **Baked Lighting**, in Hoard's tab, turns it off and on for everything it lights in your file, and sets its **Strength**. Off, your own
  lights light the scene.
- **While it's on, your own lights add only shine, and light only metal.** The rest has its light already, so nothing is lit twice.
- **Some parts are lit evenly,** and the message says how many. For a model with **Generate Lightmap UVs** ticked in its settings, Unity works
  out itself where the lightmap goes, and keeps that where Hoard can't read it. The same goes for Unity's own cubes, spheres, cylinders and
  capsules. Each gets the average of its own light: as bright as in Unity, with no shadows across it.
- **What moves isn't lit by it.** In Unity, avatars and other things that move get their light from light probes, which aren't brought in.
  Turn it off, or add lights, to light them.
- **Only what was baked:** lights that were live in Unity, and other lightmaps a world's scripts can switch to, aren't in it.
- **For Unity's colours,** choose **Standard** for **View Transform**, under **Color Management** in Blender's Render Properties. Blender's own
  first choice there is made for photographs, and looks greyer.

## Import settings

**New in 0.8.0.** **Import** shows the settings for that kind of file first, with **Import** to go on and **Cancel** to change nothing.
They're kept in Blender's preferences, so each import starts with what you chose last, in every file you open.

![The settings that come before an import](https://hoard.furryup.link/img/docs/blender-settings-en.webp)

1. Puts an outfit on the avatar's own bones.
2. What's switched off in Unity comes in hidden.
3. Keeps the avatar's toggles, for [Toggles](#toggles).
4. Makes materials like Unity's.
5. Bigger or smaller than in Unity.
6. Untick this to import straight away next time.

| Setting | Models | Prefabs | Scenes | Unity materials | On at first |
|---|---|---|---|---|---|
| **Merge armatures** | | Yes | | | Yes |
| **Put it on the avatar** | | Yes | | | Yes |
| **With its constraints** | | Yes | Yes | | Yes |
| **Keep shape keys in range** | `.fbx` | Yes | Yes | | Yes |
| **Hide what Unity hides** | | Yes | Yes | | Yes |
| **Set up its toggles** | | Yes | Yes | | Yes |
| **With its particle systems** | | Yes | Yes | | Yes |
| **With its textures** | Yes | | | | Yes |
| **With Unity's materials** | | Yes | Yes | | Yes |
| **With matcaps** | | Yes | Yes | Yes | Yes |
| **With glow** | | Yes | Yes | Yes | Yes |
| **With its baked lighting** | | | Yes | | Yes |
| **Scale** | Yes | Yes | Yes | | 1 |
| **At the 3D cursor** | Yes | Yes | Yes | | No |

They're in three groups: **Putting it together**, **Materials** and **Where it goes**.

- **Its materials.** Untick **With Unity's materials**, and each part keeps the materials its model came with, and their main textures,
  in place of the ones Unity gives it. **With matcaps** and **With glow** leave those out of what's made from a Unity material.
- **Hide what Unity hides.** Untick it, and what's switched off in Unity is shown too. A lower level of detail, and what a shader cuts
  away whole, stay hidden.
- **Set up its toggles.** Untick it, and its toggles aren't kept under [Toggles](#toggles).
- **With its particle systems.** Untick it, and they're all left out. See [Particles](#particles).
- **With its baked lighting.** Untick it, and a scene comes in without the light Unity baked. It needs **With Unity's materials** on. See
  [Baked lighting](#baked-lighting).
- **Where it goes.** **Scale** makes it bigger or smaller, from Unity's size, and **At the 3D cursor** brings it in where the 3D cursor
  is, rather than where it is in its file. An outfit put on an avatar that's in your file stays the avatar's size, on the avatar.

### Going straight on

- Untick **Ask before each import**, in the settings or in the add-on's preferences, to import straight away with what you chose last.
- The gear beside **Import** still shows the settings, without importing.
- **Shift**-click **Import** does the other, once: with **Ask before each import** on, it goes straight on; with it off, it asks.
- **Cancel** puts back the settings as they were.

A `.blend` file asks what to bring in instead (with **Link instead**), and an image has its two buttons. Dragging a material onto a part
brings it in with the settings as they are, without asking. A script, or Blender with no window, is never asked.

## Your Unity projects

Choose **Unity projects** at the top of the tab to import from the projects on Hoard's **Projects** page, with the pictures you chose
for them, the one you opened from Hoard last first. Choose one to see the prefabs, scenes, models, materials and images in its
**Assets** folder, and in the packages kept in its **Packages** folder. Importing works as it does from a download.

![A Unity project in Hoard's tab, with the avatar in it](https://hoard.furryup.link/img/docs/blender-projects-en.webp)

1. Choose **Unity projects**.
2. Click a project's name to choose it.
3. What's in it, by kind.
4. **Import** brings in the one you've chosen.

- **Importing changes nothing in a project.** Its files are read where they are, whether it's open in Unity or not. Files and folders
  whose names begin with a dot or end with `~`, which Unity passes by, are left out, and so is anything through a link.
- **Your `.blend` file doesn't say which project something came from,** or where that is. A project's things aren't in your credits
  list, as there's nobody to credit.
- **Pictures.** A project keeps no pictures that can be read, so another Blender draws each prefab, model and material in the
  background as you scroll to it. That takes a few seconds, once: the picture is kept until its file changes. To turn it off, untick
  **Draw pictures of what's in your Unity projects** in the add-on's preferences.
- **Where the list comes from.** Hoard 6.0 beta 10 or newer says which projects it has each time you open its **Projects** page. With
  an older Hoard, they're the projects on its **Projects** page all the same, which it shares with the Creator Companion and ALCOM
  (**new in 0.8.0**), and any that have [Hoard for Unity](Hoard-for-Unity) in them. A project that isn't there any more is left out.
  Choose **Reload** once the list has changed.

When none are listed, the tab says to open **Projects** in the Hoard app once.

## Send to Unity

Select a model and open **Send to Unity** to put it in one of the projects on Hoard's **Projects** page, as an `.fbx` in its
**Assets**.

![The mascot selected, and Send to Unity in Hoard's tab](https://hoard.furryup.link/img/docs/blender-send-en.webp)

1. The project it goes to.
2. The folder, and the file's name.
3. Whether its pictures go in the file too.
4. Sends what you've selected.

- **Project:** which one it goes to.
- **Folder:** where in the project, **Assets/From Blender** unless you name another. It's made if it isn't there. It has to be inside
  **Assets**, with plain names, through no link.
- **Name:** what the file is called. Left empty, it's called what your model is: its armature, or the object you chose last.
- **With its textures** (off at first) puts its pictures in the file too. Leave it off for a model that has its materials in Unity
  already.
- **Send 1 Object** writes it.

What happens:

- **It arrives as Unity takes it best:** the right size and way up, with its bones, weights and shape keys, in the shape it was made
  rather than the pose it's in now. A mesh's armature goes with it, so it keeps its weights. What's hidden can't be selected, so it
  isn't sent.
- **Send it again to update it.** Under the same name, whatever uses it in Unity has the new one, as its `.meta` stays as it is.
  Hoard asks before it replaces a file, and the old one can't be brought back.
- **That one file is all that's written** in the project. It's written whole before it gets its name, so Unity never sees half of
  one. It doesn't say where the project is on your computer, or carry anything the add-on noted on your objects.

Unity takes it in when you go back to it.

## In This File and your credits

**In This File** lists the products your `.blend` file uses, with each one's creator:

![In This File, with the product the mascot came from](https://hoard.furryup.link/img/docs/blender-credits-en.webp)

1. Selects everything from that product.
2. Keeps it in the Asset Browser.
3. How the list is written.
4. **Copy Credits** copies it.

- The arrow selects everything from that product.
- The button with books on it keeps it in the [Asset Browser](#the-asset-browser).
- It says when Hoard has downloaded a newer version since you imported it, or when there's an update waiting for it in Hoard.

It counts what's in use: objects in your scenes, their materials and pictures, and materials and pictures kept on their own.
Something you've deleted stays until the file is saved and opened again. Up to 30 are listed.

**Copy Credits** copies the list, to paste where you share your work. Choose how it's written first:

| Style | What each line is |
|---|---|
| **List** | `- Name by Creator (Store) link` |
| **Markdown** | `- [Name](https://…) by Creator (Store)`, under a heading |
| **By creator** | `Creator: Name, Name` |

Each link is the product's public page on its store, never a page of your own as its buyer. Your own files in **Local** have no store
after them.

## The Asset Browser

The button with books on it, beside each product in **In This File**, keeps a copy of what you imported in Blender's **Asset
Browser**, in a library called **Hoard**. From there you can drag it into any file.

- It has the product's picture and its creator, and it's sorted by store and creator.
- It's a copy of how it is in your file now. Keep it again to replace it.
- Blender adds it as one instance. To get at its parts, use **Object › Apply › Make Instances Real**, or choose not to instance it in
  the box that appears as you drop it.
- A part that was hidden stays hidden: the screen icon in the Outliner shows it.
- Your credits list knows where it's from in every file you drag it into.
- The copies are in Blender's own folder for your files (`datafiles/hoard_assets`). Delete one there to take it out.

## Pictures of your own files

Something in **Local** often has no picture. When you import it, Hoard for Blender makes one of what you imported: just that, on a
plain background, with its materials. You see it here, in Hoard and in Hoard for Unity.

- A second Blender draws it in the background, which takes a few seconds and needs no graphics card. Your scene, its settings and
  its undo steps aren't touched.
- **Make Its Picture**, with the product chosen, draws a new one from what's in your file: pose it, or hide a part, first. Import
  something from it first, as the picture is made from your file.
- It never replaces a picture you chose in Hoard, or one that came with the files. It's kept in the folder Hoard has for the product
  in **Local**, never in a folder of your own.
- To turn it off, untick **Make a picture of your own files as you import them** in the add-on's preferences.

## The add-on's preferences

In **Edit › Preferences › Add-ons**, open **Hoard**:

| Setting | On at first | What it does |
|---|---|---|
| **Hoard's downloads folder** | Empty | Your library's folder, when it isn't where Hoard says. Empty uses the folder chosen in Hoard's Settings |
| **Make a picture of your own files as you import them** | Yes | Something from **Local** with no picture gets one of what you imported |
| **Draw pictures of what's in your Unity projects** | Yes | A project's prefabs, models and materials get a picture as you scroll to them |
| **Ask before each import** | Yes | **Import** shows the [import settings](#import-settings) first. Off, it imports with the ones you chose last |

How you show your products and their files (**Pictures** or **List**, how big, **In folders**), and the [import settings](#import-settings),
are kept with them too, for every file you open.

## What it reads, writes and runs

- **It only reads your Hoard library.** Nothing in it is changed, moved or deleted. The one thing it adds is a picture for
  [your own files](#pictures-of-your-own-files), in Hoard's folder for them.
- **In a Unity project, it writes only a model you send there.** Everything else is read where it is.
- **What it takes out of an archive** goes in Blender's own temporary folder, and is deleted once it's imported.
- **Scripts aren't run.** A `.blend` file can have scripts in it: the add-on says so, and never turns on **Auto Run Python Scripts**.
  It never brings in or runs the scripts in a Unity package. The one program it starts is Blender itself, to draw a picture, with
  scripts switched off there too.
- **It checks every file it takes out.** A name that leads outside the folder is refused, and so is a package that claims an
  impossible size. It uses the same code as Hoard's own **Look inside**.
- **It checks Hoard's seal.** See [Hoard's seal](#hoards-seal).
- **Your library stays yours.** Your `.blend` file holds the name, creator, store and public page of what you imported, for the
  credits, and not the rest of your library: no order page, no note, no folder on your computer. Which product is chosen is saved
  as a number, so a file you share never carries your library's list. When you import from a `.blend` file, or an animation from an
  `.abc` or `.usd` file, Blender itself notes where that file is, as it always does.
- **It contacts nobody.** The only things it opens are a store page or a folder you ask for, and Hoard, by **Open in Hoard**.
- **What it asks Blender for:** to read your Hoard library and send models to your Unity projects, and the clipboard, for your credits.

See [Security and privacy](Security-and-Privacy) for Hoard as a whole.

## Where it keeps things

| What | Where |
|---|---|
| What's in each archive, and Unity's pictures of it, so the next look is instant | The add-on's own folder (an extension's own user folder, or `datafiles/hoard_for_blender` when it's installed as an add-on). The oldest go first, once there are 400 archives or 512 MB of pictures |
| Small copies of images, first frames of animated pictures, pictures drawn of a project's files | The add-on's own folder too |
| Files taken out to import | Blender's temporary folder, deleted once they're in |
| Copies kept in the Asset Browser | `datafiles/hoard_assets` in Blender's folder for your files |
| A picture of something in **Local** | The folder Hoard keeps for that product |
| What you imported, its images, its toggles | Your `.blend` file |

## What the import message means

When an import finishes, Blender says how it went in the status bar, and keeps it in the **Info** editor. When something didn't come
in as it should, it's a warning. It can say:

| It says | What it means |
|---|---|
| **Imported Name.** | It's in, in the product's collection |
| **Put Jacket on Avatar.** | An outfit went on the avatar that was in your file |
| **Imported 3 models.** / **Imported 2 of 3 models.** | How many of the ticked models came in. The rest are named after it |
| **Stopped after 2 of 3 models.** | You pressed **Esc**. Those already in stay |
| **Stopped. Nothing was imported.** | You pressed **Esc** before anything was in |
| **Parts that are hidden, as they are in Unity: 4.** | They start off in the game. Switch them on under [Toggles](#toggles) or in the Outliner |
| **Its toggles are in Hoard's tab, under Toggles.** | It has toggles: see [Toggles](#toggles) |
| **Materials left plain, so that Blender stays usable: 12.** | **New in 0.14.0.** See [Avatars with a lot of materials](#avatars-with-a-lot-of-materials) |
| **Its particle systems are in Hoard's tab, under Particles: 6.** | **New in 0.10.0.** How many came in: see [Particles](#particles) |
| **Particle systems left out, as other particles give them off: 1.** | **New in 0.10.0.** They only show as another system's particles land or end, which Blender's don't do |
| **What they do in Unity that Blender's particles don't: collisions, lights.** | **New in 0.12.0.** The particles came in without that: see [What's as Unity has it](#whats-as-unity-has-it) |
| **With its constraints: 6.** | How many constraints were set |
| **Constraints that couldn't be set: 1.** | Blender has no match for them |
| **Shape keys kept at what Unity shows, that were set to more: 2.** | **Keep shape keys in range** kept them there |
| **Shape keys set to more than Unity shows: 2.** | They're as far as their file sets them, past what Unity shows |
| **2 of its textures couldn't be found.** | Pictures its materials use that aren't in the download. See [A model came in grey](#a-model-came-in-grey) |
| **Files it uses that Hoard couldn't find: 3.** | Models or materials from another download. See [When it uses files from elsewhere](#when-it-uses-files-from-elsewhere) |
| **Parts that couldn't be put in: Name.** | Their mesh isn't in any of its model files, such as one Unity made itself |
| **Couldn't be read: Name.** | A prefab or material in it that couldn't be read |
| **Parts fitted to their bones as near as Hoard could...** | **New in 0.8.0.** A bone they're on is scaled to nothing in Unity. Check how they look |
| **Shape keys kept as the prefab sets them, though its animator begins them otherwise: Name.** | **New in 0.8.0.** See [Shape keys](#shape-keys) |
| **Shape keys an outfit keeps as its prefab sets them, rather than following the body's: Name.** | **New in 0.8.0.** See [Outfits on your avatar](#outfits-on-your-avatar) |
| **Shape keys the prefab sets that its mesh hasn't got: Name.** | **New in 0.8.0.** The model has no shape key of that name |
| **Shape keys the prefab sets on parts Hoard couldn't find: Name.** | **New in 0.8.0.** The setting is for a part it couldn't find, and the model has more than one skinned mesh |
| **Imported Showroom: 120 objects.** | **New in 0.8.0.** A scene is in, with how many objects |
| **Not brought in: 3 lights, 1 camera.** | **New in 0.8.0.** What a scene has that stays in Unity |
| **Parts lit by its baked lighting: 120.** | **New in 0.11.0.** How many parts of a scene have their light from Unity. See [Baked lighting](#baked-lighting) |
| **Of those, lit evenly...: 30.** | **New in 0.11.0.** Parts with the right brightness, but no shadows across them. See [Baked lighting](#baked-lighting) |
| **Hoard couldn't find or read its baked lighting.** | **New in 0.11.0.** The scene was baked, but the file its lighting is in isn't in the download or the project, or can't be read |
| **Its animation is read from the file as it plays...** | See [Importing a model](#importing-a-model) |

A message names the first few problems, and the rest are left out of it.

## Troubleshooting

### The panel says...

- **"Nothing here yet":** choose your Hoard downloads folder (the one with `catalog.json` in it) with **Choose Folder...**, or download
  something with Hoard first.
- **"The catalog.json in that folder isn't Hoard's":** the folder you chose isn't a Hoard library. Choose the one Hoard uses.
- **"Your library is from a newer Hoard":** update Hoard for Blender.
- **"Hoard's catalog couldn't be read":** choose **Sync** in Hoard to write it again, then **Reload**.
- **"Something other than Hoard changed your catalog":** see [Hoard's seal](#hoards-seal).
- **"Nothing matches":** no product, or file, has every word you searched for. Check the store and set menus, and **Only what Blender
  may open**.
- **"There's nothing in it that Blender can open":** its downloads have no model, `.blend` file, image, or Unity prefab, scene or
  material.
- **"Open Projects in the Hoard app once":** no Unity projects are known yet. Open Hoard's **Projects** page, then **Reload**.

### An archive, or a file in one

- **"It's locked with a password", "packed in a way Blender can't read", or "an archive inside an archive":** unpack it yourself, and
  add what's in it to [Local](Your-Own-Packages) to have it in the list. A `.rar` or `.7z` inside a `.zip` isn't read either.
- **"It couldn't be read. It may be damaged":** download it again in Hoard.
- **"That download has changed since Blender looked in it":** Hoard has replaced it. Choose **Reload**, then try again.
- **"That file isn't in your library any more":** choose **Reload**.
- **"Its name leads outside the folder":** a file named to be written somewhere else. It's left where it is, for your safety.
- **"There isn't room for it on the disk":** Blender's temporary folder is on a disk that's full. Free some room.

### Importing

- **"This Blender can't open .x files":** Blender's importer for it is switched off or gone. Turn it on in **Edit › Preferences ›
  Add-ons**.
- **"Blender couldn't import Name":** Blender's importer stopped on it. What the importer said follows. The file may be damaged, or
  made for a newer Blender.
- **"Blender couldn't open Name. It may be from a newer Blender, or damaged":** a `.blend` file from a newer Blender than yours.
- **"Another import is under way":** wait for it, or press **Esc** to stop it.
- **"Blender's own FBX add-on is switched off":** turn it on in **Edit › Preferences › Add-ons**.
- **"There's nothing to see in Name":** a prefab that holds only settings, sounds or lights, or whose models Hoard couldn't find.
- **"It's saved in Unity's binary form":** in the Unity project, set **Edit › Project Settings › Editor › Asset Serialization** to
  **Force Text**, and export the package again.
- **"It has too many objects", or "too many prefabs inside each other":** it's past what Hoard reads, to keep Blender safe.
- **"Blender was running out of memory, so Hoard stopped the import at 60%":** nothing of it was left behind. Close other programs, untick
  **With Unity's materials** in the [import settings](#import-settings), or, for a scene, import its prefabs one at a time.
- **"It isn't a material this can read":** the `.mat` isn't one of Unity's materials, or is too big to be one.

### A model came in grey

When **Materials Left Plain** is in Hoard's tab, there was no room for all its textures: see
[Avatars with a lot of materials](#avatars-with-a-lot-of-materials). Otherwise:

Its download may not say which textures it uses, or they aren't in it. Find them under **Images**, select the object and choose **As a
material**. Or drag a material from the list onto it.

### An outfit didn't go on the avatar

- Select the avatar, or its body, before you import the outfit, when there's more than one in your file.
- Check that **Merge armatures** and **Put it on the avatar** are ticked in the [import settings](#import-settings).
- An outfit with no VRCFury or Modular Avatar settings goes on by its bones' names. One whose bones are named nothing like the
  avatar's comes in by itself.

### Something's missing from an avatar

- It may be hidden as it is in the game: look under [Toggles](#toggles), or for its eye in the Outliner.
- Part of a mesh may be left out by the **Hidden in Unity** Mask modifier. Press **Mask Modifiers** under [Toggles](#working-on-its-meshes), or remove it.
- Its bones may be hidden, as they are once it has pose controls. Press [Other Bones](#what-shows-while-you-pose).
- Untick **Hide what Unity hides** in the [import settings](#import-settings) to bring it in with everything shown.
- PhysBones, contacts, lights, sounds and animations aren't brought in.

### Unity projects

- **None are listed:** open Hoard's **Projects** page, then **Reload** in Blender.
- **One is missing:** it isn't on Hoard's **Projects** page, or its folder isn't a Unity project any more.
- **"That project isn't there any more":** it's been moved or deleted. Choose **Reload**.
- **Send to Unity says the folder "leads somewhere else, or is a file", or "isn't a folder Unity can use":** give it a folder inside
  **Assets**, such as **Assets/From Blender**.

### Blender doesn't offer an update

It was installed by dragging the `.zip` in. See [Why a `.zip` dragged in doesn't update](#why-a-zip-dragged-in-doesnt-update).

### Still stuck

See [Troubleshooting](Troubleshooting) for Hoard as a whole, and **Report a problem** there.

## FAQ

### Does Hoard need to be running?

No. Hoard for Blender reads the library Hoard leaves on your disk. Only **Open in Hoard** opens the app.

### Does it download anything?

No. It only reads what Hoard has downloaded, and contacts nobody.

### Does importing change my library or my Unity project?

No. Files are read where they are, or taken out into Blender's temporary folder. The only things it writes are a picture for your own
files in **Local**, and a model you send to a project.

### Why does a prefab look different from Unity?

Shader effects (outlines, glitter, dissolves) and PhysBones stay in Unity. Blender's material is as near as a Principled BSDF gets,
with the picture, colour, decals, normal map, metal, roughness, glow and matcaps.

### Can I pose an avatar, or animate it?

Yes. Its bones are Blender's like any other's, and [Pose controls](#pose-controls) let you move it by its hands and feet, curl its
tail, and keyframe all of it. Its animations stay in Unity.

### Can I import a VRChat avatar's whole menu?

Its menu's toggles, buttons, sliders and puppets, and those of VRCFury and Modular Avatar, are under [Toggles](#toggles). The panel says how
many can't be shown in Blender, and the ghost at its top lists them.

### Why can't I link a `.blend` file?

**Link instead** is only for a `.blend` file that isn't inside an archive. A file taken out of one is deleted once it's imported, so
there'd be nothing left to link to.

### Can I use it with a library on another computer?

Yes, when that library's folder is reachable from this one. Choose it in the add-on's preferences. Hoard's seal is checked with
this computer's own Hoard, so a catalog it didn't write may be shown as changed.

### Which languages is it in?

English, Japanese, Korean and Brazilian Portuguese, whichever Blender is set to.

### Is it free?

Yes, and open source, under the MIT license, like Hoard.
