// Mix and match's slot machine sounds (ui/SlotMachine.svelte), made in the browser with Web Audio as they play: no
// sound files, nothing fetched, so each one is Hoard's own. The lever's ratchet, a reel's ticks as it runs, its clunk
// as it stops, a hold, and a jingle for each prize. Muted is remembered in this browser ("hoard-mix-sound"), and
// nothing plays while it's on. heard lists what played last (for the tests).
const KEY = 'hoard-mix-sound', LOUD = 0.32;
let ctx = null, master = null, hiss = null, lastTick = 0;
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

// The page's audio, started on the first sound (a click has come before it, as browsers ask); null when muted or
// when this browser has none.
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

// A note: freq in Hz from at (seconds, the audio's clock) for dur, sliding to slide when given, with a quick start
// and a fall to nothing.
function tone(c, freq, at, dur, { type = 'triangle', gain = 0.2, slide = 0 } = {}) {
  const o = c.createOscillator(), g = c.createGain();
  o.type = type;
  o.frequency.setValueAtTime(freq, at);
  if (slide) o.frequency.exponentialRampToValueAtTime(slide, at + dur);
  g.gain.setValueAtTime(0.0001, at);
  g.gain.exponentialRampToValueAtTime(gain, at + 0.006);
  g.gain.exponentialRampToValueAtTime(0.0001, at + dur);
  o.connect(g).connect(master);
  o.start(at);
  o.stop(at + dur + 0.03);
}

// A burst of noise through a band around freq: a click, a ratchet's tooth, a coin's rattle.
function noise(c, at, dur, { gain = 0.2, freq = 2400, q = 1.2 } = {}) {
  if (!hiss) {
    hiss = c.createBuffer(1, Math.ceil(c.sampleRate * 0.5), c.sampleRate);
    const data = hiss.getChannelData(0);
    for (let i = 0; i < data.length; i++) data[i] = Math.random() * 2 - 1;
  }
  const src = c.createBufferSource(), band = c.createBiquadFilter(), g = c.createGain();
  src.buffer = hiss;
  band.type = 'bandpass'; band.frequency.value = freq; band.Q.value = q;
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

const C5 = 523.25, E5 = 659.25, G5 = 783.99, C6 = 1046.5, E6 = 1318.5, G6 = 1568;

export const sounds = {
  // The lever pulled: a ratchet's teeth, then the thunk as it lets go.
  lever: () => play('lever', (c, t) => {
    for (let i = 0; i < 6; i++) noise(c, t + i * 0.034, 0.03, { gain: 0.35, freq: 3200 - i * 260, q: 4 });
    tone(c, 120, t + 0.22, 0.2, { type: 'sine', gain: 0.6, slide: 48 });
  }),
  // A reel's tick as a product runs past (one at a time, however many reels run).
  tick: () => {
    const c = ctx && !muted() ? ctx : null;
    if (c && c.currentTime - lastTick < 0.04) return false;
    return play('tick', (c, t) => { lastTick = t; noise(c, t, 0.018, { gain: 0.18, freq: 5200, q: 6 }); tone(c, 1900, t, 0.014, { type: 'square', gain: 0.025 }); });
  },
  // A reel stopping (the first is lowest): a clunk and a click.
  stop: (reel = 0) => play('stop', (c, t) => {
    tone(c, 160, t, 0.16, { type: 'sine', gain: 0.55, slide: 55 });
    tone(c, 620 + reel * 140, t, 0.06, { type: 'triangle', gain: 0.12 });
    noise(c, t, 0.05, { gain: 0.22, freq: 1400, q: 2 });
  }),
  // A reel held (a blip up) or let go (down).
  hold: (on = true) => play('hold', (c, t) => {
    tone(c, on ? 660 : 880, t, 0.07, { type: 'square', gain: 0.06 });
    tone(c, on ? 990 : 590, t + 0.07, 0.09, { type: 'square', gain: 0.06 });
  }),
  // What a spin won: a little arpeggio for a pair, more for three or a lucky fit, a fanfare and a shower of coins for
  // the jackpot, and a soft two notes when there's nothing.
  win: (kind = '') => play('win:' + (kind || 'none'), (c, t) => {
    if (kind === 'jackpot') {
      [C5, E5, G5, C6, E6, G6].forEach((f, i) => tone(c, f, t + i * 0.09, 0.22, { type: 'square', gain: 0.08 }));
      [C6, E6, G6].forEach(f => tone(c, f, t + 0.6, 0.9, { type: 'triangle', gain: 0.12 }));
      for (let i = 0; i < 16; i++) {
        const at = t + 0.7 + i * 0.075;
        tone(c, i % 2 ? 1760 : 2637, at, 0.12, { type: 'square', gain: 0.05 * (1 - i / 20) });
        noise(c, at, 0.04, { gain: 0.08, freq: 6000, q: 3 });
      }
    } else if (kind === 'three' || kind === 'fit') {
      [C5, E5, G5, C6, G5, C6].forEach((f, i) => tone(c, f, t + i * 0.08, 0.18, { type: 'square', gain: 0.07 }));
      tone(c, E6, t + 0.5, 0.5, { type: 'triangle', gain: 0.12 });
    } else if (kind === 'pair') {
      [E5, G5, C6].forEach((f, i) => tone(c, f, t + i * 0.09, 0.2, { type: 'triangle', gain: 0.14 }));
    } else {
      tone(c, G5, t, 0.16, { type: 'sine', gain: 0.12 });
      tone(c, E5, t + 0.14, 0.26, { type: 'sine', gain: 0.12 });
    }
  }),
};
