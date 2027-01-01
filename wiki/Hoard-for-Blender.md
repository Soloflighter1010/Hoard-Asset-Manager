**Hoard for Blender** brings what Hoard has downloaded into Blender, so you can import a model without hunting for it,
unpacking it or downloading it again. It's for Blender 4.0 and newer.

This page is a quick look. The [Hoard for Blender guide](Hoard-for-Blender-Guide) goes through everything it does, every
button and setting, and what its messages mean.

## What it does

In the 3D View, open the sidebar (press **N**) and choose the **Hoard** tab.

![The Hoard tab beside the 3D View, with the mascot brought in](https://hoard.furryup.link/img/docs/blender-tab-en.webp)

1. What's listed: your downloads, or your Unity projects.
2. Search by name, creator, store or tag.
3. Big pictures or a list, and how big the pictures are.
4. Click a product's name to choose it.
5. Hides products with nothing for Blender in them.

- **Find a product:** everything Hoard has downloaded, with its picture. Search by name, creator, store or tag, or show
  one store or one of your [sets](Sets). **Only what Blender may open** hides products with no model, `.blend` file or
  archive in them.
- **As big as you like.** Your products are big pictures, a page at a time. The magnifying glasses with **+** and **-** make
  them bigger and smaller. Once one is as wide as the sidebar, drag the sidebar's edge: it grows with it. **Pictures** and
  **List** beside them switch between pictures and a list, and Blender remembers how you like it.
- **See what's in it.** Choose a product, and Hoard lists the avatars, prefabs, scenes, models, `.blend` files, materials and images in its
  downloads, the ones inside a `.zip`, a `.unitypackage`, or a `.unitypackage` in a `.zip` too. Nothing is unpacked to look, and what's
  in an archive is remembered, so the next look is instant.
- **A whole avatar, as it is in Unity.** Import a Unity **prefab**, and Hoard puts it together: every model it uses, each part
  where Unity has it, with its Unity materials and its shape keys as they're set. Its outfits are on the avatar's own
  bones, so posing the avatar moves its clothes too. See [Prefabs](#prefabs).
- **Pose it by its hands, feet and tail** (0.9.0). Give an avatar controls, move a hand, a foot or the tip of its tail, and the rest of it
  follows. Its body turns by bones that join up, from hips to head (0.12.0), its back bends by its chest (0.13.0), and there's a control for
  its head and its hips (0.15.0). Its neck, chest and forearms go along as yours do (0.16.0), its hands
  close and its feet roll (0.17.0), and a hand can stay on a hip (0.18.0). Its eyes look where you say, and its hair, ears and
  skirt curl (0.19.0). See [Pose controls](#pose-controls).
- **Fire, sparks, smoke and rain** (0.10.0). A prefab's or a scene's particle systems come in too, as Blender's own (0.12.0), and play with
  the timeline. Show and hide them in Hoard's tab. See [Particles](#particles).
- **A whole scene** (0.8.0). Import a Unity **scene**, and every model and prefab in it comes in where the scene has it, lit as it was
  baked in Unity (0.11.0). See [Scenes](#scenes).
- **Unity materials:** import a `.mat` for a Blender material that looks like it, with its textures, on the object you've
  selected. Or press on its name and drag it onto a part of something in the 3D View (0.7.0). Its picture goes along with the
  pointer, and the faces it would go on light up (0.7.1). Among the pictures, you can drag one by its picture too.
- **Import** a model: `.fbx`, `.obj`, `.glb`, `.gltf`, `.vrm`, `.stl`, `.ply`, `.usd` and `.abc` (and `.dae`, in Blenders
  that still open it), with Blender's own importers. Only the file you chose is taken out of its archive. It goes in a
  collection named after its product.
- **Several at once:** tick the models you want, or choose **Tick All**, and import them together. Drag down the boxes to
  tick many. Each goes in a collection of its own inside the product's, so you can hide one without the others.
- **Settings before each import** (0.8.0): how big, where, and what comes with it. See [Import settings](#import-settings).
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

A big package takes a moment to read. Hoard's mascot shows how far the import has got (0.14.0): it's
built as an avatar over the 3D View, from a hollow outline to its armature and its colours, and comes to life once everything is in. It's
at the top of the Hoard tab too, with a button to stop the import. **Esc** stops it too: of several models,
those that are in already stay. One import runs at a time. An import can be undone like anything else in Blender, several models in
one step.

It's in English, Japanese, Korean and Brazilian Portuguese, whichever Blender is in.

## Seeing what's in a download

![A chosen product, with the files in its download](https://hoard.furryup.link/img/docs/blender-product-en.webp)

1. What's in the download, by kind.
2. Click a file's name to choose it. The button beside it imports it.
3. **Import** brings the chosen one in.
4. The gear shows the [import settings](#import-settings).
5. **What's in It** lists its parts, without importing it.

- **In its folders** (0.7.0). When there are more than a few files, you see them in the folders they're in. Click a folder to open it, and the line
  above the list to go back out. The folder button beside the search turns this off, for one long list. Where the files came from has
  its own icon: a box for a Unity package, a zip for a `.zip`, and a drive for the **Assets** and **Packages** that a project or a package
  keeps them in, with the packages in **Packages** as boxes too. The folder they're all in is in a frame at the top.
- **Search** (0.7.0). Type words from a file's name, or from the name of a folder it's in. It looks in every folder, and the numbers beside
  **Prefabs**, **Models** and the rest show how many match.
- **Each file has a picture** (0.5.0): the one Unity keeps of it in the package. An image Unity kept none of, or one in a
  `.zip`, has one made from it as you scroll to it. The small copies are kept in the add-on's own folder, so the next look is
  quicker. A file with no picture has its kind's icon.
- **As big as you like** (0.5.0). The magnifying glasses with **+** and **-** above the files make their pictures bigger and
  smaller, as your products' do, up to the sidebar's whole width. Click a file's name to choose it, or the button beside it
  to import it. **List** shows a line for each instead, with the chosen one's picture below **Import**. Unity's pictures are
  small (128 pixels), so an image drawn bigger than that is read from the download to be sharp; models, materials and
  prefabs have only Unity's.
- **What's in It** (0.5.0), below a prefab's **Import**, lists its parts without importing it: what's in what, each part's
  materials, and which are hidden at first. It also says how many files it uses that aren't in the download. A long list can be
  searched, by a part's name or its material's (0.7.0).

## Your Unity projects

**Unity projects** at the top of the tab (0.5.0) lists the projects on Hoard's **Projects** page, with the pictures you chose for
them. Choose one to see the prefabs, scenes, models, materials and images in its **Assets** folder, and in the packages kept in its
**Packages** folder. Importing works as it does from a download: a prefab or a scene comes in as it's set up, and a model with its
Unity materials.

- **Importing changes nothing in a project.** Its files are read where they are, whether it's open in Unity or not. Your `.blend`
  file doesn't say which project something came from, or where that is.
- **Its prefabs, models and materials have pictures** (0.7.0). A project keeps none that can be read, so another Blender draws each one in the
  background as you scroll to it. That takes a few seconds, once: the picture is kept until its file changes. One with nothing to see, such as a
  sound, has its kind's icon. To turn it off, untick **Draw pictures of what's in your Unity projects** in the add-on's preferences.
- **They come from Hoard.** Hoard (6.0 beta 10 or newer) says which projects it has each time you open its **Projects** page. With an older
  Hoard (0.8.0), they're the projects on its **Projects** page all the same, which it shares with the Creator Companion and ALCOM,
  and any that have [Hoard for Unity](Hoard-for-Unity) in them. Choose **Reload** once the list has changed.

## Send a model to Unity

Select a model and open **Send to Unity** (0.6.0) to put it in one of the projects on Hoard's **Projects** page. It goes in the project's
**Assets** as an `.fbx`, in **Assets/From Blender** unless you name another folder.

- **It arrives as Unity takes it best:** the right size and way up, with its bones, weights and shape keys, in the shape it was made rather than
  the pose it's in now. A mesh's armature goes with it. What's hidden can't be selected, so it isn't sent.
- **Send it again to update it.** Under the same name, whatever uses it in Unity has the new one. Hoard asks before it replaces a
  file, and the old one can't be brought back.
- **With its textures** puts its pictures in the file too. Leave it off for a model that has its materials in Unity already.
- That one file is all that's written in the project. It doesn't say where the project is on your computer, or have anything the
  add-on noted on your objects.

Unity takes it in when you go back to it.

## Keep things in the Asset Browser

The button with books on it, beside each product in **In This File** (0.6.0), keeps a copy of what you imported in Blender's **Asset
Browser**, in a library called **Hoard**. From there you can drag it into any file.

- It has the product's picture and its creator, and it's sorted by store and creator.
- It's a copy of how it is in your file now. Keep it again to replace it.
- Blender adds it as one instance. To get at its parts, use **Object › Apply › Make Instances Real**, or choose not to instance it in the box that
  appears as you drop it.
- A part that was hidden stays hidden: the screen icon in the Outliner shows it.
- Your credits list knows where it's from in every file you drag it into.
- The copies are in Blender's own folder for your files (`datafiles/hoard_assets`). Delete one there to take it out.

## Pictures of your own files

Something in **Local** often has no picture. When you import it, Hoard for Blender makes one of what you imported (0.5.0): just that, on a
plain background, with its materials. You see it here, in Hoard and in Hoard for Unity.

- A second Blender draws it in the background, which takes a few seconds and needs no graphics card. Your scene, its settings
  and its undo steps aren't touched.
- **Make Its Picture**, with the product chosen, draws a new one from what's in your file: pose it, or hide a part, first.
- It never replaces a picture you chose in Hoard, or one that came with the files. It's kept in the folder Hoard has for the
  product in Local, never in a folder of your own.
- To turn it off, open the add-on's preferences and untick **Make a picture of your own files as you import them**.

## Import settings

**Import** shows the settings for that kind of file first (0.8.0), with **Import** to go on and **Cancel** to change nothing. Each import
starts with what you chose last, in every file you open: they're kept with Blender's preferences.

- **Models:** **With its textures**, **Keep shape keys in range** (for an `.fbx`), and where it goes.
- **Prefabs:** **Merge armatures**, **Put it on the avatar**, **With its constraints**, **Keep shape keys in range**, **Hide what Unity
  hides**, **Set up its toggles**, **With its particle systems**, its materials, and where it goes.
- **Scenes:** the same as a prefab's, but for the two about an avatar that's in your file already, and **With its baked lighting**.
- **Unity materials:** **With matcaps** and **With glow**.
- **Its materials.** Untick **With Unity's materials**, and each part keeps the materials its model came with, and their main textures,
  in place of the ones Unity gives it. **With matcaps** and **With glow** leave those out of what's made from a Unity material.
- **Hide what Unity hides.** Untick it, and what's switched off in Unity is shown too. A lower level of detail, and what a shader cuts away
  whole, stay hidden.
- **Set up its toggles.** Untick it, and its toggles aren't kept under [Toggles](#toggles).
- **With its particle systems.** Untick it, and they're left out. See [Particles](#particles).
- **With its baked lighting.** Untick it, and a scene comes in without the light Unity baked. See [Scenes](#scenes).
- **Where it goes.** **Scale** makes it bigger or smaller, from Unity's size, and **At the 3D cursor** brings it in where the 3D cursor
  is. An outfit put on an avatar that's in your file stays the avatar's size, on the avatar.

To import straight away, untick **Ask before each import** there, or in the add-on's preferences. The gear beside **Import** still shows
the settings, and **Shift**-click **Import** asks once. With **Ask before each import** on, **Shift**-click goes straight on, once.
A `.blend` file asks what to bring in instead, and an image has its two buttons. Dragging a material onto a part brings it in as the
settings are, without asking.

## Prefabs

A Unity package's prefabs are its avatars and outfits as their maker, or you, set them up. Avatars have a list of their own
(0.9.0): choose **Avatars** in a product's list, or in one of your Unity projects, for each prefab with VRChat's Avatar Descriptor,
and each one made from such a prefab. Outfits and props are under **Prefabs**. Import one:

- **It starts as the avatar does in the game.** What its toggles and animators have switched off is in your file, but hidden:
  switch it on under [Toggles](#toggles), or click its eye in the Outliner. That's read from the avatar's own animator, and from VRCFury and Modular Avatar.
  Parts of a mesh that Poiyomi or lilToon don't draw (their UV tile discard) are left out by a **Mask** modifier, **Hidden in
  Unity**, that you can switch off.
- **Outfits go on the avatar.** VRCFury's and Modular Avatar's settings say which bone each goes on, and for an outfit
  with neither, the bones' names do. Bones the avatar hasn't got (a skirt's, a tail's) are added to it. Where an outfit's
  shape keys follow the body's in Unity, they do here.
- **An outfit's own prefab** goes on the avatar that's in your file already: the one you've selected, or the only one there is. It
  doesn't matter if you've moved, scaled or posed the avatar since. Untick **Put it on the avatar** to bring it in by itself.
- **Merge armatures** (0.7.0) is what puts them on the avatar's own bones. Untick it in the [import settings](#import-settings), and each outfit keeps its own armature,
  which moves where the avatar does but not as it's posed.
- **Bone collections** (0.7.0). The avatar's bones are in one for each armature it's made of, called what it's called in Unity.
- **Materials** for Unity's own shaders, lilToon and Poiyomi become Blender's: the picture, colour, see-through parts, normal
  map, metal, roughness, glow and matcaps (0.7.0). Each matcap is in a frame with its name in the Shader Editor, and so is each decal
  of Poiyomi's, and lilToon's second and third colours (0.14.0). Outlines, glitter and other
  effects stay in Unity. A material of a shader Hoard doesn't know comes in by what its pictures and colours are called (0.15.0).
- **Constraints** (0.7.0), VRChat's and Unity's own, become Blender's on the same bones and parts. What they follow is in a hidden bone collection,
  **Constraints**. A bone that's held, such as a twist bone, can still be posed by hand, on top (0.13.0). One Blender has no match for isn't set, and Hoard says how many there were. Untick **With its constraints** to leave them
  all out.
- **Shape keys stay in range** (0.7.0). One that's set further than Unity shows it is kept at the most Unity shows. Untick **Keep shape keys in range** to have it
  as far as it's set.
- **Not brought in:** PhysBones, contacts, lights, sounds and animations.
- **Clothes by themselves are shown,** even when their toggle begins off (0.6.0).

A prefab made with files from another download (an avatar set up in your own project, say) comes in without them, and
Hoard says how many it couldn't find. If you export a prefab from Unity yourself, keep **Include dependencies** ticked, so
that all it uses is in the package.

### Avatars with a lot of materials

Blender could freeze on one, or be closed. Now its materials are loaded one at a time, and those there's no room for are left one plain
colour (0.14.0). **Esc** stops it. **Materials Left Plain**, in Hoard's tab, loads the rest, or only those on what you've selected.
[The guide](Hoard-for-Blender-Guide#avatars-with-a-lot-of-materials) says more.

### Toggles

Select an avatar you've imported, or any part of it, and open **Toggles** (0.6.0). Its toggles are there, under the menus they're
in: the toggles and buttons of its own menu in VRChat, worked out from its animators, and those made with VRCFury or Modular Avatar. Each one shows or
hides what it does in VRChat, and sets the same shape keys, so the body under a jacket is hidden with the jacket on.

- **Its menus open and close** (0.14.0), with a search, a star on what's on by default, and **Reset Toggles** to go back to that.
- They're kept in your `.blend` file, so they work without the download, and after you rename things.
- An outfit you put on the avatar adds its own.
- Turning one off puts its shape keys back as they were when it came in.
- The toggles of an outfit picker, that share one of the avatar's settings, turn each other off, as they do in VRChat.
- A radial puppet in its menu is a slider, with buttons for 0 to 100. Its menu's toggles work out together, as in VRChat.
- A two-axis puppet is a slider for each way it moves. Toggles can swap a part's material, or leave out tiles of a Poiyomi or lilToon
  material's UV map.
- They also resize, move and turn bones and parts, and change a material's colours, glow, matcaps and transparency (0.13.0). Your own pose
  and your own changes to a material are kept. What can't be shown in Blender is counted below them, and the ghost
  at the top lists it.

### Pose controls

Select an avatar you've imported, or any part of it, and open **Pose Controls** (0.9.0). **Add IK and FK Controls** gives it a ring at
each hand and foot, a ball for where each elbow and knee points, and a ball at the tip of its tail (0.12.0). You're in Pose Mode, ready to
move them.

- **IK:** move or turn a ring, and the arm or leg follows it. Move the hips, and the feet stay where they are. Move the ball at the tail's
  tip, and the tail bends to it.
- **FK:** you turn it bone by bone, with bones that join up (0.15.0). **Off** has you turn the avatar's own. Each arm, leg and tail has a
  button for each, and keeps the pose it's in when you change it. The slider beside them can be keyframed, and is part of the way between.
- **The body** (0.12.0) gets yellow bones that join up from the hips to the head, to turn. Move the square at its hips, and all of it goes
  along (0.15.0). Move the ring at its chest (0.13.0), and its back bends; turn it, and its chest turns (0.18.0). Move or turn the ring round
  its head (0.15.0), and its neck and head follow. Turn **Body** off to use the avatar's own bones there.
- **The circle on the floor** (0.16.0) moves and turns the whole avatar, its hands and feet too.
- **What goes along** (0.16.0): the neck takes half of the head's turn, a forearm half of its hand's twist, and the chest leans a little. A
  shoulder goes with its hand (0.17.0).
  Select the ring of a hand, a foot or the head, and the sliders for it are in **Pose Controls**.
- **Hands** (0.17.0): a slider closes each hand, with its fingertips at the palm. There are six hand poses to choose, and each finger has a
  control to curl it.
- **Feet** (0.17.0): turn the arc behind a heel, and the foot rolls over its toes, or back on its heel.
- **What a control goes with** (0.18.0): select a hand's ring, and choose **Hips** under **Goes With** to keep it on a hip, or **Nothing** to
  keep it on a wall. The same goes for feet, elbows, knees and the head.
- **Eyes** (0.19.0): move the ball in front of its face, and its eyes look at it. Its head can turn to it too.
- **Hair, Ears and Clothes** (0.19.0) gives each lock of hair, ear or side of a skirt a control that curls it. Hoard finds them by what makes them
  swing in VRChat. On FK, a tail has one too.
- **Keyframes and IK/FK** (0.19.0) keyframes every control at once, and changes an arm, a leg, the head, the back or a tail from IK to FK, or back, over many
  frames.
- **Pick a Control** (0.18.0) is a small figure to select a control from, and hides the parts you don't need.
- **Auto IK** (0.15.0), Blender's own, works on what's on FK: pull a bone, and those before it bend.
- **The avatar's own bones stay as they are:** their names, and what its meshes are on. The bones that are added aren't sent to Unity.
- **Remove Controls** takes all of it away, and the avatar keeps its pose.

It works on any armature whose body, arm or leg bones Hoard knows by Unity's settings or by their names, not only a prefab's.

### Particles

Unity's particle systems come in with their prefab or scene (0.10.0), and go with the bone or the part they're on. Play the timeline to
see them. Each is an object with Blender's own particles (0.12.0).

- **Particles**, in Hoard's tab, lists those of the avatar you've selected, or all in the scene. Show or hide each, or all at once. One
  that plays only once has a play button.
- What's off in Unity begins hidden, and the avatar's own [toggles](#toggles) show and hide its particles too.
- **To change one,** select it and open the **Particles** tab of Blender's Properties: everything there works on it.
- **They're right at any frame** you go to (0.14.0). To render from the command line or on a render farm, choose **Bake All Physics** in
  Hoard's **Particles** first.
- They look as Unity's do as a whole, but no single particle is where Unity had it. Particles that other particles give off, collisions and
  the light they give aren't brought in, and those that have come out stay behind when what they're on moves.
- **Black in a Cycles render?** Set the number that **Particles** shows then to 32 or more.

[The guide](Hoard-for-Blender-Guide#particles) says exactly what comes in and what doesn't.

## Scenes

A Unity scene (a `.unity` file) is a whole place: a world, a showroom, a photo set. Choose **Scenes** in a product's list, or in one of
your [Unity projects](#your-unity-projects), and import one (0.8.0):

- **Everything that's a model comes in where the scene has it:** each model and prefab, and Unity's own cubes, spheres and planes, with
  their Unity materials and shape keys. What's switched off in Unity, or only for the editor, is in your file but hidden.
- **In collections.** The scene gets a collection inside the product's. Each of its top objects that comes to more than one part gets a
  collection of its own inside that, called what it's called in Unity. One that's a single part goes straight in the scene's.
- **An avatar in a scene** is put together as its prefab would be: its outfits on its own bones, its toggles under [Toggles](#toggles),
  and its constraints, unless you untick **With its constraints**. Nothing in a scene goes on an avatar that's in your file already.
- **The same model many times** (a hundred rocks, say) shares one mesh in Blender, so a big scene stays light. Edit one, and they all change;
  choose **Object › Relations › Make Single User** first to change only one.
- **Lit as it was in Unity** (0.11.0). Light that Unity, or Bakery, baked into the scene comes in with it. **Baked Lighting**, in Hoard's tab,
  turns it off and on, and sets how strong it is. While it's on, your own lights add only shine. Some parts are lit evenly, with no shadows
  across them: [the guide](Hoard-for-Blender-Guide#baked-lighting) says why.
- **Not brought in:** lights, cameras, terrain, reflection and light probes, sounds, sprites, lines and trails, UI, videos,
  scripts and the scene's sky and fog. Hoard says how many of each it left out, and **What's in It** says so before you import.
- **Meshes Unity made** (with ProBuilder, say, or a script) aren't in any model file, so they can't come in. Hoard names the parts it
  couldn't put in.
- **Big scenes** take a while. The mascot shows how far it's got, and **Esc** stops it and leaves nothing of it behind. A scene in
  a project is only read, where it is.
- **If memory runs low** (0.8.1), Hoard stops the scene before Windows or Linux would close Blender, takes it back, and says so, with
  room to spare for Blender's undo step of it. Close other programs, untick **With Unity's materials** in **Import Settings**, or import
  the scene's prefabs one at a time.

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

**Installed it by dragging the `.zip` in?** That copy is kept in Blender's own **Local** repository, which never gets
updates, even with Hoard's repository added. To change it, add the repository as above, remove **Hoard** where it says
**Local** (in **Get Extensions**, or **Add-ons**), then install it from Hoard's repository. If you had chosen your library's
folder in its preferences, choose it again.

It finds your library the same way the app does. If yours is somewhere else, choose the folder in the add-on's
preferences.

## Safe by design

- **It only reads your Hoard library.** Nothing in it is changed, moved or deleted. The one thing it adds is a picture for
  [your own files](#pictures-of-your-own-files), in Hoard's folder for them. In a Unity project it writes only
  [a model you send there](#send-a-model-to-unity). What it takes out of an archive goes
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

## If the panel says...

- **"Nothing here yet":** choose your Hoard downloads folder (the one with `catalog.json` in it) with **Choose Folder...**,
  or download something with Hoard first.
- **"Something other than Hoard changed your catalog":** see the seal note above.
- **"It's locked with a password", or "an archive inside an archive":** unpack it yourself, and add what's in it to
  [Local](Your-Own-Packages) to have it in the list.
- **"This Blender can't open .vrm files"** (or another kind): Blender's importer for it is switched off or gone. Turn it on in
  **Edit › Preferences › Add-ons**.
- **"It's saved in Unity's binary form":** in the Unity project, set **Edit › Project Settings › Editor › Asset Serialization**
  to **Force Text**, and export the package again.
- **A model came in grey:** its download may not say which textures it uses. Find them under **Images**, select the object
  and choose **As a material**.
