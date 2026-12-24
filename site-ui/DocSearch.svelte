<script>
  // The docs' search (docs/*.html): every section of every page (search.json, built with the docs), found by its
  // heading and words as they're typed in the page's search box, best first. Each result is drawn as text.
  let { box } = $props();
  let sections = null, hits = $state([]), shown = $state(false), list;
  const none = $derived(box.dataset.none || "Nothing in the docs matches that.");   // (in the page's own language)

  // The docs' search index, read once.
  const load = () => sections || fetch("search.json").then(r => r.json()).then(j => (sections = Array.isArray(j) ? j : []))
    .catch(() => (sections = []));
  // Text folded for searching: lower case, without accents.
  const norm = s => String(s).toLowerCase().normalize("NFKD").replace(/[\u0300-\u036f]/g, "");
  // Show the docs' sections that have every word searched for.
  async function find() {
    const words = norm(box.value).split(/\s+/).filter(Boolean);
    if (!words.length) { hits = []; shown = false; return; }
    const all = await load();
    hits = all.map(s => {
      const head = norm(s.heading), text = norm(s.text);
      if (!words.every(w => head.includes(w) || text.includes(w))) return null;
      return { s, score: words.filter(w => head.includes(w)).length * 3 + (s.anchor ? 0 : 1) };
    }).filter(Boolean).sort((a, b) => b.score - a.score).slice(0, 12).map(h => h.s);
    shown = true;
  }

  $effect(() => {
    let timer;
    // Typed: found again in a moment.
    const typed = () => { clearTimeout(timer); timer = setTimeout(find, 120); };
    // Enter opens the first result; Escape empties the box.
    const key = e => {
      if (e.key === "Enter") { const first = list.querySelector("a"); if (first) location.href = first.href; }
      if (e.key === "Escape") { box.value = ""; find(); }
    };
    // "/" goes to the search box, as in the app.
    const slash = e => { if (e.key === "/" && !e.target.closest("input, textarea")) { e.preventDefault(); box.focus(); } };
    box.addEventListener("input", typed);
    box.addEventListener("focus", load, { once: true });
    box.addEventListener("keydown", key);
    document.addEventListener("keydown", slash);
    return () => {
      clearTimeout(timer);
      box.removeEventListener("input", typed);
      box.removeEventListener("keydown", key);
      document.removeEventListener("keydown", slash);
    };
  });
</script>

<ol id="docResults" hidden={!shown} bind:this={list}>
  {#each hits as s}<li><a href={s.page + (s.anchor ? "#" + s.anchor : "")}>{s.heading}<small>{s.anchor ? s.title : ""}</small></a></li>{/each}
  {#if shown && !hits.length}<li class="none">{none}</li>{/if}
</ol>
