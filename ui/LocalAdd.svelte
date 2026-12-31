<script>
  // Add your own (ui/localadd.js opens it, in one of Hoard's pop-ups): a folder or a file already on this computer, added
  // to Local. One thing is asked at a time: what (dropped here, chosen with the system's picker, or its path pasted);
  // then Hoard looks at it (/api/local/look) and says what it found, with the way it looks like it should be added
  // chosen already: as one product, or each folder inside it as a product of its own. Under that, what they'd be
  // called, and whether the files stay where they are or are copied into Hoard. A name, who made it, a note and one of
  // Local's folders are there to fill in, folded away. Nothing is added until Add to Local.
  import { onMount, untrack } from "svelte";
  import Icon from "./Icon.svelte";
  import SplitList from "./SplitList.svelte";

  let { start = "", asked = "", tr, post, size, browse = null, syncing = false, many = { over: 500, said: "" },
        ready = () => {}, busy = () => {}, finish, leave } = $props();

  let path = $state(untrack(() => start)), missing = $state(untrack(() => asked));   // (missing: a dropped folder Hoard couldn't place)
  let found = $state(null), looking = $state(false), adding = $state(false), over = $state(false), said = $state("");
  let way = $state(0), keep = $state("link"), everyWay = $state(false), list = $state(null), noSplit = $state("");
  let name = $state(""), creator = $state(""), note = $state(""), group = $state("");
  let picker = $state(null);   // the browser's own file picker, where Hoard has no window of its own to ask with
  let asks = 0, lists = 0;     // (only the last look's answer, and the last list's, is shown)

  const single = $derived(!!found && found.kind === "file");
  const copying = $derived(single || keep === "copy");
  const count = $derived(found && way ? (found.ways.find(w => w.depth === way) || { count: 0 }).count : 1);
  // Two and three folders down, only when that's what it looks like, or once you ask for every way
  const ways = $derived(found && !single ? found.ways.filter(w => w.depth === 1 || w.depth === found.suggest || everyWay) : []);
  const moreWays = $derived(!!found && !single && !everyWay && found.ways.length > ways.length);
  const can = $derived(!!found && !found.linked && !noSplit && (way > 0 || single || found.whole) && !looking);
  $effect(() => ready(can && !adding));

  onMount(() => { if (start) look(start); });

  // How many products a way makes, in words ("at least": there were too many folders to count them all).
  const products = n => found.more ? tr("at least {0} products", n.toLocaleString()) : tr(n === 1 ? "{0} product" : "{0} products", n.toLocaleString());
  const WAYS = { 1: "Each folder inside it as its own product", 2: "Each folder two levels down, made by the folder above it",
                 3: "Each folder three levels down, made by the folder above it" };
  // What's directly in the folder, in words.
  const inside = f => [f.folders && tr(f.folders === 1 ? "1 folder" : "{0} folders", f.folders.toLocaleString()),
                       f.files && tr(f.files === 1 ? "1 file" : "{0} files", f.files.toLocaleString())].filter(Boolean).join(", ") || tr("Nothing in it");

  // Look at what's at a path: what it is, and how it's best added.
  async function look(where) {
    where = String(where || "").trim().replace(/^"(.*)"$/, "$1");
    if (!where || (found && where === found.path)) return;
    const n = ++asks;
    path = where; found = null; list = null; noSplit = said = missing = ""; looking = true; everyWay = false;
    const r = await post("/api/local/look", { path: where });
    if (n !== asks) return;
    looking = false;
    if (!r.ok) { said = tr(r.data.error || "That didn't work."); return; }
    found = r.data; path = r.data.path;
    way = found.suggest || 0;
    keep = found.copy ? "copy" : "link";
    name = creator = note = "";
    group = way && !found.files ? found.name : "";
    draw();
  }
  // What it would add, by name, for the way chosen (none for one product: its name is said beside it).
  async function draw() {
    const n = ++lists;
    noSplit = ""; list = null;
    if (!found || !way) return;
    const r = await post("/api/local/preview", { path: found.path, depth: way, copy: copying });
    if (n !== lists) return;
    if (!r.ok) { noSplit = tr(r.data.error || "That folder can't be split."); return; }
    const d = r.data;
    list = { head: d.loose ? tr(d.loose === 1 ? "1 file in the folders above isn't in any of them, so it's left out:"
                                              : "{0} files in the folders above aren't in any of them, so they're left out:", d.loose.toLocaleString()) : "",
      rows: d.packages.map(p => ({ name: p.name, creator: p.creator ? tr("by {0}", p.creator) : "", added: !!p.added, ready: !!p.ready })),
      more: d.count > d.packages.length ? tr("and {0} more", (d.count - d.packages.length).toLocaleString()) : "",
      warn: d.count > many.over ? tr(many.said, d.count.toLocaleString()) : "" };
  }
  // The system's own picker, in Hoard's window.
  async function choose(kind) {
    const got = await browse(kind);
    if (got) look(got);
  }
  // Something dropped on this window: a folder is looked at here; files (or several folders) go on to where they're
  // added as when they're dropped on the page.
  async function dropped(e) {
    over = false;
    if (!e.dataTransfer || !e.dataTransfer.files.length) return;
    e.preventDefault();   // (the page behind leaves it to this window)
    const entries = [...e.dataTransfer.items].map(i => i.webkitGetAsEntry && i.webkitGetAsEntry()).filter(Boolean);
    const dirs = entries.filter(x => x.isDirectory).map(x => x.name);
    const files = [...e.dataTransfer.files].filter(f => !dirs.includes(f.name));
    if (dirs.length !== 1 || files.length) { leave({ dirs, files }); return; }
    const r = await post("/api/local/where", { names: dirs });
    const at = r.ok && r.data.folders[0];
    if (at) { look(at.path); return; }
    const wrong = r.ok ? (r.data.errors[0] || {}).error : r.data.error;
    found = null; said = wrong ? tr(wrong) : ""; missing = wrong ? "" : dirs[0];
  }
  // Add it: a task, whose answer finish passes on. What's wrong is said here, and nothing is added.
  export async function go() {
    if (!can || adding) return;
    adding = true; said = ""; busy(true);
    const body = { path: found.path, depth: way, name: way ? "" : name.trim(), creator: creator.trim(), note: note.trim(), group: group.trim() };
    const r = copying ? await post("/api/local/add", { ...body, copy: true }) : await post("/api/local/link", { ...body, chosen: true });
    adding = false; busy(false);
    if (r.ok) finish(r); else said = tr(r.data.error || "That didn't work.");
  }
  // It's in Local already, listed where it is: read again now.
  async function again() {
    const r = await post("/api/local/link", { path: found.path, depth: 0 });
    if (r.ok) finish(r); else said = tr(r.data.error || "That didn't work.");
  }
  // Enter in the path's box: look at it (never while an input method is putting a word together).
  function enter(e) {
    if (e.key === "Enter" && !e.isComposing && e.keyCode !== 229) { e.preventDefault(); look(path); }
  }
