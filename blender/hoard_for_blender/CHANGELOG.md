# Changelog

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
