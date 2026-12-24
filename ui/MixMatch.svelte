<script>
  // Mix and match's picks (issues #156, #440; the picking is ui/mix.js): the avatar, then clothing, hair and an
  // accessory, each with its picture (the page's markup), name and creator, and a tick to keep it when the rest are
  // picked again; and whether only what suits the avatar is picked. The page's words come from tr. They show as a list,
  // or on a slot machine (ui/SlotMachine.svelte) whose reels spin to them; which one is remembered in this browser.
  import { untrack } from 'svelte';
  import { roll, withLetters, pictureOrLetters } from './mix.js';
  import SlotMachine from './SlotMachine.svelte';
  let { pools, art, letters = null, label, tr } = $props();
  const MODE = 'hoard-mix-mode';
  let fit = $state(true), held = $state([]);
  let now = $state(untrack(() => roll(pools)));
  let mode = $state(remembered()), machine = $state();

  // The way to show the picks chosen last time in this browser: "list" (to begin with) or "slots".
  function remembered() {
    try { return localStorage.getItem(MODE) === 'slots' ? 'slots' : 'list'; } catch (e) { return 'list'; }
  }
  function show(m) {
    mode = m;
    try { localStorage.setItem(MODE, m); } catch (e) { /* this time only */ }
  }
  // Pick those not kept again; returns what's picked now (the slot machine spins its reels to it).
  function pick() { now = roll(pools, { picks: now.picks, held, fit }); return now; }

  // Pick those not kept again (Pick again; and when Only what suits the avatar changes): on the slot machine, a spin.
  export function again() { if (mode === 'slots' && machine) machine.spin(); else pick(); }
  // The products picked now.
  export function items() { return now.picks.map(p => p.item); }
  // Keep a pick, or let it go.
  function hold(slot, on) { held = on ? [...held, slot] : held.filter(s => s !== slot); }
</script>

<div class="mixmode" role="group" aria-label={tr("Show the picks as")}>
  <button type="button" data-mixmode="list" aria-pressed={mode === 'list'} onclick={() => show('list')}>{tr("List")}</button>
  <button type="button" data-mixmode="slots" aria-pressed={mode === 'slots'} onclick={() => show('slots')}>{tr("Slot machine")}</button>
</div>
{#if mode === 'slots'}
  <SlotMachine bind:this={machine} {pools} picks={now.picks} {held} {fit} {art} {letters} {label} {tr} next={pick} onhold={hold} />
{:else}
  <ul class="mixlist" use:pictureOrLetters>
    {#each now.picks as p (p.slot)}
      <li>
        <span class="mixart">{@html withLetters(art(p.item), p.item, letters)}</span>
        <span class="mixtext"><small>{label(p.slot)}</small><b translate="no">{p.item.name}</b><span class="muted" translate="no">{p.item.creator || ""}</span></span>
        <label class="check"><input type="checkbox" data-mixhold={p.slot} checked={held.includes(p.slot)}
          onchange={e => hold(p.slot, e.currentTarget.checked)}> {tr("Keep")}</label>
      </li>
    {/each}
  </ul>
{/if}
<label class="check"><input type="checkbox" id="mixFit" checked={fit}
  onchange={e => { fit = e.currentTarget.checked; again(); }}> {tr("Only what shares a tag with the avatar")}</label>
{#if now.unfit.length}
  <p class="hint">{tr("Nothing in {0} shares a tag with this avatar, so that pick is from all of them.", now.unfit.map(label).join(", "))}</p>
{/if}

<style>
  /* List or Slot machine: two buttons as one, the one shown filled */
  .mixmode { display: inline-flex; gap: 2px; padding: 3px; margin-top: 4px; border-radius: 10px; background: var(--cave);
    box-shadow: inset 0 0 0 1px var(--seam); }
  .mixmode button { height: 30px; padding: 0 14px; border: 0; border-radius: 7px; cursor: pointer; background: none;
    color: var(--dust); font: 700 13px var(--body); }
  .mixmode button[aria-pressed="true"] { background: var(--stone); color: var(--bone); }
  .mixmode button:hover { color: var(--bone); }
</style>
