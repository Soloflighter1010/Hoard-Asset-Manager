/* Hoard's mascot in the videos and the stills (issue #637): the app's own drawing and poses (hoard/web/mascot.js and
   mascot.css, which film.html and still.html load), held at a moment, so a frame looks the same whenever it's drawn.
   What it's doing is a name: one of its poses (MASCOT_POSES: reading, downloading, success ...) or one of its moments
   (MASCOT_ACT_MS: wave, look, stretch, polish, spin). It wears no hat: a video is watched all year round. */
"use strict";
const MASCOT_SIZE = [112, 116];   // its drawing's own width and height (the middle of its box is at 56, 66)
const MASCOT_MIDDLE = 66 / 116;   // how far down the drawing the middle of its box is...
const MASCOT_FEET = 114 / 116;    // ...and the soles of its feet
// the moment a still shows of each thing it does, in seconds into it: up in its jump, its lid open, a box in the air
const MASCOT_MOMENT = { idle: 0, wave: .5, reading: .8, working: .35, new: 1.4, success: .55, problems: 1 };

// A mascot, size px wide, to put on a frame; in a light look, the logo's yellow with its dark outline (.hm-light).
function mascotMake(size, light) {
  const n = document.createElement("div");
  n.className = "abs mascot-here";
  n.wide = size;
  n.tall = size * MASCOT_SIZE[1] / MASCOT_SIZE[0];
  n.style.cssText = `width:${n.wide}px;height:${n.tall}px`;
  n.innerHTML = mascotMarkup("idle");
  n.firstChild.style.cssText = "width:100%;height:100%";
  n.firstChild.classList.toggle("hm-light", !!light);
  return n;
}
// Whether a name is something it does.
const mascotDoes = name => MASCOT_POSES.includes(name) || name in MASCOT_ACT_MS;
// It doing something (name), since seconds into it. A moment of its own ends as it does in Hoard: back to standing.
function mascotHold(n, name, since) {
  const svg = n.firstChild, act = name in MASCOT_ACT_MS && since * 1000 < MASCOT_ACT_MS[name] ? name : "";
  const pose = name in MASCOT_ACT_MS ? "idle" : name;
  if (svg.dataset.pose !== pose) svg.dataset.pose = pose;
  if ((svg.dataset.act || "") !== act) { if (act) svg.dataset.act = act; else delete svg.dataset.act; }
  for (const a of svg.getAnimations({ subtree: true })) { a.pause(); a.currentTime = Math.max(0, since) * 1000; }
}
// What a plan ([[seconds, name], ...], in order) has it do at t: its name, and how long it has been doing it.
function mascotAt(plan, t) {
  let now = plan[0];
  for (const p of plan) if (t >= p[0]) now = p;
  return { name: now[1], since: Math.max(0, t - now[0]), first: now === plan[0] };
}
// It at t in its plan, with a small hop as it goes from one thing to the next; how far up the hop has it, in px.
function mascotPlay(n, plan, t) {
  const now = mascotAt(plan, t);
  mascotHold(n, now.name, now.since);
  n.doing = now.name;
  return now.first || now.since > .3 ? 0 : n.tall * .08 * Math.sin(Math.PI * now.since / .3);
}
