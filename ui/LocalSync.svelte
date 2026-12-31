<script>
  // Set up a sync folder (ui/localadd.js opens it, in one of Hoard's pop-ups, for the Local tab's button and Settings):
  // what the folder does, where it goes (Hoard suggests one and makes it if it isn't there yet), and Add to Hoard, the
  // option Hoard puts in this computer's right-click menu while there's a sync folder, shown as it looks there. Nothing
  // is made or changed until the main button.
  import { onMount, untrack } from "svelte";
  import Icon from "./Icon.svelte";

  let { value = "", kind = "", menuOn = true, tr, post, browse = null, heap = null, ready = () => {}, busy = () => {}, finish } = $props();

  let path = $state(untrack(() => value)), menu = $state(untrack(() => menuOn)), show = $state(true);
  let place = $state(null), said = $state(""), making = $state(false);   // (place: what Hoard says of that path)
  let asks = 0;

  // Where the option is, in each system's own file manager (hoard/explorer.py's where)
  const WHERE = {
    explorer: { label: "Add it to File Explorer's right-click menu", how: "Right-click any file or folder and choose Add to Hoard. On Windows 11 it's under Show more options." },
    finder: { label: "Add it to Finder's right-click menu", how: "Right-click any file or folder and choose Add to Hoard, under Quick Actions." },
    files: { label: "Add it to your file manager's right-click menu", how: "Right-click any file or folder and choose Add to Hoard. In GNOME Files it's under Scripts, and Dolphin and Nemo show it with their own options." } };
  $effect(() => ready(!!path.trim() && !(place && place.error) && !making));
  onMount(() => { consider(); });

  // What Hoard says of the folder chosen: there already (and how much is in it), or one it would make, or why not.
  async function consider() {
    const n = ++asks, where = path.trim();
    if (!where) { place = null; return; }
    const r = await post("/api/local/sync", { consider: where });
    if (n === asks) place = r.ok ? r.data.place : { error: r.data.error || "That folder can't be used." };
  }
  let later;
  // What's typed, asked about once you pause.
  function typed() { said = ""; place = null; asks++; clearTimeout(later); later = setTimeout(consider, 400); }
  async function choose() {
    const got = await browse("folder");
    if (got) { path = got; said = ""; consider(); }
  }
  // Use this folder: made if it isn't there, then watched, and opened in the file manager if that's ticked.
  export async function go() {
    if (making || !path.trim()) return;
    making = true; said = ""; busy(true);
    const r = await post("/api/local/sync", { folder: path.trim(), make: true, ...(kind ? { explorer: menu } : {}) });
    making = false; busy(false);
    if (r.ok) finish(r, show); else said = tr(r.data.error || "That folder can't be used.");
  }
  function enter(e) {
    if (e.key === "Enter" && !e.isComposing && e.keyCode !== 229) { e.preventDefault(); go(); }
  }
  // The logo's boxes, drawn by the page (shared.js's heapMarkup).
  const boxes = g => { if (heap) heap(g); };
</script>

