<script>
  // Issue #470: something Hoard's page is doing that takes a moment (a set being imported), shown at once in a card
  // at the window's corner, as a download shows in Tasks: what it's doing now, how far it's got (a bar, with "2 of 5"
  // when the total is known, or moving while it isn't), then how it went. It always ends: done (it goes by itself
  // after a while), or with something to look at (left out, or it couldn't be done), which stays until closed.
  // ui/progress.js starts one and gives the page its stage() and finish().
  import Icon from "./Icon.svelte";

  let { title, tr, gone, stop = null } = $props();   // stop: what Stop does, when it can be stopped part way
  let stopping = $state(false);

  let text = $state(""), count = $state(0), total = $state(0);
  let done = $state(false), tone = $state("ok"), lines = $state([]), action = $state(null);
  let timer = 0;

  // What it's doing now; count of total when the total is known (a bar that moves while it isn't).
  export function stage(said, n = 0, of = 0) {
    if (done) return;
    text = said; count = n; total = of;
  }
  // How it went: said, with lines under it (each one left out, and why); tone: "ok", "warn" (some left out) or
  // "error" (it couldn't be done); act: {label, run}, a button (Open it). Done, it closes by itself after a while.
  export function finish({ said = "", more = [], how = "ok", act = null } = {}) {
    if (done) return;
    done = true; text = said; lines = more.filter(Boolean); tone = how; action = act;
    if (how === "ok") timer = setTimeout(close, 8000);
  }
  // Close it (its X, its button, or by itself).
  export function close() {
    clearTimeout(timer);
    gone();
  }
</script>

<section class="hp {tone}" class:done role={tone === "error" ? "alert" : "status"} aria-live="polite" aria-label={title}>
  <div class="hp-head">
    <span class="hp-ic"><Icon name={!done ? "refresh" : tone === "ok" ? "sets" : "alert"} size={16} /></span>
    <strong class="hp-title">{title}</strong>
    {#if done}
      <button type="button" class="hp-x" aria-label={tr("Close")} onclick={close}><Icon name="x" size={16} /></button>
    {/if}
  </div>
  <p class="hp-text">{text}</p>
  {#if !done}
    {#if total}
      <div class="hp-bar"><progress max={total} value={count}></progress><span class="hp-n">{tr("{0} of {1}", count, total)}</span></div>
    {:else}
      <div class="hp-bar"><progress aria-label={text}></progress></div>
    {/if}
  {/if}
  {#if !done && stop}
    <div class="hp-act"><button type="button" class="ghost sm" data-progress-stop disabled={stopping}
      onclick={() => { stopping = true; stop(); }}>{stopping ? tr("Stopping...") : tr("Stop")}</button></div>
  {/if}
  {#if lines.length}
    <ul class="hp-lines">{#each lines as line}<li>{line}</li>{/each}</ul>
  {/if}
  {#if done && action}
    <div class="hp-act"><button type="button" class="ghost sm" onclick={() => { action.run(); close(); }}>{action.label}</button></div>
  {/if}
</section>

<style>
  .hp { box-sizing: border-box; width: min(360px, calc(var(--vw, 100vw) - 32px)); padding: 12px 14px 14px; border-radius: 14px;
    background: var(--stone); color: var(--bone); box-shadow: 0 10px 30px rgb(0 0 0 / .35), inset 0 0 0 1px var(--ledge);
    pointer-events: auto; animation: hp-in .18s ease-out; }
  @keyframes hp-in { from { opacity: 0; transform: translateY(8px); } }
  :global(body.less-motion) .hp { animation: none; }
  @media (prefers-reduced-motion: reduce) { .hp { animation: none; } }
  .hp-head { display: flex; align-items: center; gap: 8px; min-width: 0; }
  .hp-ic { flex: none; display: grid; place-items: center; width: 26px; height: 26px; border-radius: 8px; color: var(--gold);
    background: color-mix(in srgb, var(--gold) 14%, transparent); }
  .hp.warn .hp-ic, .hp.error .hp-ic { color: var(--warn); background: color-mix(in srgb, var(--warn) 14%, transparent); }
  .hp-title { flex: 1; min-width: 0; font-size: 14px; overflow-wrap: anywhere; }
  .hp-x { flex: none; width: 28px; height: 28px; margin: -4px -6px -4px 0; padding: 0; border: 0; border-radius: 8px;
    display: grid; place-items: center; background: none; color: var(--dust); cursor: pointer; }
  .hp-x:hover, .hp-x:focus-visible { color: var(--bone); background: var(--ledge); }
  .hp-text { margin: 8px 0 0; font-size: 13px; line-height: 1.5; color: var(--bone); overflow-wrap: anywhere; }
  .hp-bar { display: flex; align-items: center; gap: 10px; margin-top: 10px; }
  .hp-bar progress { flex: 1; min-width: 0; height: 6px; accent-color: var(--gold); }
  .hp-n { flex: none; font-size: 12px; color: var(--dust); }
  .hp-lines { margin: 8px 0 0; padding-left: 18px; max-height: 140px; overflow: auto; font-size: 12.5px; line-height: 1.5;
    color: var(--dust); overflow-wrap: anywhere; }
  .hp-act { display: flex; justify-content: flex-end; margin-top: 10px; }
</style>
