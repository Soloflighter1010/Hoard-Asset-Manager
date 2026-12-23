<script>
  // The asset manifest maker in Hoard's window (ui/manifest.js opens it in a pop-up): an asset-manifest.json for a
  // folder, a product's or one you choose, made in steps and checked by Hoard as you type (hoard/api/manifest.py, the
  // same checks as everywhere else), then saved at the folder's top. It starts from the manifest already there, else
  // from the product's details. Everything shown is text: nothing typed or read from a file is ever taken as markup.
  import { onMount, untrack } from "svelte";

  let { start = {}, prefill = {}, api, ask, canPick = false, tr = s => s } = $props();

  const CATEGORIES = ["Avatar", "Clothing", "Accessory", "Hair", "Texture", "Shader", "Gimmick", "Script", "Tool",
                      "Animation", "World", "Other"];
  // Each store's own sites, to file a store link under its store (Hoard checks the page itself). Jinxxy's too: kept as
  // a link, never read (hoard/asset_manifest.py)
  const STORES = { booth: ["booth.pm"], gumroad: ["gumroad.com"], payhip: ["payhip.com"], itch: ["itch.io"], jinxxy: ["jinxxy.com"] };

  let target = $state(untrack(() => ({ ...start })));   // {folder} (a product's place) or {path} (a folder you chose)
  let pathText = $state(untrack(() => start.path || ""));
  let loaded = $state(null), loadError = $state("");
  let name = $state(""), creator = $state(""), id = $state(""), idTouched = $state(false), version = $state("");
  let category = $state(""), avatars = $state(""), needs = $state(""), links = $state(""), thumbnail = $state("");
  let chosen = $state(new Set());
  let problems = $state([]), checking = $state(false), said = $state(""), saving = $state(false);
  let existingNote = $state("");

  // A part of an asset_id: lower case letters, digits and -.
  const idPart = s => String(s || "").normalize("NFKD").replace(/[\u0300-\u036f]/g, "").toLowerCase()
    .replace(/[^a-z0-9]+/g, "-").replace(/^-+|-+$/g, "").slice(0, 63).replace(/-+$/, "");
  // The ID it gets while you haven't typed one: yours, then the asset's.
  const suggested = $derived(idPart(creator) && idPart(name) ? `${idPart(creator)}.${idPart(name)}` : "");
  // Lines of a box, each trimmed, empty ones left out.
  const lines = s => s.split(/\r?\n/).map(l => l.trim()).filter(Boolean);
  // The store a link is on, by its site ("" for none of them).
  function storeOf(url) {
    try {
      const host = new URL(url).hostname.replace(/\.$/, "").toLowerCase();
      return Object.keys(STORES).find(s => STORES[s].some(h => host === h || host.endsWith("." + h))) || "";
    } catch (e) { return ""; }
  }
  // The manifest as the fields say it, for Hoard to check and save.
  const manifest = $derived.by(() => {
    const m = { schema_version: 1, asset_id: (idTouched ? id : id || suggested).trim(), name: name.trim(),
                creator: creator.trim(), version: version.trim() };
    if (category) m.category = category;
    if (lines(avatars).length) m.compatible_avatars = lines(avatars);
    const byStore = {};
    for (const l of lines(links)) byStore[storeOf(l) || l] = l;   // (a link on no store is kept as is: Hoard says why)
    if (Object.keys(byStore).length) m.store_links = byStore;
    if (lines(needs).length) m.dependencies = lines(needs);
    if (thumbnail) m.thumbnail = thumbnail;
    m.files = loaded ? loaded.files.filter(f => chosen.has(f)) : [];
    return m;
  });
  const json = $derived(JSON.stringify(manifest, null, 2) + "\n");

  // Read the folder: its files and pictures, and the manifest already there, to start from.
  async function load() {
    loadError = ""; said = ""; loaded = null;
    const r = await api.open(target);
    if (!r.ok) { loadError = r.data.error || tr("That folder can't be read."); return; }
    loaded = r.data;
    const was = r.data.existing && r.data.existing.manifest;
    const m = was || {};
    name = m.name || prefill.name || r.data.name || "";
    creator = m.creator || prefill.creator || "";
    id = m.asset_id || ""; idTouched = !!m.asset_id;
    version = m.version || "";
    category = CATEGORIES.includes(m.category) ? m.category
      : CATEGORIES.find(c => c.toLowerCase() === String(prefill.category || "").toLowerCase()) || "";
    avatars = (m.compatible_avatars || []).join("\n");
    needs = (m.dependencies || []).join("\n");
    // (its page, when it has one on a store a manifest names)
    links = Object.values(m.store_links || {}).join("\n") || (storeOf(prefill.page || "") ? prefill.page : "");
    thumbnail = r.data.pictures.includes(m.thumbnail) ? m.thumbnail   // (else Hoard's picture of a download, else the first)
      : r.data.pictures.find(p => p.startsWith("_thumbnail.")) || r.data.pictures[0] || "";
    const listed = new Set(r.data.files);
    chosen = new Set(Array.isArray(m.files) && m.files.some(f => listed.has(f)) ? m.files.filter(f => listed.has(f)) : r.data.files);
    existingNote = !r.data.existing ? ""
      : r.data.existing.hoards ? tr("Hoard wrote the manifest here from its store page. Save it with your changes and it's yours: Hoard won't write over it.")
      : r.data.existing.problems.length ? tr("There's a manifest here that doesn't check out yet. Fix what's said below and save it.")
      : tr("There's a manifest here already. Saving replaces it, and you're asked first.");
  }

  // Check the manifest as you type (a moment after you stop), with the same checks Hoard reads one with.
  let timer = null, asked = 0;
  $effect(() => {
    const m = manifest;   // (read here: a change to any field checks again)
    if (!loaded) return;
    clearTimeout(timer);
    timer = setTimeout(async () => {
      const mine = ++asked;
      checking = true;
      const r = await api.check(target, m);
      if (mine !== asked) return;   // (another check started meanwhile)
      checking = false;
      problems = r.ok ? r.data.problems : [r.data.error || tr("Hoard couldn't check it.")];
    }, 300);
    return () => clearTimeout(timer);
  });

  // Save asset-manifest.json at the folder's top; asked first before replacing one that's yours or its creator's.
  async function save(replace = false) {
    saving = true; said = "";
    const r = await api.save(target, manifest, replace);
    saving = false;
    if (r.ok) { said = tr("Saved: {0}", r.data.path); existingNote = ""; return; }
    if (r.data.exists && !replace && await ask(tr("Replace the asset-manifest.json that's there? It was written by you or by the asset's creator."), tr("Replace it"))) {
      return save(true);
    }
    said = r.data.error || tr("It couldn't be saved.");
    if (r.data.problems) problems = r.data.problems;
  }
  // Copy the manifest's text.
  async function copy() {
    try { await navigator.clipboard.writeText(json); said = tr("Copied."); } catch (e) { said = tr("It couldn't be copied."); }
  }
  // Choose a folder with the system's picker, then read it.
  async function browse() {
    const picked = await api.pick();
    if (picked) { pathText = picked; useFolder(); }
  }
  // Read the folder typed or chosen.
  function useFolder() {
    target = { path: pathText.trim() };
    load();
  }
  // Tick every file, or none.
  function all(on) { chosen = new Set(on && loaded ? loaded.files : []); }
  // Tick or untick one file.
  function flip(f) { const next = new Set(chosen); next.has(f) ? next.delete(f) : next.add(f); chosen = next; }

  onMount(() => { if (target.folder || target.path) load(); });
