// Issue #470: what Hoard's page is doing that takes a moment (a set being imported), as a card in the window's
// corner (ui/Progress.svelte): start() shows it at once, stage() says how far it's got, finish() says how it went.
// Several at once stack, the newest at the bottom.
import { mount, unmount, flushSync } from 'svelte';
import Progress from './Progress.svelte';

let stack = null;

// The cards' place on the page, made the first time one's needed (over the page and its panels, under its pop-ups).
function place() {
  if (stack && stack.isConnected) return stack;
  stack = document.createElement('div');
  stack.className = 'hoard-progress';
  stack.style.cssText = 'position:fixed;right:16px;bottom:16px;z-index:65;display:flex;flex-direction:column;gap:10px;' +
    'align-items:flex-end;pointer-events:none;max-height:calc(100vh - 32px);overflow:hidden';
  document.body.append(stack);
  return stack;
}

// Show a card: title, what it's for ("Importing a set"); stop, what its Stop button does, when it can be stopped part
// way (none without). Returns { stage(said, count, total), finish({said, more, how, act}), close() }: Progress.svelte's.
export function start({ title, tr, stop = null }) {
  const target = document.createElement('div');
  place().append(target);
  let card;
  const gone = () => { setTimeout(() => { unmount(card); target.remove(); }, 0); };
  flushSync(() => { card = mount(Progress, { target, props: { title, tr, gone, stop } }); });
  return {
    stage: (...a) => flushSync(() => card.stage(...a)),
    finish: (...a) => flushSync(() => card.finish(...a)),
    close: () => card.close(),
  };
}
