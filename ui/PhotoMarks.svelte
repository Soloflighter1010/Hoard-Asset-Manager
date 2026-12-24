<script>
  // Mark products on a set's photo (issues #346 and #444): choose a product, then click where it is on the photo (or, by
  // keyboard, Place puts it in the middle); a chosen mark moves with the arrow keys (Shift for bigger steps) and comes
  // off with Delete. shared.js's markPhoto opens it in Hoard's pop-up and saves result() once you choose Save: nothing
  // is saved before. rows: the set's products [{key, name, store, pic}]; marks: [[key, x, y]], with places from 0 to
  // 1000 of the photo's width and height, as a set keeps them.
  import { tick, untrack } from 'svelte';
  let { src, alt = '', rows = [], marks = [], tr = s => s } = $props();
  const MOST = 30;   // (sets.py's MAX_MARKS)
  let now = $state(untrack(() => marks.map(m => [...m]))), placing = $state(null), said = $state('');
  let pic;
  const byKey = $derived(new Map(rows.map(r => [r.key, r])));
  export function result() { return $state.snapshot(now); }

  // A place on the photo, as a whole number from 0 to 1000.
  const clamp = v => Math.max(0, Math.min(1000, Math.round(v)));
  // Put a product's mark at a place (a new one goes last, so its number is the next), and the keyboard on it.
  async function put(key, x, y) {
    const m = now.find(m => m[0] === key);
    if (m) { m[1] = clamp(x); m[2] = clamp(y); }
    else if (now.length < MOST) now.push([key, clamp(x), clamp(y)]);
    else { said = tr('A photo has up to 30 products marked on it.'); return; }
    placing = null;
    said = tr('{0} is marked.', byKey.get(key).name);
    await tick();
    const b = pic.querySelector(`.pmark[data-pmark="${CSS.escape(key)}"]`);
    if (b) b.focus();
  }
  // Take a product's mark off.
  function off(key) { now = now.filter(m => m[0] !== key); }
  // Place or Move: the next click on the photo says where; from the keyboard, the middle (or where it is) for a start.
  function place(e, key) {
    if (e.detail === 0) { const m = now.find(m => m[0] === key); put(key, m ? m[1] : 500, m ? m[2] : 500); return; }
    placing = placing === key ? null : key;
    said = placing ? tr('Now click where it is on the photo.') : '';
  }
  // A click on the photo, while a product is being placed.
  function clicked(e) {
    if (!placing || e.target.closest('.pmark')) return;
    const box = pic.getBoundingClientRect();
    put(placing, (e.clientX - box.left) / box.width * 1000, (e.clientY - box.top) / box.height * 1000);
  }
  // The keys on a mark: the arrows move it, Delete takes it off.
  function keys(e, m) {
    const step = e.shiftKey ? 50 : 10, move = { ArrowLeft: [-step, 0], ArrowRight: [step, 0], ArrowUp: [0, -step], ArrowDown: [0, step] }[e.key];
    if (move) { e.preventDefault(); put(m[0], m[1] + move[0], m[2] + move[1]); }
    else if (e.key === 'Delete' || e.key === 'Backspace') { e.preventDefault(); off(m[0]); }
  }
</script>

<div class="pm-body">
  <!-- svelte-ignore a11y_click_events_have_key_events, a11y_no_static_element_interactions -->
  <div class="setphoto-pic pm-edit" bind:this={pic} onclick={clicked}><img {src} {alt}>{#each now as m, i (m[0])}{@const row = byKey.get(m[0])}{#if row}<button
    type="button" class="pmark" style="left:{m[1] / 10}%;top:{m[2] / 10}%" data-pmark={m[0]} aria-label={tr('{0}: {1}, on {2}', i + 1, row.name, row.store)}
    onkeydown={e => keys(e, m)}>{i + 1}<span class="pcard" aria-hidden="true">{#if row.pic}<img src={row.pic} alt="">{/if}<b translate="no">{row.name}</b></span></button>{/if}{/each}</div>
  <ol class="pm-list">
    {#each rows as r (r.key)}
      {@const at = now.findIndex(m => m[0] === r.key)}
      <li class:placing={placing === r.key}><span class="pnum" aria-hidden="true">{at < 0 ? '' : at + 1}</span><span class="pname" translate="no">{r.name}</span><button type="button" class="ghost sm"
        data-pm-place={r.key} aria-pressed={placing === r.key} onclick={e => place(e, r.key)}>{tr(at < 0 ? 'Place' : 'Move')}</button>{#if at >= 0}<button type="button" class="linkish"
        data-pm-off={r.key} onclick={() => off(r.key)}>{tr('Take off')}</button>{/if}</li>
    {/each}
  </ol>
</div>
<p class="pm-status" role="status" aria-live="polite">{said}</p>
