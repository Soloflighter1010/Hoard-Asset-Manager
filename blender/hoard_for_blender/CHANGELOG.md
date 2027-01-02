# Changelog

## Coming next

- **Each eye can be aimed on its own.** The ball in front of the face is now a wide ring round both eyes, with a ring and a cross for each
  eye inside it, **Look at.L** and **Look at.R**. Move the wide ring to aim both eyes, or an eye's own to aim that one a little on its own.
  For an avatar that has its controls already, choose **Add the Rest of Its Controls**: the ball stays where it is.
- **Bring in one object of a scene without the rest.** In **What's in It**, under a scene, each object has an **Import** button. It comes in
  where the scene has it, with what's in it, and only the models it uses are brought into Blender.
- **Controls are easier to see:** 30% bigger, drawn with thicker lines, and in colours that stand out on a yellow avatar and on skin and fur:
  teal in place of yellow for the middle, a redder left and a bluer right. For an avatar that has its controls already, take them away and add
  them again.
- **Toggles stay in the tab when a toggle hides the mesh you had selected.** They went away with it, as Blender leaves a hidden object out of
  what's selected.
- **Toggles deep in nested menus are found:** menus in menus are followed 40 deep (it was 12), Modular Avatar's **Menu Group** inside a menu
  is followed, and a VRCFury **Full Controller** that only adds a menu, for settings another's animator works, has its toggles listed. Import
  the avatar again for them.

## 0.20.0

- **The Hoard tab is in sections now:** **Library**, **Pose Controls**, **Toggles**, **Materials and Effects**, **Send to Unity** and **In This File**.
  Each one folds away, and you can drag them into another order. **Pose Controls** is above **Toggles**.
- **Only the pose controls show while you pose.** An avatar's other bones, such as its hair, its clothes and its twist bones, are hidden once it
  has controls. **Other Bones** shows them again, and so does taking the controls away. For an avatar that has its controls already, press
  **Other Bones** once to hide them.
- **Work on a mesh without its Mask modifiers.** When you remove one, a toggle doesn't add it back any more. **Mask Modifiers**, in **Toggles**,
  removes them all at once, and brings them back when you're done. An avatar's toggles go on working without them.
- **Taken out, as they made the tab hard to use:** **Pick a Control**, **Hair, Ears and Clothes**, and **Keyframes and IK/FK** with its keying set.
  A file where hair has controls still opens and moves as before, and **Remove Controls** takes those away too. To keyframe all of them at once,
  select them with **A** and use Blender's own keying set, **Whole Character (Selected Bones Only)**.

## 0.19.0

- **Controls for hair, ears, skirts and whatever else swings.** Hoard finds them by the avatar's PhysBones. One control curls a whole strand, and
  each of its bones can be turned on top of that, or the strand moved by its tip. They're in **Hair, Ears and Clothes**, under **Pose Controls**.
  For an avatar you've imported before, import it again, or select the bones yourself.
- **Eyes that look at something.** A ball in front of the face has both eyes follow it, and the head too, as far as you say.
- **From IK to FK, or back, over many frames:** an arm, a leg, the head, the back or a tail changes on all of them at once, with keyframes in the
  same pose. It's in **Keyframes and IK/FK**, with a button that keyframes every control of the avatar.
- **A keying set of Hoard's own,** for the **I** key and Auto Keying: **Hoard Pose Controls**.
- **One control curls a tail.** A tail can also stay where it is as the hips move, as a hand does.
- **Turn the body round its middle** in place of its hips, for a flip or a fall.
- **A pose can be turned round, as in a mirror,** with Blender's own **Paste Pose Flipped**. It did that for hands and feet, but not for the chest, a
  tail, or an arm or a leg on FK. For an avatar that has its controls already, take them away and add them again.
- For an avatar that has its controls already, choose **Add the Rest of Its Controls**. It keeps its pose, and what's animated goes on as it is.

## 0.18.0

