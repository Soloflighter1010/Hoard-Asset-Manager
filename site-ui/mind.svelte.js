// What the website's mascot is up to: one mind, whether it's standing on the heap at the top of the front page
// (HeapMascot.svelte) or going along with you (Companion.svelte). It does something about what you point at, choose, play and
// come to (mascot-core.js), has moments of its own while you read, falls asleep when nobody's there, and wakes when you're
// back. It says a few words now and then: each once a visit, as they're only for fun (screen readers aren't told them).
import { ACTS, CHOSEN, MOMENTS, POINTED, about } from "./mascot-core.js";
import { confetti } from "./confetti.js";

export const mind = $state({ mood: null, pointed: null, own: null, asleep: false, watching: null, words: "", pet: "",
  // where it is on the front page: on the heap ("on"), or off it ("off", from: where it jumped down). null: there's no heap
  heap: null, from: null,
  // whether it's been sent away (kept in this browser), and whether it may come along at all (not when motion is reduced)
  away: false, comes: false });
// What it's doing now: what it feels, else something about what's pointed at, else a moment of its own.
export const doing = () => mind.mood || mind.pointed || mind.own || (mind.asleep ? { pose: "sleep" } : { pose: "idle" });
const AWAY = "hoard-site-mascot", SAID = "hoard-site-mascot-said";
const DOZE = 70000;   // ms without anyone at the page
const moodTimers = {};
let wordsTimer, petTimer, fidgetTimer, dozeTimer, pets = [];
const been = new Set();   // the parts of the page it's done something about

// Whether it's been sent away on another page.
export function readAway() {
  try { mind.away = localStorage.getItem(AWAY) === "away"; } catch (e) { mind.away = false; }
}
// Send it away, or have it back; this browser remembers.
export function setAway(away) {
  mind.away = away;
  try { if (away) localStorage.setItem(AWAY, "away"); else localStorage.removeItem(AWAY); } catch (e) { /* (this page alone) */ }
}
// Say something over its head for a moment; once: not if it's been said on this visit.
export function say(words, once = true) {
  if (once) {
    try {
      const said = JSON.parse(sessionStorage.getItem(SAID) || "[]");
      if (said.includes(words)) return;
      sessionStorage.setItem(SAID, JSON.stringify([...said, words]));
    } catch (e) { return; }
  }
  mind.words = words;
  clearTimeout(wordsTimer);
  wordsTimer = setTimeout(() => { mind.words = ""; }, 2600);
}
// Do something for that long, then something else if there's any, then as it was. as: "mood" or "own".
function be(as, what, ms, then, thenMs) {
  clearTimeout(moodTimers[as]);
  mind[as] = what;
  mind.asleep = false;
  if (what.say) say(what.say, what.once !== false);
  moodTimers[as] = setTimeout(() => { if (then) be(as, then, thenMs); else mind[as] = null; }, ms);
}
// Feel something, whatever it's doing.
export const feel = (...it) => be("mood", ...it);
// Have a moment of its own: what's pointed at comes before it.
export const fancy = (...it) => be("own", ...it);
// Petted: a happy wiggle, a wink every third time, a spin for three quick ones, and every box in the hoard for ten.
export function pet() {
  const now = Date.now();
  pets = [...pets.filter(t => now - t < 4000), now];
  stir();
  if (pets.length >= 10) { pets = []; feel({ pose: "success", face: "stars" }, 3000); confetti(); return; }
  if (pets.length % 4 === 3 && now - pets[pets.length - 3] < 1600) { mind.pet = ""; feel({ pose: "idle", act: "spin" }, ACTS.spin); return; }
  for (const as of ["mood", "own"]) { clearTimeout(moodTimers[as]); mind[as] = null; }
  mind.pet = "";
  requestAnimationFrame(() => { mind.pet = pets.length % 3 === 0 ? "wink" : "on"; });
  clearTimeout(petTimer);
  petTimer = setTimeout(() => { mind.pet = ""; }, 1000);
  if (pets.length === 2) say("That tickles!");
}
// Someone's here: it stays awake, or wakes with a stretch.
export function stir() {
  clearTimeout(dozeTimer);
  dozeTimer = setTimeout(() => { if (!mind.watching) mind.asleep = true; }, DOZE);
  if (!mind.asleep) return;
  mind.asleep = false;
  feel({ pose: "idle", act: "stretch", say: "I wasn't asleep!" }, ACTS.stretch);
}
// The part of the page in the middle of the window: something about it, the first time.
export function arrive() {
  const middle = innerHeight * .55, end = scrollY > 300 && scrollY + innerHeight >= document.documentElement.scrollHeight - 8;
  for (const [where, mood, ms] of MOMENTS) {
    const here = [...document.querySelectorAll(where)].some(el => {
      const r = el.getBoundingClientRect();
      return where === ".foot" ? end && r.height : r.top < middle && r.bottom > middle;
    });
    if (!here || been.has(where)) continue;
    been.add(where);
    if (!mind.mood) fancy(mood, ms);
    return;
  }
}
// One of its own moments, while nothing else is going on; then the next, some seconds later.
function fidget() {
  const own = ["look", "look", "wave", "stretch", "polish", "cat"], one = own[Math.floor(Math.random() * own.length)];
  if (!mind.mood && !mind.pointed && !mind.own && !mind.asleep && !mind.watching && !mind.pet && document.visibilityState !== "hidden") {
    if (one === "cat") fancy({ pose: "idle", cat: "on" }, 7000, { pose: "idle", cat: "leaving" }, 600);
    else fancy({ pose: "idle", act: one }, ACTS[one]);
  }
  fidgetTimer = setTimeout(fidget, 9000 + Math.random() * 9000);
}
// Start minding the page; what's returned stops it.
export function attend() {
  // What's under the pointer or the keyboard (not the mascot itself).
  const point = e => {
    if (e.target.closest && e.target.closest(".follower")) return;
    const found = about(POINTED, e.target);
    mind.pointed = found ? found[1] : null;
    if (found && found[1].say) say(found[1].say);
  };
  // Something chosen: a download, a store, words copied.
  const choose = e => {
    const found = about(CHOSEN, e.target);
    if (found) feel(...found.slice(1));
  };
  // A video: it watches it, and cheers at the end.
  const play = e => { if (e.target.matches("video")) mind.watching = e.target; };
  // That video stopped, or ended.
  const stop = e => {
    if (e.target !== mind.watching) return;
    mind.watching = null;
    if (e.type === "ended") feel({ pose: "success" }, 2400);
  };
  // Back at the page after a while in another tab.
  let left = 0;
  // The tab was left, or come back to.
  const seen = () => {
    if (document.visibilityState === "hidden") left = Date.now();
    else if (Date.now() - left > 30000) { stir(); fancy({ pose: "idle", act: "wave", say: "Welcome back!" }, ACTS.wave); }
  };
  const on = [["visibilitychange", seen], ["pointerover", point], ["focusin", point], ["click", choose], ["play", play], ["pause", stop], ["ended", stop],
              ["pointermove", stir], ["keydown", stir], ["scroll", stir]];
  for (const [kind, fn] of on) document.addEventListener(kind, fn, { capture: true, passive: true });
  stir();
  fidgetTimer = setTimeout(fidget, 9000);
  return () => {
    for (const [kind, fn] of on) document.removeEventListener(kind, fn, { capture: true });
    for (const t of [...Object.values(moodTimers), wordsTimer, petTimer, fidgetTimer, dozeTimer]) clearTimeout(t);
  };
}