</script>

<!-- svelte-ignore a11y_no_static_element_interactions (dropping here is one of three ways to say what to add) -->
<div class="la" ondragover={e => { if (e.dataTransfer?.types.includes("Files")) { e.preventDefault(); over = true; } }}
     ondragleave={e => { if (!e.currentTarget.contains(e.relatedTarget)) over = false; }} ondrop={dropped}>
  {#if !found}
    <div class="la-drop" class:over>
      <span class="la-ic"><Icon name="folder" size={34} /></span>
      <p class="la-big">{missing ? tr("Where is {0}?", missing) : tr("Drop a folder or files here")}</p>
      {#if missing}<p class="la-dim">{tr("Hoard can't tell from here where a dropped folder is. Choose it, or paste its path below.")}</p>{/if}
      <div class="la-btns">
        {#if browse}
          <button type="button" class="primary" data-la="folder" onclick={() => choose("folder")}>{tr("Choose a folder")}</button>
          {#if !missing}<button type="button" class="ghost" data-la="file" onclick={() => choose("file")}>{tr("Choose a file")}</button>{/if}
        {:else if !missing}
          <button type="button" class="ghost" data-la="files" onclick={() => picker.click()}>{tr("Choose files")}</button>
          <input bind:this={picker} type="file" multiple hidden onchange={e => { if (e.currentTarget.files.length) leave({ dirs: [], files: [...e.currentTarget.files] }); }}>
        {/if}
      </div>
    </div>
    <label class="la-path"><span>{tr(browse ? "Or paste its full path" : "For a folder, paste its full path")}</span>
      <span class="la-row"><input id="localPath" spellcheck="false" autocomplete="off" translate="no" placeholder="D:\VRChat\My assets" maxlength="1000"
          bind:value={path} onkeydown={enter} onpaste={() => setTimeout(() => look(path), 0)}>
        <button type="button" class="ghost" data-la="look" disabled={!path.trim() || looking} onclick={() => look(path)}>{tr("Next")}</button></span></label>
    {#if looking}<p class="la-dim" role="status">{tr("Looking in that folder...")}</p>{/if}
    <div class="la-other"><p class="la-dim">{tr("Other ways to fill Local:")}</p>
      {#if !syncing}<button type="button" class="linkish" data-la="sync" onclick={() => leave({ sync: "" })}>{tr("Set up a sync folder")}</button>{/if}
      <button type="button" class="linkish" data-la="kono" onclick={() => leave({ kono: true })}>{tr("Bring in from KonoAsset...")}</button>
      <button type="button" class="linkish" data-la="bblm" onclick={() => leave({ bblm: true })}>{tr("Bring in from BB's Library Manager...")}</button></div>
  {:else}
    <div class="la-found">
      <span class="la-ic small"><Icon name={single ? "package" : "folder"} size={22} /></span>
      <div class="la-what"><strong translate="no">{found.name}</strong><span class="la-where" translate="no">{found.path}</span>
        <span class="la-dim">{single ? size(found.size) : inside(found)}</span></div>
      <button type="button" class="ghost sm" data-la="other" disabled={adding} onclick={() => { asks++; found = null; path = ""; said = ""; }}>{tr("Choose another")}</button>
    </div>
    {#if found.linked}
      <p class="la-note">{tr("This folder is in Local already. Hoard picks up its changes by itself, or you can check it now.")}</p>
      <div><button type="button" class="primary" data-la="again" onclick={again}>{tr("Check it now")}</button></div>
    {:else}
      {#if !single && ways.length}
        <fieldset class="la-set"><legend>{tr("Add it as")}</legend>
          <label class="la-pick" class:off={!found.whole}><input type="radio" name="laWay" value={0} bind:group={way} onchange={draw} disabled={!found.whole || adding}>
            <span><b>{tr("One product")}</b><span class="la-dim">{found.whole ? found.one.name
              : tr("Hoard's downloads folder is inside this one, so it can't be added whole.")}</span></span>
            {#if found.suggest === 0 && found.whole}<i class="la-chip">{tr("Recommended")}</i>{/if}</label>
          {#each ways as w (w.depth)}
            <label class="la-pick"><input type="radio" name="laWay" value={w.depth} bind:group={way} onchange={draw} disabled={adding}>
              <span><b>{tr(WAYS[w.depth])}</b><span class="la-dim">{products(w.count)}</span></span>
              {#if found.suggest === w.depth}<i class="la-chip">{tr("Recommended")}</i>{/if}</label>
          {/each}
          {#if moreWays}<button type="button" class="linkish" data-la="ways" onclick={() => { everyWay = true; }}>{tr("My products are further down")}</button>{/if}
        </fieldset>
      {/if}
      {#if way && list}<ul class="la-list" id="localPreview"><SplitList m={list} {tr} /></ul>{/if}
      {#if noSplit}<p class="la-said" role="alert">{noSplit}</p>{/if}
      {#if !way && found.one.ready}
        <p class="la-note"><span class="ready-chip" translate="no">Hoard ready</span> {tr("Its asset-manifest.json says what it is: {0}, by {1}. Fill in a field below to call it something else.", found.one.name, found.one.creator)}</p>
      {/if}
      {#if !way && found.packages > 1}
        <p class="la-note">{tr("{0} packages are loose in this folder. Added like this, they share one tile. For a tile each, use the folder as your sync folder instead.", found.packages.toLocaleString())}
          {#if !syncing}<button type="button" class="linkish" data-la="as-sync" onclick={() => leave({ sync: found.path })}>{tr("Use it as my sync folder")}</button>{/if}</p>
      {/if}
      {#if single}
        <p class="la-note">{tr("Hoard copies this file into its own folder. The original stays where it is.")}</p>
      {:else}
        <fieldset class="la-set two"><legend>{tr("Where should the files be?")}</legend>
          <label class="la-pick"><input type="radio" name="laKeep" value="link" id="localLink" bind:group={keep} onchange={draw} disabled={adding}>
            <span><b>{tr("Leave them where they are")}</b><span class="la-dim">{tr("Nothing is copied, moved or changed, and it takes no more space. Hoard picks up your changes by itself.")}</span></span></label>
          <label class="la-pick"><input type="radio" name="laKeep" value="copy" id="localCopy" bind:group={keep} onchange={draw} disabled={adding}>
            <span><b>{tr("Copy them into Hoard")}</b><span class="la-dim">{tr("Hoard keeps its own copy with your downloads. Changing the originals later doesn't change it.")}</span></span></label>
        </fieldset>
      {/if}
      <details class="la-more" ontoggle={e => { if (e.currentTarget.open) e.currentTarget.scrollIntoView({ block: "nearest" }); }}><summary>{tr(way ? "Creator, note and folder (optional)" : "Name, creator, note and folder (optional)")}</summary>
        <div class="la-fields">
          {#if !way}<label>{tr("Name")}<input id="localName" maxlength="300" bind:value={name} placeholder={found.one.name} disabled={adding}></label>{/if}
          <label>{tr("Made by")}<input id="localCreator" maxlength="200" bind:value={creator} disabled={adding}
            placeholder={way > 1 ? tr("The folder above each, or type one for all") : (!way && found.one.creator) || tr("You")}></label>
          <label>{tr("Who or what it's for")}<input id="localNote" maxlength="300" bind:value={note} placeholder={(!way && found.one.note) || tr("A commission, a project, a friend")} disabled={adding}></label>
          <label>{tr("Keep in this folder in Local")}<input id="localGroup" maxlength="60" bind:value={group} disabled={adding}></label>
        </div></details>
    {/if}
  {/if}
  {#if said}<p class="la-said" role="alert">{said}</p>{/if}
</div>

<style>
  .la { display: flex; flex-direction: column; gap: 14px; padding-bottom: 6px; }
  .la p { margin: 0; }
  .la-dim { color: var(--dust); font-size: 13px; line-height: 1.5; }
  .la-drop { display: flex; flex-direction: column; align-items: center; gap: 10px; padding: 26px 18px 24px; text-align: center; border-radius: 16px;
    border: 2px dashed var(--seam); background: color-mix(in srgb, var(--stone) 55%, transparent); }
  .la-drop.over { border-color: var(--gold); background: color-mix(in srgb, var(--gold) 12%, transparent); }
  .la-ic { flex: none; display: grid; place-items: center; width: 60px; height: 60px; border-radius: 18px; color: var(--gold-text, var(--gold));
    background: color-mix(in srgb, var(--gold) 14%, transparent); }
  .la-ic.small { width: 42px; height: 42px; border-radius: 12px; }
  .la-big { font: 700 17px/1.35 var(--body); }
  .la-btns { display: flex; flex-wrap: wrap; justify-content: center; gap: 10px; margin-top: 4px; }
  .la-path { display: flex; flex-direction: column; gap: 6px; font-size: 13px; font-weight: 700; color: var(--dust); }
  .la-row { display: flex; gap: 8px; }
  .la input:not([type=radio]):not([type=file]) { box-sizing: border-box; flex: 1; min-width: 0; width: 100%; height: 42px; margin: 0; padding: 0 13px; border: 0; border-radius: 11px;
    font: 400 14px var(--body); color: var(--bone); background: var(--cave); box-shadow: inset 0 0 0 1px var(--seam); }
  .la input:not([type=radio]):not([type=file]):focus { outline: none; box-shadow: inset 0 0 0 2px var(--gold); }
  .la input::placeholder { color: var(--dust); }
  .la-other { display: flex; flex-wrap: wrap; align-items: baseline; gap: 4px 16px; }
  .la .linkish { font-size: 13px; text-align: left; }
  .la-found { display: flex; align-items: center; gap: 12px; padding: 12px 14px; border-radius: 14px; background: var(--stone); }
  .la-what { flex: 1; min-width: 0; display: flex; flex-direction: column; }
  .la-what strong { font-size: 15px; overflow-wrap: anywhere; }
  .la-where { font-size: 12.5px; color: var(--dust); overflow-wrap: anywhere; }
  .la-set { margin: 0; padding: 0; border: 0; min-width: 0; display: flex; flex-direction: column; gap: 8px; }
  .la-set legend { padding: 0; margin-bottom: 8px; font: 700 13px var(--body); color: var(--dust); }
  .la-set.two { display: grid; grid-template-columns: repeat(auto-fit, minmax(230px, 1fr)); }
  .la-set.two legend { grid-column: 1 / -1; }
  .la-pick { display: flex; align-items: flex-start; gap: 10px; padding: 11px 13px; border-radius: 12px; cursor: pointer; box-shadow: inset 0 0 0 1px var(--seam); }
  .la-pick:hover { background: color-mix(in srgb, var(--stone) 60%, transparent); }
  .la-pick:has(input:checked) { box-shadow: inset 0 0 0 2px var(--gold); background: color-mix(in srgb, var(--gold) 9%, transparent); }
  .la-pick:has(input:focus-visible) { outline: 2px solid var(--gold); outline-offset: 2px; }
  .la-pick.off { opacity: .6; cursor: default; }
  .la-pick input { flex: none; margin: 3px 0 0; accent-color: var(--gold); }
  .la-pick > span { flex: 1; min-width: 0; display: flex; flex-direction: column; gap: 1px; overflow-wrap: anywhere; }
  .la-pick b { font-size: 14px; }
  .la-chip { flex: none; padding: 1px 8px; border-radius: 999px; font: 700 11.5px/19px var(--body); color: var(--gold-ink); background: var(--gold); }
  .la-list { list-style: none; margin: 0; padding: 2px 13px; max-height: 142px; overflow: auto; font-size: 13px; border-radius: 12px; background: var(--cave); }
  .la-list :global(li) { padding: 5px 0; border-top: 1px solid var(--seam); overflow-wrap: anywhere; }
  .la-list :global(li:first-child) { border-top: 0; }
  .la-list :global(li.muted), .la-list :global(.muted) { color: var(--dust); }
  .la-list :global(li.warn) { color: var(--warn); }
  .la-note { font-size: 13.5px; line-height: 1.55; }
  .la-said { color: var(--warn); font-size: 13.5px; line-height: 1.5; overflow-wrap: anywhere; }
  .la-more summary { cursor: pointer; font-size: 13.5px; font-weight: 700; }
  .la-fields { display: grid; grid-template-columns: repeat(auto-fit, minmax(230px, 1fr)); gap: 10px 14px; padding: 12px 0 4px; }
  .la-fields label { display: flex; flex-direction: column; gap: 4px; font-size: 12.5px; font-weight: 700; color: var(--dust); }
</style>
