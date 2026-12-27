/* ---------- Hoard's mascot: the heap's gold box, alive (with a face, stick arms and legs, and its lid to flip open).
   One drawing (mascotMarkup) takes every pose: its data-pose picks which parts show and how they move (mascot.css),
   so a change of pose is a change of one attribute. It stands in the bar as what Hoard is doing (mascotStatus, from
   the same look at /api/status the Tasks count and the shelf's pill take theirs from); its words are its button's
   label, for screen readers, and the pill, the Tasks window and the download panel still say it all in words. When
   something goes wrong it turns red with a "!" until it's chosen: then the problems Hoard saw are listed, with a way
   to make a support report. A few run about the splash while Hoard opens. While nothing runs it has moments of its
   own (mascotAct): it waves hello, looks about, stretches, polishes itself, spins when petted quickly, and peeks out
   from under its lid at the pointer. It reads in its glasses, puts on a headlamp for a long download and sticks its
   tongue out at a long job (data-long), winks now and then when petted, has stars for eyes at a milestone (data-face),
   and wears the day's hat (mascotHat); each theme gives it touches of its own (themes.py's MASCOT: --mascot-*).
   Reduce motion (Settings, or the system's) keeps it still, in the pose, with none of those moments, and none run
   about. Everything it wears is drawn here by hand, as the rest of it is. */

const MASCOT_POSES = ["idle", "reading", "downloading", "working", "waiting", "new", "success", "problems", "error", "offline", "run",
                      "catch", "sleep"];

