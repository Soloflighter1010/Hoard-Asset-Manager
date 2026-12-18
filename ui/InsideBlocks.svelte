<script>
  // Look inside's file tree (downloads.js, drawInside): what's in a package or a .zip, as its parts in order. A part is a
  // line ({sum}, {note}, {more}), a list of folders and files ({list}), a package's folders still to draw ({slot}: drawn
  // when it's opened, so a package of thousands opens at once), or a package or the zip's files folded ({fold}). Each
  // file or folder has its tick to take it out, and a file its picture (or its type), its code mark and its size.
  import Self from './InsideBlocks.svelte';
  let { m, tr } = $props();
</script>

{#snippet pick(p)}<input type="checkbox" class="pick" data-pick={p.key} data-count={p.count} checked={p.on} disabled={p.under} aria-label={p.label}>{/snippet}
{#snippet code(c)}<span class={c.cls} title={c.title}>{c.kind}{#if c.editor}{" · " + c.editor}{/if}{#if c.tool}{" · "}<span translate="no">{c.tool}</span>{/if}</span>{/snippet}
{#each m as b, i (i)}{#if b.sum != null}<p class="sum">{b.sum}</p
  >{:else if b.note != null}<p class="note">{b.note}</p
  >{:else if b.more != null}<p class="more">{b.more}</p
  >{:else if b.slot}<div data-pkg-node></div
  >{:else if b.fold}<details class={b.fold.cls} open={b.fold.open} data-pkg={b.fold.n}
    >{#if b.fold.own}<summary translate="no">{b.fold.summary}</summary>{:else}<summary>{b.fold.summary}</summary>{/if}<Self m={b.fold.blocks} {tr} /></details
  >{:else if b.list}<ul class={b.list.cls}>{#each b.list.items as it, j (j)}{#if it.dir}<li><details data-node
      ><summary>{@render pick(it.pick)}<span translate="no">{it.dir}</span><span class="n">{it.n}</span></summary></details></li
    >{:else}<li class={it.f ? "f" : undefined}>{@render pick(it.pick)}{#if it.zip}<span class="pv" aria-hidden="true">zip</span
      >{:else if it.src}<img class="pv" loading="lazy" alt="" src={it.src}>{:else if it.ext != null}<span class="pv" aria-hidden="true">{it.ext}</span
      >{/if}<span class="nm" translate="no">{it.name + (it.code ? " " : "")}{#if it.code}{@render code(it.code)}{/if}{#if it.where}<small>{it.where}</small>{/if}</span
      ><span class="sz">{it.size}</span></li
    >{/if}{/each}</ul
  >{/if}{/each}
