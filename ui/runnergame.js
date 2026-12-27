// Hoard run: the game behind the mascot (ui/Runner.svelte draws it, mascot.js opens it after ten quick pets). The mascot
// runs along the heap's floor; boxes stand in its way to jump, and the "!" it wears when something went wrong flies at
// it, to duck under or jump over. It goes faster as the score climbs, and the place it runs through changes every so
// often (ENVIRONMENTS). Everything here is the world alone, with no page in it, so it can be stepped and tested on its
// own: newGame() makes one, step() moves it on, and the drawing reads what's in it.

// The world's size, in its own units (the canvas is scaled to fit): its height, and where the floor is.
export const H = 240, FLOOR = 204;
// The runner: where it stands, and its body (the box, without the arms or the shadow) when it stands and when it ducks.
export const RUNNER = { x: 64, left: 21, width: 31, tall: 45, low: 27 };
const GRAVITY = 2500, JUMP = 840, SHORT_HOP = 320, DIVE = 2.6;
const START_SPEED = 380, TOP_SPEED = 920, SPEEDING = 0.2;   // (units a second, and how much faster each point makes it)
export const SPARK_POINTS = 50;

// The places it runs through, in order (from each one's score on); after the last one they come round again, faster.
export const ENVIRONMENTS = [
  { id: 'heap', from: 0 },
  { id: 'lane', from: 500 },
  { id: 'night', from: 1200 },
  { id: 'vault', from: 2000 },
];
const ROUND = 3000, LAP = 700;   // (from ROUND on, a new place every LAP points)

// The place it's in at this score.
export function envAt(score) {
  if (score < ROUND) {
    let at = ENVIRONMENTS[0];
    for (const e of ENVIRONMENTS) if (score >= e.from) at = e;
    return at;
  }
  return ENVIRONMENTS[Math.floor((score - ROUND) / LAP) % ENVIRONMENTS.length];
}

// How fast it runs at this score.
export const speedAt = score => Math.min(TOP_SPEED, START_SPEED + score * SPEEDING);

// A random number from a seed (the same seed, the same run: for the tests).
function seeded(seed) {
  let s = (seed >>> 0) || 1;
  return () => { s = (s * 1664525 + 1013904223) >>> 0; return s / 4294967296; };
}

// A new game, ready to start: width is the world's width in its units (the canvas's shape decides it).
export function newGame({ width = 800, seed = Date.now(), best = 0 } = {}) {
  return { width, rand: seeded(seed), state: 'ready', time: 0, distance: 0, score: 0, best, newBest: false,
           y: 0, vy: 0, ducking: false, held: false, things: [], nextAt: 620, env: 'heap', changedAt: -99,
           milestone: 0, events: [] };
}

// Start (or start again after a crash): the same world, cleared.
export function start(g) {
  Object.assign(g, { state: 'running', time: 0, distance: 0, score: 0, newBest: false, y: 0, vy: 0, ducking: false,
                     things: [], nextAt: 620, env: 'heap', changedAt: -99, milestone: 0 });
  g.events.push('start');
}

// A jump (pressed: the jump key went down; let go of it early, release() makes it a short hop).
export function jump(g) {
  if (g.state !== 'running') { start(g); return; }
  g.held = true;
  if (g.y > 0.5) return;   // (already in the air)
  g.vy = JUMP;
  g.events.push('jump');
}
export function release(g) {
  g.held = false;
  if (g.vy > SHORT_HOP) g.vy = SHORT_HOP;
}
// Duck (on: held down), or stand up again. In the air it comes down faster.
export function duck(g, on) {
  if (on && !g.ducking && g.state === 'running') g.events.push('duck');
  g.ducking = !!on && g.state === 'running';
}

