<script>
  // The selection's menu (from a bar button, or a right-click): each group's actions (data-i, their place in the
  // menu, as the page runs them), under the group's name when there's more than one, with a line between groups. An
  // action can say what it does (hint), under its name, and said with it (its description) to a screen reader.
  let { m } = $props();
</script>

{#each m as g, gi (gi)}{#if g.head}<p class="selmenu-h" role="presentation">{g.head}</p>{/if}{#each g.items as it, j (j)}<button
  role="menuitem" class={it.danger ? "danger" : ""} data-i={it.i} translate={it.raw ? "no" : undefined}
  aria-describedby={it.hint ? `selmenu-hint-${it.i}` : undefined}><span class="selmenu-l">{it.label}</span>{#if it.hint}<span
  class="selmenu-hint" id={`selmenu-hint-${it.i}`} aria-hidden="true">{it.hint}</span>{/if}</button>{/each
}{#if gi < m.length - 1}<!-- svelte-ignore a11y_no_redundant_roles --><hr role="separator">{/if}{/each}
