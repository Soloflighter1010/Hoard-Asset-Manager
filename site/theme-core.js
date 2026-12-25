// The theme builder's own sums (theme-builder.html): reading and writing a theme file as Hoard does
// (hoard/themes.py's read and file_text), the contrast Hoard checks its themes for, making a theme from one colour,
// and fixing what's hard to read. No page in it: the builder's page uses it, and so do the tests (with Node.js), so
// what the builder says passes is what Hoard says passes. The rules come from theme-presets.js (HOARD_THEMES),
// written from hoard/themes.py.
(function (root) {
  "use strict";
  const P = root.HOARD_THEMES;
  const HEX = /^#([0-9a-fA-F]{6}|[0-9a-fA-F]{3})$/;
  const PERCENT = /^(\d{1,3})%?$/;
  const UNPRINTABLE = /[\u0000-\u001f\u007f-\u009f\u200b-\u200f\u2028-\u202e\u2060-\u206f\ufeff]/g;

  // ---- colours
  // A colour as #RRGGBB in capitals (from #rrggbb or #rgb), or null for anything that isn't one.
  function hex(value) {
    if (typeof value !== "string" || !HEX.test(value.trim())) return null;
    const h = value.trim().slice(1);
    return "#" + (h.length === 6 ? h : h.split("").map(c => c + c).join("")).toUpperCase();
  }
  const rgb = h => { const n = parseInt(h.slice(1), 16); return [(n >> 16) & 255, (n >> 8) & 255, n & 255]; };   // a colour's red, green and blue
  const toHex = c => "#" + c.map(v => Math.max(0, Math.min(255, Math.round(v))).toString(16).padStart(2, "0")).join("").toUpperCase();   // red, green and blue as #RRGGBB
  // A colour's hue (0 to 360), saturation and lightness (0 to 100).
  function hsl(h) {
    const [r, g, b] = rgb(h).map(v => v / 255), max = Math.max(r, g, b), min = Math.min(r, g, b), l = (max + min) / 2;
    if (max === min) return [0, 0, l * 100];
    const d = max - min, s = l > .5 ? d / (2 - max - min) : d / (max + min);
    const hue = max === r ? (g - b) / d + (g < b ? 6 : 0) : max === g ? (b - r) / d + 2 : (r - g) / d + 4;
    return [hue * 60, s * 100, l * 100];
  }
  // A colour from its hue, saturation and lightness.
  function fromHsl(hue, s, l) {
    hue = ((hue % 360) + 360) % 360; s = Math.max(0, Math.min(100, s)) / 100; l = Math.max(0, Math.min(100, l)) / 100;
    const k = n => (n + hue / 30) % 12, a = s * Math.min(l, 1 - l);   // (the CSS spec's HSL to RGB)
    const f = n => l - a * Math.max(-1, Math.min(k(n) - 3, 9 - k(n), 1));   // (one channel of it)
    return toHex([f(0) * 255, f(8) * 255, f(4) * 255]);
  }
  function luminance(h) {   // how bright a colour looks: WCAG's relative luminance
    const c = rgb(h).map(v => v / 255).map(v => v <= 0.03928 ? v / 12.92 : ((v + 0.055) / 1.055) ** 2.4);
    return 0.2126 * c[0] + 0.7152 * c[1] + 0.0722 * c[2];
  }
  // WCAG's contrast ratio of two colours, as hoard/themes.py's contrast.
  function contrast(a, b) {
    const x = luminance(a), y = luminance(b);
    return (Math.max(x, y) + 0.05) / (Math.min(x, y) + 0.05);
  }
  // How far apart two colours look (CIE76), as hoard/themes.py's distance: under about 20, easily taken for each other.
  function distance(a, b) {
    const lab = h => {   // a colour in CIELAB
      const [r, g, bl] = rgb(h).map(v => v / 255).map(v => v <= 0.04045 ? v / 12.92 : ((v + 0.055) / 1.055) ** 2.4);
      const f = t => t > 0.008856 ? Math.cbrt(t) : 7.787 * t + 16 / 116;   // (CIELAB's cube root, with its linear part near black)
      const x = f((r * .4124 + g * .3576 + bl * .1805) / .95047), y = f(r * .2126 + g * .7152 + bl * .0722),
        z = f((r * .0193 + g * .1192 + bl * .9505) / 1.08883);
      return [116 * y - 16, 500 * (x - y), 200 * (y - z)];
    };
    const p = lab(a), q = lab(b);
    return Math.hypot(p[0] - q[0], p[1] - q[1], p[2] - q[2]);
  }

  // ---- the checks: hoard/themes.py's problems, the same pairs and the same thresholds
  function problems(theme) {
    const out = [];
    for (const mode of ["dark", "light"]) {
      const c = theme[mode];
      for (const [fg, grounds, needs] of P.readable)
        for (const ground of grounds) {
          const ratio = contrast(c[fg], c[ground]);
          if (ratio < needs) out.push({ mode, colour: fg, on: ground, ratio: Math.round(ratio * 100) / 100, needs });
        }
      for (const s of P.stores) {
        const ratio = contrast(c[s], c.cave);
        if (ratio < 3) out.push({ mode, colour: s, on: "cave", ratio: Math.round(ratio * 100) / 100, needs: 3 });
        if (s !== "local" && distance(c[s], c.gold) < 20) out.push({ mode, colour: s, like: "gold" });
      }
    }
    return out;
  }
  // Every check for one mode, passed or not, for the builder's list: [{colour, on, ratio, needs, ok}, ...].
  function checks(theme, mode) {
    const c = theme[mode], out = [];
    for (const [fg, grounds, needs] of P.readable)
      for (const ground of grounds) {
        const ratio = contrast(c[fg], c[ground]);
        out.push({ colour: fg, on: ground, ratio, needs, ok: ratio >= needs });
      }
    for (const s of P.stores) {
      const ratio = contrast(c[s], c.cave);
      out.push({ colour: s, on: "cave", ratio, needs: 3, ok: ratio >= 3 });
      if (s !== "local") { const d = distance(c[s], c.gold); out.push({ colour: s, like: "gold", distance: d, ok: d >= 20 }); }
    }
    return out;
  }

  // ---- reading and writing a theme file: hoard/themes.py's read and file_text
  class ThemeError extends Error {}
  function words(value, length, what, needed) {   // a line of text from a file: one line, shown, cut to length
    if ((value === undefined || value === null) && !needed) return "";
    if (typeof value !== "string") throw new ThemeError(`The theme's ${what} needs to be text.`);
    const text = Array.from(value.replace(/\s+/g, " ").replace(UNPRINTABLE, "").replace(/ +/g, " ").trim())
      .slice(0, length).join("").trim();
    if (needed && !text) throw new ThemeError(`The theme needs a ${what}.`);
    return text;
  }
  function percent(value, what) {   // a percentage from a file, as "30%"
    if (typeof value === "number" && Number.isInteger(value)) value = String(value);
    const m = typeof value === "string" ? PERCENT.exec(value.trim()) : null;
    if (!m || +m[1] > 100) throw new ThemeError(`${what} needs to be a percentage from 0 to 100.`);
    return `${+m[1]}%`;
  }
  function modeColours(given, mode, unknown) {   // one mode's colours from a file, checked, over Hoard's own for what it leaves out
    const name = mode === "dark" ? "Dark" : "Light";
    if (!given || typeof given !== "object" || Array.isArray(given)) throw new ThemeError(`The theme needs its ${name.toLowerCase()} colours.`);
    const out = { ...P.base[mode] };
    for (const k of P.picked) if (!(k in given)) throw new ThemeError(`${name}: the theme needs a colour for ${k}.`);
    for (const [k, v] of Object.entries(given)) {
      if (P.percents.includes(k)) out[k] = percent(v, `${name} ${k}`);
      else if (P.picked.includes(k) || P.extras.includes(k)) {
        const h = hex(v);
        if (!h) throw new ThemeError(`${name} ${k} needs to be a colour such as #F0B429.`);
        out[k] = h;
      } else unknown.add(String(k).slice(0, 40));
    }
    return out;
  }
  // A theme from a theme file's text (or what it holds), checked as Hoard checks one: {theme, unknown}, or a
  // ThemeError saying what's wrong.
  function read(text) {
    let given = text;
    if (typeof text === "string") {
      if (new TextEncoder().encode(text).length > P.max_file) throw new ThemeError("That's too large to be a theme. A theme file is a few kilobytes.");
      try { given = JSON.parse(text); } catch (e) { throw new ThemeError("That isn't a theme file."); }
    }
    if (!given || typeof given !== "object" || Array.isArray(given) || given.format !== P.format) throw new ThemeError("That isn't a theme file.");
    const version = "version" in given ? given.version : 1;
    if (!Number.isInteger(version) || version < 1) throw new ThemeError("That theme file's version isn't one Hoard knows.");
    if (version > P.version) throw new ThemeError("That theme was made for a newer Hoard.");
    const shapes = "shapes" in given ? given.shapes : "rounded";
    if (!P.shapes.includes(shapes)) throw new ThemeError("The theme's shapes need to be rounded, cut, drips or paws.");
    const unknown = new Set();
    const dark = modeColours(given.dark, "dark", unknown), light = modeColours(given.light, "light", unknown);
    const theme = { name: words(given.name, P.lengths.name, "name", true), mood: words(given.mood, P.lengths.mood, "line about it"),
                    author: words(given.author, P.lengths.author, "maker's name"), shapes, dark, light };
    return { theme, unknown: [...unknown].sort() };
  }
  // A theme as a theme file, written as hoard/themes.py's file_text writes one (the same text, to the character).
  function fileText(theme) {
    const out = { format: P.format, version: P.version, name: theme.name, mood: theme.mood || "" };
    if (theme.author) out.author = theme.author;
    out.shapes = theme.shapes || "rounded";
    for (const mode of ["dark", "light"]) out[mode] = Object.fromEntries(P.keys.map(k => [k, theme[mode][k]]));
    return JSON.stringify(out, null, 2) + "\n";
  }
  // A theme file's name: the theme's own, without what a file name can't have.
  const fileName = theme => (theme.name.replace(/[\\/:*?"<>|.\u0000-\u001f]+/g, " ").trim().slice(0, P.lengths.name) || "Theme") + P.extension;

  // ---- a link to a theme (the builder's address, after #theme=): its file, shortened to what isn't Hoard's own
  function toLink(theme) {
    const short = { n: theme.name, m: theme.mood || undefined, a: theme.author || undefined, s: P.shapes.indexOf(theme.shapes) > 0 ? P.shapes.indexOf(theme.shapes) : undefined };   // (1: cut, 2: drips, 3: paws)
    for (const mode of ["dark", "light"])
      short[mode[0]] = Object.fromEntries(P.keys.filter(k => P.picked.includes(k) || theme[mode][k] !== P.base[mode][k])
        .map(k => [k, P.percents.includes(k) ? theme[mode][k] : theme[mode][k].slice(1)]));
    const bytes = new TextEncoder().encode(JSON.stringify(short));
    let bin = ""; for (const b of bytes) bin += String.fromCharCode(b);
    return btoa(bin).replace(/\+/g, "-").replace(/\//g, "_").replace(/=+$/, "");
  }
  function fromLink(code) {   // a theme from a link's code
    if (typeof code !== "string" || code.length > 8000 || !/^[A-Za-z0-9_-]+$/.test(code)) throw new ThemeError("That link doesn't hold a theme.");
    let short;
    try {
      const bin = atob(code.replace(/-/g, "+").replace(/_/g, "/"));
      short = JSON.parse(new TextDecoder().decode(Uint8Array.from(bin, ch => ch.charCodeAt(0))));
    } catch (e) { throw new ThemeError("That link doesn't hold a theme."); }
    if (!short || typeof short !== "object") throw new ThemeError("That link doesn't hold a theme.");
    const mode = m => Object.fromEntries(Object.entries(short[m] || {}).map(([k, v]) => [k, typeof v === "string" && /^[0-9a-fA-F]{3,6}$/.test(v) ? "#" + v : v]));   // a mode's colours from the link, with their #
    return read({ format: P.format, version: 1, name: short.n, mood: short.m, author: short.a, shapes: P.shapes[short.s || 0] || "rounded",
                  dark: mode("d"), light: mode("l") }).theme;
  }

  // ---- fixing what's hard to read: moving the one colour of a pair that's the text (or the line) lighter or darker,
  // keeping its hue, until it reads; a store's colour taken for the accent turned round the colour wheel
  function reach(colour, ground, needs) {
    if (contrast(colour, ground) >= needs) return colour;
    const [h, s, l] = hsl(colour), up = luminance(ground) < 0.18;   // (on a dark ground lighter, on a light one darker)
    let best = null;
    for (const dir of up ? [1, -1] : [-1, 1]) {
      for (let step = 1; step <= 100; step++) {
        const next = fromHsl(h, s, l + dir * step);
        if (contrast(next, ground) >= needs) { best = next; break; }
      }
      if (best) return best;
    }
    return luminance(ground) < 0.18 ? "#FFFFFF" : "#000000";
  }
  const READS = () => P.readable;   // [fg, grounds, needs]
  // A theme with every check in a mode passing (both, unless a mode's named): the text colours moved, never the
  // grounds you chose. Returns the theme, changed in place, and how many colours moved.
  function fix(theme, only) {
    let moved = 0;
    for (const mode of only ? [only] : ["dark", "light"]) {
      const c = theme[mode];
      for (let pass = 0; pass < 6; pass++) {
        let changed = false;
        for (const [fg, grounds, needs] of READS()) {
          for (const ground of grounds) {
            if (contrast(c[fg], c[ground]) >= needs) continue;
            // (the accent's own text follows the accent; everything else moves against its ground)
            const before = c[fg];
            let worst = ground;
            for (const g of grounds) if (contrast(c[fg], c[g]) < contrast(c[fg], c[worst])) worst = g;
            c[fg] = reach(c[fg], c[worst], needs);
            if (c[fg] !== before) { changed = true; moved++; }
          }
        }
        for (const s of P.stores) {
          if (s !== "local" && distance(c[s], c.gold) < 20) {
            const [h, sat, l] = hsl(c[s]);
            for (const turn of [40, -40, 80, -80, 120, -120, 180]) {
              const next = fromHsl(h + turn, Math.max(sat, 45), l);
              if (distance(next, c.gold) >= 20) { c[s] = next; break; }
            }
            changed = true; moved++;
          }
          if (contrast(c[s], c.cave) < 3) { c[s] = reach(c[s], c.cave, 3); changed = true; moved++; }
        }
        if (!changed) break;
      }
    }
    return { theme, moved };
  }

  // ---- making a theme from one colour (the accent) and a tint for the grounds: both modes, every check passing
  function generate({ accent = "#F0B429", tint = null, name = "My theme", mood = "", shapes = "rounded", depth = 50 } = {}) {
    const [ah, as] = hsl(hex(accent) || "#F0B429");
    const [th, ts] = tint ? hsl(hex(tint) || accent) : [ah, Math.min(as, 30)];
    const sat = Math.min(ts, 32), deep = Math.max(0, Math.min(100, depth)) / 100;   // (depth: how dark the dark is)
    const darkL = 4 + (1 - deep) * 10;
    const dark = { ...P.base.dark,
      cave: fromHsl(th, sat, darkL), ledge: fromHsl(th, sat, darkL + 4.5), stone: fromHsl(th, sat, darkL + 9),
      seam: fromHsl(th, sat * .9, darkL + 18), bone: fromHsl(th, Math.min(sat, 30), 94), dust: fromHsl(th, Math.min(sat, 18), 70),
      gold: fromHsl(ah, Math.max(as, 60), 60), "gold-text": fromHsl(ah, Math.max(as, 60), 66), "gold-ink": fromHsl(ah, 90, 9) };
    const light = { ...P.base.light,
      cave: fromHsl(th, sat * .6, 94), ledge: fromHsl(th, sat * .4, 99), stone: fromHsl(th, sat * .6, 89),
      seam: fromHsl(th, sat * .5, 81), bone: fromHsl(th, Math.min(sat, 35), 11), dust: fromHsl(th, Math.min(sat, 15), 38),
      gold: fromHsl(ah, Math.max(as, 60), 36), "gold-text": fromHsl(ah, Math.max(as, 60), 30), "gold-ink": "#FFFFFF" };
    // text on the accent: dark ink on a bright accent, white on a deep one, whichever reads better
    for (const c of [dark, light]) {
      const ink = contrast("#FFFFFF", c.gold) >= contrast(fromHsl(ah, 90, 9), c.gold) ? "#FFFFFF" : fromHsl(ah, 90, 9);
      c["gold-ink"] = ink;
      if (contrast(c["gold-ink"], c.gold) < 4.5) c.gold = reach(c.gold, c["gold-ink"], 4.6);
    }
    const theme = { name, mood, author: "", shapes, dark, light };
    fix(theme);
    return theme;
  }
  // The other mode made from one (light from dark, or dark from light): the same hues, lightness turned round.
  function flip(theme, from) {
    const to = from === "dark" ? "light" : "dark", c = theme[from], out = { ...theme[to] };
    const turn = (k, lo, hi) => { const [h, s, l] = hsl(c[k]); out[k] = fromHsl(h, s * .8, Math.max(lo, Math.min(hi, 100 - l))); };   // one colour turned round to the other mode, kept within a range
    if (to === "light") { turn("cave", 88, 96); turn("ledge", 95, 100); turn("stone", 84, 92); turn("seam", 74, 86); turn("bone", 6, 18); turn("dust", 30, 42); }
    else { turn("cave", 4, 14); turn("ledge", 8, 18); turn("stone", 12, 22); turn("seam", 20, 32); turn("bone", 88, 97); turn("dust", 62, 74); }
    const [gh, gs] = hsl(c.gold);
    out.gold = fromHsl(gh, Math.max(gs, 55), to === "light" ? 36 : 60);
    out["gold-text"] = fromHsl(gh, Math.max(gs, 55), to === "light" ? 30 : 66);
    out["gold-ink"] = contrast("#FFFFFF", out.gold) >= contrast("#111111", out.gold) ? "#FFFFFF" : fromHsl(gh, 90, 9);
    for (const s of P.stores) out[s] = P.base[to][s];
    out.warn = P.base[to].warn;
    theme[to] = out;
    fix(theme, to);
    return theme;
  }
  // A theme to start from: one of Hoard's own, copied (so changing it changes nothing of theirs).
  function preset(id) {
    const t = P.themes.find(x => x.id === id) || P.themes[0];
    return { name: t.name, mood: t.mood, author: "", shapes: t.shapes, dark: { ...t.dark }, light: { ...t.light } };
  }

  const Core = { hex, hsl, fromHsl, contrast, distance, problems, checks, read, fileText, fileName, toLink, fromLink,
                 fix, generate, flip, preset, ThemeError, rules: P };
  root.HoardThemeCore = Core;
  if (typeof module === "object" && module.exports) module.exports = Core;
})(typeof window !== "undefined" ? window : globalThis);