// The mascot's drawing: one SVG for every pose (pose: one of MASCOT_POSES). Parts a pose doesn't use are there and
// hidden, so the drawing never has to be made again; its colours are the theme's (--gold, --cave, --bone ...).
function mascotMarkup(pose = "idle", opts = {}) {
  // One of the little boxes (a store's colour): placed and turned, with a group inside that its pose moves.
  const box = (cls, store, x = 0, y = 0, r = 0) =>
    `<g transform="translate(${x} ${y}) rotate(${r})"><g class="${cls}"><rect x="-5" y="-5" width="10" height="10" rx="2.7" class="hm-line-s hm-c-${store}"/></g></g>`;
  const spark = "M0-3.7L1.02-1.02L3.7 0L1.02 1.02L0 3.7L-1.02 1.02L-3.7 0L-1.02-1.02Z";
  const store = ["booth", "itch", "payhip", "gumroad", "local"];   // (the little boxes: the stores' colours, mascot.css)
  const label = opts.label ? ` role="img" aria-label="${String(opts.label).replace(/[&<>"]/g, c => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;" })[c])}"` : ` aria-hidden="true"`;
  return `<svg class="hm" data-pose="${pose}" viewBox="-56 -66 112 116" focusable="false"${label}>` +
    `<ellipse class="hm-shadow" cx="0" cy="47" rx="22" ry="3.4"/>` +
    `<g transform="translate(0 46)"><g class="hm-all"><g class="hm-tilt"><g transform="translate(0 -46)">` +
      // legs and arms (behind the box: the box's outline cuts them off where they join it, as the heap's boxes are cut)
      `<g transform="translate(-11 28)"><g class="hm-leg hm-leg-l"><path d="M0 0V16H-6"/></g></g>` +
      `<g transform="translate(11 28)"><g class="hm-leg hm-leg-r"><path d="M0 0V16H6"/></g></g>` +
      `<g transform="translate(-28 4)"><g class="hm-arm hm-arm-l"><path d="M0 0L-13 11"/><circle cx="-13" cy="11" r="3.8"/></g></g>` +
      `<g transform="translate(28 4)"><g class="hm-arm hm-arm-r"><path d="M0 0L13 11"/><circle cx="13" cy="11" r="3.8"/></g></g>` +
      // what falls in while it downloads, and what pops out when there's something new (behind the box's front)
      `<g class="hm-drops">${box("hm-drop hm-d1", store[0], 14, 0, 8)}${box("hm-drop hm-d2", store[1], 16, 0, -10)}` +
        `${box("hm-drop hm-d3", store[2], 12, 0, 14)}${box("hm-drop hm-d4", store[3], 15, 0, -4)}</g>` +
      `<g transform="translate(6 -12)"><g class="hm-burst">` +
        `<path class="hm-burst-star" transform="scale(3.1)" d="${spark}"/>` +
        `${box("hm-bb hm-bb1", store[0], 0, 0, 12)}${box("hm-bb hm-bb2", store[2], 0, 0, -16)}${box("hm-bb hm-bb3", store[4], 0, 0, 6)}` +
      `</g></g>` +
      // the box: its bottom part, then its face, then its lid (the top of the box, hinged at the left)
      `<path class="hm-fill" d="M-30-12.6H30V14.7A15.3 15.3 0 0 1 14.7 30H-14.7A15.3 15.3 0 0 1-30 14.7Z"/>` +
      `<path class="hm-line" d="M30-12V14.7A15.3 15.3 0 0 1 14.7 30H-14.7A15.3 15.3 0 0 1-30 14.7V-12"/>` +
      `<path class="hm-rim" d="M-30-12H30"/>` +
      `<g class="hm-face">` +
        `<g class="hm-cheeks"><circle cx="-18" cy="11" r="3.6"/><circle cx="18" cy="11" r="3.6"/></g>` +
        `<g class="hm-wear hm-wear-tears"><path d="M-12.800 6H-7.200C-7.300 10-7.800 11-8 15.500A1.300 1.300 0 0 1-10.500 15.500C-10.600 13-10.700 12.500-10.900 11.500C-11.200 13-11.300 17-11.400 19.500A1.100 1.100 0 0 1-13.500 19.500C-13.500 14-13-.5-12.800 6Z"/></g>` +
        `<g class="hm-eyes">` +
          `<g class="hm-eyes-open"><g transform="translate(-10 3)"><g class="hm-eye"><rect x="-2.6" y="-5" width="5.2" height="10" rx="2.6"/></g></g>` +
            `<g transform="translate(10 3)"><g class="hm-eye"><rect x="-2.6" y="-5" width="5.2" height="10" rx="2.6"/></g></g></g>` +
          `<path class="hm-eyes-happy" d="M-14 4Q-10-1-6 4M6 4Q10-1 14 4"/>` +
          `<path class="hm-eyes-shut" d="M-14 3H-6M6 3H14"/>` +
          // a wink (now and then when it's petted), and stars for eyes (at a milestone)
          `<g class="hm-eyes-wink"><rect x="-12.6" y="-2" width="5.2" height="10" rx="2.6"/><path d="M6 4Q10-1 14 4"/></g>` +
          `<g class="hm-eyes-star"><g transform="translate(-10 3)"><g class="hm-star"><path transform="scale(1.9)" d="${spark}"/></g></g>` +
            `<g transform="translate(10 3)"><g class="hm-star"><path transform="scale(1.9)" d="${spark}"/></g></g></g>` +
        `</g>` +
        `<path class="hm-brows" d="M-15-6L-6-9.5M15-6L6-9.5"/>` +
        `<path class="hm-m hm-m-smile" d="M-5 13Q0 17.5 5 13"/>` +
        `<ellipse class="hm-m hm-m-o" cx="0" cy="15" rx="3" ry="3.6"/>` +
        `<path class="hm-m hm-m-grin" d="M-7 12H7Q7 20 0 20Q-7 20-7 12Z"/>` +
        `<path class="hm-m hm-m-wavy" d="M-7 15Q-5.25 12.5-3.5 15T0 15T3.5 15T7 15"/>` +
        `<path class="hm-m hm-m-flat" d="M-4.5 15H4.5"/>` +
        `<path class="hm-m hm-m-tongue" d="M1.2 15.3Q1.6 19.8 4 19.6Q6.3 19.3 5.7 15.3Z"/>` +
        // its reading glasses (while it reads), and the headlamp it puts on for a long download
        `<g class="hm-glasses"><circle cx="-10" cy="3" r="7"/><circle cx="10" cy="3" r="7"/>` +
          `<path d="M-3 2Q0-.6 3 2M-17 1.5L-28-.5M17 1.5L22.5 .5"/></g>` +
        `<g class="hm-lamp"><path class="hm-lamp-strap" d="M-25.7-7H25.7"/>` +
          `<g transform="translate(0 -7.5)"><circle class="hm-lamp-glow" r="8"/><rect x="-4.6" y="-3.4" width="9.2" height="6.8" rx="2.2"/>` +
          `<circle class="hm-lamp-lens" r="2.3"/></g></g>` +
      `</g>` +
      // what a theme dresses it in (finery.css): Paws and Bows' ears and bow; Catacomb's long fringe and run eyeliner
      `<g class="hm-wear hm-wear-bow" transform="translate(0 28.5)"><path d="M0 0C-5-8-14-8.500-13.500-.5S-5 7.500 0 0ZM0 0C5-8 14-8.500 13.500-.5S5 7.500 0 0Z"/><circle r="3.2"/></g>` +
      `<g transform="translate(-30 -12)"><g class="hm-lid">` +
        `<g class="hm-wear hm-wear-ears"><path class="hm-ear" d="M3-8C2.500-20 4-28 7-32.500C8-34 9.500-34 10.800-33C16-28.500 20.500-22 23-15Z"/>` +
          `<path class="hm-ear" d="M57-8C57.500-20 56-28 53-32.500C52-34 50.500-34 49.200-33C44-28.500 39.500-22 37-15Z"/>` +
          `<path class="hm-ear-in" d="M7.500-16C7.400-21 8-25 9.300-27.500C12-24.500 14.500-21 16-17.500ZM52.500-16C52.600-21 52-25 50.700-27.500C48-24.500 45.500-21 44-17.500Z"/></g>` +
        `<path class="hm-fill" d="M0 0V-2.7A15.3 15.3 0 0 1 15.3-18H44.7A15.3 15.3 0 0 1 60-2.7V0Z"/>` +
        `<path class="hm-line" d="M0 0V-2.7A15.3 15.3 0 0 1 15.3-18H44.7A15.3 15.3 0 0 1 60-2.7V0"/>` +
        `<g transform="translate(44 -8)"><g class="hm-spark"><path transform="scale(2.2)" d="${spark}"/></g></g>` +
        `<g class="hm-wear hm-wear-fringe"><path d="M-2 2C-4-13 6-21 24-20.500C46-22 62-15 62 1L61 17C60 23 56.500 27.500 51 29.500C52.500 25 52 21.500 50.500 19C49 23 46 26 41.500 27.500C42.500 24 42 21 40.500 18.500C38.500 21 36 22.500 32.500 23C35 17.500 34.500 12 31 7.500C22 3 10 4 3.500 12C1.500 14.500 .5 18 0 21.500C-2.200 15-2.500 9-2 2Z"/>` +
          `<path class="hm-streak" d="M22-13.500C38-13 48-5 49.500 11"/></g>` +
        // the day's hat (data-hat, mascotHat): a Santa hat in December, a pumpkin in October ...
        `<g class="hm-hat hm-hat-santa"><path class="hm-santa-red" d="M9-21Q13-47 40-45Q43.5-43 42.5-40.5Q29-39 37-21Z"/>` +
          `<rect class="hm-santa-trim" x="6" y="-24.5" width="34" height="7.5" rx="3.7"/><circle class="hm-santa-trim" cx="43" cy="-41.5" r="4.2"/></g>` +
        `<g class="hm-hat hm-hat-pumpkin"><path class="hm-pumpkin-stem" d="M22.6-33.5Q22-38 24.6-40.5L26.6-39Q24.8-37 25.6-33.5Z"/>` +
          `<path class="hm-pumpkin-leaf" d="M25.6-37.5Q31-42 35-38Q30-34.5 25.6-37.5Z"/>` +
          `<ellipse class="hm-pumpkin" cx="24.4" cy="-26" rx="14" ry="9"/>` +
          `<path class="hm-pumpkin-ribs" d="M24.4-35Q19-26 24.4-17M24.4-35Q29.8-26 24.4-17M18-34Q9-26 17-17.6M31-34Q39.8-26 31.8-17.6"/></g>` +
        // a flower in spring, a straw hat in summer, and a party hat on Hoard's birthday
        `<g class="hm-hat hm-hat-flower"><path class="hm-flower-stem" d="M16.5-20Q14.6-29 18.5-37"/>` +
          `<path class="hm-flower-leaf" d="M16-24Q8.6-27.6 7-22.6Q12.2-20.4 16-24Z"/><path class="hm-flower-leaf" d="M16.8-28.6Q22.8-34 26.6-30.2Q22.2-26.2 16.8-28.6Z"/>` +
          `<g transform="translate(18.5 -41)"><g class="hm-flower-head">` +
            [[0, -4.6], [4.37, -1.42], [2.7, 3.72], [-2.7, 3.72], [-4.37, -1.42]].map(([x, y]) => `<circle class="hm-petal" cx="${x}" cy="${y}" r="4.1"/>`).join("") +
            `<circle class="hm-flower-heart" r="3.2"/></g></g></g>` +
        `<g class="hm-hat hm-hat-straw"><ellipse class="hm-straw" cx="28" cy="-21.5" rx="30" ry="5.6"/>` +
          `<path class="hm-straw" d="M13.5-22.5Q13.5-40 28-40Q42.5-40 42.5-22.5Z"/>` +
          `<path class="hm-straw-band" d="M14.2-25H41.8V-29.6H14.2Z"/></g>` +
        `<g class="hm-hat hm-hat-party"><path class="hm-party" d="M14-21L25-50L36-21Z"/>` +
          `<path class="hm-party-stripe" d="M17.08-29.12L18.4-32.6H31.6L32.92-29.12ZM20.38-37.82L21.7-41.3H28.3L29.62-37.82Z"/>` +
          `<circle class="hm-party-pom" cx="25" cy="-51" r="3.4"/></g>` +
      `</g></g>` +
      // the calico cat that visits now and then (mascotCat), sitting on the top of the box
      `<g transform="translate(13 -27) scale(1.15)"><g class="hm-cat">` +
        `<g transform="translate(7 -1)"><g class="hm-cat-tail"><path d="M0 0C7-1 8-9 4-12"/></g></g>` +
        `<path class="hm-cat-white" d="M-8 0C-9-9-6-14 0-14C6-14 9-9 8 0Z"/>` +
        `<ellipse class="hm-cat-orange" cx="-4" cy="-3" rx="3" ry="2.4"/><ellipse class="hm-cat-black" cx="4" cy="-7" rx="3" ry="4"/>` +
        `<path class="hm-cat-orange hm-cat-ear" d="M-6-20L-5.5-27L-1.5-22Z"/><path class="hm-cat-black hm-cat-ear" d="M6-20L5.5-27L1.5-22Z"/>` +
        `<circle class="hm-cat-white" cy="-17" r="6.5"/>` +
        `<path class="hm-cat-orange hm-cat-patch" d="M-6.3-15.5A6.5 6.5 0 0 1-1.5-23.3Q-.8-19-3.2-15.6Q-5-14.6-6.3-15.5Z"/>` +
        `<g class="hm-cat-eyes"><circle cx="-2.4" cy="-17.6" r="1"/><circle cx="2.4" cy="-17.6" r="1"/></g>` +
        `<path class="hm-cat-nose" d="M-.9-15.6H.9L0-14.6Z"/>` +
        `<path class="hm-cat-whiskers" d="M-3.5-15L-8-15.8M-3.5-14.2L-7.8-13.4M3.5-15L8-15.8M3.5-14.2L7.8-13.4"/>` +
      `</g></g>` +
      // the page it reads (a store's list), held at its side
      `<g transform="translate(42 10) rotate(10)"><g class="hm-page">` +
        `<rect class="hm-paper" x="-9" y="-12" width="18" height="23" rx="2.5"/>` +
        `<rect class="hm-page-head" x="-6" y="-8.5" width="12" height="3.2" rx="1.6"/>` +
        `<rect class="hm-page-scan" x="-7.5" y="-3.8" width="15" height="3.6" rx="1.4"/>` +
        `<path class="hm-page-lines" d="M-6-2H6M-6 2.5H4M-6 7H5"/>` +
        `<circle class="hm-thumb" cx="-9" cy="2" r="3.8"/>` +
      `</g></g>` +
      `<g transform="translate(35 -15)"><g class="hm-sweat"><path d="M0-6C3-1 4 2 4 3.5A4 4 0 0 1-4 3.5C-4 2-3-1 0-6Z"/></g></g>` +
    `</g></g>` +
    // what doesn't lean with it: what it juggles, the confetti, its thought dots, the "!" and the cloud it's lost
    `<g transform="translate(0 -46)">` +
      `<g class="hm-jug">${box("hm-j hm-j1", store[1], 0, 0, 0)}${box("hm-j hm-j2", store[3], 0, 0, 0)}</g>` +
      `<g class="hm-confetti">${box("hm-cf hm-cf1", store[0], 0, -34)}${box("hm-cf hm-cf2", store[1], 0, -34)}` +
        `${box("hm-cf hm-cf3", store[2], 0, -34)}${box("hm-cf hm-cf4", store[3], 0, -34)}` +
        `<g transform="translate(0 -34)"><g class="hm-cf hm-cf5"><path transform="scale(1.6)" d="${spark}"/></g></g>` +
        `<g transform="translate(0 -34)"><g class="hm-cf hm-cf6"><path transform="scale(1.3)" d="${spark}"/></g></g></g>` +
      `<g transform="translate(24 -40)"><g class="hm-zzz"><path class="hm-z1" d="M-3-3H3L-3 3H3"/><path class="hm-z2" d="M3-11H8L3-6H8"/><path class="hm-z3" d="M9-20H15L9-14H15"/></g></g>` +
      `<g class="hm-dots" transform="translate(0 -48)"><circle cx="-8" r="2.6"/><circle r="2.6"/><circle cx="8" r="2.6"/></g>` +
      `<g transform="translate(31 -36)"><g class="hm-alert"><circle r="11"/><rect x="-1.9" y="-7" width="3.8" height="9" rx="1.9"/><circle cy="5.6" r="2.2"/></g></g>` +
      `<g transform="translate(29 -40)"><g class="hm-off"><path d="M-8 4H8A4.5 4.5 0 0 0 7-4.6A6 6 0 0 0-4.5-4A4.5 4.5 0 0 0-8 4Z"/><path d="M-9-8L9 8"/></g></g>` +
    `</g>` +
    `</g></g></svg>`;
}

