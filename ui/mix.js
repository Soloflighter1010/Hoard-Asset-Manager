// Mix and match (issues #156, #440) in Svelte (HoardUI.mix, ui/MixMatch.svelte): an outfit picked at random from what
// you own, by each product's type (Hoard's guess, or as you set it): an avatar, then clothing, hair and an accessory
// that suit it. The page gives it the products and draws their pictures; the picking is here. Its slot machine
// (ui/SlotMachine.svelte) spins reels that land on the same picks, with lights and sounds.
import { mount, flushSync } from 'svelte';
import MixMatch from './MixMatch.svelte';

// What goes with the avatar, a pick of each, in this order.
export const SLOTS = ['clothing', 'hair', 'accessory'];

// What Mix and match picks from: your avatars, and each of SLOTS' products, by their type.
export function pools(items) {
  const avatars = items.filter(a => a.type === 'avatar');
  const slots = SLOTS.map(type => ({ type, items: items.filter(a => a.type === type) })).filter(s => s.items.length);
  return { avatars, slots };
}

// Whether a product suits an avatar: it has one of the avatar's tags (yours: "rusk" on Rusk and on its hoodie).
export const suits = (a, avatar) => (a.tags || []).some(t => (avatar.tags || []).includes(t));

/* Pick an avatar and one of each slot at random. The picks held (by slot) stay, nothing's picked twice, and with fit
   only what suits the avatar is picked from (all of a slot, when none of it does: that slot is in unfit). random is
   Math.random's stand-in for the tests. Returns {picks: [{slot, item}], unfit: [slot]}. */
export function roll({ avatars, slots }, { picks = [], held = [], fit = true } = {}, random = Math.random) {
  // One of a list, at random.
  const any = list => list[Math.floor(random() * list.length)];
  const kept = new Map(picks.filter(p => held.includes(p.slot)).map(p => [p.slot, p]));
  const avatar = kept.has('avatar') ? kept.get('avatar').item : any(avatars);
  const taken = new Set([avatar.tag_key, ...[...kept.values()].map(p => p.item.tag_key)]);
  const out = [{ slot: 'avatar', item: avatar }], unfit = [];
  for (const s of slots) {
    if (kept.has(s.type)) { out.push(kept.get(s.type)); continue; }
    const fits = s.items.filter(a => suits(a, avatar));
    if (fit && !fits.length) unfit.push(s.type);
    const item = any((fit && fits.length ? fits : s.items).filter(a => !taken.has(a.tag_key)));
    if (item) { out.push({ slot: s.type, item }); taken.add(item.tag_key); }
  }
  return { picks: out, unfit };
}

/* A reel's strip for a slot machine spin (ui/SlotMachine.svelte): from what it shows now (from) to where it lands
   (to), with products of its pool at random between them, so the reel runs past things you own. No product is
   next to itself where the pool has more than one. A missing from or to (a slot with nothing left to pick) is null. */
export function strip(pool, from, to, length = 16, random = Math.random) {
  const out = [from ?? null];
  for (let i = 1; i < length - 1; i++) {
    const near = [out[i - 1], i === length - 2 ? to : undefined];
    const choices = pool.length > 1 ? pool.filter(a => !near.includes(a)) : pool;
    out.push(choices.length ? choices[Math.floor(random() * choices.length)] : null);
  }
  out.push(to ?? null);
  return out;
}

/* What a slot machine spin won, by the picks it landed on: "jackpot" when every pick (three or more) is by one
   creator; "three" when three are; "fit" when, with Only what shares a tag with the avatar turned off, everything
   shares one by luck; "pair" when two are by one creator; "" for none. With the creator it's about (and how many). */
export function prize(picks, { fit = true } = {}) {
  const all = picks.map(p => p.item).filter(Boolean), [avatar, ...rest] = all;
  if (!avatar || !rest.length) return { kind: '' };
  const by = a => String(a.creator || '').trim(), count = new Map();
  for (const a of all) if (by(a)) count.set(by(a), (count.get(by(a)) || 0) + 1);
  const [creator = '', n = 0] = [...count].sort((x, y) => y[1] - x[1])[0] || [];
  if (n === all.length && n >= 3) return { kind: 'jackpot', creator, count: n };
  if (n >= 3) return { kind: 'three', creator, count: n };
  if (!fit && (avatar.tags || []).length && rest.every(a => suits(a, avatar))) return { kind: 'fit' };
  if (n === 2) return { kind: 'pair', creator, count: n };
  return { kind: '' };
}

// The slot machine's sound effects, made as it plays (ui/slotsound.js), and whether they're muted.
export { sounds, heard, muted, setMuted } from './slotsound.js';

// A product's picture as Mix and match shows it (art(item): the page's markup): over its letters (letters(item), the
// tile Hoard draws without a picture), which show while it loads and if it doesn't (pictureOrLetters). A product with
// no picture is its letters already.
export function withLetters(markup, item, letters) {
  const m = String(markup);
  return letters && /^\s*<img\b/i.test(m) ? String(letters(item) || '') + m : m;
}
// The pictures in what holds them (an action): once one has loaded, the letters under it are hidden (so none shows
// through a picture with a clear background); one that didn't load (Hoard's copy couldn't be had: the store's gone,
// or Hoard is offline) is hidden instead, so its letters show in place of a broken picture. (Their load and error
// don't bubble, so they're caught on the way down; and a picture already loaded is seen to at once.)
export function pictureOrLetters(node) {
  // The letters under a picture, if it has them.
  const under = img => { const ph = img.previousElementSibling; return ph && ph.classList.contains('ph') ? ph : null; };
  // A picture that loaded: the letters under it hidden.
  const loaded = img => { const ph = under(img); if (ph) ph.style.visibility = 'hidden'; };
  // A picture that loaded, or failed: as each says.
  const done = e => {
    const img = e.target;
    if (!img || img.tagName !== 'IMG') return;
    if (e.type === 'load') loaded(img);
    else { img.hidden = true; const ph = under(img); if (ph) ph.style.visibility = ''; }
  };
  node.addEventListener('load', done, true);
  node.addEventListener('error', done, true);
  for (const img of node.querySelectorAll('img')) if (img.complete && img.naturalWidth) loaded(img);
  return { destroy() { node.removeEventListener('load', done, true); node.removeEventListener('error', done, true); } };
}

/* Draw Mix and match's picks in box, from pools(items): art(item) is a product's picture (the page's own markup),
   letters(item) its letters (shown when the picture doesn't load), label(slot) a slot's name and tr the page's words. Returns the drawing: again() picks those not kept again, and
   items() are the picks now (for Make a set of them). */
export function show(box, props) {
  let drawn;
  flushSync(() => { box.replaceChildren(); drawn = mount(MixMatch, { target: box, props }); });
  return drawn;
}
