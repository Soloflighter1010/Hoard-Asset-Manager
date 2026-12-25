<script>
  // A product's tile, the same in the Library and Downloads (products.js's productTile gives each view's values): its
  // picture (a node of products.js's own, kept between redraws so a tile drawn again doesn't flicker: issue #406), its
  // store's colour on the spine, its marks (18+, what's wrong with it, a note, downloaded) and badges (New, Update,
  // ×2...), then its name, creator and the row view's store, state and day. What's clicked, dragged and selected is read
  // from the button as before (its class, data-key or data-id, aria-current).
  let { m } = $props();
  // Put the picture products.js made (or kept) first in the art, before the spine and the marks.
  const picture = art => { if (m.picture) art.prepend(m.picture); };
  // Hoard's own page on a store: the mascot peeks over the edge of its picture (ui/InOwnHoard.svelte has the rest).
  const peek = $derived(m.itself && typeof window.mascotMarkup === 'function' ? window.mascotMarkup('idle') : '');
  const scheme = node => { if (typeof window.mascotScheme === 'function') window.mascotScheme(node); };
</script>

<!-- (no space between the tile's parts: a space would be laid out in the row view and between the marks) -->
<button draggable="true" class={m.cls} aria-label={m.label} aria-current={m.current ? "true" : undefined}
        data-key={m.key === "key" ? m.id : undefined} data-id={m.key === "id" ? m.id : undefined}
  ><span class="art" {@attach picture}
    ><i class={m.notch.cls} data-s={m.notch.s} data-all={m.notch.all} style:--c2={m.notch.other ? `var(--${m.notch.other})` : undefined}></i
    ><i class="tick" aria-hidden="true"></i
    >{#if m.adult}<span class="adult-mark" title={m.adult} aria-hidden="true" translate="no">18+</span>{/if}{#if m.problem}<span
      class={m.problem.changed ? "problem-mark change-mark" : "problem-mark"} title={m.problem.title} aria-hidden="true"
      ><svg viewBox="0 0 16 16" fill="none" stroke="currentColor" stroke-width="1.7" stroke-linecap="round" stroke-linejoin="round"
        ><path d={m.problem.changed ? "M10.6 2.8 13.2 5.4 6 12.6 2.8 13.2 3.4 10zM9.2 4.2 11.8 6.8" : "M8 2.2 14.3 13.3H1.7zM8 6.4v3.4M8 11.6v.1"}></path></svg></span
    >{/if}{#if m.note}<span class="note-mark" title={m.note} aria-hidden="true"
      ><svg viewBox="0 0 16 16" fill="none" stroke="currentColor" stroke-width="1.7" stroke-linecap="round" stroke-linejoin="round"
        ><path d="M3.5 2.5h6.2l2.8 2.8v8.2h-9zM6 7.5h4M6 10h4"></path></svg></span
    >{/if}{#if m.downloaded}<span class="ondisk-mark" title={m.downloaded} aria-hidden="true"
      ><svg viewBox="0 0 16 16" fill="none" stroke="currentColor" stroke-width="1.7" stroke-linecap="round" stroke-linejoin="round"
        ><path d="M8 2v7.5M4.8 6.5 8 9.7l3.2-3.2M2.5 11v2.5h11V11"></path></svg></span
    >{/if}<span class="badges">{#each m.badges as b, i (i)}<span class="badge {b.kind || ''}" aria-hidden={b.hidden ? "true" : undefined}>{b.text}</span>{/each}</span
    >{#if peek}<span class="itself-peek" aria-hidden="true" {@attach scheme}>{@html peek}</span>{/if}</span
  ><span class={m.nameCls} translate="no">{m.name}</span
  ><span class="cr">{m.size ? m.size + " · " : ""}<span translate="no">{m.creator}</span></span
  ><span class="row-meta" aria-hidden="true"
    ><span class="rm-store"><span class="dot {m.store}"></span>{m.storeName}</span
    ><span class="rm-state {m.statusKind || ''}">{m.status}</span
    ><span class="rm-when">{m.added}</span
  ></span
  >{#if m.tags.length}<span class="tile-tags" translate="no">{#each m.tags as t, i (i)}<span>{t}</span>{/each}</span>{/if}</button>
