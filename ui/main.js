// Hoard's Svelte parts, in one bundle (hoard/web/ui.generated.js, global HoardUI): Look inside's window, the pop-ups,
// Projects' folder tiles, what's dragged under the pointer, Settings' frame, the filters' views, the setup
// assistant's features step, files dropped on the window to add to Local, Local's folders, the cards that show how
// something the page does is going, Disk space at a glance, with its charts (Hoard's own) and tabs (Bits UI, after
// shadcn-svelte): ui/kit, and the asset manifest maker. Python releases serve the checked-in bundle without Node. A part
// of the pages that's redone is redone here, so the pages move over to Svelte a part at a time.
export * as inside from './inside.js';
export * as changes from './changes.js';   // and what you change, shown at once and kept behind it
export * as mix from './mix.js';   // and Mix and match (issue #440)
export * as device from './device.js';   // and this device's notifications (issue #457)
export * as notifywhen from './notifywhen.js';   // and when each place has the news (issue #457)
export * as dialogs from './dialogs.js';
export * as projects from './projects.js';
export * as sets from './sets.js';   // and Sets and Wishlists (issue #444)
export * as drag from './drag.js';
export * as settings from './settings.js';
export * as fields from './fields.js';   // and Settings' own fields, filled from what Hoard has (issue #444)
export * as views from './views.js';
export * as setup from './setup.js';   // and every step of the setup assistant (issue #444)
export * as tour from './tour.js';   // and the tour's card, and the New here notes
export * as tiles from './tiles.js';   // and a product's tile, in the Library's and Downloads' grids
export * as lists from './lists.js';   // and the lists around the grids: store tabs, filters, status, empty grids, view notes
export * as mascotlog from './mascotlog.js';   // and the list of what went wrong, opened from the mascot (issue #444)
export * as runner from './runner.js';   // and Hoard run, the game behind the mascot (ten quick pets)
export * as detail from './detail.js';   // and what each page's product details show under the frame
export * as tasks from './tasks.js';   // and the Tasks window, a file's bar and a task's count
export * as manifest from './manifest.js';   // and the asset-manifest maker (ManifestMaker.svelte)
export * as progress from './progress.js';
export * as localfolders from './localfolders.js';
export * as localdrop from './localdrop.js';
export * as localadd from './localadd.js';   // and Local's Add your own, and setting up its sync folder
export * as space from './space.js';
export * as themes from './themes.js';   // and Settings' themes, a tab for each kind (ThemePicker.svelte)
