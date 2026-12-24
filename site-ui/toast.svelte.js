// A moment's note at the foot of the window, as the app shows them (Toast.svelte draws it): toast(text) shows it for
// three seconds.
export const note = $state({ text: "", shown: false });
let timer;
// Show a short message at the bottom of the page.
export function toast(text) {
  note.text = text;
  note.shown = true;
  clearTimeout(timer);
  timer = setTimeout(() => { note.shown = false; }, 3200);
}
