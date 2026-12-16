// Issue #456: files dropped on Hoard's window, offered to Local (ui/LocalDrop.svelte) in one of Hoard's pop-ups
// (ui/Dialog.svelte, a window whose inside is drawn here). shared.js's dropToLocal opens it with the files that
// weren't a set's JSON file or a saved store page.
import { mount, unmount, flushSync } from 'svelte';
import { open as dialog } from './dialogs.js';
import LocalDrop from './LocalDrop.svelte';

// Offer files to Local. post: the pages' apiPost; size: a size in bytes as words. Resolves with Hoard's answer to
// adding them (its add-local task, started or queued), or null when the window was closed before they were added.
export async function open({ files, tr, post, size }) {
  const box = document.createElement('div'), control = {};
  let part, added = null;
  flushSync(() => {
    part = mount(LocalDrop, { target: box, props: {
      files, tr, post, size, busy: on => control.busy && control.busy(on),
      finish: answer => { added = answer; control.close('yes'); } } });
  });
  const one = files.length === 1;
  await dialog({ kind: 'host', cls: 'localdrop', width: 'wide', icon: 'package', tr, content: box, control,
    title: tr(one ? 'Add this file to Local?' : 'Add these {0} files to Local?', files.length),
    detail: tr(one ? 'It's added to Local as your own product, alongside what you've bought.'
                   : 'Each one is added to Local as your own product, alongside what you've bought.'),
    cancel: tr('Cancel'), ok: '',
    buttons: [{ label: tr('Add to Local'), primary: true, attrs: { 'data-localdrop': 'go' }, act: () => part.go() }] });
  if (!added) added = await part.settle();   // (closed: sending stops, unless they were already being added)
  setTimeout(() => unmount(part), 0);
  return added;
}
