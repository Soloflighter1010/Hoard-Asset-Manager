<script>
  // When the news comes (issue #457; ui/notifywhen.js): each place Hoard sends it, this device's own notifications and
  // each Apprise address, has it right away, in one message a day (the daily digest, at its time), or not at all;
  // what's waiting for the digest, and Send it now; and which of a wishlist's price drops are news. The page saves
  // each change (save), sends the digest (sendNow) and gives the words (tr).
  import { untrack } from 'svelte';
  let { places = [], chosen = {}, digestAt = '09:00', waiting = 0, prices = false, rule = 'any', minPct = 10,
        save = () => {}, sendNow = () => {}, tr = s => s } = $props();
  let how = $state(untrack(() => Object.fromEntries(places.map(p => [p.id, chosen[p.id] || 'immediate']))));
  let at = $state(untrack(() => digestAt));
  let picked = $state(untrack(() => rule));
  let pct = $state(untrack(() => minPct));
  let sending = $state(false);
  const daily = $derived(places.some(p => how[p.id] === 'digest'));
  const CHOICES = [['immediate', 'Right away'], ['digest', 'In the daily digest'], ['off', 'Off']];

  // One place's choice, kept (the page saves every place's, so one set back to Right away is said too).
  function choose(id, value) {
    how = { ...how, [id]: value };
    save({ notify_delivery: { ...how } });
  }
  // The digest's time, kept once it's a whole time (the box gives "" while it's being typed).
  function time(value) {
    if (!/^([01]\d|2[0-3]):[0-5]\d$/.test(value)) return;
    at = value;
    save({ notify_digest_at: value });
  }
  // The share a drop must take off, kept when it's a whole number Hoard takes (1 to 90).
  function share(value) {
    const n = Math.round(Number(value));
    if (!Number.isFinite(n) || n < 1 || n > 90) return;
    pct = n;
    save({ price_min_pct: n, ...(picked === 'min' ? {} : { price_rule: (picked = 'min') }) });
  }
  async function now() {
    sending = true;
    try { await sendNow(); } finally { sending = false; }
  }
</script>

{#if places.length}
  <p class="hint">{tr("Each place can get the news as it happens, in one message a day (the daily digest), or not at all.")}</p>
  <ul class="nw-places" aria-label={tr("When each place gets the news")}>
    {#each places as p (p.id)}
      <li class="nw-place">
        <span class="nw-name"><b>{p.name}</b>{#if p.label} <span class="muted" translate="no">{p.label}</span>{/if}</span>
        <select data-notify-when={p.id} aria-label={tr("When {0} gets the news", p.label ? `${p.name} (${p.label})` : p.name)}
          value={how[p.id]} onchange={e => choose(p.id, e.currentTarget.value)}>
          {#each CHOICES as [value, label] (value)}<option {value}>{tr(label)}</option>{/each}
        </select>
      </li>
    {/each}
  </ul>
  {#if daily || waiting}
    <div class="nw-digest">
      {#if daily}
        <label class="nw-at">{tr("The daily digest comes at")}
          <input type="time" id="notifyDigestAt" value={at} onchange={e => time(e.currentTarget.value)}></label>
      {/if}
      <p class="hint" aria-live="polite">{waiting === 1 ? tr("1 notification is waiting for it.")
        : waiting ? tr("{0} notifications are waiting for it.", waiting.toLocaleString())
        : tr("Nothing is waiting for it.")}
        {#if waiting}<button class="ghost sm" data-notify-digest-now disabled={sending} onclick={now}>{tr("Send it now")}</button>{/if}</p>
    </div>
  {/if}
{:else}
  <p class="hint">{tr("To choose when each place gets the news, add an Apprise address, or open Hoard's window for this device's notifications.")}</p>
{/if}
{#if prices}
  <fieldset class="nw-rule">
    <legend>{tr("Which price drops on your wishlists you hear about")}</legend>
    <label class="check"><input type="radio" name="priceRule" value="any" checked={picked === 'any'}
      onchange={() => { picked = 'any'; save({ price_rule: 'any' }); }}> {tr("Every drop")}</label>
    <span class="nw-min">
      <label class="check"><input type="radio" name="priceRule" value="min" checked={picked === 'min'}
        onchange={() => { picked = 'min'; save({ price_rule: 'min' }); }}> {tr("Drops of at least")}</label>
      <input type="number" id="priceMinPct" min="1" max="90" step="1" value={pct} aria-label={tr("How much the price drops, in percent")}
        onchange={e => share(e.currentTarget.value)}><span aria-hidden="true">%</span>
    </span>
    <label class="check"><input type="radio" name="priceRule" value="target" checked={picked === 'target'}
      onchange={() => { picked = 'target'; save({ price_rule: 'target' }); }}> {tr("Only products that reach the target price I set")}</label>
    <p class="hint">{tr("Set a product's target price with Target on its tile in a wishlist. You're always told when one reaches its target.")}</p>
  </fieldset>
{/if}

<style>
  .nw-places { list-style: none; margin: 6px 0 10px; padding: 0; display: flex; flex-direction: column; gap: 6px; }
  .nw-place { display: flex; flex-wrap: wrap; align-items: center; justify-content: space-between; gap: 6px 12px; min-width: 0;
    padding: 8px 12px; border-radius: 10px; background: var(--stone); box-shadow: inset 0 0 0 1px var(--ledge); }
  .nw-name { flex: 1 1 12em; min-width: 0; overflow-wrap: anywhere; }
  .nw-name .muted { margin-left: 6px; color: var(--dust); font-size: 13px; }
  .nw-place select { flex: none; width: auto; min-width: 13em; max-width: 100%; }
  .nw-at { display: flex; flex-wrap: wrap; align-items: center; gap: 8px; padding: 4px 0; font-size: 14px; }
  .nw-at input, .nw-min input[type="number"] { height: 34px; padding: 0 10px; border: 0; border-radius: 8px; background: var(--stone);
    color: var(--bone); box-shadow: inset 0 0 0 1px var(--seam); font: 500 14px var(--body); font-variant-numeric: tabular-nums; }
  .nw-at input:focus, .nw-min input[type="number"]:focus { outline: none; box-shadow: inset 0 0 0 2px var(--gold); }
  .nw-rule { margin: 10px 0 0; padding: 0; border: 0; min-width: 0; }
  .nw-rule legend { padding: 0; margin-bottom: 4px; font-weight: 700; }
  .nw-min { display: flex; flex-wrap: wrap; align-items: center; gap: 6px; }
  .nw-min input[type="number"] { width: 4.5em; }
</style>