- **Choose what a hand or a foot goes with:** the hips, the chest, the head, the circle on the floor, or nothing. A hand on a hip stays there as the
  body moves, and one on a wall stays on the wall. An elbow and a knee can go with their hand or foot too, and the head with the floor. Nothing moves
  when you choose, and a control that's animated keeps what comes before, and is where it was on each of its keyframes after.
- **The ring at the chest turns as well.** Turn it, and the chest turns with it, each part of the back an equal share. It stays round the chest as you
  move it.
- **Pick a control from a small figure** in Hoard's tab, where the avatar's body, arms, legs, fingers and tail can be hidden too.
- **The bones you turn (FK) are circles** round the arm, the leg or the back they turn, so they're easy to tell from the rings you move (IK).
- **An arm or a leg on FK can go on pointing where it did** as the body turns, all the way or in part.
- For an avatar that has its controls already, choose **Add the Rest of Its Controls**. It keeps its pose, and what's animated goes on as it is.

## 0.17.0

- **Fingers.** A slider closes a hand until its fingertips, or its claws, are at the palm and not in it. Another closes the thumb over them, and
  a third spreads the fingers. They're in **Hands**, under **Pose Controls**.
- **Six hand poses:** open, relaxed, fist, point, peace and thumbs up, for one hand or both. They can go in Blender's pose library too.
- **Each finger has a control of its own** to curl it, and a bone for each of its joints.
- **Feet roll.** Turn the arc behind a heel one way, and it comes up over the ball of the foot with the toes flat on the floor. Turn it the
  other way, and the foot goes back on its heel. The toes have controls as well.
- **A shoulder goes along with its hand:** up as you raise it, and forward as it reaches out. How far is up to you.
- For an avatar that has its controls already, choose **Add the Rest of Its Controls**. It keeps its pose, and what's animated goes on as it is.
  The same button gives an arm, a leg or the body its controls back when you've deleted some of them.

## 0.16.0

- **The neck goes along with the head.** Turn the ring round the head, and the neck takes half of it, so that a look to the side isn't all in
  one joint. Move it, and the chest leans a little too. A head can also go on facing where it did while the body turns.
- **Twist a hand, and its forearm twists too,** and a shin with its foot, where the wrist or the ankle took all of it.
- **How much is up to you.** Select the ring of a hand, a foot or the head, and its sliders are in **Pose Controls**. Each can be keyframed.
- **A circle on the floor** moves and turns the whole avatar, its hands and feet too.
- **Posing is smoother.** The rings at the chest and round the head stay under your mouse, and Blender keeps up with Hoard's tab open.
- **Auto IK bends what's nearest the bone you pull the most,** in place of the whole back.
- **Pose Controls says so when the neck or the head is bent further than most go.**
- With **Body** off, the head's ring is off too.
- **Hoard for Blender in Brazilian Portuguese,** when Blender is. It was made with AI help, so please tell us what reads wrong.
- For an avatar that has its controls already, choose **Add the Rest of Its Controls**. It keeps its pose, and what's animated goes on as it is.

## 0.15.1

- **Fixed: the card that shows how far an import has got turned gold** as it faded away.

## 0.15.0

- **Fixed: a toggle that swaps a material left the part blank.** The other material now comes on with its pictures, colours too when another
  toggle or slider changes them.
- **Materials of a shader Hoard doesn't know** are no longer plain white. Hoard goes by what their pictures and colours are called.
- **A control for the head.** Move the ring round it, and the neck follows. Turn it, and the head turns. **Head** has IK and FK, as a limb does.
- **A control for the hips.** Move or turn the square round them, and the whole body goes along. Hands and feet on IK stay where they are.
- **Blender's Auto IK works.** What you turn on FK is a chain that joins up, for each arm, leg and tail as well as the body: with **Auto IK**
  on, pull any of its bones, and those before it bend. The switch is in **Pose Controls** too.
