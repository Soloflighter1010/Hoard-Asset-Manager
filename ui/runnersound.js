// Hoard run's sounds (ui/Runner.svelte), made in the browser with Web Audio as they play, as the slot machine's are
// (ui/slotsound.js): no sound files, nothing fetched, so each one is Hoard's own. A hop for a jump, a whoosh for a duck,
// a glint for a spark, two notes every 100 points, a crunch and a fall for a crash, a little fanfare for a new place,
// and a quiet sound of each place while it runs (ambient). Muted is remembered in this browser ("hoard-run-sound"),
// and nothing plays while it's on. heard lists what played last (for the tests).
const KEY = 'hoard-run-sound', LOUD = 0.3;
let ctx = null, master = null, hiss = null;
export const heard = [];

// Whether the sounds are muted.
export function muted() {
  try { return localStorage.getItem(KEY) === 'off'; } catch (e) { return false; }
}
// Mute the sounds (true) or let them play.
export function setMuted(on) {
  try { localStorage.setItem(KEY, on ? 'off' : 'on'); } catch (e) { /* kept for this page only */ }
  if (master) master.gain.value = on ? 0 : LOUD;
}

// The page's audio, started on the first sound (a key or a click has come before it, as browsers ask); null when muted
// or when this browser has none.
function audio() {
  if (muted()) return null;
  if (!ctx) {
    const Audio = window.AudioContext || window.webkitAudioContext;
    if (!Audio) return null;
    try { ctx = new Audio(); } catch (e) { return null; }
    master = ctx.createGain();
    master.gain.value = LOUD;
    master.connect(ctx.destination);
  }
  if (ctx.state === 'suspended') ctx.resume().catch(() => {});
  return ctx;
}

// A note: freq in Hz from at (the audio's clock) for dur, sliding to slide when given, with a quick start and a fall.
function tone(c, freq, at, dur, { type = 'triangle', gain = 0.2, slide = 0 } = {}) {
  const o = c.createOscillator(), g = c.createGain();
  o.type = type;
  o.frequency.setValueAtTime(freq, at);
  if (slide) o.frequency.exponentialRampToValueAtTime(slide, at + dur);
  g.gain.setValueAtTime(0.0001, at);
  g.gain.exponentialRampToValueAtTime(gain, at + 0.008);
  g.gain.exponentialRampToValueAtTime(0.0001, at + dur);
  o.connect(g).connect(master);
  o.start(at);
  o.stop(at + dur + 0.03);
}

// A burst of noise through a band around freq (to slide when given): a whoosh, a crunch, a tick.
function noise(c, at, dur, { gain = 0.2, freq = 2400, q = 1.2, slide = 0 } = {}) {
  if (!hiss) {
    hiss = c.createBuffer(1, Math.ceil(c.sampleRate * 0.6), c.sampleRate);
    const data = hiss.getChannelData(0);
    for (let i = 0; i < data.length; i++) data[i] = Math.random() * 2 - 1;
  }
  const src = c.createBufferSource(), band = c.createBiquadFilter(), g = c.createGain();
  src.buffer = hiss;
  band.type = 'bandpass'; band.Q.value = q;
  band.frequency.setValueAtTime(freq, at);
  if (slide) band.frequency.exponentialRampToValueAtTime(slide, at + dur);
  g.gain.setValueAtTime(gain, at);
  g.gain.exponentialRampToValueAtTime(0.0001, at + dur);
  src.connect(band).connect(g).connect(master);
  src.start(at);
  src.stop(at + dur + 0.02);
}

// Play one: make(c, now) schedules its notes; it's added to heard.
function play(name, make) {
  const c = audio();
  if (!c) return false;
  try { make(c, c.currentTime + 0.01); } catch (e) { return false; }
  heard.push(name);
  if (heard.length > 50) heard.splice(0, heard.length - 50);
  return true;
}

// A major pentatonic scale from A (the night's bell picks from it).
const PENTA = [440, 494, 554, 659, 740, 880, 988, 1109];

export const sounds = {
  // Off it goes: three notes up.
  start: () => play('start', (c, t) => [392, 523.25, 659.25].forEach((f, i) => tone(c, f, t + i * 0.07, 0.12, { type: 'square', gain: 0.06 }))),
  // A jump: a quick hop up.
  jump: () => play('jump', (c, t) => { tone(c, 300, t, 0.14, { type: 'square', gain: 0.07, slide: 720 }); }),
  // A duck: a short whoosh down.
  duck: () => play('duck', (c, t) => { noise(c, t, 0.12, { gain: 0.16, freq: 2200, slide: 600, q: 1.6 }); }),
  // A spark caught: a glint of two high notes.
  spark: () => play('spark', (c, t) => {
    tone(c, 1568, t, 0.09, { type: 'triangle', gain: 0.1 });
    tone(c, 2349, t + 0.06, 0.16, { type: 'triangle', gain: 0.09 });
  }),
  // Another 100 points: two notes, a fifth apart.
  milestone: () => play('milestone', (c, t) => {
    tone(c, 880, t, 0.08, { type: 'square', gain: 0.05 });
    tone(c, 1318.5, t + 0.08, 0.14, { type: 'square', gain: 0.05 });
  }),
  // A crash: a crunch, a thud, and a sad slide down.
  crash: () => play('crash', (c, t) => {
    noise(c, t, 0.22, { gain: 0.35, freq: 900, q: 0.8 });
    tone(c, 140, t, 0.25, { type: 'sine', gain: 0.5, slide: 45 });
    tone(c, 523.25, t + 0.18, 0.5, { type: 'square', gain: 0.05, slide: 196 });
  }),
  // A new place: a little fanfare in its own key.
  env: (id = 'heap') => play('env:' + id, (c, t) => {
    const root = { heap: 392, lane: 440, night: 349.23, vault: 523.25 }[id] || 392;
    [1, 1.25, 1.5, 2].forEach((m, i) => tone(c, root * m, t + i * 0.09, 0.2, { type: 'triangle', gain: 0.1 }));
    tone(c, root * 2, t + 0.4, 0.5, { type: 'sine', gain: 0.08 });
  }),
  // A place's own quiet sound, played on each of its beats (beat counts them): a low thump in the heap, the ticks of
  // packets on the download lane, a bell now and then on the night shelf, a shimmer of coins in the vault.
  ambient: (id = 'heap', beat = 0) => play('ambient:' + id, (c, t) => {
    if (id === 'heap') {
      tone(c, beat % 4 === 0 ? 82 : 98, t, 0.22, { type: 'sine', gain: 0.18, slide: 60 });
    } else if (id === 'lane') {
      noise(c, t, 0.03, { gain: 0.08, freq: 7000, q: 5 });
      if (beat % 2 === 0) tone(c, beat % 8 === 0 ? 1760 : 1320, t, 0.04, { type: 'square', gain: 0.02 });
    } else if (id === 'night') {
      if (beat % 3 === 0) tone(c, PENTA[(beat * 5) % PENTA.length], t, 1.2, { type: 'sine', gain: 0.06 });
    } else if (id === 'vault') {
      [0, 1, 2].forEach(i => tone(c, PENTA[(beat + i * 2) % PENTA.length] * 2, t + i * 0.05, 0.18, { type: 'triangle', gain: 0.025 }));
    }
  }),
};

// How long each place's beat is (seconds): what Runner.svelte plays its ambient sound on.
export const BEAT = { heap: 0.8, lane: 0.4, night: 0.8, vault: 1.6 };