// Whether things may move: not when Reduce motion is on, in Settings (body.less-motion; until the settings are read,
// the page's own mark, data-motion) or in the system.
function mascotMotionOk() {
  return !document.body.classList.contains("less-motion") && document.documentElement.dataset.motion !== "less" &&
         !matchMedia("(prefers-reduced-motion: reduce)").matches;
}

// In a light theme (the page's colour scheme) every mascot on the page is the logo's yellow with its dark outline, never
// the light theme's darker gold: mascot.css, .hm-light.
function mascotScheme(root = document) {
  const light = getComputedStyle(document.documentElement).colorScheme.includes("light");
  for (const svg of root.querySelectorAll(".hm")) svg.classList.toggle("hm-light", light);
}

/* The calico cat: now and then, while nothing's running, it hops up on top of the box in
   the bar, sits a while with its tail going, and goes again. With Reduce motion it comes and goes without moving. */
let mascotCatTimer = 0;
// Bring the cat (on), or send it away; then, unless it's only been shown (once), another visit some minutes later.
function mascotCat(on = true, once = false) {
  const svg = document.querySelector("#mascot .hm");
  clearTimeout(mascotCatTimer);
  if (svg && on && document.visibilityState !== "hidden" && svg.dataset.pose === "idle") {
    svg.dataset.cat = "on";
    mascotCatTimer = setTimeout(() => mascotCat(false, once), 9000 + Math.random() * 6000);
    return;
  }
  if (svg && svg.dataset.cat === "on") {
    svg.dataset.cat = "leaving";
    setTimeout(() => { if (svg.dataset.cat === "leaving") delete svg.dataset.cat; }, 650);
  }
  if (!once) mascotCatTimer = setTimeout(() => mascotCat(true), (60 + Math.random() * 180) * 1000);
}