- **IK, FK and Off for each arm, leg and tail,** Off being the avatar's own bones. **Back** has IK and FK as well.
- **Only what can be moved shows,** so there's nothing to grab that does nothing. What only shows where a limb goes is a line.
- **An arm or a leg keeps its twist** when you change it from FK to IK.
- For an avatar that has its controls already, choose **Add the Rest of Its Controls**. It keeps its pose. Import an avatar again for the
  materials.

## 0.14.0

- **The mascot shows how far an import has got.** In place of the bar, it's built as an avatar: hollow and grey at first, then its armature
  bone by bone, then its colours. Once everything is in, it opens its eyes, hops and waves.
- **All of an avatar's menus, without the clutter.** Each menu in **Toggles** opens and closes, and says how many of its toggles are on. An
  avatar with a lot of them begins with its menus closed, and there's a search.
- **Toggles that were missing from their menus are there:** all of VRCFury's kinds, its sliders too, and Modular Avatar's menu items. A
  button lists what only works in VRChat as well.
- **A star on what's on by default,** and **Reset Toggles** to put everything back to that.
- **Decals.** Poiyomi's four decals and lilToon's second and third colours come in, each where its shader puts it, with its masks, blending
  and glow. Toggles change them too.
- **An avatar with a lot of materials no longer freezes Blender, or has it closed.** Its materials are loaded one at a time, and **Esc** stops
  that. Those there's no room for stay one plain colour, and **Materials Left Plain** loads them when you want.
- **A prefab that would run Blender out of memory** is stopped and taken back, as a scene was already.
- **Particles are right at any frame,** not only once you've played up to it, and are worked out again when you move or change them.
- **Trails bend** as their particles go, and an effect that plays once begins when its toggle switches it on.
- **Fixed: particles turned sideways** once their file was saved and opened again. Files from 0.12 and 0.13 are put right as they open.
- Import an avatar again to have its decals, its stars and the toggles that were missing.

## 0.13.0

- **An avatar's whole menu.** Its animators are kept with it, so its toggles and sliders work out together, as they do in VRChat. A radial
  puppet is a slider, and a two-axis puppet is a slider for each way it moves.