<div class="ls">
  <ol class="ls-steps">
    <li><span class="ls-ic"><Icon name="folder" size={19} /></span><div><b>{tr("Put folders and files in it")}</b>
      <p>{tr("Each becomes its own tile in Local. A folder is listed right where it is, and a file is copied into Hoard.")}</p></div></li>
    <li><span class="ls-ic"><Icon name="refresh" size={19} /></span><div><b>{tr("Hoard adds them by itself")}</b>
      <p>{tr("It looks every couple of minutes while it's running. To have it look right away, choose Refresh sync folder in Local.")}</p></div></li>
    {#if WHERE[kind]}
      <li><span class="ls-ic"><Icon name="plus" size={19} /></span><div class="ls-menu"><div><b>{tr("Or right-click anything to send it to Hoard")}</b>
        <p>{tr(WHERE[kind].how)} {tr("A file goes into the sync folder, and a folder is added to Local where it is.")}</p>
        <label class="ls-check"><input type="checkbox" data-ls="menu" bind:checked={menu} disabled={making}> {tr(WHERE[kind].label)}</label></div>
        <div class="ls-pic" class:off={!menu} aria-hidden="true"><i style="width: 58%"></i><i style="width: 40%"></i>
          <span><svg viewBox="0 0 64 64"><g {@attach boxes}></g></svg>{tr("Add to Hoard")}</span><i style="width: 66%"></i><i style="width: 48%"></i></div></div></li>
    {/if}
  </ol>
  <label class="ls-path"><span>{tr("Where the folder goes")}</span>
    <span class="ls-row"><input id="syncNew" spellcheck="false" autocomplete="off" translate="no" maxlength="1000" bind:value={path} oninput={typed} onkeydown={enter} disabled={making}>
      {#if browse}<button type="button" class="ghost" data-ls="browse" onclick={choose} disabled={making}>{tr("Browse…")}</button>{/if}</span></label>
  <p class="ls-dim" class:wrong={place && place.error} role="status">{!place ? " " : place.error ? tr(place.error)
    : place.new ? tr("It isn't there yet, so Hoard makes it.")
    : !place.inside ? tr("This folder is there already, and empty.")
    : tr(place.inside === 1 ? "This folder is there already, with 1 thing in it. It's added to Local too." : "This folder is there already, with {0} things in it. They're added to Local too.", place.inside.toLocaleString())}</p>
  <label class="ls-check"><input type="checkbox" data-ls="open" bind:checked={show} disabled={making}> {tr("Open the folder when it's ready")}</label>
  <p class="ls-dim">{tr("Files over 800 MB, and folders or compressed files over 8 GB, aren't added. The folder has to be on this computer, not on a network drive. You can change it or turn it off in Settings, under Local sync folder.")}</p>
  {#if said}<p class="ls-dim wrong" role="alert">{said}</p>{/if}
</div>

<style>
  .ls { display: flex; flex-direction: column; gap: 12px; padding-bottom: 6px; }
  .ls p { margin: 0; }
  .ls-steps { list-style: none; margin: 0; padding: 0; display: flex; flex-direction: column; gap: 14px; }
  .ls-steps li { display: flex; gap: 12px; }
  .ls-steps li > div { flex: 1; min-width: 0; }
  .ls-steps b { font-size: 14.5px; }
  .ls-steps p { color: var(--dust); font-size: 13.5px; line-height: 1.5; }
  .ls-ic { flex: none; display: grid; place-items: center; width: 36px; height: 36px; border-radius: 11px; color: var(--gold-text, var(--gold));
    background: color-mix(in srgb, var(--gold) 14%, transparent); }
  .ls-menu { display: flex; flex-wrap: wrap; gap: 14px; align-items: flex-start; }
  .ls-menu > div:first-child { flex: 1 1 260px; }
  .ls-check { display: flex; align-items: center; gap: 8px; margin-top: 8px; font-size: 13.5px; }
  .ls > .ls-check { margin-top: 0; }
  .ls-check input { flex: none; margin: 0; accent-color: var(--gold); }
  .ls-pic { flex: none; width: 178px; padding: 9px 0; border-radius: 10px; background: var(--cave); box-shadow: 0 0 0 1px var(--seam), 0 8px 22px rgb(0 0 0 / .28); }
  .ls-pic i { display: block; height: 6px; margin: 8px 14px; border-radius: 4px; background: var(--seam); }
  .ls-pic span { display: flex; align-items: center; gap: 8px; margin: 3px 5px; padding: 5px 9px; border-radius: 7px; font-size: 13px; font-weight: 700;
    background: color-mix(in srgb, var(--gold) 20%, transparent); }
  .ls-pic.off span { opacity: .35; }
  .ls-pic svg { width: 17px; height: 17px; flex: none; }
  .ls-path { display: flex; flex-direction: column; gap: 6px; margin-top: 2px; font-size: 13px; font-weight: 700; color: var(--dust); }
  .ls-row { display: flex; gap: 8px; }
  .ls-row input { box-sizing: border-box; flex: 1; min-width: 0; height: 42px; margin: 0; padding: 0 13px; border: 0; border-radius: 11px; font: 400 14px var(--body);
    color: var(--bone); background: var(--cave); box-shadow: inset 0 0 0 1px var(--seam); }
  .ls-row input:focus { outline: none; box-shadow: inset 0 0 0 2px var(--gold); }
  .ls-dim { color: var(--dust); font-size: 13px; line-height: 1.5; min-height: 1.5em; overflow-wrap: anywhere; }
  .ls-dim.wrong { color: var(--warn); }
</style>
