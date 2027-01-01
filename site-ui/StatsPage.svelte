<script>
  // Hoard in numbers (stats.html): the headline numbers and charts, from the counter's latest snapshot (stats-core.js
  // reads it). The page asks the counter for that one file and nothing else, and draws every value as text. How rough the
  // numbers are, and what's counted, are the page's own HTML, under this.
  import { onMount } from "svelte";
  import { read, numbers, num, dayName } from "./stats-core.js";
  import { LANG, tr } from "./say.js";
  import StatsTrend from "./StatsTrend.svelte";
  import StatsRows from "./StatsRows.svelte";
  import StatsMonths from "./StatsMonths.svelte";
  const STATS = "https://hoard-stats.furryup.link/v1/stats", ONLY = "hoard-stats-verified-only";
  const WHAT = [["hoards", "Hoards"], ["assets", "Assets"]], BACK = [[30, "30 days"], [90, "90 days"], [365, "A year"]];

  let data = $state.raw(null), missing = $state(false), what = $state("hoards"), back = $state(90);
  // Verified Hoards only: every number from verified Hoards alone, and GitHub's downloads (which aren't Hoards) out of
  // view; remembered in this browser, where it can be
  let verified = $state((() => { try { return localStorage.getItem(ONLY) === "1"; } catch (e) { return false; } })());
  const n = $derived(data ? numbers(data, verified) : null);
  const updated = $derived.by(() => {
    if (missing) return "The numbers aren't available right now. Try again later.";
    if (!data) return "Reading the latest numbers…";
    const when = new Date(data.updated);
    return isNaN(when) ? "" : tr("Updated {0}. The numbers are rough estimates for {1}, and change every 12 hours.",
      when.toLocaleString(LANG, { dateStyle: "medium", timeStyle: "short" }), n.day ? dayName(n.day) : tr("yesterday")) + (verified ? " " + tr("Showing verified Hoards only.") : "");
  });
  // Remember which are shown.
  function chosen() {
    try { localStorage.setItem(ONLY, verified ? "1" : "0"); } catch (e) { /* (not kept: this visit only) */ }
  }
  // (the page's styles go by these: .downloads-part is hidden, and what's missing is faded)
  $effect(() => {
    const main = document.getElementById("main");
    main.classList.toggle("verified-only", verified);
    main.classList.toggle("stats-missing", missing);
  });
  onMount(async () => {
    try {
      const r = await fetch(STATS, { credentials: "omit" });
      if (!r.ok) throw new Error(String(r.status));
      data = read(await r.json());
    } catch (e) { missing = true; }
  });
</script>

{#snippet tile(label, id, value, note, cls = "")}
  <div class="stat-tile{cls}"><span class="stat-label">{label}</span><span class="stat-value" {id}>{value}</span><span class="stat-note" id="{id}Note">{note}</span></div>
{/snippet}

<section class="page-head">
  <h1>Hoard in numbers</h1>
  <p class="lede">How many Hoards are out there, which versions they run and how many assets they look after.
    Counted only from Hoards whose owners turned on <strong>Share anonymous counts</strong>, plus GitHub's own
    download counts. No names, no IDs, no IP addresses. Every number here is a rough estimate: see
    <a href="#roughTitle">how rough</a>.</p>
  <p class="stats-updated" id="statsUpdated" aria-live="polite">{updated}</p>
  <label class="stats-only"><span>Verified Hoards only</span><input type="checkbox" role="switch" id="verifiedOnly" bind:checked={verified} onchange={chosen}></label>
  <p class="stats-only-note">Every number then comes only from Hoards running a version of Hoard that's been
    released, and GitHub's download counts are hidden.</p>
</section>

<section class="stats-tiles" aria-label="The headline numbers">
  {@render tile("Hoards counted yesterday, about", "tileHoards", n ? num(n.hoards) : "–", n ? n.hoardsNote : "")}
  {@render tile("Assets they look after, about", "tileAssets", n ? num(n.assets) : "–", n ? n.assetsNote : "")}
  {@render tile("Most used version", "tileVersion", n ? n.version : "–", n ? n.versionNote : "")}
  {@render tile("Installer downloads, about", "tileDownloads", n ? num(n.downloads) : "–", n ? n.downloadsNote : "", " downloads-part")}
</section>

<section class="stats-panel" aria-labelledby="trendTitle">
  <div class="panel-head">
    <h2 id="trendTitle">Every day</h2>
    <div class="toggle" role="group" aria-label="What the chart shows">
      {#each WHAT as [k, name] (k)}<button type="button" class="toggle-btn" data-trend={k} aria-pressed={what === k} onclick={() => (what = k)}>{name}</button>{/each}
    </div>
    <div class="toggle" role="group" aria-label="How far back">
      {#each BACK as [k, name] (k)}<button type="button" class="toggle-btn" data-range={k} aria-pressed={back === k} onclick={() => (back = k)}>{name}</button>{/each}
    </div>
  </div>
  {#if n}<StatsTrend days={n.days.slice(-back)} {what} />{:else}<div class="chart" id="trendChart"></div>{/if}
</section>

<div class="stats-pair">
  <section class="stats-panel" aria-labelledby="versionsTitle">
    <h2 id="versionsTitle">Versions in use</h2>
    <p class="panel-note">Yesterday's Hoards, by the version they ran.</p>
    {#if n}<StatsRows id="versionsChart" rows={n.versions} unit="Hoards" total={n.hoards} />{:else}<div class="chart" id="versionsChart"></div>{/if}
  </section>
  <section class="stats-panel" aria-labelledby="sinceTitle">
    <h2 id="sinceTitle">When they started</h2>
    <p class="panel-note">Yesterday's Hoards, by the month each was installed.</p>
    {#if n}<StatsMonths id="sinceChart" rows={n.months} />{:else}<div class="chart" id="sinceChart"></div>{/if}
  </section>
</div>

<div class="stats-pair with-downloads">
  <section class="stats-panel" aria-labelledby="sizesTitle">
    <h2 id="sizesTitle">How big libraries are</h2>
    <p class="panel-note">Yesterday's Hoards, by how many assets each looks after.</p>
    {#if n}<StatsRows id="sizesChart" rows={n.sizes} unit="Hoards" total={n.hoards} />{:else}<div class="chart" id="sizesChart"></div>{/if}
  </section>
  <section class="stats-panel downloads-part" aria-labelledby="releasesTitle">
    <h2 id="releasesTitle">Downloads by release</h2>
    <p class="panel-note">From GitHub, for the newest releases, updates and re-downloads included. Betas are marked β.</p>
    {#if n}<StatsRows id="releasesChart" rows={n.releases} unit="downloads" />{:else}<div class="chart" id="releasesChart"></div>{/if}
  </section>
</div>