- **Toggles and sliders do more.** They resize, move and turn bones and parts (a body's size, ears that go up), change a material's colours,
  glow, matcaps, transparency and how far it's dissolved, put another material on a part, and leave out tiles of a UV map.
- **What you've done yourself is kept.** Pose a bone, and a slider that moves it goes on from there. Change a material, and it's as you left
  it once the toggle is off.
- **It says how much of a menu can't be shown in Blender,** such as sounds, or a camera's own controls.
- **Bend the back by the chest.** An avatar's pose controls have a ring at its chest: move it, and the back bends from the hips up, the head
  and shoulders with it. You can still turn each bone of the body on top. For an avatar that has its controls already, choose **Add the Rest
  of Its Controls**.
- **Twist bones are yours to pose.** A bone that one of the avatar's constraints turns, such as a twist bone, can now be turned, moved and
  sized by hand too, and goes on following its constraint. Import the avatar again to have this.

## 0.12.0

- **Pose controls that join up.** The bones you turn an avatar's body with now go from joint to joint, from its hips to its head, with a line
  to each shoulder, leg and tail. The avatar's own bones turn as they do, and are hidden meanwhile. **Body** turns this off and on, in the
  pose it's in.
- **Tails.** An avatar's tail gets a control at its tip: move it, and the tail follows (IK), or turn the tail bone by bone (FK). It goes along
  with the hips, and each of several tails has its own.
- **An avatar that has its controls already** keeps them. **Add the Rest of Its Controls** adds the body's and the tail's.
- **Particles are Blender's own.** Unity's particle systems now become Blender's particle emitters instead of geometry nodes. They're lighter,
  go nearer to where Unity's do, and everything in Blender's **Particles** tab works on them. Ribbons come in too, as streaks.
- **Bake before you render.** Blender works its own particles out frame after frame, so play from the first frame or choose **Bake All
  Physics**, now in Hoard's **Particles** too. **Fit Them to the Scene** works them out again when the scene's
  first or last frame, or its frame rate, changes.
- The import message says what a particle system does in Unity that Blender's particles don't, such as collisions.
- Particles that came in with an earlier version stay as they are. Import them again to have the new ones.

## 0.11.1

- **Fixed: some Japanese and Korean words were Blender's, with another meaning.** Korean **Project**, under **Send to Unity**, said
  "projection", and Korean **Scale** said "accumulation" in some Blenders. Each button and setting now says what the guide calls it.
- **The guide has pictures,** with numbers on what to press.

## 0.11.0

- **A scene's baked lighting.** Import a Unity scene, and its parts are lit as they were baked in Unity, by Unity itself or by Bakery, with
  no lights needed in Blender. Untick **With its baked lighting** as you import to leave it out.
- **Turn it off, or up and down.** **Baked Lighting**, in Hoard's tab, has one switch and one strength for everything it lights. Off, your
  own lights light the scene.
- **Fixed: textures on Unity's own cubes, planes and quads.** They showed as one colour. Now each side has its texture as Unity lays it.
- **Fixed: a model that's in a scene several times.** Some of its copies could come in at the wrong size, or with another copy's materials.
  Two parts of a model that share one mesh could get each other's materials too.

## 0.10.0

- **Particle systems.** The fire, sparks, smoke and rain in a prefab or a scene come in too, and play with Blender's timeline: how many,
  from where, how they move, and their pictures and colours, as Unity has them. They go with the bone they're on, and there's nothing to
  bake. In the viewport they face you, and in a render the camera.
- **Turn them on and off.** **Particles**, in Hoard's tab, lists them. Show or hide each, or all at once, and play one that only plays once.
  What's off in Unity begins hidden, and an avatar's own toggles work on its particles too. To leave them all out, untick **With its
  particle systems** as you import.
- **Fixed: something that isn't a bone could be taken for one.** On an avatar whose model was unpacked in Unity, an object that only had a
  bone's name ("Head") could be used in its place. What VRCFury shows in first person now goes on the head as well.

## 0.9.0

- **Avatars have a list of their own.** **Avatars** is beside **Prefabs** in a product's list and in your Unity projects: each prefab with
  VRChat's Avatar Descriptor, and each one made from such a prefab. Outfits and props stay under **Prefabs**.
- **A progress bar you can't miss.** It's near the bottom of every 3D View while something is imported: what's coming in, what's being
  done now, and how much of all of it is done, from reading it to its last texture. It's at the top of the Hoard tab too, with a button
  to stop it. **Esc** still does.
- **Pose controls.** Select an avatar, open **Pose Controls** and choose **Add IK and FK Controls**. Move the ring at a hand or a foot, and
  its arm or leg follows (IK); a ball says where each elbow and knee points. Each limb can go back to being turned bone by bone (FK), and
  back again, in the pose it's in. The avatar's own bones stay as they are, what's added isn't sent to Unity, and **Remove Controls** takes
  it all away.

## 0.8.1

- **Fixed: a big scene could close Blender.** Hoard now stops a scene before memory runs out, takes it back and says so, leaving room for
  Blender's undo step. A big scene also takes less memory: a world's scripts aren't read, and what was read of the scene is let go once
  it's worked out.
- **A big top object is put together a part at a time,** so the status bar keeps moving and **Esc** works all the way through.
- **Fixed: the same avatar twice in a scene** shared one armature. Each has its own now.
- **Big scenes are quicker:** hundreds of models, or a thousand rocks of one name, no longer slow it down more and more as they come in.

## 0.8.0

- **Whole Unity scenes.** Choose **Scenes** in a product's list, or in one of your Unity projects, and import one. Every model and prefab
  in it comes in where the scene has it, with its Unity materials and its shape keys, and what's switched off in Unity is hidden. The scene
  gets a collection, and each of its top objects with more than one part gets one inside that. An avatar in it is put together with its
  outfits, as its prefab would be, and its toggles and constraints come too.
- **What stays in Unity is said.** Lights, cameras, terrain, particles, sounds, UI and scripts aren't brought in. Hoard says how many of
  each it left out, and so does **What's in It**, which lists a scene's parts before you import it.
- **Big scenes stay quick.** The same model used many times shares one mesh in Blender, and the status bar says how far it's got.
  **Esc** stops it and leaves nothing behind. A project's scene is only read, where it is.
- **Settings before each import.** **Import** shows the settings for that kind of file first: a model, a prefab, a scene or a Unity
  material. Each import starts with what you chose last, in every file you open. Untick **Ask before each import** to go straight on;
  the gear beside **Import** still shows them, and **Shift**-click does the other, once.
- **New settings.** **Scale** and **At the 3D cursor** say how big it comes in and where. A prefab or a scene can leave out Unity's
  materials (each part keeps its model's own), its matcaps or its glow, show what Unity hides, or leave its toggles out. **With its
  textures**, **Merge armatures**, **Put it on the avatar**, **With its constraints** and **Keep shape keys in range** are there too,
  and no longer under the button.
- **Drag a material by its picture.** Press on a material's picture and move, as you can on its name: it goes along with the pointer, and
  onto the part you let go over.
- **Packages, `.zip`s and Assets stand out in the folders.** A Unity package has a box beside it, a `.zip` a zip, and the **Assets** and
  **Packages** that a project or a package keeps its files in a drive, with each package in a project's **Packages** as a box too. They
  used to look like any other folder. The folder that everything is in is in a frame at the top, and pointing at one says what it is.
- **Get its updates in Blender.** Install it from Hoard's repository (in **Get Extensions**, add
  `https://hoard.furryup.link/blender/index.json`) rather than by dragging in the `.zip`, which Blender keeps in its **Local**
  repository and never updates. The wiki says how to move a copy you've already installed.
- **An in-depth guide** to every part of it, with what to do when something goes wrong, in English, Japanese and Korean, on the wiki.
- **Fixed: Unity projects didn't show with the latest Hoard release.** Only Hoard 6.0 beta 10 and newer tell Blender which projects
  they have, so with Hoard 5, **Unity projects** stayed empty unless Hoard for Unity was in a project. Now the projects on Hoard's
  **Projects** page are listed with any Hoard, the last one you opened from Hoard first, with the picture you chose for it. Choose
  **Reload** once you've added one.
- **Fixed: a project could be left out** when the Creator Companion or ALCOM wrote its folder with `/` instead of `\`, or with one at
  the end.
- **Fixed: a big prefab could stop importing with "Singular matrix".** When the first bone an outfit's mesh is on was scaled to nothing
  in Unity, as parts that are switched off often are, Hoard couldn't work out where some of its points go, and the whole import stopped.
  Now those points are fitted on the other bones they're on, or as near as Hoard can, the rest comes in as before, and the import
  says which parts that was.
- **Fixed: shape keys a prefab sets could come in at 0.** A shape key you set on a prefab in Unity now comes in as you set it, in three
  cases where it didn't:
  - **An outfit linked to the body.** VRCFury's Blendshape Link made each of the outfit's shape keys follow the body's of the same name,
    even one the outfit's prefab sets itself. Now that one is kept as the prefab sets it, and the others still follow the body.
  - **The avatar's animator.** One that begins a shape key at another value, such as a slider in its menu that starts at 0, no longer
    changes one the prefab sets. VRCFury's and Modular Avatar's toggles still do, as before.
  - **A part numbered another way.** When Hoard couldn't find the part of a model a prefab's setting is for, the setting was skipped
    without a word. Now it goes on the model's skinned mesh, when it has only one.
- The import says when it kept a shape key as the prefab sets it, and which, or when it couldn't put one on: the mesh hasn't got it, or
  Hoard couldn't find the part. The System Console lists each, with why.

## 0.7.1

- **See what you're dragging.** Press on a material's name and move: its picture and name go along with the pointer, out of Hoard's tab and
  into the 3D View. The faces it would go on light up as you pass over them, and the card says which part that is.
- **Fixed: dragging a material by the name under its picture could crash Blender,** or do nothing. In 0.7.0, only dragging from the list was
  safe.

## 0.7.0

- **Folders.** A product or a project with more than a few files shows them in their folders, a folder at a time. The folder button turns that
  off for one long list.
- **Search inside.** Type part of a name, or of a folder's, to find a file in a product or a project. A prefab with many parts can be
  searched too, by a part's name or its material's.
- **Pictures of what's in your Unity projects.** Prefabs, models and materials get one as you scroll to them. Another Blender draws each
  once, in the background. You can turn it off in the add-on's preferences.
- **Drag a material onto a part.** Press on a material's name, and let go over something in the 3D View. It goes on that part of it.
- **Matcaps.** Poiyomi's four and lilToon's two are in the Blender material, with their masks, colours and how they're blended. Each is in a
  frame with its name in the Shader Editor.
- **Constraints.** VRChat's, and Unity's own, become Blender's on the same bones and parts: parent, position, rotation, scale, aim and look at.
- **Merge armatures** is a choice now, on by default. Turn it off before you import, and each outfit keeps its own armature.
- **Bone collections.** An avatar's bones are in one for each armature it's made of, called what it's called in Unity.
- **Fixed: missing shape keys.** Some models lost every shape key after a certain one in Blender 4.4 and older. Now they all come in, with the names Unity
  shows.
- **Fixed: shape keys far stronger than in Unity.** A file can say that one is only all there at 1000. **Keep shape keys in range** (on by
  default) also stops any from being set past what Unity shows, and Hoard says how many were.
- **Fixed: a mesh a prefab puts on other bones** than its model does now follows those, as in Unity.

## 0.6.0

- **Send a model to your Unity project.** Select it, open **Send to Unity**, and choose one of the projects Hoard has. It goes in the
  project's **Assets** as an `.fbx` with the settings Unity takes best, its bones, weights and shape keys with it, in the shape
  it was made rather than the pose it's in. Send it again under the same name and Unity uses the new one everywhere.
  Hoard asks before it replaces one, and touches nothing else in the project.
- **Keep what you've imported in the Asset Browser.** The new button beside each product in **In This File** keeps a copy in an
  asset library called Hoard, with its picture and creator, to drag into any file. Your credits list still knows where it's from.
- **Your avatar's toggles.** Import its prefab, select it and open **Toggles**: each of its VRCFury toggles shows or hides what
  it does in VRChat, and sets the same shape keys. They're kept in your file.
- **Clothes imported by themselves are shown,** even when their toggle begins off.
- **Fixed: avatars that came in wrong.** One whose models were unpacked in Unity could have clothes many times too big, glasses
  facing backwards and materials on the wrong parts. Colours were paler than in Unity, and a glow on something see-through,
  such as whiskers, didn't show.

## 0.5.0

- **A picture of every file.** Prefabs, models, materials and images show the picture Unity keeps of them in a package,
  and an image it kept none of, or one in a `.zip`, has a picture made from it as you scroll to it.
- **As big as you like,** as your products are: a page at a time, with the magnifying glasses to make them bigger and
  smaller, up to the sidebar's whole width. **List** beside them shows a line for each file instead. An image drawn bigger
  than Unity's picture of it is read itself, so it's sharp.
- **What's in a prefab,** before you import it. **What's in It** lists its parts, their materials and what's hidden at first,
  and says when it uses files that aren't in the download.
- **Your Unity projects.** Choose **Unity projects** at the top of the tab to import from the ones Hoard has: a whole avatar as
  its prefab has it, a model, a material or an image. A project is only read, where it is, so it's quicker than a package.
  Update Hoard and open **Projects** in it once, to have them all listed. Each has the picture you chose for it in Hoard, or of its
  scene, which Hoard for Unity takes as Unity closes.
- **Pictures of your own files.** Import something from Local that has no picture, and it gets one of what you imported, here
  and in Hoard. Another Blender draws it in the background, so yours stays usable. **Make Its Picture** draws a new one. A
  picture you chose in Hoard is never replaced.

## 0.4.0

- **A whole avatar, as it is in Unity.** Choose **Prefabs** in a Unity package's list and import one. Hoard puts it together
  from every model it uses, with its Unity materials and its shape keys as they're set, and its outfits on the avatar's own
  bones. What the avatar's toggles and animators have off to begin with is hidden, one click from showing.
- **Outfits go on your avatar.** An outfit's own prefab goes on the avatar that's in your file, wherever you've put it and
  however you've posed it. Bones the avatar hasn't got, for a skirt or a tail, are added to it.
- **Unity materials become Blender's.** Import a `.mat`, made for Unity's own shaders, lilToon or Poiyomi, to put it on the
  selected object with its textures.
- It says what it couldn't find, and **Esc** partway leaves nothing behind.

## 0.3.0

- **Several models at once.** Tick the ones you want in a product's list, or choose **Tick All**, and one button brings them
  all in. Drag down the boxes to tick many. The package is read once for all of them, where each used to read it all again.
- **Each in a collection of its own,** inside the product's, so you can hide one without the others. A picture they share is
  in your file once.
- **You see how far it's got,** and **Esc** stops it and keeps the models that are in. One that's damaged doesn't stop the rest.
  It's all one step to undo.

## 0.2.1

- **Pictures as big as you have room for.** The **Picture size** slider stopped doing anything once a picture was as wide as
  the sidebar, from 8 on in most, and some of its smaller steps did nothing either. There's a **-** and a **+** in its
  place, and every press changes the size. Once one picture fills the sidebar, drag the sidebar's edge, and the picture
  grows with it.
- **Animated pictures show.** Products with a GIF for a picture, as many on Gumroad have, had none in Blender. They show its
  first frame. AVIF pictures and animated WebPs show too.
- **No line of wrong colours** at the edge of some pictures. Blender leaves one when it makes its small copy of a JPEG.

## 0.2.0

- **Your products as big pictures**, as in Hoard itself, a page at a time. **Picture size** makes them bigger or smaller, a
  wider sidebar has room for more, and Blender remembers how you like them. The list is still there, one click away.
- **Open in Hoard** shows the chosen product in the Hoard app (6.0 or newer), at its details.
- **A product's name keeps its room** in the list. A long creator's name used to squeeze it down to a few letters.

## 0.1.0

The first version, for Blender 4.0 and newer.

- **Your Hoard library in Blender's sidebar** (press **N** in the 3D View, then **Hoard**): search everything Hoard has
  downloaded, by name, creator, store, tag or set, with pictures.
- **See what's in a download**, inside its `.zip` or `.unitypackage` too, without unpacking it: models, `.blend` files and
  images.
- **Import just the one you want**, into a collection named after its product: `.fbx`, `.obj`, `.glb`, `.gltf`, `.vrm`,
  `.stl`, `.ply`, `.usd` and `.abc`; collections from a `.blend` file, copied or linked; and images, or a material that
  shows one.
- **Models come in with their textures.** One from a Unity package gets the images, colour and normal map its Unity
  materials use, where Blender alone would bring it in grey.
- **Credits:** a list of the products your file uses and who made them, to copy where you share it.
- **It only reads your library**, checks Hoard's seal on it, contacts nobody, and never runs a script that's in a file.
- In English, Japanese and Korean.
