// The Tasks window in Svelte (HoardUI.tasks): shared.js reads the tasks and makes the models; panel draws the window's
// list (ui/TasksPanel.svelte), and transfer and pace keep a file's bar and a task's count in a box of their own,
// changed in place as they go (Downloads' panel), so a bar slides rather than jumps. A null model empties the box and
// hides it.
import { mount, unmount, flushSync } from 'svelte';
import TasksPanel from './TasksPanel.svelte';
import XferBox from './XferBox.svelte';
import PaceBox from './PaceBox.svelte';
const drawn = new Map();   // box: what's drawn in it

export function panel(box, m, tr) {
  if (!box) return;
  if (drawn.has(box)) unmount(drawn.get(box));
  drawn.delete(box);
  box.textContent = '';
  if (m) flushSync(() => { drawn.set(box, mount(TasksPanel, { target: box, props: { m, tr } })); });
}

const live = new Map();   // box: { part, it }
function keep(box, part, model) {
  if (!box) return;
  let d = live.get(box);
  if (!model) {
    if (d) unmount(d.it);
    live.delete(box);
    box.textContent = '';
    box.hidden = true;
    return;
  }
  box.hidden = false;
  if (!d || d.part !== part) {
    if (d) unmount(d.it);
    box.textContent = '';
    d = { part };
    flushSync(() => { d.it = mount(part, { target: box }); });
    live.set(box, d);
  }
  flushSync(() => d.it.set(model));
}
export const transfer = (box, t) => keep(box, XferBox, t);
export const pace = (box, p) => keep(box, PaceBox, p);
