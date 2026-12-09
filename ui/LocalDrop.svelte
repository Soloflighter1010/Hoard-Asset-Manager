<script>
  // Issue #456: files dropped on Hoard's window from a file manager (File Explorer, Finder, Files...), offered to Local
  // in one of Hoard's pop-ups (ui/localdrop.js opens it). Each file is a product of its own: its name (the file's,
  // without its ending, to start with) and, if you like, its page on a store; who made them and a note go with all
  // of them. Add to Local sends each file in, a part at a time, showing how far it's got, then has Hoard add them (a
  // task). Nothing is added until then. Closing the window (Cancel, the X, Esc) while they're being sent stops it,
  // and what was sent of them is deleted. The files you dropped are never changed: Hoard keeps its own copy.
  import { untrack } from "svelte";
  import Icon from "./Icon.svelte";

  let { files, tr, post, size, finish, busy = () => {} } = $props();

  const PART = 4 * 1024 * 1024;   // bytes sent at once (hoard/dropped.py's PART)
  // A file's name without its ending: what its product is called unless you call it something else.
  const stem = name => { const i = name.lastIndexOf("."); return i > 0 ? name.slice(0, i) : name; };
  // (the files dropped, once: the window is opened for them, and closed for the next drop)
  let rows = $state(untrack(() => files.map((file, id) => ({ id, file, name: stem(file.name), link: "", token: "", sent: 0, going: false }))));
  let creator = $state(""), note = $state(""), sending = $state(false), said = $state(""), wrongLink = $state(-1);
  let stopped = false, adding = null;   // (adding: the request to add them, once it's on its way)
  const tokens = [];   // every file Hoard was asked to take in: deleted there if the window closes before they're added

  const total = $derived(rows.reduce((n, r) => n + r.file.size, 0));
  const sentSoFar = $derived(rows.reduce((n, r) => n + r.sent, 0));

  // A part of a file as base64 (how every request to Hoard carries what it sends: JSON).
  function base64(blob) {
    return new Promise((ok, fail) => {
      const reader = new FileReader();
      reader.onload = () => ok(String(reader.result).split(",", 2)[1] || "");
      reader.onerror = () => fail(reader.error);
      reader.readAsDataURL(blob);
    });
  }
  // Send one file in, unless it's in already. False when the window closed meanwhile; throws what went wrong.
  async function send(row) {
    if (row.token && row.sent === row.file.size) return true;
    row.going = true;
    const r = await post("/api/local/drop", { action: "start", name: row.file.name, size: row.file.size });
    if (!r.ok) throw new Error(r.data.error || tr("{0} couldn't be sent to Hoard.", row.file.name));
    row.token = r.data.token; row.sent = 0;
    tokens.push(row.token);
    for (let at = 0; at < row.file.size; at += PART) {
      if (stopped) return false;
      let data;
      try { data = await base64(row.file.slice(at, at + PART)); }
      catch (e) { throw new Error(tr("{0} couldn't be read. It may have been moved or deleted.", row.file.name)); }
      if (stopped) return false;
      const p = await post("/api/local/drop", { action: "part", token: row.token, at, data });
      if (!p.ok) throw new Error(p.data.error || tr("{0} couldn't be sent to Hoard.", row.file.name));
      row.sent = p.data.got;
    }
    return true;
  }
  // Add to Local: each file sent in, then all of them added, each with its name and page. A link that isn't a
  // store's product page is said, on its row, and nothing is added until it's put right (the files stay sent in).
  export async function go() {
    if (sending || !rows.length) return;
    sending = true; said = ""; wrongLink = -1; busy(true);
    try {
      for (const row of rows) if (!await send(row)) return;
      adding = post("/api/local/drop", { action: "add", files: rows.map(row => ({
        token: row.token, name: row.name.trim(), link: row.link.trim(), creator: creator.trim(), note: note.trim() })) });
      const r = await adding;
      adding = null;
      if (!r.ok) {
        said = r.data.error || tr("That didn't work.");
        if (r.data.link) wrongLink = rows.findIndex(row => row.link.trim().slice(0, 200) === r.data.link);
        else for (const row of rows) { row.token = ""; row.sent = 0; }   // (taken in vain: sent again next time)
        return;
      }
      tokens.length = 0;   // (Hoard's now, to add)
      finish(r);
    } catch (e) {
      said = e.message || tr("That didn't work.");
    } finally {
      sending = false; busy(false);
      for (const row of rows) row.going = false;
    }
  }
  // The window closed: stop sending, and have Hoard delete what was sent of files it won't add. Closed while they
  // were already being added, they're added all the same: resolves with Hoard's answer then, else null.
  export async function settle() {
    stopped = true;
    const r = adding && await adding;
    if (r && r.ok) return r;
    if (tokens.length) post("/api/local/drop", { action: "cancel", tokens: [...tokens] });
    return null;
  }
  // Enter in a box: Add to Local (not while an input method is putting a word together).
  function enter(e) {
    if (e.key === "Enter" && !e.isComposing && e.keyCode !== 229) { e.preventDefault(); go(); }
  }
