// The grids' lists and lines drawn in Svelte (HoardUI.lists, issue #444): the store tabs and the Stores window's rows,
// the filters' chips and creators, the status line's filters and count, why a grid is empty, a view's note above it,
// Downloads' library folders and Local's tabs, what the last check of the downloads found, the tags (the filter's and
// the tag manager's), the selection's bar and menu, and what the search box suggests; and the lists of a few windows (the
// files to download and their kinds, what an import or a download couldn't do, the recovery phrase's words, what splitting
// a folder into Local would add) and Backup's note. Each page makes the
// model and draws it in the box its markup keeps for it; the same model again leaves what's drawn as it is (as the
// pages did with the markup they made), and a part whose box was emptied meanwhile (the store tabs, which Downloads
// fills with its own) is drawn again.
import { mount, unmount, flushSync } from 'svelte';
import StoreTabs from './StoreTabs.svelte';
import StoreRows from './StoreRows.svelte';
import Chips from './Chips.svelte';
import Creators from './Creators.svelte';
import StatusPills from './StatusPills.svelte';
import GridCount from './GridCount.svelte';
import GridEmpty from './GridEmpty.svelte';
import ViewBar from './ViewBar.svelte';
import DriveTabs from './DriveTabs.svelte';
import Integrity from './Integrity.svelte';
import CheckList from './CheckList.svelte';
import TagOptions from './TagOptions.svelte';
import SelectionBar from './SelectionBar.svelte';
import SelMenu from './SelMenu.svelte';
import SearchMenu from './SearchMenu.svelte';
import TagRows from './TagRows.svelte';
import TextItems from './TextItems.svelte';
import FileKinds from './FileKinds.svelte';
import PickRows from './PickRows.svelte';
import SplitList from './SplitList.svelte';
import SavedNote from './SavedNote.svelte';
const PARTS = { storeTabs: StoreTabs, storeRows: StoreRows, chips: Chips, creators: Creators, status: StatusPills,
                count: GridCount, empty: GridEmpty, viewBar: ViewBar, drives: DriveTabs, integrity: Integrity,
                check: CheckList, tagOptions: TagOptions, bulk: SelectionBar, selmenu: SelMenu, qmenu: SearchMenu,
                tagRows: TagRows, items: TextItems, fileKinds: FileKinds, pickRows: PickRows, split: SplitList, savedNote: SavedNote };
const drawn = new Map();   // a box: {part, was (its model, as text), first (its first node, to tell it's still there), it}

// What a focused control is, to find the same one in what's drawn again: its tag, id and data-* attributes (a chip's
// data-type, a file's data-pick...), or null when it has none of those to tell it by.
function mark(el) {
  const data = [...el.attributes].filter(a => a.name.startsWith('data-')).map(a => a.name + '=' + a.value).sort();
  return el.id || data.length ? el.tagName + '#' + el.id + '|' + data.join('|') : null;
}

// Draw a part (by its name in PARTS) in box from m, in place of what's there; m null empties it. tr: the page's.
export function show(box, part, m, tr = s => s) {
  if (!box) return;
  const was = drawn.get(box), now = m == null ? '' : JSON.stringify(m);
  const there = was && (!was.first || was.first.parentNode === box);
  if (was && there && was.part === part && was.was === now) return;
  // The control the keyboard was on (a chip pressed with Enter, a file ticked with Space), found again once it's
  // drawn, so drawing again doesn't drop the keyboard back to the top of the page.
  const had = box.contains(document.activeElement) ? mark(document.activeElement) : null;
  if (was) unmount(was.it);
  drawn.delete(box);
  box.replaceChildren();
  if (m == null) return;
  let it = null;
  flushSync(() => { it = mount(PARTS[part], { target: box, props: { m, tr } }); });
  drawn.set(box, { part, was: now, first: box.firstChild, it });
  if (had) [...box.querySelectorAll('[id], button, input, select, a, [tabindex]')].find(el => mark(el) === had)?.focus({ preventScroll: true });
}