/* A few of them running about (n, at random: where to, how fast, when to stop and look about) across the foot of host,
   which is positioned; what's returned takes them away. They're pictures and nothing more: hidden from screen readers,
   never in the way of a click, and none at all when things mustn't move. */
function mascotRunners(host, n = 3) {
  if (!host || !mascotMotionOk()) return () => {};
  const layer = document.createElement("div");
  layer.className = "hm-runners";
  layer.setAttribute("aria-hidden", "true");
  host.appendChild(layer);
  const timers = [];
  let live = true;
  // Take them all away, for good.
  const stop = () => { live = false; timers.forEach(clearTimeout); layer.remove(); };
  // Do fn in ms (each step looks first whether they are still about).
  const later = (fn, ms) => timers.push(setTimeout(fn, ms));
  for (let i = 0; i < n; i++) {
    const r = document.createElement("div");
    const size = 30 + Math.round(Math.random() * 20);
    r.className = "hm-runner";
    r.style.width = r.style.height = `${size}px`;
    r.innerHTML = mascotMarkup("idle");
    layer.appendChild(r);
    mascotScheme(r);
    mascotHat(r.firstElementChild);
    let x = Math.random(), y = .66 + Math.random() * .26;   // (where it is, as fractions of the layer: below the words)
    // Put it where it is now (its move there takes as long as its transition says).
    const place = () => {
      r.style.transform = `translate(${Math.round(x * (layer.clientWidth - size))}px, ${Math.round(y * layer.clientHeight - size)}px)`;
      r.style.zIndex = String(Math.round(y * 100));   // (the nearer one in front)
    };
    place();
    // Its next move: a moment to look about, or a run somewhere else at its own speed.
    const step = () => {
      if (!live) return;
      if (!mascotMotionOk() || !layer.isConnected) { stop(); return; }   // (still now, or the splash has gone)
      const svg = r.firstElementChild;
      if (Math.random() < .28) {   // a moment to look about
        svg.dataset.pose = "idle";
        r.style.transitionDuration = "0ms";
        later(step, 500 + Math.random() * 1300);
        return;
      }
      const nx = Math.random(), ny = .66 + Math.random() * .26;
      const far = Math.hypot((nx - x) * layer.clientWidth, (ny - y) * layer.clientHeight);
      const ms = Math.max(450, far / (110 + Math.random() * 90) * 1000);
      svg.dataset.pose = "run";
      r.dataset.dir = nx < x ? "left" : "right";
      r.style.transitionDuration = `${Math.round(ms)}ms`;
      x = nx; y = ny;
      place();
      later(step, ms);
    };
    later(step, 150 + i * 320 + Math.random() * 300);
  }
  return stop;
}

/* ---------- In the bar: what Hoard is doing, as one of its poses (mascotStatus is given each look at /api/status) */
// the tasks that read (your stores, what's on disk), and background work by what it does
const MASCOT_READS = new Set(["refresh", "quick-refresh", "check-updates", "verify", "rescan-local", "list-files", "routine",
                              "wishlists", "quick-wishlist", "links"]);
const MASCOT_BACKGROUND = { "package-reader": "reading", "routine-check": "reading", "hoard-update-check": "reading",
  "picture-matching": "working", "Checking Unity catalog": "reading", "Updating Unity catalog": "downloading",
  "Caching store pictures": "downloading", "Forgetting old share links": "working" };
const MASCOT_BACKGROUND_NAMES = { "package-reader": "Reading packages", "routine-check": "Routine check",
  "hoard-update-check": "Checking Hoard updates", "picture-matching": "Matching pictures" };
const MASCOT = { lanes: [{}, {}, {}], flash: "", flashUntil: 0, flashTimer: 0, problems: [], incidents: -1, seenWrong: new Set(),
                 misses: 0, st: null, wired: false };
const MASCOT_SEEN_KEY = "hoard-mascot-seen";   // (when its list of what went wrong was last looked at: those before stay quiet)
// When the list of what went wrong was last looked at (0: never).
function mascotSeenAt() {
  try { return Number(localStorage.getItem(MASCOT_SEEN_KEY)) || 0; } catch (e) { return 0; }
}
// the problems already looked at, by what they are (one that's still there when Hoard opens again stays quiet)
function mascotSeenKeys() {
  try { return new Set(JSON.parse(localStorage.getItem(MASCOT_SEEN_KEY + "-keys") || "[]")); } catch (e) { return new Set(); }
}

