// Mix and match (issues #156, #440) in Svelte (HoardUI.mix, ui/MixMatch.svelte): an outfit picked at random from what
// you own, by each product's type (Hoard's guess, or as you set it): an avatar, then clothing, hair and an accessory
// that suit it. The page gives it the products and draws their pictures; the picking is here.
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

/* Draw Mix and match's picks in box, from pools(items): art(item) is a product's picture (the page's own markup),
   label(slot) a slot's name and tr the page's words. Returns the drawing: again() picks those not kept again, and
   items() are the picks now (for Make a set of them). */
export function show(box, props) {
  let drawn;
  flushSync(() => { box.replaceChildren(); drawn = mount(MixMatch, { target: box, props }); });
  return drawn;
}
