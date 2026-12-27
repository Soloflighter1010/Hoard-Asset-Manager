// Hoard run, the game behind the mascot (HoardUI.runner, ui/Runner.svelte): made when it's opened (ten quick pets of
// the mascot, mascot.js) and taken away again when it's closed, so until then it's nothing on the page. open() takes
// { face, rect, tr, scheme, onclose } (Runner.svelte's) and returns { element, game, palette, close }. The world it runs in is
// ui/runnergame.js, here too for the tests (world).
import { mount, unmount, flushSync } from 'svelte';
import Runner from './Runner.svelte';
export * as world from './runnergame.js';
export { heard, muted, setMuted } from './runnersound.js';

export function open(props) {
  let drawn = null, gone = false;
  const done = () => {
    if (gone) return;
    gone = true;
    const was = drawn;
    queueMicrotask(() => unmount(was));
    if (props.onclose) props.onclose();
  };
  flushSync(() => { drawn = mount(Runner, { target: document.body, props: { ...props, onclose: done } }); });
  return { element: () => drawn.element(), game: () => drawn.game(), palette: () => drawn.palette(), close: () => { const d = drawn.element(); if (d && d.open) d.close(); else done(); } };
}
