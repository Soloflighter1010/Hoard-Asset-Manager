<script>
  // What Hoard for Unity found in a project (shared.js, pjReport): its products as tiles (ProjectTiles), and the credits
  // to give, in the style chosen, to copy (or to make a set of what's in it).
  import ProjectTiles from './ProjectTiles.svelte';
  let { m, tr } = $props();
</script>

<div class="proj"><h4>{tr("What Hoard for Unity found in it")}</h4>{#if m.tiles.length}<ProjectTiles m={{ tiles: m.tiles }} {tr} />{:else}<p class="none">{tr("Nothing from Hoard is in it yet.")}</p>{/if}<h4
>{tr("Credits")}</h4><div class="row"><select data-proj-style aria-label={tr("Credits style")}>{#each m.styles as [k, v], i (i)}<option value={k} selected={k === m.style}>{v}</option>{/each}</select
><button class="ghost sm" data-proj="copy">{tr("Copy")}</button>{#if m.set}<button class="ghost sm" data-proj="set">{tr("Make a set")}</button>{/if}</div
><textarea readonly aria-label={tr("Credits")} value={m.text}></textarea><p class="hint">The same list as <strong>Create Credits List</strong> in Unity, with what you changed there.</p></div>
