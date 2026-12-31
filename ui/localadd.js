// The Local tab's two windows, each one of Hoard's pop-ups (ui/Dialog.svelte, whose inside is drawn here): Add your own
// (ui/LocalAdd.svelte: a folder or file already on this computer, added to Local), and Set up a sync folder
// (ui/LocalSync.svelte). shared.js's addToLocal and setUpSync open them.
import { mount, unmount, flushSync } from 'svelte';
import { open as dialog } from './dialogs.js';
import LocalAdd from './LocalAdd.svelte';
import LocalSync from './LocalSync.svelte';

// Open Part in a pop-up, its own go() behind the pop-up's main button (held until it says it's ready, and while it
// works). Resolves with what it closed itself with (answer(...)), or null when it was closed.
async function inDialog(Part, props, { tr, label, mark, ...look }) {
  const box = document.createElement('div'), control = {};
  let part, answer = null, ok = false, working = false;
  // The main button waits while there's nothing to do yet, or something's being done
  const held = () => control.busy && control.busy(!ok || working);
  const end = got => { answer = got; control.close('yes'); };
  flushSync(() => {
    part = mount(Part, { target: box, props: { ...props, tr, ready: on => { ok = on; held(); }, busy: on => { working = on; held(); },
                                              ...props.ends(end) } });
  });
  const shown = dialog({ kind: 'host', width: 'wide', tr, content: box, control, cancel: tr('Cancel'), ok: '', ...look,
                         buttons: [{ label, primary: true, attrs: { [mark]: 'go' }, act: () => part.go() }] });
  held();   // (the pop-up's there now to hold)
  await shown;
  setTimeout(() => unmount(part), 0);
  return answer;
}

// Add your own. start: a folder's path, already known (dropped on Hoard's window); asked: the name of one dropped that
// Hoard couldn't place, to choose here; browse(kind): the system's picker, null where there isn't one; syncing: there's
// a sync folder already; many: {over, said}, from how many it's said that it could take a while. Resolves with {added:
// Hoard's answer} (its task, started or queued), or what was chosen instead: {dirs, files} (dropped, or chosen files),
// {sync: a path or ""}, {kono: true} or {bblm: true}; null when it was closed.
export const add = ({ tr, ...props }) => inDialog(LocalAdd, { ...props, ends: end => ({ finish: r => end({ added: r }), leave: end }) }, {
  tr, cls: 'localadd', icon: 'plus', label: tr('Add to Local'), mark: 'data-localadd', title: tr('Add your own files'),
  detail: tr("Packages, textures, models or whole folders you already have. They're tagged, searched and imported like everything else in Hoard.") });

// Set up a sync folder. value: where it's suggested; kind: this computer's file manager (explorer, finder, files; "" for
// none); menuOn: whether its right-click option is on now; heap: draws the logo's boxes. Resolves with {made: Hoard's
// answer, show: whether to open the folder}, or null.
export const sync = ({ tr, ...props }) => inDialog(LocalSync, { ...props, ends: end => ({ finish: (r, show) => end({ made: r, show }) }) }, {
  tr, cls: 'localsync', icon: 'folder', label: tr('Use this folder'), mark: 'data-localsync', title: tr('Set up a sync folder?'),
  detail: tr('A sync folder is a folder on this computer that Hoard watches. What you put in it shows up in Local by itself.'),
  cancel: tr('Not now') });
