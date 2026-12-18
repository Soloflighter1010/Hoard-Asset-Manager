<script>
  // Products as their library tiles, in Projects (shared.js, pjTiles): what went into a project (with its files and
  // Take out...), New project's From your library (with Leave out), or what Hoard for Unity found in one (with how it's
  // used, and Update). Each has its picture (the page's own node, put in first: products.js's productPicture), or its
  // initials when it isn't in your library now, its store's colour, its name and creator; one in your library opens it.
  let { m, tr } = $props();
  // Put a tile's picture (the page's node) first in its art, before the spine.
  const picture = p => art => { if (p) art.prepend(p); };
</script>

{#snippet inner(t)}<span class="art" {@attach picture(t.picture)}
  >{#if !t.picture}<span class="ph" style:--h={t.hue} translate="no"><b>{t.initials}</b></span>{/if}<i class={t.notch.cls} data-s={t.notch.s} data-all={t.notch.all}></i></span
  ><span class="nm-t" translate="no">{t.name}</span><span class="cr" translate="no">{t.creator}</span>{/snippet}
<div class="grid pj-tiles">{#each m.tiles as t, i (i)}<div class="slot ext pj-tile {t.store}" data-takeout={t.takeout}
  >{#if t.id != null}<button class="ext-main" data-pj="showitem" data-id={t.id}>{@render inner(t)}</button
  >{:else}<span class="ext-main">{@render inner(t)}</span>{/if}<span class="pj-below"
    >{#if t.files}<details class="pj-files" data-files-of={t.takeout} open={t.files.open}><summary>{t.files.summary}</summary
      >{#each t.files.items as f, j (j)}<span class="pj-file" translate="no" title={f.title}>{f.label}</span>{/each}</details
      ><button class="ghost sm" data-pj="takeout" data-key={t.takeout}>{tr("Take out...")}</button
    >{:else if t.picks}{#if t.picks.items.length > 1}<details class="pj-files"><summary>{t.picks.summary}</summary><span class="pj-chips"
        >{#each t.picks.items as x, j (j)}<button class="pill" data-pj="unpick" data-i={x.i} title={tr("Leave out")}><span translate="no">{x.label}</span><span aria-hidden="true">×</span></button>{/each}</span></details
      >{:else}<span class="pj-file" translate="no">{t.picks.items[0].label}</span>{/if}<button class="ghost sm" data-pj="unpickall" data-key={t.picks.key}>{tr("Leave out")}</button
    >{:else if t.used}<span class="st {t.used.status}">{t.used.text}</span>{#if t.used.update}{" "}<span class="upd">{tr("Update")}</span>{/if}{/if}</span
></div>{/each}</div>