// The runner's body now, as a box: { l, r, t, b } (the world's units, top down).
export function body(g) {
  const b = FLOOR - 2 - g.y;
  const h = g.ducking && g.y < 1 ? RUNNER.low : RUNNER.tall;
  return { l: RUNNER.x + RUNNER.left, r: RUNNER.x + RUNNER.left + RUNNER.width, t: b - h, b };
}
// A thing's box (what's in the way, or a spark to catch).
export function box(t) {
  if (t.kind === 'alert' || t.kind === 'spark') return { l: t.x - t.r, r: t.x + t.r, t: t.y - t.r, b: t.y + t.r };
  return { l: t.x, r: t.x + t.w, t: FLOOR - t.h, b: FLOOR };
}
// Whether two boxes overlap (by more than a little: a graze isn't a crash).
export function hits(a, b, give = 3) {
  return a.l + give < b.r && a.r - give > b.l && a.t + give < b.b && a.b - give > b.t;
}

// What comes next, at x: boxes from the start; the "!" from 250 points (low: jump it, at head height: duck under it,
// high: run under it); now and then a spark above, for points.
function spawn(g, x) {
  const r = g.rand(), score = g.score;
  if (score >= 250 && r < 0.3) {
    const height = g.rand();
    const y = height < 0.34 ? FLOOR - 15 : height < 0.75 ? FLOOR - 47 : FLOOR - 92;
    g.things.push({ kind: 'alert', x: x + 12, y, r: 12, wobble: g.rand() * 6.28 });
  } else {
    const wide = score > 150 && g.rand() < 0.35 ? 2 : 1;
    const tall = 1 + Math.floor(g.rand() * (score > 400 ? 3 : 2));
    const stores = [];
    for (let i = 0; i < wide * tall; i++) stores.push(Math.floor(g.rand() * 5));
    g.things.push({ kind: 'crates', x, w: 22 * wide, h: 22 * Math.min(tall, wide === 2 ? 2 : 3), wide, stores });
  }
  if (g.rand() < 0.22) g.things.push({ kind: 'spark', x: x + 90 + g.rand() * 60, y: FLOOR - 70 - g.rand() * 70, r: 9, got: false });
}

// Move the world on by dt seconds. What happened (a jump, a crash, a new place, every 100 points) goes on g.events
// for the sounds and the drawing to take.
export function step(g, dt) {
  if (g.state !== 'running') return g;
  dt = Math.min(dt, 1 / 20);
  g.time += dt;
  const speed = speedAt(g.score), move = speed * dt;
  g.distance += move;
  // the runner: up, and down again (faster when it ducks in the air)
  if (g.y > 0 || g.vy > 0) {
    g.vy -= GRAVITY * (g.ducking ? DIVE : 1) * dt;
    g.y += g.vy * dt;
    if (g.y <= 0) { g.y = 0; g.vy = 0; g.events.push('land'); }
  }
  // what's in the way, and the sparks
  for (const t of g.things) {
    t.x -= move;
    if (t.kind === 'alert') { t.wobble += dt * 5; t.y += Math.sin(t.wobble) * 8 * dt; }
  }
  g.things = g.things.filter(t => t.x + (t.w || t.r * 2) > -40);
  g.nextAt -= move;
  if (g.nextAt <= 0) {
    spawn(g, g.width + 30);
    g.nextAt = speed * 0.55 + 150 + g.rand() * speed * 0.65;
  }
  const me = body(g);
  for (const t of g.things) {
    if (!hits(me, box(t))) continue;
    if (t.kind === 'spark') {
      if (!t.got) { t.got = true; g.distance += SPARK_POINTS * 10; g.events.push('spark'); }
      continue;
    }
    crash(g);
    return g;
  }
  g.things = g.things.filter(t => !(t.kind === 'spark' && t.got));
  // the score, every 100 points, and a new place
  g.score = Math.floor(g.distance / 10);
  const hundred = Math.floor(g.score / 100);
  if (hundred > g.milestone) { g.milestone = hundred; g.events.push('milestone'); }
  const env = envAt(g.score).id;
  if (env !== g.env) { g.env = env; g.changedAt = g.time; g.events.push('env'); }
  return g;
}

// It ran into something: the game's over, and a best kept if it's one.
function crash(g) {
  g.score = Math.floor(g.distance / 10);   // (as far as it got)
  g.state = 'over';
  g.ducking = false;
  if (g.score > g.best) { g.best = g.score; g.newBest = true; }
  g.events.push('crash');
}

// What happened since the last look (and forget it).
export function events(g) {
  return g.events.splice(0);
}
