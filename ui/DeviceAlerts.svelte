<script>
  // Notifications on this device (issue #457; ui/device.js): the news the system itself shows while Hoard's app runs,
  // with nothing to set up and no Apprise address needed, each kind ticked on its own; a sample of each to see how it
  // looks; when Windows has notifications off (off), that, with its Settings to open (system); and Counts only, for these and for what's sent through Apprise. The page saves each change (save) and shows
  // a sample (test); its words come from tr.
  import { untrack } from 'svelte';
  let { canNotify = false, off = false, events = [], chosen = [], countsOnly = false, save = () => {}, test = async () => ({}), system = () => {}, tr = s => s } = $props();
  let on = $state(untrack(() => [...chosen]));
  let counts = $state(untrack(() => countsOnly));
  let isOff = $state(untrack(() => off));

  // Show a sample, and learn from its answer whether Windows has notifications off (it may have been turned since).
  async function sample(which) {
    isOff = !!(await test(which)).blocked;
  }

  // Tick a kind of news, or untick it, and save what's ticked (in events' order).
  function flip(key, tick) {
    on = events.map(e => e.key).filter(k => k === key ? tick : on.includes(k));
    save({ device_events: on });
  }
</script>

{#if canNotify}
  <p class="hint">{tr("Your system shows these itself while Hoard is open, even with no Apprise address. Its own settings for notifications (quiet hours, what's shown on the lock screen) still apply.")}</p>
  {#if isOff}
    <div class="off" role="status"><p>{tr("Notifications are off in Windows, so none of these can show. Turn on Notifications in Windows' Settings, under System, then show a sample.")}</p>
      <button class="ghost sm" data-device-system onclick={() => system()}>{tr("Open Windows' settings")}</button></div>
  {/if}
  <div class="apprise-events" role="group" aria-label={tr("What this device shows")}>
    {#each events as e (e.key)}
      <label class="check"><input type="checkbox" data-device-event={e.key} checked={on.includes(e.key)}
        onchange={ev => flip(e.key, ev.currentTarget.checked)}> {e.label}</label>
    {/each}
  </div>
  <div class="apprise-acts">
    <button class="ghost sm" data-device-test="prices" onclick={() => sample("prices")}>{tr("Show a sample price drop")}</button>
    <button class="ghost sm" data-device-test="partial" onclick={() => sample("partial")}>{tr("Show a sample partial download")}</button>
  </div>
{:else}
  <p class="hint">{tr("Your system's own notifications come from Hoard's app. Open Hoard's window to choose them.")}</p>
{/if}
<label class="check"><input type="checkbox" id="notifyCountsOnly" checked={counts}
  onchange={ev => { counts = ev.currentTarget.checked; save({ notify_counts_only: counts }); }}>
  {tr("Counts only: no product names, prices, links or pictures here or through Apprise (good for a lock screen, or a channel others read)")}</label>

<style>
  .off { margin: 10px 0; padding: 10px 12px; border-radius: 10px; box-shadow: inset 0 0 0 2px var(--warn); font-size: 13.5px; line-height: 1.5; }
  .off p { margin: 0 0 8px; }
</style>
