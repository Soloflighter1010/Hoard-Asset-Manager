// The theme builder's page (theme-builder.html): a theme's colours to change, a picture of Hoard drawn in them as
// you go, the checks Hoard's own themes pass, and the theme saved as a file to import in Hoard. The sums are
// theme-core.js's (HoardThemeCore), the rules and Hoard's own themes theme-presets.js's, both from hoard/themes.py.
// Nothing leaves the page: what you make is kept in this browser (localStorage) until you start another. Everything
// shown from a theme (its name, a file's words) is set as text, never as markup.
(function () {
  "use strict";
  const C = window.HoardThemeCore, R = C.rules, L = window.HoardThemeLink;
  const $ = s => document.querySelector(s);   // one element of the page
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
  const name = k => (INFO[k] || [k])[0];   // a colour's name, as the page says it

  // ---- what's being made, and going back
  let theme = null, mode = "dark", screen = "library", both = false, past = [], ahead = [], editing = false;
  const snapshot = () => JSON.stringify(theme);   // the theme as it is now, to go back to
  // Keep how the theme is now, so Undo can bring it back (once for each change, not for each step of a drag).
  function before() {
    if (editing) return;
    past.push(snapshot());
    if (past.length > 100) past.shift();
    ahead = [];
  }
  function undo(back) {   // Undo (back) or Redo
    const from = back ? past : ahead, to = back ? ahead : past;
    if (!from.length) return;
    to.push(snapshot());
    theme = JSON.parse(from.pop());
    editing = false;
    render(true);
  }

  // ---- the colours, built once and filled in by render()
  const rows = {};
  function buildColours() {   // every colour's row, in its group
    const box = $("#tbColours");
    for (const [title, keys] of GROUPS) {
      const h = document.createElement("p");
      h.className = "tb-group";
      h.textContent = title;
      box.append(h);
      for (const k of keys) box.append(R.percents.includes(k) ? percentRow(k) : colourRow(k));
    }
  }
  function colourRow(k) {   // one colour's row: picker, code and what it's for
    const row = document.createElement("div"), pick = document.createElement("input"), label = document.createElement("label"),
      code = document.createElement("input"), note = document.createElement("small");
    row.className = "tb-colour";
    row.dataset.key = k;
    pick.type = "color";
    pick.id = "tbc-" + k;
    label.htmlFor = pick.id;
    label.textContent = name(k);
    code.type = "text";
    code.className = "tb-code";
    code.maxLength = 7;
    code.spellcheck = false;
    code.setAttribute("aria-label", name(k) + ": colour code");
    pick.addEventListener("input", () => { before(); editing = true; set(k, pick.value); });
    pick.addEventListener("change", () => { editing = false; });
    code.addEventListener("input", () => {
      const h = C.hex(code.value.startsWith("#") ? code.value : "#" + code.value);
      code.setAttribute("aria-invalid", h ? "false" : "true");
      if (h && h !== theme[mode][k]) { before(); editing = true; set(k, h, code); }
    });
    code.addEventListener("blur", () => { editing = false; code.value = theme[mode][k]; code.setAttribute("aria-invalid", "false"); });
    row.append(pick, label, code, note);
    rows[k] = { row, pick, code, note };
    return row;
  }
  function percentRow(k) {   // a percentage's row: a slider
    const row = document.createElement("div"), label = document.createElement("label"), range = document.createElement("input"),
      out = document.createElement("output");
    row.className = "tb-pct";
    range.type = "range";
    range.min = "0"; range.max = "100";
    range.id = "tbc-" + k;
    label.htmlFor = range.id;
    label.textContent = name(k) + ": " + INFO[k][1].toLowerCase();
    range.addEventListener("input", () => { before(); editing = true; set(k, range.value + "%"); });
    range.addEventListener("change", () => { editing = false; });
    row.append(label, range, out);
    rows[k] = { row, range, out };
    return row;
  }
  // Change one colour of the mode being changed, and show it.
  function set(k, value, from) {
    theme[mode][k] = R.percents.includes(k) ? value : C.hex(value);
    render(false, from);
  }

  // ---- the picture of Hoard
  function buildPreviews() {
    const box = $("#tbPreviews"), tpl = $("#tbPreview");
    box.replaceChildren();
    box.classList.toggle("both", both);
    for (const m of both ? ["dark", "light"] : [mode]) {
      const pv = tpl.content.firstElementChild.cloneNode(true), shot = document.createElement("figure");
      pv.dataset.mode = m;
      shot.className = "pv-shot";
      if (both) {
        const tag = document.createElement("figcaption");
        tag.className = "pv-modename";
        tag.textContent = m === "dark" ? "Dark" : "Light";
        shot.append(tag);
      }
      shot.append(pv);
      box.append(shot);
    }
    paint();
  }
  function paint() {   // the picture of Hoard in the theme's colours
    for (const pv of document.querySelectorAll("#tbPreviews .pv")) {
      const m = both ? pv.dataset.mode : mode;
      for (const k of R.keys) pv.style.setProperty("--" + k, theme[m][k]);
      pv.style.colorScheme = m;
      pv.classList.toggle("cut", theme.shapes === "cut");
      for (const s of pv.querySelectorAll(".pv-screen")) s.hidden = s.dataset.screen !== screen;
    }
  }

  // ---- the checks
  function describe(c) {
    if (c.like) return `${name(c.colour)} isn't taken for the accent`;
    if (R.stores.includes(c.colour)) return `${name(c.colour)} shows on the page`;
    if (c.colour === "gold" && c.needs === 3) return `The accent stands out on ${SHORT[c.on] || name(c.on).toLowerCase()}`;
    return `${name(c.colour)} on ${SHORT[c.on] || name(c.on).toLowerCase()}`;
  }
  function drawChecks() {   // the list of checks, and each row's note
    const list = $("#tbChecks"), all = C.checks(theme, mode).sort((a, b) => a.ok - b.ok);
    list.replaceChildren();
    for (const c of all) {
      const li = document.createElement("li"), b = document.createElement("button"), pair = document.createElement("span"),
        what = document.createElement("span"), num = document.createElement("span"), mark = document.createElement("span");
      li.className = c.ok ? "ok" : "no";
      pair.className = "pair";
      pair.setAttribute("aria-hidden", "true");
      if (c.like) { pair.style.background = `linear-gradient(90deg, ${theme[mode][c.colour]} 50%, ${theme[mode].gold} 50%)`; }
      else {
        pair.style.background = theme[mode][c.on];
        pair.style.color = theme[mode][c.colour];
        pair.textContent = R.stores.includes(c.colour) || (c.colour === "gold" && c.needs === 3) ? "■" : "Aa";
      }
      what.className = "what";
      what.textContent = describe(c);
      num.className = "num";
      num.textContent = c.like ? (c.ok ? "apart" : "too close") : `${c.ratio.toFixed(1)}:1 of ${c.needs}`;
      mark.className = "mark";
      mark.textContent = c.ok ? "✓" : "✕";
      mark.setAttribute("aria-label", c.ok ? "passes" : "doesn't pass");
      b.type = "button";
      b.title = "Show this colour";
      b.addEventListener("click", () => light(c.colour));
      b.append(pair, what, num, mark);
      li.append(b);
      list.append(li);
    }
    const found = C.problems(theme), dark = found.filter(p => p.mode === "dark").length, lightN = found.length - dark;
    const sum = $("#tbSummary");
    sum.classList.toggle("ok", !found.length);
    sum.textContent = !found.length ? "Every check passes, in dark and in light."
      : `${found.length} ${found.length === 1 ? "check doesn't" : "checks don't"} pass: ${dark} in dark, ${lightN} in light.`;
    $("#tbFix").disabled = !found.length;
    // each colour's own line: what it doesn't pass, in the mode being changed
    for (const k of Object.keys(rows)) {
      if (!rows[k].note) continue;
      const bad = all.filter(c => !c.ok && c.colour === k);
      rows[k].note.replaceChildren(INFO[k][1]);
      if (bad.length) {
        const s = document.createElement("span");
        s.className = "tb-bad";
        s.textContent = " · " + (bad[0].like ? "too like the accent" : `${bad[0].ratio.toFixed(1)}:1 on ${SHORT[bad[0].on] || name(bad[0].on).toLowerCase()}, needs ${bad[0].needs}`);
        rows[k].note.append(s);
      }
    }
  }
  // Point at one colour's row: scrolled to, lit for a moment, its picker ready.
  function light(k) {
    const r = rows[k];
    if (!r) return;
    r.row.scrollIntoView({ block: "center", behavior: matchMedia("(prefers-reduced-motion: reduce)").matches ? "auto" : "smooth" });
    r.row.classList.add("lit");
    setTimeout(() => r.row.classList.remove("lit"), 1600);
    (r.pick || r.range).focus({ preventScroll: true });
  }

  // ---- showing it all
  function render(all, typing) {
    if (all) {
      $("#tbName").value = theme.name;
      $("#tbMood").value = theme.mood || "";
      $("#tbAuthor").value = theme.author || "";
      for (const r of document.querySelectorAll('input[name="tbShapes"]')) r.checked = r.value === theme.shapes;
      for (const b of document.querySelectorAll(".tb-modehead [data-mode]")) b.setAttribute("aria-checked", String(b.dataset.mode === mode));
      buildPreviews();
    } else paint();
    for (const [k, r] of Object.entries(rows)) {
      const v = theme[mode][k];
      if (r.pick) {
        r.pick.value = v.toLowerCase();
        if (r.code !== typing) { r.code.value = v; r.code.setAttribute("aria-invalid", "false"); }
      } else { r.range.value = parseInt(v, 10); r.out.textContent = v; }
    }
    $("#tbFlip").textContent = mode === "dark" ? "Make light from dark" : "Make dark from light";
    $("#tbUndo").disabled = !past.length;
    $("#tbRedo").disabled = !ahead.length;
    drawChecks();
    try { localStorage.setItem(DRAFT, C.fileText({ ...theme, name: theme.name || "My theme" })); } catch (e) { /* (a browser that keeps nothing) */ }
    wearIt();
  }
  // Hoard's website in the theme (site-theme.js), while Show Hoard's website in it is on: this page in the mode being
  // changed, and every other page of the site in your computer's, until it's taken off.
  function wearIt() {
    const site = window.HoardSiteTheme;
    if (!site) return;
    if ($("#tbWear").checked) site.wear({ name: theme.name || "your theme", dark: { ...theme.dark }, light: { ...theme.light } }, mode, true);
    else site.wear(null, null, false);
  }
  function say(text, bad) {   // a line under Save it and Open one
    const note = $("#tbNote");
    note.textContent = text;
    note.classList.toggle("bad", !!bad);
  }

  // ---- starting points
  function fillPresets() {
    const sel = $("#tbPreset");
    for (const g of R.groups) {
      const og = document.createElement("optgroup");
      og.label = g.name;
      for (const t of R.themes.filter(x => x.group === g.id)) {
        const o = document.createElement("option");
        o.value = t.id;
        o.textContent = t.name;
        og.append(o);
      }
      sel.append(og);
    }
  }
  function start(next, said) {   // a new theme to change, after keeping the old for Undo
    if (theme) before();
    theme = next;
    editing = false;
    render(true);
    if (said) say(said);
  }
  function fromPreset() {   // Start from it: one of Hoard's themes
    const id = $("#tbPreset").value, t = C.preset(id);
    t.name = ("My " + t.name).slice(0, R.lengths.name);
    start(t, `Started from ${R.themes.find(x => x.id === id).name}.${past.length ? " Undo brings back what you had." : ""}`);
  }
  function make(surprise) {   // Make it, or Surprise me
    if (surprise) {
      const r = (a, b) => a + Math.random() * (b - a), hue = r(0, 360);   // a random number between a and b
      $("#tbGenAccent").value = C.fromHsl(hue, r(60, 95), r(50, 64)).toLowerCase();
      $("#tbGenTint").value = C.fromHsl(Math.random() < .5 ? hue + r(150, 210) : hue + r(-30, 30), r(15, 45), r(20, 45)).toLowerCase();
      $("#tbGenDepth").value = String(Math.round(r(20, 90)));
    }
    const t = C.generate({ accent: $("#tbGenAccent").value, tint: $("#tbGenTint").value, depth: +$("#tbGenDepth").value,
                           name: theme && theme.name || "My theme", mood: theme && theme.mood || "", shapes: theme ? theme.shapes : "rounded" });
    t.author = theme ? theme.author : "";
    start(t, "Made from your colours: every check passes." + (past.length ? " Undo brings back what you had." : ""));
  }

  // ---- saving and opening
  function fileOrSay() {
    if (!theme.name.trim()) { say("Give your theme a name first.", true); $("#tbName").focus(); return null; }
    const text = C.fileText(theme);
    try { C.read(text); } catch (e) { say(e.message, true); return null; }
    return text;
  }
  function save() {   // Save theme file
    const text = fileOrSay();
    if (!text) return;
    const a = document.createElement("a");
    a.href = URL.createObjectURL(new Blob([text], { type: "application/json" }));
    a.download = C.fileName(theme);
    document.body.append(a);
    a.click();
    setTimeout(() => { URL.revokeObjectURL(a.href); a.remove(); }, 10000);
    const n = C.problems(theme).length;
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
  async function copy(text, said) {   // copy text, saying so
    try { await navigator.clipboard.writeText(text); say(said); }
    catch (e) { say("Your browser didn't let the page copy. Save the theme file instead.", true); }
  }
  function open(text, from) {   // open a theme file's text
    try {
      const { theme: t, unknown } = C.read(text);
      start(t, `Opened ${from}.` + (unknown.length ? ` Left out what Hoard doesn't know: ${unknown.join(", ")}.` : ""));
    } catch (e) { say(e instanceof C.ThemeError ? e.message : "That isn't a theme file.", true); }
  }
  async function openFile(file) {   // open a theme file chosen or dropped
    if (!file) return;
    if (file.size > R.max_file) { say("That's too large to be a theme. A theme file is a few kilobytes.", true); return; }
    try { open(await file.text(), `“${file.name}”`); } catch (e) { say("That file couldn't be read.", true); }
  }

  // ---- wiring
  function wire() {
    $("#tbUsePreset").addEventListener("click", fromPreset);
    $("#tbGenerate").addEventListener("click", () => make(false));
    $("#tbSurprise").addEventListener("click", () => make(true));
    for (const [id, key] of [["#tbName", "name"], ["#tbMood", "mood"], ["#tbAuthor", "author"]]) {
      const box = $(id);
      box.addEventListener("focus", () => { before(); editing = true; });
      box.addEventListener("blur", () => { editing = false; });
      box.addEventListener("input", () => { theme[key] = box.value; render(false); });
    }
    for (const r of document.querySelectorAll('input[name="tbShapes"]'))
      r.addEventListener("change", () => { before(); theme.shapes = r.value; render(false); });
    for (const b of document.querySelectorAll(".tb-modehead [data-mode]"))
      b.addEventListener("click", () => { mode = b.dataset.mode; render(true); });
    for (const b of document.querySelectorAll(".tb-screens [data-screen]")) {
      b.addEventListener("click", () => {
        screen = b.dataset.screen;
        for (const x of document.querySelectorAll(".tb-screens button")) x.setAttribute("aria-checked", String(x === b));
        paint();
      });
    }
    $("#tbBoth").addEventListener("change", e => { both = e.target.checked; buildPreviews(); });
    $("#tbWear").addEventListener("change", e => {
      try { localStorage.setItem(DRAFT + "-wear", e.target.checked ? "on" : "off"); } catch (err) { /* (this visit alone) */ }
      wearIt();
      say(e.target.checked ? "Hoard's website is in your theme: look round it, and take it off from the note at the bottom of any page."
                           : "Hoard's website is back in Hoard's own colours.");
    });
    $("#tbFlip").addEventListener("click", () => {
      before();
      C.flip(theme, mode);
      mode = mode === "dark" ? "light" : "dark";
      render(true);
      say(`Made ${mode} from ${mode === "dark" ? "light" : "dark"}: the same colours, turned round. Change anything after.`);
    });
    $("#tbFix").addEventListener("click", () => {
      before();
      const { moved } = C.fix(theme);
      render(true);
      say(moved ? `Moved ${moved === 1 ? "a colour" : moved + " colours"} until every check passes.` : "Nothing to fix.");
    });
    $("#tbUndo").addEventListener("click", () => undo(true));
    $("#tbRedo").addEventListener("click", () => undo(false));
    document.addEventListener("keydown", e => {
      if (!(e.ctrlKey || e.metaKey) || e.target.matches('input[type="text"], select')) return;
      const k = e.key.toLowerCase();
      if (k === "z" && !e.shiftKey) { e.preventDefault(); undo(true); }
      else if (k === "y" || (k === "z" && e.shiftKey)) { e.preventDefault(); undo(false); }
    });
    $("#tbSave").addEventListener("click", save);
    $("#tbCopy").addEventListener("click", () => { const t = fileOrSay(); if (t) copy(t, "Copied the theme file's text."); });
    let short = null;   // [a theme's link code, its short link's part], so asking again for the same theme gives the same link
    $("#tbLink").addEventListener("click", () => {   // a short link (theme-link.js), else the long one with the theme in it
      if (!fileOrSay()) return;
      const code = C.toLink(theme), page = location.href.split("#")[0];
      say("Making a short link...");
      const made = (short && short[0] === code ? Promise.resolve(short[1]) : L.make(code).then(s => { short = [code, s]; return s; }))
        .then(s => ({ url: page + "#t=" + s, said: "Copied a short link to your theme: whoever opens it in the next year sees it here, and can save it. Hoard's share server keeps it locked, so only the link opens it." }),
              () => ({ url: page + "#theme=" + code, said: "Hoard's share server couldn't keep it, so this link holds the whole theme. It works just the same." }));
      copyWhenMade(made);
    });
    $("#tbOpen").addEventListener("click", () => $("#tbFile").click());
    $("#tbFile").addEventListener("change", e => { openFile(e.target.files[0]); e.target.value = ""; });
    const drop = $("#tbDrop");
    for (const ev of ["dragenter", "dragover"]) drop.addEventListener(ev, e => { e.preventDefault(); drop.classList.add("over"); });
    for (const ev of ["dragleave", "drop"]) drop.addEventListener(ev, () => drop.classList.remove("over"));
    drop.addEventListener("drop", e => { e.preventDefault(); openFile(e.dataTransfer.files[0]); });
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

  try { $("#tbWear").checked = localStorage.getItem(DRAFT + "-wear") !== "off"; } catch (e) { /* (on, as it starts) */ }
  buildColours();
  fillPresets();
  wire();
  // The page is shown once its first theme is had: a short link's comes from Hoard's share server first
  // (theme-link.js), so what you were making isn't put aside for Hoard's own while it comes, nor changed under you.
  (async () => {
    let [t, said] = first(/^#t=/.test(location.hash)), bad = false;
    if (/^#t=/.test(location.hash)) {
      const got = await L.open(location.hash.slice(3));
      let linked = null;
      try { linked = got.code ? C.fromLink(got.code) : null; } catch (e) { /* (said below) */ }
      if (linked) [t, said] = [linked, "Opened the theme in this link."];
      else [said, bad] = [(got.why || "That link doesn't hold a theme.") + (t ? " Here's what you were making." : " Here's Hoard's own to start from."), true];
    }
    if (!t) { const h = C.preset("hoard"); h.name = "My theme"; h.mood = ""; theme = h; } else theme = t;
    mode = matchMedia("(prefers-color-scheme: light)").matches ? "light" : "dark";
    render(true);
    if (said) say(said, bad);
    $("#builder").hidden = false;
  })();
})();