const MASCOT_DOZE_MS = 4 * 60 * 1000;   // (nobody at Hoard this long, and nothing running: it dozes off)
const MASCOT_MILESTONES = [100, 250, 500, 1000, 2500, 5000, 10000];
MASCOT.lastActive = Date.now();
MASCOT.poseSince = Date.now();   // (when it took up its pose: mascotPaint)
MASCOT.dragAt = 0;
const MASCOT_BIRTHDAY = [8, 23];   // (Hoard's birthday, month from 0 and day: 23 September, when 1.0.0 came out)
const MASCOT_LONG_MS = 60 * 1000;   // (doing the same this long: a headlamp for a long download, its tongue out at a long job)
// The day's hat: a party hat on Hoard's birthday, a Santa hat in December, a pumpkin in October, a flower in spring
// (March to May) and a straw hat in summer (June to August); none in September, November, January and February.
function mascotHat(svg, when = new Date()) {
  const m = when.getMonth();
  const hat = m === MASCOT_BIRTHDAY[0] && when.getDate() === MASCOT_BIRTHDAY[1] ? "party" : m === 11 ? "santa" : m === 9 ? "pumpkin"
    : m >= 2 && m <= 4 ? "flower" : m >= 5 && m <= 7 ? "straw" : "";
  if (hat) svg.dataset.hat = hat; else delete svg.dataset.hat;
}
// Whether a set has everything (each product downloaded; a wishlist, each one yours).
function mascotSetDone(s) {
  try {
    const c = setCounts(s);
    return s.items.length > 0 && c.buy === 0 && (isWish(s) || c.owned === 0);
  } catch (e) { return false; }
}
// A milestone reached since it last looked (the 100th product, the 1,000th ..., a set or wishlist with everything in
// it): a hop for joy. The first look only notes what's already there: that's not news.
function mascotMilestones() {
  if (typeof DATA === "undefined" || !DATA || !Array.isArray(DATA.items) || !DATA.items.length) return;
  mascotItself();
  const key = "hoard-mascot-milestones";
  let had = null;
  try { had = JSON.parse(localStorage.getItem(key) || "null"); } catch (e) { return; }
  const n = DATA.items.length, reached = MASCOT_MILESTONES.filter(m => n >= m).pop() || 0;
  const sets = typeof SETS !== "undefined" && SETS && Array.isArray(SETS.sets) ? SETS.sets : null;
  const done = sets ? sets.filter(mascotSetDone).map(x => x.id) : null;
  const now = { items: Math.max(reached, (had && had.items) || 0), sets: done || (had && had.sets) || [] };
  if (had) {
    if (reached > (had.items || 0)) mascotFlash("success", tr("{0} products in your hoard!", reached.toLocaleString()), 6000, "stars");
    const fresh = done && had.sets ? sets.find(x => done.includes(x.id) && !had.sets.includes(x.id)) : null;
    if (fresh) mascotFlash("success", tr("{0} has everything in it!", fresh.name || ""), 6000, "stars");
    if (now.items === had.items && JSON.stringify(now.sets) === JSON.stringify(had.sets)) return;
  }
  try { localStorage.setItem(key, JSON.stringify(now)); } catch (e) {}
}
// Hoard itself, in the hoard for the first time (products.js's itsHoard): a hop for joy, once.
function mascotItself() {
  if (MASCOT.itself || typeof itsHoard !== "function" || !DATA.items.some(i => itsHoard(i.page, i.url))) return;
  MASCOT.itself = true;
  try {
    if (localStorage.getItem("hoard-mascot-itself")) return;
    localStorage.setItem("hoard-mascot-itself", "1");
  } catch (e) { return; }
  mascotFlash("success", tr("Hoard is in your hoard!"), 6000, "stars");
}
// Petted: a happy wiggle (just a happy face with Reduce motion), every third time with a wink, and now and then the
// cat joins in.
function mascotPet() {
  const svg = document.querySelector("#mascot .hm");
  if (!svg) return;
  MASCOT.lastActive = Date.now();
  mascotPaint();
  const now = Date.now();
  MASCOT.taps = [...(MASCOT.taps || []).filter(t => now - t < MASCOT_SECRET_MS), now];
  if (MASCOT.taps.length >= MASCOT_SECRET_TAPS) { MASCOT.taps = []; MASCOT.pets = []; mascotSecret(); return; }   // (Hoard run)
  MASCOT.pets = [...(MASCOT.pets || []).filter(t => now - t < MASCOT_SPIN_MS), now];
  if (MASCOT.pets.length >= 3) {   // (petted three times quickly: a spin, in the pet's place)
    clearTimeout(MASCOT.petTimer);
    delete svg.dataset.pet;
    if (mascotAct("spin")) { MASCOT.pets = []; return; }
  }
  delete svg.dataset.act;   // (a moment under way gives way to the pet)
  delete svg.dataset.pet; void svg.getBoundingClientRect();
  MASCOT.petted = (MASCOT.petted || 0) + 1;
  svg.dataset.pet = MASCOT.petted % 3 === 0 ? "wink" : "on";
  clearTimeout(MASCOT.petTimer);
  MASCOT.petTimer = setTimeout(() => delete svg.dataset.pet, 1000);
  if (svg.dataset.cat !== "on" && Math.random() < .35) mascotCat(true);
}

/* ---------- Hoard run: petted ten times quickly, it shakes, the tiles of the library (or whatever view is open) fall
   out of their grid, and in their place it runs, in a game of its own (ui/Runner.svelte, HoardUI.runner). Closed, the
   tiles come back as they were: nothing in your library is touched, only how the page shows it while the game is open
   (body.hm-secret, mascot.css). With Reduce motion it doesn't shake and the tiles go without falling. */
