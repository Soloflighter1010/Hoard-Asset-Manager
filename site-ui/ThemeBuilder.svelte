<script>
  // The theme builder (theme-builder.html, mounted by site-ui/theme-builder.js): a theme's colours to change, a picture
  // of Hoard drawn in them as you go, the checks Hoard's own themes pass, and the theme saved as a file to import in
  // Hoard. The sums are theme-core.js's (HoardThemeCore), the rules and Hoard's own themes theme-presets.js's, both
  // from hoard/themes.py, and a short link theme-link.js's (HoardThemeLink: its one request, to Hoard's share server).
  // Nothing else leaves the page: what you make is kept in this browser (localStorage) until you start another.
  // Everything shown from a theme (its name, a file's words) is shown as text, never as markup.
  import { onMount } from "svelte";
  import ThemePreview from "./ThemePreview.svelte";
  import { LANG, shareable, tr } from "./say.js";

  const C = window.HoardThemeCore, R = C.rules, L = window.HoardThemeLink;
  const DRAFT = "hoard-theme-builder";

  // What each colour is for, as Settings' style guide says it (hoard/server.py's TOKEN_USES), and the groups shown
  const INFO = {
    cave: ["The page", "Behind everything"], ledge: ["Panels", "Panels, bars, and the ground under tiles"],
    stone: ["Hover", "What the pointer's over, and boxes in panels"], seam: ["Lines", "Lines and edges"],
    bone: ["Text", "Words, everywhere"], dust: ["Quieter text", "Hints, counts and second lines"],
    gold: ["Accent", "Yours, or do this: buttons, ticks, the chosen tab"], "gold-ink": ["Text on the accent", "Words on accent buttons"],
    "gold-text": ["Accent as text", "Links, and the chosen tab's name"], warn: ["Problems", "What went wrong, and updates"],
    booth: ["Booth", "Its tiles' band and its dot"], gumroad: ["Gumroad", "Its tiles' band and its dot"],
    jinxxy: ["Jinxxy", "Its tiles' band and its dot"], payhip: ["Payhip", "Its tiles' band and its dot"],
    itch: ["itch.io", "Its tiles' band and its dot"], local: ["Local", "Your own packages"],
    "ph-l": ["Lightness", "Of a picture's stand-in, before it loads"], "ph-s": ["Colour", "How colourful a stand-in is"]
  };
  const GROUPS = [["The page", ["cave", "ledge", "stone", "seam"]], ["Words", ["bone", "dust"]],
                  ["The accent", ["gold", "gold-ink", "gold-text"]], ["Problems", ["warn"]], ["Stores", R.stores],
                  ["Pictures not loaded yet", R.percents]];
  const SHORT = { cave: "the page", ledge: "panels", stone: "hover", gold: "the accent" };
  const SCREENS = [["library", "Library"], ["details", "A product"], ["downloads", "Downloads"], ["settings", "Settings"]];
  const PRESETS = R.groups.map(g => ({ name: g.name, themes: R.themes.filter(x => x.group === g.id) }));
  const name = k => tr((INFO[k] || [k])[0]);   // a colour's name, as the page says it
  // a colour a check is on, in a few words
  const onWhat = k => tr(SHORT[k] || (INFO[k] || [k])[0].toLowerCase());

  // ---- what's being made, and going back
  let theme = $state(null), mode = $state("dark"), screen = $state("library"), both = $state(false);
  let past = $state([]), ahead = $state([]), editing = false;
  let note = $state({ text: "", bad: false });
  let wear = $state((() => { try { return localStorage.getItem(DRAFT + "-wear") !== "off"; } catch (e) { return true; } })());
  let preset = $state(PRESETS.flatMap(g => g.themes)[0]?.id || "hoard");
  let genAccent = $state("#3fb8af"), genTint = $state("#1f3a44"), genDepth = $state(55);
  let typing = $state(null), typed = $state(""), invalid = $state({});   // the colour code being typed, and those that aren't one
  let lit = $state(""), over = $state(false);
  const rowEls = {}, pickEls = {};
  let fileInput = $state(), nameBox = $state();   // (drawn once the first theme is had)

  // the theme as it is now, to go back to
  const snapshot = () => JSON.stringify(theme);
  // Keep how the theme is now, so Undo can bring it back (once for each change, not for each step of a drag).
  function before() {
    if (editing) return;
    past.push(snapshot());
    if (past.length > 100) past.shift();
    ahead = [];
  }
  // Undo (back) or Redo
  function undo(back) {
    const from = back ? past : ahead, to = back ? ahead : past;
    if (!from.length) return;
    to.push(snapshot());
    theme = JSON.parse(from.pop());
    editing = false;
  }
  // A box's words being changed: kept for Undo once, as they were before.
  function changing() { before(); editing = true; }
  // Done changing a box's words.
  function changed() { editing = false; }
  // Change one colour of the mode being changed.
  function set(k, value) {
    theme[mode][k] = R.percents.includes(k) ? value : C.hex(value);
  }
  // A colour's code, typed: put on once it's a colour.
  function typedCode(k, value) {
    typing = k; typed = value;
    const h = C.hex(value.startsWith("#") ? value : "#" + value);
    invalid[k] = !h;
    if (h && h !== theme[mode][k]) { before(); editing = true; set(k, h); }
  }
  // Done typing a colour's code: it shows the colour as it is.
  function codeDone(k) { typing = null; editing = false; invalid[k] = false; }

  // ---- the checks
  const checks = $derived(theme ? C.checks(theme, mode).sort((a, b) => a.ok - b.ok) : []);
  const found = $derived(theme ? C.problems(theme) : []);
  const summary = $derived.by(() => {
    if (!found.length) return "Every check passes, in dark and in light.";
    const dark = found.filter(p => p.mode === "dark").length;
    return `${found.length} ${found.length === 1 ? "check doesn't" : "checks don't"} pass: ${dark} in dark, ${found.length - dark} in light.`;
  });
  // A contrast's number, as the page's language writes it (4.5, 4,5).
  const ratio = n => new Intl.NumberFormat(LANG, { minimumFractionDigits: Number.isInteger(n) ? 0 : 1, maximumFractionDigits: 1 }).format(n);
  // What a check is, in words.
  function describe(c) {
    if (c.like) return tr("{0} isn't taken for the accent", name(c.colour));
    if (R.stores.includes(c.colour)) return tr("{0} shows on the page", name(c.colour));
    if (c.colour === "gold" && c.needs === 3) return tr("The accent stands out on {0}", onWhat(c.on));
    return tr("{0} on {1}", name(c.colour), onWhat(c.on));
  }
  // What a check's pair of colours looks like, beside it.
  function pairLook(c) {
    const t = theme[mode];
    return c.like ? `background: linear-gradient(90deg, ${t[c.colour]} 50%, ${t.gold} 50%)` : `background: ${t[c.on]}; color: ${t[c.colour]}`;
  }
  // A colour's own line: what it doesn't pass, in the mode being changed ("" when it passes).
  function badOf(k) {
    const bad = checks.find(c => !c.ok && c.colour === k);
    return !bad ? "" : " · " + (bad.like ? tr("too like the accent") : tr("{0}:1 on {1}, needs {2}", ratio(bad.ratio), onWhat(bad.on), ratio(bad.needs)));
  }
  // Point at one colour's row: scrolled to, lit for a moment, its picker ready.
  function light(k) {
    const row = rowEls[k];
    if (!row) return;
    row.scrollIntoView({ block: "center", behavior: matchMedia("(prefers-reduced-motion: reduce)").matches ? "auto" : "smooth" });
    lit = k;
    setTimeout(() => { if (lit === k) lit = ""; }, 1600);
    pickEls[k].focus({ preventScroll: true });
  }

  // ---- kept, and worn
  // What you're making, kept in this browser as you go.
  $effect(() => {
    if (!theme) return;
    const t = $state.snapshot(theme);
    try { localStorage.setItem(DRAFT, C.fileText({ ...t, name: t.name || tr("My theme") })); } catch (e) { /* (a browser that keeps nothing) */ }
  });
  // Hoard's website in the theme (site-theme.js), while Show Hoard's website in it is on: this page in the mode being
  // changed, and every other page of the site in your computer's, until it's taken off.
  $effect(() => {
    const site = window.HoardSiteTheme;
    if (!site || !theme) return;
    const t = $state.snapshot(theme);
    if (wear) site.wear({ name: t.name || "your theme", dark: t.dark, light: t.light }, mode, true);
    else site.wear(null, null, false);
  });
  // a line under Save it and Open one
  function say(text, bad) { note = { text, bad: !!bad }; }
  // Show Hoard's website in it, turned on or off: remembered, and said.
  function wearChanged() {
    try { localStorage.setItem(DRAFT + "-wear", wear ? "on" : "off"); } catch (err) { /* (this visit alone) */ }
    say(wear ? "Hoard's website is in your theme: look round it, and take it off from the note at the bottom of any page."
             : "Hoard's website is back in Hoard's own colours.");
  }

  // ---- starting points
  // a new theme to change, after keeping the old for Undo
  function start(next, said) {
    if (theme) before();
    theme = next;
    editing = false;
    if (said) say(said);
  }
  // Start from it: one of Hoard's themes
  function fromPreset() {
    const t = C.preset(preset);
    t.name = tr("My {0}", t.name).slice(0, R.lengths.name);
    start(t, tr("Started from {0}.", tr(R.themes.find(x => x.id === preset).name)) + (past.length ? " Undo brings back what you had." : ""));
  }
  // Make it, or Surprise me
  function make(surprise) {
    if (surprise) {
      const r = (a, b) => a + Math.random() * (b - a), hue = r(0, 360);   // a random number between a and b
      genAccent = C.fromHsl(hue, r(60, 95), r(50, 64)).toLowerCase();
      genTint = C.fromHsl(Math.random() < .5 ? hue + r(150, 210) : hue + r(-30, 30), r(15, 45), r(20, 45)).toLowerCase();
      genDepth = Math.round(r(20, 90));
    }
    const t = C.generate({ accent: genAccent, tint: genTint, depth: +genDepth,
                           name: theme && theme.name || tr("My theme"), mood: theme && theme.mood || "", shapes: theme ? theme.shapes : "rounded" });
    t.author = theme ? theme.author : "";
    start(t, "Made from your colours: every check passes." + (past.length ? " Undo brings back what you had." : ""));
  }
  // Make the other mode from this one: the same colours, turned round.
  function flipIt() {
    before();
    C.flip(theme, mode);
    mode = mode === "dark" ? "light" : "dark";
    say((mode === "dark" ? "Made dark from light" : "Made light from dark") + ": the same colours, turned round. Change anything after.");
  }
  // Fix them for me
  function fixIt() {
    before();
    const { moved } = C.fix(theme);
    say(moved ? moved === 1 ? "Moved a colour until every check passes." : `Moved ${moved} colours until every check passes.` : "Nothing to fix.");
  }

  // ---- saving and opening
  // The theme file's text, or null (said why) when it can't be saved.
  function fileOrSay() {
    if (!theme.name.trim()) { say("Give your theme a name first.", true); nameBox.focus(); return null; }
    const text = C.fileText($state.snapshot(theme));
    try { C.read(text); } catch (e) { say(e.message, true); return null; }
    return text;
  }
  // Save theme file
  function save() {
    const text = fileOrSay();
    if (!text) return;
    const a = document.createElement("a");
    a.href = URL.createObjectURL(new Blob([text], { type: "application/json" }));
    a.download = C.fileName(theme);
    document.body.append(a);
    a.click();
    setTimeout(() => { URL.revokeObjectURL(a.href); a.remove(); }, 10000);
    const n = found.length;
    say(`Saved ${a.download}. Import it in Hoard: Settings › Appearance › Import a theme...` +
        (n ? ` Hoard will say ${n === 1 ? "one check doesn't" : n + " checks don't"} pass.` : ""));
  }
  // Copy a link that's still being made (a short link): asked for in the click itself, where the browser can wait
  // for it (ClipboardItem: Safari copies nothing asked for after a wait), else once it's made.
  async function copyWhenMade(made) {
    try {
      if (window.ClipboardItem && navigator.clipboard && navigator.clipboard.write) {
        await navigator.clipboard.write([new ClipboardItem({ "text/plain": made.then(m => new Blob([m.url], { type: "text/plain" })) })]);
        const m = await made;
        history.replaceState(null, "", m.url);
        say(m.said);
        return;
      }
    } catch (e) { /* (not copied that way: as below) */ }
    const m = await made;
    history.replaceState(null, "", m.url);
    copy(m.url, m.said);
  }
  // copy text, saying so
  async function copy(text, said) {
    try { await navigator.clipboard.writeText(text); say(said); }
    catch (e) { say("Your browser didn't let the page copy. Save the theme file instead.", true); }
  }
  let short = null;   // [a theme's link code, its short link's part], so asking again for the same theme gives the same link
  // Copy a link to it: a short link (theme-link.js), else the long one with the theme in it
  function link() {
    if (!fileOrSay()) return;
    const code = C.toLink($state.snapshot(theme)), page = shareable(location.href.split("#")[0]);
    say("Making a short link...");
    const made = (short && short[0] === code ? Promise.resolve(short[1]) : L.make(code).then(s => { short = [code, s]; return s; }))
      .then(s => ({ url: page + "#t=" + s, said: "Copied a short link to your theme: whoever opens it in the next year sees it here, and can save it. Hoard's share server keeps it locked, so only the link opens it." }),
            () => ({ url: page + "#theme=" + code, said: "Hoard's share server couldn't keep it, so this link holds the whole theme. It works just the same." }));
    copyWhenMade(made);
  }
  // open a theme file's text
  function open(text, from) {
    try {
      const { theme: t, unknown } = C.read(text);
      start(t, `Opened ${from}.` + (unknown.length ? ` Left out what Hoard doesn't know: ${unknown.join(", ")}.` : ""));
    } catch (e) { say(e instanceof C.ThemeError ? e.message : "That isn't a theme file.", true); }
  }
  // open a theme file chosen or dropped
  async function openFile(file) {
    if (!file) return;
    if (file.size > R.max_file) { say("That's too large to be a theme. A theme file is a few kilobytes.", true); return; }
    try { open(await file.text(), `“${file.name}”`); } catch (e) { say("That file couldn't be read.", true); }
  }
  // Ctrl+Z and Ctrl+Y (or Cmd), but not while typing in a box
  function onKeys(e) {
    if (!(e.ctrlKey || e.metaKey) || e.target.matches('input[type="text"], select')) return;
    const k = e.key.toLowerCase();
    if (k === "z" && !e.shiftKey) { e.preventDefault(); undo(true); }
    else if (k === "y" || (k === "z" && e.shiftKey)) { e.preventDefault(); undo(false); }
  }

  // ---- the first theme: a link's, else what you were making, else one made from Hoard's own (noLink: not the link's)
  function first(noLink) {
    const m = !noLink && /^#theme=([A-Za-z0-9_-]+)$/.exec(location.hash);
    if (m) {
      try { return [C.fromLink(m[1]), "Opened the theme in this link."]; }
      catch (e) { return [null, "That link doesn't hold a theme, so here's Hoard's own to start from."]; }
    }
    try {
      const kept = localStorage.getItem(DRAFT);
      if (kept) return [C.read(kept).theme, "Here's what you were making. Start from something else above."];
    } catch (e) { /* (nothing kept, or nothing that reads: start afresh) */ }
    return [null, ""];
  }
  // The page is shown once its first theme is had: a short link's comes from Hoard's share server first
  // (theme-link.js), so what you were making isn't put aside for Hoard's own while it comes, nor changed under you.
  onMount(async () => {
    let [t, said] = first(/^#t=/.test(location.hash)), bad = false;
    if (/^#t=/.test(location.hash)) {
      const got = await L.open(location.hash.slice(3));
      let linked = null;
      try { linked = got.code ? C.fromLink(got.code) : null; } catch (e) { /* (said below) */ }
      if (linked) [t, said] = [linked, "Opened the theme in this link."];
      else [said, bad] = [tr(got.why || "That link doesn't hold a theme.") + (t ? " Here's what you were making." : " Here's Hoard's own to start from."), true];
    }
    if (!t) { t = C.preset("hoard"); t.name = tr("My theme"); t.mood = ""; }
    mode = matchMedia("(prefers-color-scheme: light)").matches ? "light" : "dark";
    theme = t;
    if (said) say(said, bad);
  });
</script>

<svelte:document onkeydown={onKeys} />

<div class="tb-app" id="builder" hidden={!theme}>
  {#if theme}
    <!-- What to start from, the theme's own words, and the colours -->
    <section class="tb-panel tb-controls" aria-labelledby="tb-start-h">
      <h2 id="tb-start-h" class="tb-h">Start from</h2>
      <div class="tb-row">
        <label class="tb-field">One of Hoard's themes
          <select id="tbPreset" bind:value={preset}>
            {#each PRESETS as g}<optgroup label={tr(g.name)}>{#each g.themes as t}<option value={t.id}>{t.name}</option>{/each}</optgroup>{/each}
          </select></label>
        <button class="ghost" id="tbUsePreset" type="button" onclick={fromPreset}>Start from it</button>
      </div>
      <details class="tb-gen" id="tbGen">
        <summary>Or make one from a colour</summary>
        <div class="tb-row tb-gen-row">
          <label class="tb-field tb-swatch-field">Accent <input type="color" id="tbGenAccent" bind:value={genAccent}></label>
          <label class="tb-field tb-swatch-field">Tint for the page <input type="color" id="tbGenTint" bind:value={genTint}></label>
          <label class="tb-field tb-range">How dark by night <input type="range" id="tbGenDepth" min="0" max="100" bind:value={genDepth}></label>
        </div>
        <div class="tb-row">
          <button class="primary" id="tbGenerate" type="button" onclick={() => make(false)}>Make it</button>
          <button class="ghost" id="tbSurprise" type="button" onclick={() => make(true)}>Surprise me</button>
        </div>
        <p class="tb-hint">Every check below passes in what it makes. Change anything after.</p>
      </details>

      <h2 class="tb-h">About it</h2>
      <label class="tb-field">Name <input type="text" id="tbName" maxlength="40" autocomplete="off" spellcheck="false"
        value={theme.name} bind:this={nameBox} onfocus={changing} onblur={changed} oninput={e => { theme.name = e.currentTarget.value; }}></label>
      <label class="tb-field">A line about it <input type="text" id="tbMood" maxlength="160" autocomplete="off"
        value={theme.mood || ""} onfocus={changing} onblur={changed} oninput={e => { theme.mood = e.currentTarget.value; }}></label>
      <label class="tb-field">Made by (shown in Hoard; leave it empty if you like) <input type="text" id="tbAuthor" maxlength="60" autocomplete="off"
        value={theme.author || ""} onfocus={changing} onblur={changed} oninput={e => { theme.author = e.currentTarget.value; }}></label>
      <fieldset class="tb-corners">
        <legend>Shapes</legend>
        <label><input type="radio" name="tbShapes" value="rounded" checked={theme.shapes === "rounded"}
                      onchange={() => { before(); theme.shapes = "rounded"; }}> Rounded</label>
        <label><input type="radio" name="tbShapes" value="cut" checked={theme.shapes === "cut"}
                      onchange={() => { before(); theme.shapes = "cut"; }}> Cut, as Neon Circuit and Redline have</label>
        <label><input type="radio" name="tbShapes" value="drips" checked={theme.shapes === "drips"}
                      onchange={() => { before(); theme.shapes = "drips"; }}> Drips and skulls, as Catacomb has</label>
        <label><input type="radio" name="tbShapes" value="paws" checked={theme.shapes === "paws"}
                      onchange={() => { before(); theme.shapes = "paws"; }}> Lace, ears and paws, as Paws and Bows has</label>
        {#if theme.shapes === "drips" || theme.shapes === "paws"}<p class="tb-hint">For Hoard 6.0.0 beta 8 and later: an older one won't take a theme with these.</p>{/if}
      </fieldset>

      <div class="tb-modehead">
        <h2 class="tb-h">Colours</h2>
        <div class="tb-seg" role="radiogroup" aria-label="Which colours you're changing">
          <button type="button" role="radio" aria-checked={mode === "dark"} data-mode="dark" onclick={() => { mode = "dark"; }}>Dark</button>
          <button type="button" role="radio" aria-checked={mode === "light"} data-mode="light" onclick={() => { mode = "light"; }}>Light</button>
        </div>
      </div>
      <p class="tb-hint">Each theme has a dark version and a light one: Hoard shows whichever your computer, or
        <b>Light or Dark</b> in Settings, asks for. <button class="tb-link" id="tbFlip" type="button" onclick={flipIt}>{mode === "dark" ? "Make light from dark" : "Make dark from light"}</button></p>
      <div id="tbColours" class="tb-colours">
        {#each GROUPS as [title, keys]}
          <p class="tb-group">{title}</p>
          {#each keys as k (k)}
            {#if R.percents.includes(k)}
              <!-- a percentage's row: a slider -->
              <div class="tb-pct" class:lit={lit === k} bind:this={rowEls[k]}>
                <label for="tbc-{k}">{(INFO[k][0] + ": " + INFO[k][1].toLowerCase())}</label>
                <input type="range" min="0" max="100" id="tbc-{k}" value={parseInt(theme[mode][k], 10)} bind:this={pickEls[k]}
                       oninput={e => { before(); editing = true; set(k, e.currentTarget.value + "%"); }} onchange={() => { editing = false; }}>
                <output>{theme[mode][k]}</output>
              </div>
            {:else}
              <!-- one colour's row: picker, code and what it's for -->
              <div class="tb-colour" class:lit={lit === k} data-key={k} bind:this={rowEls[k]}>
                <input type="color" id="tbc-{k}" value={theme[mode][k].toLowerCase()} bind:this={pickEls[k]}
                       oninput={e => { before(); editing = true; set(k, e.currentTarget.value); }} onchange={() => { editing = false; }}>
                <label for="tbc-{k}">{name(k)}</label>
                <input type="text" class="tb-code" maxlength="7" spellcheck="false" aria-label={tr("{0}: colour code", name(k))}
                       aria-invalid={invalid[k] ? "true" : "false"} value={typing === k ? typed : theme[mode][k]}
                       oninput={e => typedCode(k, e.currentTarget.value)} onblur={() => codeDone(k)}>
                <small>{INFO[k][1]}{#if badOf(k)}<span class="tb-bad">{badOf(k)}</span>{/if}</small>
              </div>
            {/if}
          {/each}
        {/each}
      </div>
      <div class="tb-row tb-undo">
        <button class="ghost" id="tbUndo" type="button" disabled={!past.length} onclick={() => undo(true)}>Undo</button>
        <button class="ghost" id="tbRedo" type="button" disabled={!ahead.length} onclick={() => undo(false)}>Redo</button>
      </div>
    </section>

    <!-- Hoard in it -->
    <section class="tb-panel tb-look" aria-labelledby="tb-look-h">
      <div class="tb-lookhead">
        <h2 id="tb-look-h" class="tb-h">Hoard in it</h2>
        <div class="tb-seg tb-screens" role="radiogroup" aria-label="Which part of Hoard">
          {#each SCREENS as [s, label]}
            <button type="button" role="radio" aria-checked={screen === s} data-screen={s} onclick={() => { screen = s; }}>{label}</button>
          {/each}
        </div>
        <label class="tb-check"><input type="checkbox" id="tbBoth" bind:checked={both}> Dark and light side by side</label>
        <label class="tb-check"><input type="checkbox" id="tbWear" bind:checked={wear} onchange={wearChanged}> Show Hoard's website in it</label>
      </div>
      <div class="tb-previews" class:both id="tbPreviews">
        {#each both ? ["dark", "light"] : [mode] as m (m)}
          <figure class="pv-shot">
            {#if both}<figcaption class="pv-modename">{m === "dark" ? "Dark" : "Light"}</figcaption>{/if}
            <ThemePreview colours={theme[m]} mode={m} {screen} shapes={theme.shapes} />
          </figure>
        {/each}
      </div>
      <p class="tb-hint">A picture of Hoard drawn in your colours: the products in it are made up. With <b>Show
        Hoard's website in it</b> on, this page and every page of the site are in your theme too, so you can look
        round the site in it; a note at the bottom of each page takes it off.</p>
    </section>

    <!-- The checks, and saving -->
    <section class="tb-panel tb-side" aria-labelledby="tb-checks-h">
      <h2 id="tb-checks-h" class="tb-h">Checks</h2>
      <p class="tb-summary" class:ok={!found.length} id="tbSummary" aria-live="polite">{summary}</p>
      <div class="tb-row">
        <button class="ghost" id="tbFix" type="button" disabled={!found.length} onclick={fixIt}>Fix them for me</button>
      </div>
      <p class="tb-hint">The checks Hoard's own themes pass: text 4.5:1 on what it's on, the accent 3:1, and each
        store's colour 3:1 on the page and not taken for the accent. Hoard imports a theme that misses some, and says
        so. Fixing moves only text, lines and store colours, never the backgrounds you chose.</p>
      <ul class="tb-checks" id="tbChecks">
        {#each checks as c}
          <li class={c.ok ? "ok" : "no"}><button type="button" title="Show this colour" onclick={() => light(c.colour)}><span
            class="pair" aria-hidden="true" style={pairLook(c)}>{c.like ? "" : R.stores.includes(c.colour) || (c.colour === "gold" && c.needs === 3) ? "■" : "Aa"}</span><span
            class="what">{describe(c)}</span><span class="num">{c.like ? (c.ok ? "apart" : "too close") : tr("{0}:1 of {1}", ratio(+c.ratio.toFixed(1)), ratio(c.needs))}</span><span
            class="mark" aria-label={c.ok ? "passes" : "doesn't pass"}>{c.ok ? "✓" : "✕"}</span></button></li>
        {/each}
      </ul>

      <h2 class="tb-h">Save it</h2>
      <div class="tb-row tb-save">
        <button class="primary" id="tbSave" type="button" onclick={save}>Save theme file</button>
        <button class="ghost" id="tbCopy" type="button" onclick={() => { const t = fileOrSay(); if (t) copy(t, "Copied the theme file's text."); }}>Copy as text</button>
        <button class="ghost" id="tbLink" type="button" onclick={link}>Copy a link to it</button>
      </div>
      <ol class="tb-steps">
        <li>Press <b>Save theme file</b>: your browser saves a <code>.hoardtheme</code> file.</li>
        <li>In Hoard, open <b>Settings</b> › <b>Appearance</b> and press <b>Import a theme...</b></li>
        <li>Choose the file. Your theme is in the <b>Yours</b> tab, chosen. Import it again after changing it here,
          and it's updated.</li>
      </ol>
      <h2 class="tb-h">Open one</h2>
      <!-- svelte-ignore a11y_no_static_element_interactions -->
      <div class="tb-drop" class:over id="tbDrop"
           ondragenter={e => { e.preventDefault(); over = true; }} ondragover={e => { e.preventDefault(); over = true; }}
           ondragleave={() => { over = false; }} ondrop={e => { e.preventDefault(); over = false; openFile(e.dataTransfer.files[0]); }}>
        <p>Drop a theme file here, or</p>
        <button class="ghost" id="tbOpen" type="button" onclick={() => fileInput.click()}>Open a theme file</button>
        <input type="file" id="tbFile" accept=".hoardtheme,.json,application/json" hidden bind:this={fileInput}
               onchange={e => { openFile(e.currentTarget.files[0]); e.currentTarget.value = ""; }}>
        <p class="tb-hint">In Hoard, <b>Save this theme as a file</b> saves any theme, Hoard's own too, to start from.</p>
      </div>
      <p class="tb-note" class:bad={note.bad} id="tbNote" role="status" aria-live="polite">{note.text}</p>
    </section>
  {/if}
</div>
