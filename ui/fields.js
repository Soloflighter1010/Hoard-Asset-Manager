// Settings' own fields drawn in Svelte (HoardUI.fields, issue #444): the parts of its settings that are filled from
// what Hoard has, each in the box Settings' markup (library.html) keeps for it. The library folders
// (ui/SetLibs.svelte), Hoard's folders (ui/SetPlaces.svelte), what the Local sync folder didn't add
// (ui/SyncSkipped.svelte), the stores and their choices (ui/SetStores.svelte), Files to leave out and its two dropdowns
// (ui/FileRules.svelte, ui/Options.svelte), the Apprise addresses kept (ui/AppriseList.svelte), the Acknowledgements
// (ui/Acks.svelte), your own store colours (ui/CustomColours.svelte), the styles to choose from
// (ui/StyleChoices.svelte) and an Apprise service's fields (ui/AppriseFields.svelte), the last three in the setup
// assistant too. shared.js makes each one's model and draws
// it again when that changes; the one drawn before is let go first. Their buttons and boxes keep the ids and data
// attributes shared.js's listeners (on the boxes and the page) answer.
import { mount, unmount, flushSync } from 'svelte';
import SetLibs from './SetLibs.svelte';
import SetPlaces from './SetPlaces.svelte';
import SyncSkipped from './SyncSkipped.svelte';
import SetStores from './SetStores.svelte';
import FileRules from './FileRules.svelte';
import Options from './Options.svelte';
import AppriseList from './AppriseList.svelte';
import Acks from './Acks.svelte';
import CustomColours from './CustomColours.svelte';
import StyleChoices from './StyleChoices.svelte';
import AppriseFields from './AppriseFields.svelte';
const PARTS = { libs: SetLibs, places: SetPlaces, skipped: SyncSkipped, stores: SetStores, rules: FileRules,
                options: Options, apprise: AppriseList, acks: Acks, colours: CustomColours, styles: StyleChoices,
                appriseFields: AppriseFields };
const drawn = new Map();   // box: the part drawn in it

// Draw a part (by its name in PARTS) in box, in place of what's there; props null: nothing.
export function show(box, part, props, tr = s => s) {
  if (!box) return;
  if (drawn.has(box)) unmount(drawn.get(box));
  drawn.delete(box);
  box.textContent = '';
  if (props) flushSync(() => { drawn.set(box, mount(PARTS[part], { target: box, props: { ...props, tr } })); });
}

// Let go of the parts drawn in boxes inside root, before root itself goes (a setup step that's drawn again).
export function release(root) {
  for (const [box, part] of drawn) if (root.contains(box)) { unmount(part); drawn.delete(box); }
}
