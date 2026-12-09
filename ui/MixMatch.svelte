<script>
  // Mix and match's picks (issues #156, #440; the picking is ui/mix.js): the avatar, then clothing, hair and an
  // accessory, each with its picture (the page's markup), name and creator, and a tick to keep it when the rest are
  // picked again; and whether only what suits the avatar is picked. The page's words come from tr.
  import { untrack } from 'svelte';
  import { roll } from './mix.js';
  let { pools, art, label, tr } = $props();
  let fit = $state(true), held = $state([]);
  let now = $state(untrack(() => roll(pools)));

  // Pick those not kept again (Pick again; and when Only what suits the avatar changes).
  export function again() { now = roll(pools, { picks: now.picks, held, fit }); }
  // The products picked now.
  export function items() { return now.picks.map(p => p.item); }
  // Keep a pick, or let it go.
  function hold(slot, on) { held = on ? [...held, slot] : held.filter(s => s !== slot); }
</script>

<ul class="mixlist">
  {#each now.picks as p (p.slot)}
    <li>
      <span class="mixart">{@html art(p.item)}</span>
      <span class="mixtext"><small>{label(p.slot)}</small><b translate="no">{p.item.name}</b><span class="muted" translate="no">{p.item.creator || ""}</span></span>
      <label class="check"><input type="checkbox" data-mixhold={p.slot} checked={held.includes(p.slot)}
        onchange={e => hold(p.slot, e.currentTarget.checked)}> {tr("Keep")}</label>
    </li>
  {/each}
</ul>
<label class="check"><input type="checkbox" id="mixFit" checked={fit}
  onchange={e => { fit = e.currentTarget.checked; again(); }}> {tr("Only what shares a tag with the avatar")}</label>
{#if now.unfit.length}
  <p class="hint">{tr("Nothing in {0} shares a tag with this avatar, so that pick is from all of them.", now.unfit.map(label).join(", "))}</p>
{/if}
