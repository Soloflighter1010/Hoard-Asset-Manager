// What the website's mascot does about the page, and where there's room for it to stand: the parts that need no browser
// (tests/test_site_mascot.py runs them on their own). A mood is one of the app's poses (hoard/web/mascot.css) or one of
// its moments ("act"), with a face and a few words now and then.

// How long each of its moments takes, in ms: the app's own (mascot.js, MASCOT_ACT_MS), and the site's (mascot.css here).
export const ACTS = { wave: 1900, look: 2400, stretch: 2200, polish: 2600, spin: 1300, startle: 650, land: 420 };

// What it does while the pointer (or the keyboard) is on something: the first of these that it's in.
export const POINTED = [
  [".star-us, .foot a[href$='/Hoard-Asset-Manager']", { pose: "idle", face: "stars", say: "Ooh, a star!" }],
  ["a[data-file], a[download], #getIt, #getBlender, .bar a.primary", { pose: "catch" }],
  [".langs, .lang-link, .lang-offer a", { pose: "idle", act: "wave" }],
  ["a[href*='demo/']", { pose: "working" }],
  [".bar .brand", { pose: "idle", act: "look" }],
  [".shot, .gallery figure, .unity figure, .doc-pic, .docs pre, .docs-search, input, textarea, select", { pose: "reading" }],
  ["table", { pose: "waiting" }],
];
// What it does when something is chosen: how long, and what then.
export const CHOSEN = [
  ["a[data-file], a[download], #getBlender", { pose: "downloading", say: "On its way!" }, 4200, { pose: "success" }, 2400],
  ["button[data-copies], .copy", { pose: "success", say: "Got it!" }, 1700],
  [".seg [data-store]", { pose: "working" }, 2600],
];
// What it does once, as you come to a part of the page.
export const MOMENTS = [
  [".lost", { pose: "problems", say: "Hm, nothing here…" }, 5000],
  ["#watch", { pose: "idle", act: "look" }, ACTS.look],
  ["#features", { pose: "idle", act: "polish" }, ACTS.polish],
  [".gallery", { pose: "reading", say: "Open one for a closer look!" }, 2600],
  ["#unity, #blender", { pose: "success" }, 2800],
  ["#download", { pose: "new", say: "Pick yours!" }, 3400],
  [".foot", { pose: "idle", act: "wave", say: "That's everything!" }, ACTS.wave],
];

// The first in a list that something is in, or null.
export function about(list, el) {
  const found = el && el.closest ? list.find(([where]) => el.closest(where)) : null;
  return found || null;
}

export const BIG = 96, SMALL = 64;   // how wide it is beside the page, and where there's no room there
const GAP = 14;   // the least there is between it and the page, or the window's edge

// Where it can stand in a window that wide, with the page's content from `left` to `right`: how wide it is, and for each side
// from where to where (null: no room). Where there's no room on either side it's small, in the corner, and peeks up from
// under the window's edge (peek), so it's hardly in the way.
export function places(wide, left, right) {
  // The room from here to there, or null when it doesn't fit.
  const room = (from, to) => (to - from >= BIG ? { from, to: to - BIG } : null);
  const there = { left: room(GAP, left - GAP), right: room(right + GAP, wide - GAP) };
  if (there.left || there.right) return { size: BIG, peek: false, ...there };
  const corner = wide - SMALL - 8;
  return { size: SMALL, peek: true, left: null, right: { from: corner, to: corner } };
}
// Which side it goes to, and how far along: the pointer's side when there's room there (it stays where it is while the
// pointer is about the middle), as near the pointer as the page allows.
export function goal(there, side, at, wide) {
  const wants = at === null ? side : at < wide * .4 ? "left" : at > wide * .6 ? "right" : side;
  const to = there[wants] ? wants : there[side] ? side : there.right ? "right" : "left";
  const { from, to: end } = there[to], near = to === "left" ? end : from;
  return { side: to, x: at === null ? near : Math.min(end, Math.max(from, at - there.size / 2)) };
}
// How far its eyes go towards a place (dx, dy from the middle of its face): the way there, as far as they go once it's a hand
// away, less when it's nearer, and how much it leans that way.
export function gaze(dx, dy) {
  const far = Math.hypot(dx, dy) || 1, much = Math.min(1, far / 160);
  return { x: dx / far * much * 4.4, y: dy / far * much * 3.4, lean: dx / far * much * 3.5 };
}
