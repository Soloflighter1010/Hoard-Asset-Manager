// Hoard in numbers (stats.html): draws the counter's latest snapshot (stats/worker.mjs), which it makes every 12 hours
// from the anonymous counts Hoards send when their owners turn on Share anonymous counts, and from GitHub's download
// counts. The page asks the counter for that one file and nothing else; every number is put on the page as text
// (textContent, SVG elements made one by one), never as markup.
(function () {
  "use strict";
  const STATS = "https://hoard-stats.furryup.link/v1/stats";
  const SVG = "http://www.w3.org/2000/svg";
  // An element on the page, by its id.
  const $ = id => document.getElementById(id);
  const num = new Intl.NumberFormat("en");
  const short = new Intl.NumberFormat("en", { notation: "compact", maximumFractionDigits: 1 });
  const pct = new Intl.NumberFormat("en", { style: "percent", maximumFractionDigits: 0 });
  // Library sizes, by the counter's names for them
  const SIZES = [["0-49", "Under 50"], ["50-199", "50 to 199"], ["200-499", "200 to 499"], ["500-999", "500 to 999"],
                 ["1000-2499", "1,000 to 2,499"], ["2500+", "2,500 or more"]];
  const MONTHS = ["Jan", "Feb", "Mar", "Apr", "May", "Jun", "Jul", "Aug", "Sep", "Oct", "Nov", "Dec"];
  let data = null;
  const state = { trend: "hoards", range: 90, verified: false };
  // What the page shows: every counted Hoard's numbers, or with Verified Hoards only, those from versions of Hoard
  // that GitHub shows as released (the counter's "verified" totals)
  function shown() {
    const latest = data.latest || {};
    if (!state.verified) return { days: data.days, latest };
    const v = latest.verified && typeof latest.verified === "object" ? latest.verified : {};
    return { days: data.days.map(d => ({ day: d.day, hoards: (d.verified || {}).hoards, assets: (d.verified || {}).assets })),
             latest: { ...v, day: latest.day } };
  }

  // A new element (an SVG one for an SVG tag), with its attributes and text.
  function el(tag, attrs, text) {
    const e = tag.startsWith("svg:") ? document.createElementNS(SVG, tag.slice(4)) : document.createElement(tag);
    for (const [k, v] of Object.entries(attrs || {})) e.setAttribute(k, v);
    if (text !== undefined) e.textContent = text;
    return e;
  }
  // A count from the snapshot as a whole number, 0 for anything that isn't one.
  const count = v => Number.isFinite(v) && v >= 0 ? Math.round(v) : 0;
  // A day (2026-12-23) as people read it: Dec 23, 2026.
  const dayName = d => { const [y, m, dd] = d.split("-").map(Number); return `${MONTHS[m - 1]} ${dd}, ${y}`; };
  // A month (2026-12) as people read it: Dec 2026.
  const monthName = m => { const [y, mm] = m.split("-").map(Number); return mm ? `${MONTHS[mm - 1]} ${y}` : m; };
  // A version as the page shows it: 6.0.0-beta.3 as 6.0.0 β3.
  const version = v => v.replace(/-beta\.(\d+)$/, " β$1");

  // A tooltip that follows the pointer within a chart
  function tooltip(box) {
    const tip = el("div", { class: "chart-tip", role: "status" });
    tip.hidden = true;
    box.append(tip);
    return {
      show(x, y, title, value) {
        tip.replaceChildren(el("span", { class: "tip-title" }, title), el("strong", {}, value));
        tip.hidden = false;
        const w = box.clientWidth, tw = tip.offsetWidth;
        tip.style.left = Math.max(0, Math.min(w - tw, x - tw / 2)) + "px";
        tip.style.top = Math.max(0, y - tip.offsetHeight - 12) + "px";
      },
      hide() { tip.hidden = true; },
    };
  }

  // Round numbers for an axis: about four steps from 0 to at least max
  function ticks(max) {
    if (max <= 0) return [0, 1];
    const raw = max / 4, mag = 10 ** Math.floor(Math.log10(raw));
    // (whole steps only: these are counts, so an axis never reads 0.5 Hoards)
    const step = Math.max(1, [1, 2, 2.5, 5, 10].map(s => s * mag).find(s => s >= raw && Number.isInteger(s)) || Math.ceil(raw));
    const out = [];
    for (let t = 0; t <= max + step * 0.001; t += step) out.push(t);
    if (out[out.length - 1] < max) out.push(out[out.length - 1] + step);
    return out;
  }

  // The daily chart: one line over an area, with a crosshair and the day's number under the pointer
  function drawTrend() {
    const box = $("trendChart");
    box.replaceChildren();
    const days = shown().days.slice(-state.range);
    if (!days.length) { box.append(el("p", { class: "chart-empty" }, "No days counted yet.")); return; }
    const key = state.trend, label = key === "hoards" ? "Hoards" : "Assets";
    const W = Math.max(320, box.clientWidth), H = 280, L = 56, R = 16, T = 16, B = 34;
    const vals = days.map(d => count(d[key])), yt = ticks(Math.max(...vals));
    const top = yt[yt.length - 1];
    // Where a day's point goes across the chart.
    const x = i => L + (days.length === 1 ? (W - L - R) / 2 : i * (W - L - R) / (days.length - 1));
    // Where a count goes up the chart.
    const y = v => T + (H - T - B) * (1 - v / top);
    const svg = el("svg:svg", { viewBox: `0 0 ${W} ${H}`, width: W, height: H, role: "img",
      "aria-label": `${label} counted each day, ${dayName(days[0].day)} to ${dayName(days[days.length - 1].day)}` });
    for (const t of yt) {
      svg.append(el("svg:line", { class: "grid", x1: L, x2: W - R, y1: y(t), y2: y(t) }));
      svg.append(el("svg:text", { class: "axis", x: L - 8, y: y(t) + 4, "text-anchor": "end" }, short.format(t)));
    }
    // a label at each month's first day shown (every other month or more, when they'd crowd)
    let firsts = days.map((d, i) => [d.day, i]).filter(([d, i]) => d.endsWith("-01"));
    // the first day too, unless a month starts too close to it for both labels to fit
    if (!firsts.length || x(firsts[0][1]) - x(0) > 100) firsts.unshift([days[0].day, 0]);
    const every = Math.max(1, Math.ceil(firsts.length / Math.max(2, Math.floor((W - L - R) / 80))));
    firsts.filter((_, n) => n % every === 0).forEach(([d, i]) => {
      const [yy, mm] = d.split("-").map(Number);
      svg.append(el("svg:text", { class: "axis", x: x(i), y: H - 10, "text-anchor": i === 0 ? "start" : "middle" },
        mm === 1 || i === 0 ? `${MONTHS[mm - 1]} ${yy}` : MONTHS[mm - 1]));
    });
    const line = vals.map((v, i) => `${i ? "L" : "M"}${x(i).toFixed(1)} ${y(v).toFixed(1)}`).join(" ");
    svg.append(el("svg:path", { class: "area", d: `${line} L${x(vals.length - 1)} ${y(0)} L${x(0)} ${y(0)} Z` }));
    svg.append(el("svg:path", { class: "line", d: line }));
    const last = vals.length - 1;
    svg.append(el("svg:circle", { class: "dot", cx: x(last), cy: y(vals[last]), r: 5 }));
    const cross = el("svg:line", { class: "cross", y1: T, y2: y(0) }), mark = el("svg:circle", { class: "dot", r: 5 });
    cross.style.display = mark.style.display = "none";
    svg.append(cross, mark);
    const hit = el("svg:rect", { class: "hit", x: L, y: T, width: W - L - R, height: H - T - B });
    svg.append(hit);
    box.append(svg);
    const tip = tooltip(box);
    hit.addEventListener("pointermove", ev => {
      const r = svg.getBoundingClientRect(), px = (ev.clientX - r.left) * W / r.width;
      const i = Math.max(0, Math.min(last, Math.round((px - L) / ((W - L - R) / Math.max(1, last)))));
      for (const [k, v] of [["x1", x(i)], ["x2", x(i)]]) cross.setAttribute(k, v);
      mark.setAttribute("cx", x(i)); mark.setAttribute("cy", y(vals[i]));
      cross.style.display = mark.style.display = "";
      tip.show(x(i) * r.width / W, y(vals[i]) * r.height / H, dayName(days[i].day), `About ${num.format(vals[i])} ${label.toLowerCase()}`);
    });
    hit.addEventListener("pointerleave", () => { cross.style.display = mark.style.display = "none"; tip.hide(); });

    const table = el("table", { class: "data-table" });
    table.appendChild(el("thead")).appendChild(el("tr")).append(el("th", { scope: "col" }, "Day"), el("th", { scope: "col" }, "Hoards"),
      el("th", { scope: "col" }, "Assets"));
    const body = table.appendChild(el("tbody"));
    for (const d of days.slice().reverse()) {
      body.appendChild(el("tr")).append(el("td", {}, dayName(d.day)), el("td", {}, num.format(count(d.hoards))),
        el("td", {}, num.format(count(d.assets))));
    }
    $("trendTable").replaceChildren(table);
  }

  // Bars across, one row a thing, its name on the left and its number at the bar's end
  function drawRows(id, rows, unit, total) {
    const box = $(id);
    box.replaceChildren();
    if (!rows.some(r => r[1] > 0)) { box.append(el("p", { class: "chart-empty" }, "Nothing counted yet.")); return; }
    const max = Math.max(...rows.map(r => r[1]), 1);
    const list = el("ol", { class: "rows" });
    const tip = tooltip(box);
    for (const [name, value] of rows) {
      const li = el("li", { class: "row" + (name === "Other" ? " other" : "") });
      li.append(el("span", { class: "row-name" }, name));
      const track = li.appendChild(el("span", { class: "row-track" }));
      const bar = track.appendChild(el("span", { class: "row-bar" }));
      bar.style.width = Math.max(1.5, value / max * 100) + "%";
      li.append(el("span", { class: "row-value" }, total ? `${num.format(value)} · ${pct.format(value / total)}` : num.format(value)));
      li.addEventListener("pointerenter", () => {
        const r = box.getBoundingClientRect(), b = bar.getBoundingClientRect();
        tip.show(b.right - r.left, b.top - r.top, name, `About ${num.format(value)} ${unit}` + (total ? ` (${pct.format(value / total)})` : ""));
      });
      li.addEventListener("pointerleave", () => tip.hide());
      list.append(li);
    }
    box.append(list);
  }

  // Bars up, one a month, oldest on the left
  function drawMonths(id, rows) {
    const box = $(id);
    box.replaceChildren();
    if (!rows.length) { box.append(el("p", { class: "chart-empty" }, "Nothing counted yet.")); return; }
    const W = Math.max(280, box.clientWidth), H = 220, L = 40, R = 8, T = 12, B = 34;
    const yt = ticks(Math.max(...rows.map(r => r[1])));
    const top = yt[yt.length - 1], band = (W - L - R) / rows.length, bw = Math.max(6, Math.min(40, band - 6));
    // Where a count's bar top goes up the chart.
    const y = v => T + (H - T - B) * (1 - v / top);
    const svg = el("svg:svg", { viewBox: `0 0 ${W} ${H}`, width: W, height: H, role: "img",
      "aria-label": "Hoards by the month they were installed: " + rows.map(([m, v]) => `${monthName(m)} ${v}`).join(", ") });
    for (const t of yt) {
      svg.append(el("svg:line", { class: "grid", x1: L, x2: W - R, y1: y(t), y2: y(t) }));
      svg.append(el("svg:text", { class: "axis", x: L - 8, y: y(t) + 4, "text-anchor": "end" }, short.format(t)));
    }
    const tip = tooltip(box);
    const every = Math.max(1, Math.ceil(rows.length / Math.floor((W - L - R) / 46)));
    rows.forEach(([m, v], i) => {
      const cx = L + band * i + band / 2, h = y(0) - y(v);
      const g = svg.appendChild(el("svg:g", { class: "col" + (m === "Other" ? " other" : "") }));
      // rounded at the top, square on the baseline
      const r = Math.min(4, bw / 2, h);
      g.append(el("svg:path", { class: "bar", d: `M${cx - bw / 2} ${y(0)} V${y(v) + r} Q${cx - bw / 2} ${y(v)} ${cx - bw / 2 + r} ${y(v)} ` +
        `H${cx + bw / 2 - r} Q${cx + bw / 2} ${y(v)} ${cx + bw / 2} ${y(v) + r} V${y(0)} Z` }));
      g.append(el("svg:rect", { class: "hit", x: L + band * i, y: T, width: band, height: H - T - B }));
      if ((rows.length - 1 - i) % every === 0) {   // (counted from the newest month, which always has its label)
        const [yy, mm] = m.split("-").map(Number);
        svg.append(el("svg:text", { class: "axis", x: cx, y: H - 10, "text-anchor": "middle" },
          m === "Other" ? "Other" : (mm === 1 || i === 0 ? `${MONTHS[mm - 1]} ’${String(yy).slice(2)}` : MONTHS[mm - 1])));
      }
      g.addEventListener("pointerenter", () => {
        const s = svg.getBoundingClientRect();
        tip.show(cx * s.width / W, y(v) * s.height / H, m === "Other" ? "Months with fewer than 3 Hoards" : monthName(m), `About ${num.format(v)} Hoards`);
      });
      g.addEventListener("pointerleave", () => tip.hide());
    });
    box.append(svg);
  }

  // A snapshot's tally ([[name, count], ...]) as checked pairs, each count a whole number; anything else gives none.
  function pairs(obj) {
    return Array.isArray(obj) ? obj.filter(p => Array.isArray(p) && typeof p[0] === "string").map(([k, v]) => [k, count(v)]) : [];
  }

  // Draw the charts and lists from the numbers shown (all Hoards, or verified ones only).
  function draw() {
    if (!data) return;
    drawTrend();
    const { latest } = shown();
    const hoards = count(latest.hoards);
    const versions = pairs(latest.versions).sort((a, b) => (a[0] === "Other") - (b[0] === "Other") || b[1] - a[1]);
    // the seven most used, and every other version as one Other bar, so the bars still add up
    const named = versions.filter(([v]) => v !== "Other"), top = named.slice(0, 7);
    const rest = versions.reduce((s, [v, n]) => s + n, 0) - top.reduce((s, [, n]) => s + n, 0);
    drawRows("versionsChart", top.map(([v, n]) => [version(v), n]).concat(rest > 0 ? [["Other", rest]] : []), "Hoards", hoards);
    // (in order, oldest first; "Other" is the months too small to show on their own, so it goes last)
    const months = pairs(latest.since).sort((a, b) => (a[0] === "Other") - (b[0] === "Other") || a[0].localeCompare(b[0]));
    drawMonths("sinceChart", months);
    const sizes = new Map(pairs(latest.sizes));
    drawRows("sizesChart", SIZES.map(([k, name]) => [name, sizes.get(k) || 0]), "Hoards", hoards);
    const releases = (data.downloads && Array.isArray(data.downloads.releases) ? data.downloads.releases : [])
      .filter(r => r && typeof r.version === "string").slice(0, 8);
    drawRows("releasesChart", releases.map(r => [version(r.version), count(r.downloads)]), "downloads");
  }

  // Fill in the tiles and the update line from the numbers shown.
  function tiles() {
    const { latest, days } = shown();
    const hoards = count(latest.hoards), assets = count(latest.assets);
    $("tileHoards").textContent = num.format(hoards);
    const weekAgo = days.length > 7 ? count(days[days.length - 8].hoards) : 0;
    const change = weekAgo ? (hoards - weekAgo) / weekAgo : 0;
    $("tileHoardsNote").textContent = !weekAgo ? "" : Math.abs(change) < 0.005 ? "The same as a week before" :
      `${change > 0 ? "Up" : "Down"} ${pct.format(Math.abs(change))} on a week before`;
    $("tileAssets").textContent = num.format(assets);
    $("tileAssetsNote").textContent = hoards ? `About ${num.format(Math.round(assets / hoards))} each` : "";
    const top = pairs(latest.versions).filter(p => p[0] !== "Other").sort((a, b) => b[1] - a[1])[0];
    $("tileVersion").textContent = top ? version(top[0]) : "–";
    $("tileVersionNote").textContent = top && hoards ? `Run by ${pct.format(top[1] / hoards)} of them` : "";
    const dl = data.downloads || {};
    $("tileDownloads").textContent = num.format(count(dl.total));
    const newest = Array.isArray(dl.releases) && dl.releases[0];
    $("tileDownloadsNote").textContent = newest && typeof newest.version === "string" ?
      `${num.format(count(newest.downloads))} for ${version(newest.version)}` : "";
    const when = new Date(data.updated);
    $("statsUpdated").textContent = isNaN(when) ? "" :
      `Updated ${when.toLocaleString("en", { dateStyle: "medium", timeStyle: "short" })}. The numbers are rough estimates for ${latest.day ? dayName(latest.day) : "yesterday"}, and change every 12 hours.` +
      (state.verified ? " Showing verified Hoards only." : "");
  }

  for (const b of document.querySelectorAll("[data-trend], [data-range]")) {
    b.addEventListener("click", () => {
      const group = b.dataset.trend ? "trend" : "range";
      state[group] = group === "trend" ? b.dataset.trend : Number(b.dataset.range);
      for (const o of b.parentElement.children) o.setAttribute("aria-pressed", String(o === b));
      if (data) drawTrend();
    });
  }
  // Verified Hoards only: every number from verified Hoards alone, and GitHub's downloads (which aren't Hoards)
  // out of view; remembered in this browser, where it can be
  const only = $("verifiedOnly"), ONLY = "hoard-stats-verified-only";
  // Show all Hoards' numbers, or verified ones only, and remember which.
  const showOnly = on => {
    only.checked = state.verified = on;
    document.querySelector("main").classList.toggle("verified-only", on);
  };
  try { showOnly(localStorage.getItem(ONLY) === "1"); } catch (e) { showOnly(false); }
  only.addEventListener("change", () => {
    showOnly(only.checked);
    try { localStorage.setItem(ONLY, only.checked ? "1" : "0"); } catch (e) { /* (not kept: this visit only) */ }
    if (data) { tiles(); draw(); }
  });
  let resize = 0;
  window.addEventListener("resize", () => { clearTimeout(resize); resize = setTimeout(draw, 150); });

  fetch(STATS, { credentials: "omit" })
    .then(r => { if (!r.ok) throw new Error(String(r.status)); return r.json(); })
    .then(json => {
      if (!json || json.schema !== 1 || !Array.isArray(json.days)) throw new Error("not the counter's snapshot");
      data = { ...json, days: json.days.filter(d => d && /^\d{4}-\d{2}-\d{2}$/.test(d.day)) };
      tiles();
      draw();
    })
    .catch(() => {
      $("statsUpdated").textContent = "The numbers aren't available right now. Try again later.";
      document.querySelector("main").classList.add("stats-missing");
    });
})();