const MASCOT_SECRET_TAPS = 10, MASCOT_SECRET_MS = 4000;   // (ten pets within this)
const MASCOT_SHAKE_MS = 650, MASCOT_FALL_MS = 1100;   // (how long it shakes, and how long the last tile takes to fall)
// The tiles of the grids on show (the Library's, Downloads', Projects', Sets'...), the ones in sight first.
function mascotTiles() {
  const tall = innerHeight, all = [...document.querySelectorAll(".grid > *")].filter(t => t.offsetParent !== null);
  const seen = all.filter(t => { const r = t.getBoundingClientRect(); return r.bottom > 0 && r.top < tall && r.width > 0; });
  return { all, seen };
}
// Where the game goes: where the grid in sight was, from its top (or the window's) down (to the window's foot, at most
// 560 pixels), as wide as it is; or nothing, for the middle of the window (Runner.svelte: when that's too small too).
function mascotSecretRect(seen) {
  const grid = seen.length ? seen[0].closest(".grid") : document.querySelector(".grid");
  if (!grid || grid.offsetParent === null) return null;
  const r = grid.getBoundingClientRect(), pad = 8;
  const left = Math.max(pad, r.left), top = Math.max(pad, Math.min(r.top, innerHeight - 340)), right = Math.min(innerWidth - pad, r.right);
  const bottom = Math.min(innerHeight - pad, top + 560);
  return { left: Math.round(left), top: Math.round(top), width: Math.round(right - left), height: Math.round(bottom - top) };
}
// Shake, drop the tiles, and open the game (once: not while it's open).
function mascotSecret() {
  if (MASCOT.run || typeof HoardUI === "undefined" || !HoardUI.runner) return;
  const b = document.getElementById("mascot"), svg = b && b.querySelector(".hm");
  if (!svg) return;
  const moving = mascotMotionOk(), { all, seen } = mascotTiles();
  const rect = mascotSecretRect(seen);
  MASCOT.run = { opening: true };
  delete svg.dataset.act; delete svg.dataset.pet;
  clearTimeout(MASCOT.petTimer);
  if (moving) b.dataset.secret = "shake";
  seen.slice(0, 400).forEach((t, i) => {   // each its own way down, one after another (the nearest the top first)
    t.style.setProperty("--fall-d", `${Math.round(Math.min(i * 18, 500) + Math.random() * 120)}ms`);
    t.style.setProperty("--fall-r", `${Math.round((Math.random() - .5) * 120)}deg`);
    t.style.setProperty("--fall-x", `${Math.round((Math.random() - .5) * 160)}px`);
    t.classList.add("hm-fall");
  });
  MASCOT.fallen = all;
  setTimeout(() => {
    delete b.dataset.secret;
    document.body.classList.add("hm-secret");
    if (!moving) all.forEach(t => t.classList.remove("hm-fall"));
  }, moving ? MASCOT_SHAKE_MS : 0);
  setTimeout(() => {
    try {
      MASCOT.run = HoardUI.runner.open({
        face: mascotMarkup("idle"), rect, tr,
        scheme: el => { mascotScheme(el); const s = el.querySelector(".hm"); if (s) mascotHat(s); },
        onclose: mascotSecretOver });
    } catch (e) { console.error(e); mascotSecretOver(); }   // (the game didn't open: the tiles back at once)
  }, moving ? MASCOT_SHAKE_MS + MASCOT_FALL_MS * .6 : 0);
}
// The game closed: the tiles back where they were, falling back in, and a wave hello.
function mascotSecretOver() {
  const tiles = MASCOT.fallen || [];
  MASCOT.fallen = null;
  MASCOT.run = null;
  document.body.classList.remove("hm-secret");
  for (const t of document.querySelectorAll(".grid > .hm-fall")) t.classList.remove("hm-fall");
  if (mascotMotionOk()) {
    tiles.forEach(t => t.classList.add("hm-back"));
    setTimeout(() => tiles.forEach(t => { t.classList.remove("hm-back"); for (const v of ["--fall-d", "--fall-r", "--fall-x"]) t.style.removeProperty(v); }), 1100);
  } else tiles.forEach(t => { for (const v of ["--fall-d", "--fall-r", "--fall-x"]) t.style.removeProperty(v); });
  const b = document.getElementById("mascot");
  if (b) b.focus({ preventScroll: true });
  mascotPaint();
  setTimeout(() => mascotAct("wave"), 300);
}

/* ---------- Its moments (6.0 beta 3's notes: new animations and actions): on top of the idle pose (data-act, mascot.css),
   each a second or two, then back to what it was doing. Only while nothing runs and nothing is wrong, and never with
   Reduce motion: they say nothing about Hoard, so the pose and its words stay what they are. */
const MASCOT_ACT_MS = { wave: 1900, look: 2400, stretch: 2200, polish: 2600, spin: 1300 };
const MASCOT_FIDGETS = ["look", "stretch", "polish"];   // (the ones it does by itself, now and then)
const MASCOT_SPIN_MS = 1600;   // (three pets within this: a spin)
const MASCOT_AWAY_MS = 10 * 60 * 1000;   // (Hoard's window out of sight this long: a wave when you're back)
// Do a moment (act: one of MASCOT_ACT_MS) if it may: whether it did.
function mascotAct(act) {
  const svg = document.querySelector("#mascot .hm");
  if (!svg || !(act in MASCOT_ACT_MS) || !mascotMotionOk() || document.visibilityState === "hidden") return false;
  if (svg.dataset.pose !== "idle" || svg.dataset.pet) return false;   // (busy showing what Hoard's doing, or being petted)
  delete svg.dataset.act; void svg.getBoundingClientRect();   // (the same one again starts again)
  svg.dataset.act = act;
  clearTimeout(MASCOT.actTimer);
  MASCOT.actTimer = setTimeout(() => { if (svg.dataset.act === act) delete svg.dataset.act; }, MASCOT_ACT_MS[act]);
  return true;
}
// Now and then while nothing runs and someone's at Hoard (not while it dozes, nor while the cat's there): one of its
// fidgets; then the next, a while later.
function mascotFidget() {
  clearTimeout(MASCOT.fidgetTimer);
  const svg = document.querySelector("#mascot .hm");
  if (svg && svg.dataset.cat !== "on" && Date.now() - MASCOT.lastActive < MASCOT_DOZE_MS)
    mascotAct(MASCOT_FIDGETS[Math.floor(Math.random() * MASCOT_FIDGETS.length)]);
  MASCOT.fidgetTimer = setTimeout(mascotFidget, (45 + Math.random() * 75) * 1000);
}

// Something went wrong (what: the kind, in a few words; detail: what Hoard said): it goes on the list, and the mascot
// turns red until the list has been looked at. key: so the same problem goes on once.
function mascotWrong(what, detail, extra = {}) {
  const key = extra.key || `${what}\n${detail}`;
  if (MASCOT.seenWrong.has(key)) return null;
  MASCOT.seenWrong.add(key);
  const p = { what, detail: String(detail || "").slice(0, 600), time: extra.time || Date.now(), id: extra.id || "", task: extra.task || "",
              store: extra.store || "", key, quiet: mascotSeenKeys().has(key) };
  MASCOT.problems.push(p);
  MASCOT.problems.splice(0, Math.max(0, MASCOT.problems.length - 50));   // (the last 50)
  mascotPaint();
  return p;
}
// How many problems on the list haven't been looked at yet (what turns the mascot red).
const mascotUnseen = () => MASCOT.problems.filter(p => p.time > mascotSeenAt() && !p.over && !p.quiet).length;

