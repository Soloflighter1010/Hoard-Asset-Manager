<script>
  // Projects' view around its parts (shared.js, drawProjects): a place for each part (mark: tabs, top, items, side,
  // detail, unlisted, page, add, git, screen: filled by ui/projects.js), and the few lines of its own a view has: a line
  // saying there's nothing (none), the way back, a heading, a path, a row of buttons, a hint, a report
  // (ProjectReport), products as tiles (ProjectTiles), From your library when it has nothing (empty), and the list's area (its folders' sidebar, the list and the chosen project's details).
  import ProjectReport from './ProjectReport.svelte';
  import ProjectTiles from './ProjectTiles.svelte';
  let { pieces, tr } = $props();
</script>

{#snippet mark(name)}{#if name === "side"}<div data-pj-side hidden></div>{:else if name === "top"}<span data-pj-top hidden></span
  >{:else if name === "tabs"}<span data-pj-tabs hidden></span>{:else if name === "items"}<span data-pj-items hidden></span
  >{:else if name === "detail"}<span data-pj-detail hidden></span>{:else if name === "unlisted"}<span data-pj-unlisted hidden></span
  >{:else if name === "page"}<span data-pj-page hidden></span>{:else if name === "add"}<span data-pj-add hidden></span
  >{:else if name === "git"}<span data-pj-git hidden></span>{:else if name === "screen"}<span data-pj-screen hidden></span>{/if}{/snippet}
{#each pieces as p, i (i)}{#if p.mark}{@render mark(p.mark)}{:else if p.none != null}<p class="none">{p.none}</p
  >{:else if p.back}<button class="linkish pj-back" data-pj={p.back[0]}>{p.back[1]}</button
  >{:else if p.h3}<h3 class="pj-h" translate={p.h3[1] ? "no" : undefined}>{p.h3[0]}</h3
  >{:else if p.meta != null}<p class="meta" translate="no">{p.meta}</p
  >{:else if p.row}<div class="row">{#each p.row as b, j (j)}<button class="ghost sm" data-pj={b.pj} data-path={b.path}>{b.text}</button>{/each}</div
  >{:else if p.hint != null}<p class="hint">{p.hint}</p
  >{:else if p.report}<ProjectReport m={p.report} {tr} />{:else if p.area}<div class={p.area.side ? "pj-area with-side" : "pj-area"}>{#if p.area.side}{@render mark("side")}{/if}<div class="pj-pane"
    >{#if p.area.empty}<p class="none">{p.area.empty}</p>{/if}<div class={p.area.chosen ? "pj-split with-detail" : "pj-split"}><div class="pj-items"
      >{@render mark("items")}</div>{#if p.area.chosen}{@render mark("detail")}{/if}</div></div></div
  >{:else if p.tiles}<ProjectTiles m={p.tiles} {tr} />{:else if p.empty}<div class="empty pj-empty"><h2>{tr("Nothing from your library in it yet")}</h2><p
    >{tr("Add assets you've downloaded, and Hoard puts them in the project, with the packages they need.")}</p><button class="primary" data-pj="addprod">{tr("Add assets")}</button></div
  >{/if}{/each}
