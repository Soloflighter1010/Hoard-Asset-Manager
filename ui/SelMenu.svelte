<script>
  // The selection's menu (from a bar button, or a right-click): each group's actions (data-i, their place in the
  // menu, as the page runs them), under the group's name when there's more than one, with a line between groups. An
  // action can say what it does (hint), under its name, and said with it (its description) to a screen reader. One of
  // a group's main ones (main: its picture's name, as Sets' Take out of, New set from these and Add to another set)
  // stands out, with its picture; a minor one (the sets you added to last) is quieter, under its own heading (sub, on
  // the first of them), named in full for a screen reader (name: "Add to Hats").
  let { m } = $props();
</script>

{#snippet picture(name)}{#if name === 'minus'}<svg viewBox="0 0 16 16" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="round" aria-hidden="true"><circle cx="8" cy="8" r="6"/><path d="M5.2 8h5.6"/></svg>{:else if name === 'plus'}<svg viewBox="0 0 16 16" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="round" aria-hidden="true"><circle cx="8" cy="8" r="6"/><path d="M8 5.2v5.6M5.2 8h5.6"/></svg>{:else if name === 'find'}<svg viewBox="0 0 16 16" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="round" aria-hidden="true"><circle cx="7" cy="7" r="4.6"/><path d="M10.5 10.5 14 14"/></svg>{/if}{/snippet}
{#each m as g, gi (gi)}{#if g.head}<p class="selmenu-h" role="presentation">{g.head}</p>{/if}{#each g.items as it, j (j)}{#if it.sub}<p
  class="selmenu-sub" role="presentation">{it.sub}</p>{/if}<button
  role="menuitem" class={[it.danger && "danger", it.main && "main", it.minor && "minor"].filter(Boolean).join(" ")} data-i={it.i}
  translate={it.raw ? "no" : undefined} aria-label={it.name || undefined}
  aria-describedby={it.hint ? `selmenu-hint-${it.i}` : undefined}>{#if it.main}{@render picture(it.main)}{/if}<span class="selmenu-l">{it.label}</span>{#if it.hint}<span
  class="selmenu-hint" id={`selmenu-hint-${it.i}`} aria-hidden="true">{it.hint}</span>{/if}</button>{/each
}{#if gi < m.length - 1}<!-- svelte-ignore a11y_no_redundant_roles --><hr role="separator">{/if}{/each}