// The newest look at /api/status (st), or null when Hoard didn't answer. Whatever goes wrong in the mascot never
// stops the look itself (watchJobs) or counts as Hoard not answering.
function mascotStatus(st) {
  try { mascotTake(st); } catch (e) { console.error(e); }
}
// What the look at /api/status says: tasks that ended and how, background work, problems recorded.
function mascotTake(st) {
  if (!st) {   // (three looks in a row with no answer: Hoard has stopped, or is stuck)
    if (++MASCOT.misses === 3) mascotWrong(tr("Hoard stopped answering"), tr("Hoard isn't running. Open it again."), { key: "gone" });
    mascotPaint();
    return;
  }
  if (MASCOT.misses >= 3) {   // it's answering again: that one's over, if it wasn't looked at
    const gone = MASCOT.problems.find(p => p.key === "gone");
    if (gone) { gone.over = true; MASCOT.seenWrong.delete("gone"); }
  }
  MASCOT.misses = 0;
  MASCOT.st = st;
  jobLanes(st).forEach((j, i) => {   // a task that has ended, and how it went
    const was = MASCOT.lanes[i] || {};
    if (was.running && !j.running) {
      const stopped = /^(Stopped|Made way|Force stopped)/.test(j.message || "");
      const problems = (j.report && j.report.problems) || [];
      if (j.error) mascotWrong(tr("A task couldn't finish"), j.job_label ? `${j.job_label}: ${j.error}` : j.error,
                               { task: j.task || "", store: j.store || "", key: `task ${was.job_id} ${j.error}` });
      else if (!stopped) mascotFlash(j.partial || problems.length ? "problems" : "success");
    }
    MASCOT.lanes[i] = { running: !!j.running, job_id: j.job_id };
  });
  for (const b of st.background || [])   // background work that couldn't finish
    if (b.error) mascotWrong(tr("Background work couldn't finish"), `${tr(MASCOT_BACKGROUND_NAMES[b.id] || b.label)}: ${b.error}`, { key: `bg ${b.id} ${b.error}` });
  if (typeof UPDATE !== "undefined" && UPDATE && UPDATE.error) mascotWrong(tr("Hoard's update didn't finish"), UPDATE.error, { key: `update ${UPDATE.error}` });
  if (typeof st.incidents === "number" && st.incidents !== MASCOT.incidents) {   // a problem Hoard recorded (diagnostics.py)
    const had = MASCOT.incidents;
    MASCOT.incidents = st.incidents;
    if (st.incidents > 0 && st.incidents > had) mascotIncidents();
  }
  mascotPaint();
}
// Read the problems Hoard recorded since it opened: each one not already on the list from its task goes on it.
async function mascotIncidents() {
  let got = [];
  try {
    const r = await api("/api/diagnostics/problems", { cache: "no-store" });
    if (r.ok) got = (await r.json()).problems || [];
  } catch (e) { return; }
  for (const x of got) {
    const time = Math.round((x.time || 0) * 1000);
    // the incident a task's failure left: the task's line gets its ID, rather than a second line
    const same = MASCOT.problems.find(p => p.task && p.task === x.task && !p.id && Math.abs(p.time - time) < 20000);
    if (same) { same.id = x.id; MASCOT.seenWrong.add(`incident ${x.id}`); continue; }
    // (something that went wrong as Hoard answered this page: what it was means nothing to anyone but Hoard's makers, who
    // have it from the report)
    const said = x.area === "request" ? tr("Hoard couldn't do something it was asked for. What went wrong is in the support report.")
      : [x.task, x.message].filter(Boolean).join(": ");
    mascotWrong(tr("A problem Hoard recorded"), said, { id: x.id, time, task: x.task, store: x.store, key: `incident ${x.id}` });
  }
  mascotPaint();
}
// A task has just ended (or a milestone reached): the pose for how it went, for a moment (problems for longer: it's
// worth a look), its words if they're its own, and its face if it has one of its own (face: stars, at a milestone).
function mascotFlash(pose, said = "", ms = 0, face = "") {
  MASCOT.flash = pose;
  MASCOT.flashSaid = said;
  MASCOT.flashFace = face;
  MASCOT.flashUntil = Date.now() + (ms || (pose === "problems" ? 12000 : 3500));
  clearTimeout(MASCOT.flashTimer);
  MASCOT.flashTimer = setTimeout(mascotPaint, MASCOT.flashUntil - Date.now() + 50);
}
// What Hoard is doing, as {pose, said, face}: the most pressing first (face: a face of its own, for a moment).
function mascotNow() {
  const st = MASCOT.st || {}, n = mascotUnseen();
  if (n) return { pose: "error", said: n === 1 ? tr("Something went wrong. Choose this to see what.") : tr("{0} things went wrong. Choose this to see what.", n) };
  if (Date.now() - MASCOT.dragAt < 700) return { pose: "catch", said: tr("Drop it on Hoard") };   // (files dragged over it)
  if (!navigator.onLine) return { pose: "offline", said: tr("You're offline") };
  const lanes = jobLanes(st);
  const j = lanes.find(l => l.running);
  if (j) {
    const said = typeof jobSaid === "function" ? jobSaid(j) : j.message || "";
    if (j.task === "download") return { pose: "downloading", said };
    if (j.sync || MASCOT_READS.has(j.task)) return { pose: "reading", said };
    return { pose: "working", said };
  }
  const up = typeof UPDATE !== "undefined" ? UPDATE : null;
  if (up && up.busy) return { pose: "downloading", said: up.message || tr("Getting the update") };
  if (MASCOT.flash && Date.now() < MASCOT.flashUntil)
    return { pose: MASCOT.flash, face: MASCOT.flashFace || "",
             said: MASCOT.flashSaid || (MASCOT.flash === "problems" ? tr("Finished, with problems") : tr("Finished")) };
  const queued = lanes.reduce((k, l) => k + (l.queue || []).length, 0);
  if (queued) return { pose: "waiting", said: tr("{0} waiting their turn", queued) };
  const bg = (st.background || []).find(b => b.status === "running");
  if (bg) return { pose: MASCOT_BACKGROUND[bg.id] || MASCOT_BACKGROUND[bg.label] || "working", said: tr(MASCOT_BACKGROUND_NAMES[bg.id] || bg.label) };
  if (up && up.available) return { pose: "new", said: tr("Hoard {0} is ready to install", verText(up.latest.version)) };
  const note = document.getElementById("routineNote");
  if (note && !note.hidden) return { pose: "new", said: tr("The routine check found something new") };
  if (Date.now() - MASCOT.lastActive > MASCOT_DOZE_MS) return { pose: "sleep", said: tr("Hoard is ready. Nothing is running.") };
  return { pose: "idle", said: tr("Hoard is ready. Nothing is running.") };
}
// Show what Hoard is doing: the pose, and its words (the button's name, for screen readers, and its tooltip); its face,
// and whether it has been at it a while (data-long: a headlamp on a long download, its tongue out at a long job).
function mascotPaint() {
  const b = document.getElementById("mascot");
  if (!b) return;
  mascotWire(b);
  mascotMilestones();
  const { pose, said, face } = mascotNow(), svg = b.querySelector(".hm");
  mascotHat(svg);
  if (svg.dataset.pose !== pose) { svg.dataset.pose = pose; MASCOT.poseSince = Date.now(); }
  if (Date.now() - MASCOT.poseSince >= MASCOT_LONG_MS) svg.dataset.long = ""; else delete svg.dataset.long;
  if (face) svg.dataset.face = face; else delete svg.dataset.face;
  const words = b.querySelector(".mascot-said");
  if (words.textContent !== said) words.textContent = said;
  b.title = said;
  b.classList.toggle("wrong", pose === "error");
  mascotScheme();
}
// The mascot's button, the first time it's shown: its drawing, and what choosing it does (it's a button: the keyboard
// works as well as a click). Red: what went wrong; an update waiting: Updates; anything else: Tasks.
function mascotWire(b) {
  if (MASCOT.wired) return;
  MASCOT.wired = true;
  b.insertAdjacentHTML("afterbegin", mascotMarkup("idle"));
  b.addEventListener("click", () => {
    const { pose } = mascotNow();
    if (pose === "error") mascotLog();
    else if (pose === "new" && typeof UPDATE !== "undefined" && UPDATE && UPDATE.available) openSettings(true);
    else if (["idle", "sleep", "success", "new", "offline"].includes(pose)) mascotPet();   // (nothing wrong, nothing running)
    else openTasks(true);
  });
  // someone's at Hoard: it wakes if it dozed off (and dozes after a while with no one)
  for (const kind of ["pointermove", "pointerdown", "keydown", "wheel"])
    addEventListener(kind, () => { const was = MASCOT.lastActive; MASCOT.lastActive = Date.now(); if (Date.now() - was > MASCOT_DOZE_MS) mascotPaint(); },
                     { passive: true, capture: true });
  setInterval(mascotPaint, 15000);
  // files dragged over Hoard: it opens its lid to catch them (where they're dropped is the page's: Local's drop)
  const dragged = e => e.dataTransfer && [...e.dataTransfer.types].includes("Files");
  for (const kind of ["dragenter", "dragover"])
    addEventListener(kind, e => {
      if (!dragged(e)) return;
      const was = MASCOT.dragAt;
      MASCOT.dragAt = MASCOT.lastActive = Date.now();
      if (Date.now() - was > 700) mascotPaint();
      clearTimeout(MASCOT.dragTimer);
      MASCOT.dragTimer = setTimeout(mascotPaint, 750);
    }, { capture: true });
  for (const kind of ["drop", "dragend"]) addEventListener(kind, () => { MASCOT.dragAt = 0; mascotPaint(); }, { capture: true });
  mascotCatTimer = setTimeout(() => mascotCat(true), (30 + Math.random() * 90) * 1000);   // (its first visit)
  setTimeout(() => mascotAct("wave"), 1500);   // (hello, as Hoard opens)
  MASCOT.fidgetTimer = setTimeout(mascotFidget, (40 + Math.random() * 60) * 1000);
  document.addEventListener("visibilitychange", () => {   // (back after a while: hello again)
    if (document.visibilityState === "hidden") { MASCOT.hiddenAt = Date.now(); return; }
    if (MASCOT.hiddenAt && Date.now() - MASCOT.hiddenAt > MASCOT_AWAY_MS) {   // (it dozed off meanwhile: you're back, so
      MASCOT.lastActive = Date.now();                                          // it wakes first, then waves)
      mascotPaint();
      setTimeout(() => mascotAct("wave"), 600);
    }
    MASCOT.hiddenAt = 0;
  });
  addEventListener("online", mascotPaint);
  addEventListener("offline", mascotPaint);
  // something in the page itself that went wrong (Hoard's own script, not an extension's)
  addEventListener("error", e => {
    if (!e.message || (e.filename && !e.filename.startsWith(location.origin)) || /ResizeObserver loop/.test(e.message)) return;
    mascotWrong(tr("Something in the page went wrong"), e.message, { key: `page ${e.message}` });
  });
  addEventListener("unhandledrejection", e => {
    const m = e.reason && (e.reason.message || String(e.reason));
    if (m && !/abort/i.test(m)) mascotWrong(tr("Something in the page went wrong"), m, { key: `page ${m}` });
  });
}

