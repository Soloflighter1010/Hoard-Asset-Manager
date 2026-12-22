<script>
  // Downloads' tabs beside the stores': each library folder (once there's more than the downloads folder), or, in
  // Local, the store each product's page is on, with how many each has. downloads.js marks the one chosen (by its
  // data-lib or data-source) and chooses by it.
  let { m } = $props();
</script>

<span class="tabsep" aria-hidden="true"></span>{#each m.libs || [] as l, i (i)}<button role="radio" data-lib={l.n} aria-checked="false"
  class={l.away ? "away" : ""} title={l.title}><svg viewBox="0 0 20 20" fill="none" stroke="currentColor" stroke-width="1.6" aria-hidden="true"
  ><rect x="2.5" y="5" width="15" height="10" rx="2.5"></rect><circle cx="14" cy="10" r="1" fill="currentColor"></circle><path d="M5.5 10h5"></path></svg
  >{l.label}<span class="n">{l.n_}</span></button>{/each}{#each m.sources || [] as s, i (i)}<button role="radio" data-source={s.key}
  aria-checked="false">{s.label}<span class="n">{s.n}</span></button>{/each}