</script>

<div class="mf-maker">
  {#if !start.folder}
    <h3>{tr("The folder your asset is in")}</h3>
    <p class="hint">{tr("The folder you ship, or the one you'll zip. Hoard reads its files' names, and writes nothing until you save.")}</p>
    <div class="field">
      <input id="mfmPath" bind:value={pathText} spellcheck="false" autocomplete="off" translate="no"
             placeholder="D:\Assets\Cyberpunk Jacket" aria-label={tr("The folder your asset is in")}
             onkeydown={e => { if (e.key === "Enter") useFolder(); }}>
      {#if canPick}<button type="button" class="ghost sm" onclick={browse}>{tr("Folder…")}</button>{/if}
      <button type="button" class="ghost sm" id="mfmRead" onclick={useFolder}>{tr("Read it")}</button>
    </div>
  {/if}
  {#if loadError}<p class="err" role="alert">{loadError}</p>{/if}

  {#if loaded}
    {#if start.folder}<p class="hint mf-where" translate="no">{loaded.path}</p>{/if}
    {#if existingNote}<p class="hint mf-existing">{existingNote}</p>{/if}

    <h3>{tr("What it is")}</h3>
    <div class="mf-grid">
      <label for="mfmName">{tr("Its name")}</label>
      <input id="mfmName" bind:value={name} maxlength="300" autocomplete="off">
      <label for="mfmCreator">{tr("Who made it")}</label>
      <input id="mfmCreator" bind:value={creator} maxlength="200" autocomplete="off">
      <label for="mfmId">{tr("Its ID")} <span class="hint">{tr("(the same in every version)")}</span></label>
      <input id="mfmId" bind:value={id} oninput={() => idTouched = true} placeholder={suggested} maxlength="120"
             spellcheck="false" autocomplete="off" translate="no">
      <label for="mfmVersion">{tr("This version")}</label>
      <input id="mfmVersion" bind:value={version} placeholder="2.4.0" maxlength="40" spellcheck="false" autocomplete="off">
      <label for="mfmCategory">{tr("What kind")}</label>
      <select id="mfmCategory" bind:value={category}>
        <option value="">{tr("(not said)")}</option>
        {#each CATEGORIES as c}<option value={c}>{tr(c)}</option>{/each}
      </select>
    </div>

    <h3>{tr("Who it's for, and what it needs")}</h3>
    <div class="mf-grid">
      <label for="mfmAvatars">{tr("Avatars it fits")} <span class="hint">{tr("(one a line)")}</span></label>
      <textarea id="mfmAvatars" bind:value={avatars} rows="3"></textarea>
      <label for="mfmNeeds">{tr("What it needs")} <span class="hint">{tr("(shaders, tools, other assets: one a line)")}</span></label>
      <textarea id="mfmNeeds" bind:value={needs} rows="2"></textarea>
      <label for="mfmLinks">{tr("Its pages on the stores")} <span class="hint">{tr("(public product pages, one a line)")}</span></label>
      <textarea id="mfmLinks" bind:value={links} rows="2" spellcheck="false"></textarea>
    </div>

    <h3>{tr("Its picture and files")}</h3>
    <div class="mf-grid">
      <label for="mfmThumb">{tr("Its picture")}</label>
      <select id="mfmThumb" bind:value={thumbnail}>
        <option value="">{tr("(none)")}</option>
        {#each loaded.pictures as p}<option value={p} translate="no">{p}</option>{/each}
      </select>
    </div>
    <p class="hint">{tr(chosen.size === 1 ? "1 of {1} files listed." : "{0} of {1} files listed.", chosen.size.toLocaleString(), loaded.files.length.toLocaleString())}
      <button type="button" class="linkish" onclick={() => all(true)}>{tr("All")}</button>
      <button type="button" class="linkish" onclick={() => all(false)}>{tr("None")}</button></p>
    <ul class="mf-files">
      {#each loaded.files as f}
        <li><label class="check"><input type="checkbox" checked={chosen.has(f)} onchange={() => flip(f)}> <span translate="no">{f}</span></label></li>
      {/each}
    </ul>
    {#if loaded.more}<p class="hint">{tr("And {0} more, which a manifest can't list (500 at most).", loaded.more.toLocaleString())}</p>{/if}

    <ul class="mf-problems" aria-live="polite">
      {#each problems as p}<li>{p}</li>{/each}
    </ul>
    {#if !problems.length && !checking}<p class="mf-ok">{tr("It checks out.")}</p>{/if}
    <details class="mf-json"><summary>{tr("See the file")}</summary><pre translate="no">{json}</pre></details>
    <div class="actions">
      <button type="button" class="primary" id="mfmSave" disabled={saving || checking || problems.length > 0} onclick={() => save()}>
        {tr("Save asset-manifest.json in this folder")}</button>
      <button type="button" class="ghost" onclick={copy}>{tr("Copy it")}</button>
    </div>
    {#if said}<p class="hint" role="status" translate="no">{said}</p>{/if}
  {/if}
</div>

<style>
  /* The dialog's own field look (Dialog.svelte's .hd-field), each label above its box, as the website's maker has it */
  .mf-maker { display: grid; gap: 6px; min-width: min(640px, 80vw); }
  .mf-maker h3 { margin: 14px 0 2px; }
  .mf-grid { display: grid; gap: 4px; }
  .mf-grid label { font-weight: 700; margin-top: 6px; }
  .mf-grid label .hint { font-weight: 400; }
  .mf-maker .field { display: flex; gap: 8px; align-items: center; }
  .mf-maker :is(input:not([type=checkbox]), textarea) { flex: 1; min-width: 0; width: 100%; box-sizing: border-box; margin: 0;
    border: 0; border-radius: var(--dlg-field-radius, 12px); background: var(--cave); color: var(--bone); font: inherit;
    font-size: 15px; box-shadow: inset 0 0 0 1px var(--seam); }
  .mf-maker input:not([type=checkbox]) { height: 44px; padding: 0 14px; }
  .mf-maker textarea { padding: 10px 14px; line-height: 1.5; resize: vertical; }
  .mf-maker :is(input, textarea):focus { outline: none; box-shadow: inset 0 0 0 2px var(--gold); }
  .mf-maker :is(input, textarea)::placeholder { color: var(--dust); }
  .mf-maker select { height: 44px; font-size: 15px; border-radius: var(--dlg-field-radius, 12px); width: 100%; }
  .mf-maker .field button { flex: none; height: 44px; }
  .mf-files { list-style: none; margin: 0; padding: 0; max-height: 180px; overflow: auto; font-size: 13px; }
  .mf-files li { padding: 2px 0; overflow-wrap: anywhere; }
  .mf-problems { margin: 6px 0 0; padding-left: 1.2em; color: var(--warn); display: grid; gap: 3px; }
  .mf-problems:empty { display: none; }
  .mf-ok { color: var(--ok, var(--gold)); margin: 6px 0 0; }
  .mf-json pre { max-height: 220px; overflow: auto; font-size: 12.5px; white-space: pre-wrap; overflow-wrap: anywhere; }
  .mf-where { overflow-wrap: anywhere; }
</style>