</script>

<div class="ld">
  <ul class="ld-files">
    {#each rows as row, i (row.id)}
      <li class="ld-file" data-file={row.file.name}>
        <div class="ld-top">
          <span class="ld-ic"><Icon name="package" size={18} /></span>
          <span class="ld-fname" translate="no">{row.file.name}</span>
          <span class="ld-size">{size(row.file.size)}</span>
          {#if rows.length > 1 && !sending}
            <button type="button" class="ld-x" aria-label={tr("Leave out {0}", row.file.name)}
                    onclick={() => { rows = rows.filter(r => r !== row); }}><Icon name="x" size={16} /></button>
          {/if}
        </div>
        <div class="ld-fields">
          <label class="ld-field"><span>{tr("Name")}</span>
            <input class="ld-name" bind:value={row.name} maxlength="300" disabled={sending} onkeydown={enter}></label>
          <label class="ld-field"><span>{tr("Its page on a store (optional)")}</span>
            <input class="ld-link" type="url" bind:value={row.link} maxlength="2000" placeholder="https://booth.pm/..."
                   disabled={sending} aria-invalid={wrongLink === i || undefined} onkeydown={enter}></label>
        </div>
        {#if row.going || row.token}
          <progress class="ld-bar" max={row.file.size || 1} value={row.file.size ? row.sent : 1}
                    aria-label={tr("Sending {0} to Hoard", row.file.name)}></progress>
        {/if}
      </li>
    {/each}
  </ul>
  <div class="ld-fields ld-all">
    <label class="ld-field"><span>{tr(rows.length === 1 ? "Made by (optional)" : "Made by, for all of them (optional)")}</span>
      <input class="ld-creator" bind:value={creator} maxlength="200" placeholder={tr("You")} disabled={sending} onkeydown={enter}></label>
    <label class="ld-field"><span>{tr("Note (optional)")}</span>
      <input class="ld-note" bind:value={note} maxlength="300" disabled={sending} onkeydown={enter}></label>
  </div>
  <p class="ld-hint">{tr("Hoard keeps its own copy in Local. The files you dropped stay where they are.")}</p>
  {#if sending}<p class="ld-status" role="status">{tr("Sending them to Hoard: {0} of {1}", size(sentSoFar), size(total))}</p>{/if}
  {#if said}<p class="ld-said" role="alert">{said}</p>{/if}
</div>

<style>
  .ld { display: flex; flex-direction: column; gap: 12px; }
  .ld-files { list-style: none; margin: 0; padding: 0; display: flex; flex-direction: column; gap: 10px; }
  .ld-file { padding: 12px 14px; border-radius: 12px; background: var(--stone); box-shadow: inset 0 0 0 1px var(--ledge); }
  .ld-top { display: flex; align-items: center; gap: 10px; min-width: 0; }
  .ld-ic { flex: none; display: grid; place-items: center; width: 30px; height: 30px; border-radius: 9px; color: var(--gold);
    background: color-mix(in srgb, var(--gold) 14%, transparent); }
  .ld-fname { flex: 1; min-width: 0; font-weight: 700; overflow-wrap: anywhere; }
  .ld-size { flex: none; color: var(--dust); font-size: 13px; }
  .ld-x { flex: none; width: 30px; height: 30px; padding: 0; border: 0; border-radius: 8px; display: grid; place-items: center;
    background: none; color: var(--dust); cursor: pointer; }
  .ld-x:hover, .ld-x:focus-visible { color: var(--bone); background: var(--ledge); }
  .ld-fields { display: grid; grid-template-columns: repeat(auto-fit, minmax(220px, 1fr)); gap: 8px 12px; margin-top: 10px; }
  .ld-all { margin-top: 0; }
  .ld-field { display: flex; flex-direction: column; gap: 4px; min-width: 0; font-size: 12px; font-weight: 700; color: var(--dust); }
  .ld-field input { box-sizing: border-box; width: 100%; height: 40px; margin: 0; padding: 0 12px; border: 0; border-radius: 10px;
    font: 400 14px var(--body); color: var(--bone); background: var(--cave); box-shadow: inset 0 0 0 1px var(--ledge); }
  .ld-field input:focus { outline: none; box-shadow: inset 0 0 0 2px var(--gold); }
  .ld-field input[aria-invalid] { box-shadow: inset 0 0 0 2px var(--warn); }
  .ld-field input:disabled { opacity: .7; }
  .ld-bar { display: block; width: 100%; height: 6px; margin-top: 10px; accent-color: var(--gold); }
  .ld-hint, .ld-status { margin: 0; color: var(--dust); font-size: 13px; line-height: 1.5; }
  .ld-said { margin: 0; color: var(--warn); font-size: 13px; line-height: 1.5; overflow-wrap: anywhere; }
</style>
