// Where the pointer is on the page, for the mascot to look at (Mascot.svelte): x and y in the window (null until it has been
// anywhere, or once it's left), and how fast it's going, in pixels a millisecond. On a touch screen it's the last place touched.
export const pointer = { x: null, y: null, speed: 0 };
const watchers = new Set();
let asked = false, was = 0;

// Tell everyone watching, once a frame however often it moves.
function tell() {
  asked = false;
  for (const fn of [...watchers]) fn(pointer);
}
// Keep where the pointer is.
function moved(e) {
  const since = Math.max(1, e.timeStamp - was);
  pointer.speed = pointer.x === null || since > 200 ? 0 : Math.hypot(e.clientX - pointer.x, e.clientY - pointer.y) / since;
  pointer.x = e.clientX;
  pointer.y = e.clientY;
  was = e.timeStamp;
  if (!asked) { asked = true; requestAnimationFrame(tell); }
}
// It's gone out of the window.
function gone() {
  pointer.x = pointer.y = null;
  pointer.speed = 0;
  tell();
}
// Start or stop keeping it.
function listen(how) {
  for (const kind of ["pointermove", "pointerdown"]) window[how](kind, moved, { passive: true });
  document.documentElement[how]("pointerleave", gone);
}
// Call fn with the pointer each time it moves; what's returned stops it.
export function watch(fn) {
  if (!watchers.size) listen("addEventListener");
  watchers.add(fn);
  return () => {
    watchers.delete(fn);
    if (!watchers.size) listen("removeEventListener");
  };
}
