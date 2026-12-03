// The asset manifest maker (ui/ManifestMaker.svelte, HoardUI.manifest): an asset-manifest.json for a product's folder
// or one you choose, in a pop-up (ui/Dialog.svelte's window, whose inside is the maker). The page gives it Hoard's
// API (open, check, save, pick), its ask for a question, and tr.
import { mount, unmount, flushSync } from 'svelte';
import ManifestMaker from './ManifestMaker.svelte';
import { open as openDialog } from './dialogs.js';

// Open the maker: start is {folder} (a product's place in the catalog) or {} (a folder you choose); prefill, a
// product's details to start from ({name, creator, page, category}). Resolves when it's closed.
export function open({ start = {}, prefill = {}, api, ask, canPick = false, tr = s => s }) {
  const box = document.createElement('div');
  let maker;
  flushSync(() => { maker = mount(ManifestMaker, { target: box, props: { start, prefill, api, ask, canPick, tr } }); });
  return openDialog({
    kind: 'host', cls: 'mfdlg', width: 'wide', icon: 'package', content: box, tr,
    title: prefill.name || tr('Asset manifest'), nameTitle: !!prefill.name,
    detail: tr("An asset-manifest.json says what an asset is, for Hoard and any tool that reads the format. Hoard checks it as you type."),
    cancel: tr('Close'), ok: '',
  }).then(answer => { unmount(maker); return answer; });
}
