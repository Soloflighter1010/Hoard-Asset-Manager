<script>
  // The Stores window's rows: each store with whether it's read and when, its buttons (Sign in or Add API key, Refresh,
  // Quick refresh, Download, Import pages, Sign out: each by its data attribute, off while a task runs), what went
  // wrong with it (Create report), the Payhip shops found on their own addresses (Review), and how its last reads went
  // (store health: what to do, and Report a problem with GitHub's fixed address). A store Hoard no longer reaches
  // (5.2.1) has its own site to open in your browser and Bring back from a backup in their place. The stores you haven't
  // said you use have a button each, to add one and sign in to it (add; first: you have none yet).
  let { m, tr } = $props();
</script>

{#each m as r, i (i)}{#if r.add}<div class="store-row store-add"><span class="nm">{r.first ? tr("Which stores do you buy from?") : tr("Add a store")}</span
  ><span class="meta">{tr("Choose one to sign in to it. Hoard reads what you own there, using your own sign-in.")}</span
  ><span class="adds">{#each r.add as s (s.store)}<button class="ghost sm" data-add-store={s.store} aria-label={tr("Add {0}", s.label)}><span
    class="dot {s.store}"></span>{s.label}</button>{/each}</span></div
>{:else if r.retired}<div class="store-row retired" data-retired={r.store}><span class="nm"><span class="dot {r.store}"></span>{r.label}</span
  ><span class="meta">{tr("Managed by hand") + (r.kept ? " · " + r.kept : "")}</span
  ><span class="btns"><a class="ghost sm" href={r.site} target="_blank" rel="noopener noreferrer">{tr("Open {0}", r.label)}<span
    class="visually-hidden">{" " + tr("(opens in your browser)")}</span></a><button class="ghost sm" data-bring-back={r.store}>{tr("Bring back from a backup…")}</button></span
  ><span class="err info">{r.why}</span></div
>{:else}<div class="store-row"><span class="nm"><span class="dot {r.store}"></span>{r.label}</span><span class="meta">{r.meta}</span><span class="btns"
  >{#if r.itch}<button class="ghost sm" data-login={r.store} disabled={r.busy}>{r.key ? "Change API key" : "Add API key"}</button
  >{:else if !r.signedIn}<button class="ghost sm" data-login={r.store} disabled={r.busy}>Sign in</button
  >{/if}<button class="ghost sm" data-refresh={r.store} disabled={r.busy}>Refresh</button
  >{#if !r.imported}<button class="ghost sm" data-quick={r.store} disabled={r.busy}>Quick refresh</button>{/if}{#if r.download}<button
    class="ghost sm" data-download={r.store} disabled={r.busy}>Download</button>{/if}{#if r.import}<button
    class="ghost sm" data-import={r.store} disabled={r.importing}>Import pages</button>{/if}{#if r.signedIn}<button
    class="ghost sm" data-logout={r.store} disabled={r.busy}>Sign out</button>{/if}</span
  >{#if r.err}<span class={r.err.info ? "err info" : "err"}>{r.err.text + (r.err.info ? "" : " ")}{#if !r.err.info}<button class="linkish"
    data-report-store={r.store}>Create report</button>{/if}</span>{/if}{#if r.found}<span class="found">{r.found + " "}<button class="linkish"
    data-review-shops>Review</button></span>{/if}{#if r.health}<span class="store-health meta">{r.health}</span>{/if}{#each r.problems as p, j (j)}<span
    class="store-health err">{p.text + " "}{#if p.href}<a href={p.href} target="_blank" rel="noopener noreferrer">{tr("Report a problem")}</a>{/if}</span>{/each}</div
>{/if}{/each}