/* ---------- What went wrong: the list, newest first, with a support report to make (shared.js's own dialog) */
let mascotLogWin = null;   // (ui/MascotLog.svelte, made the first time it's opened)
// Open the list; looked at, the mascot stops blinking.
function mascotLog() {
  if (!mascotLogWin) {
    const face = document.createElement("template");
    face.innerHTML = mascotMarkup("problems");   // (its own drawing, which Hoard ships)
    mascotLogWin = HoardUI.mascotlog.make({ face: face.content, act: mascotLogDo, tr });
  }
  const d = mascotLogWin.element();
  mascotLogWin.show(mascotProblems());
  mascotScheme(d);
  try {   // (looked at: it stops blinking)
    localStorage.setItem(MASCOT_SEEN_KEY, String(Date.now()));
    const keys = [...mascotSeenKeys(), ...MASCOT.problems.map(p => p.key)];
    localStorage.setItem(MASCOT_SEEN_KEY + "-keys", JSON.stringify([...new Set(keys)].slice(-100)));
  } catch (e) {}
  mascotPaint();
}
// What went wrong and isn't over, newest first, as the list shows it.
function mascotProblems() {
  return MASCOT.problems.filter(p => !p.over).reverse()
    .map(p => ({ what: p.what, detail: p.detail, id: p.id || "", when: new Date(p.time).toLocaleTimeString([], { hour: "numeric", minute: "2-digit" }) }));
}
// Do what one of the list's buttons says: Clear, Open logs folder, or Create a support report (shared.js's own window).
async function mascotLogDo(act) {
  if (act === "clear") { MASCOT.problems = []; mascotLogWin.show([]); mascotPaint(); }
  if (act === "logs") { const r = await apiPost("/api/open-logs"); toast(r.ok ? tr("Opened the logs folder.") : (r.data.error || tr("The logs folder didn't open."))); }
  if (act === "report") {
    const newest = MASCOT.problems[MASCOT.problems.length - 1] || {};
    openSupportReport({ source: "mascot", store: newest.store || "", error: newest.detail || "" });
  }
}

// A few run about the splash while Hoard opens (the splash takes them with it when it goes)
const mascotSplash = document.getElementById("splash");
if (mascotSplash && !mascotSplash.hidden) mascotRunners(mascotSplash, 3);
