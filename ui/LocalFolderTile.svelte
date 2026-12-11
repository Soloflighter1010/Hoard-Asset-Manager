<script>
  // One of Local's folders as a tile (issue #479's folders, drawn as Projects' are: ui/FolderTile.svelte), at the start
  // of Local's grid while all of it is shown: a folder in Hoard's gold with its first products' pictures tucked into it
  // (ui/FolderArt.svelte), its name and how many it holds. What's in a folder is in its tile, not loose in the grid.
  // The button keeps what Downloads' clicks, right-clicks and drops read, as the folders in its filters do
  // (ui/LocalFolders.svelte): data-lg (its place) and data-lgroup (its name). Choosing it shows only what's in it; a
  // product dropped on it goes in it. What's wrong with what's in it, or an update for it, is said under its name, as
  // Projects' folders say "updates inside": problems (how many have something wrong), updates (how many have one).
  import FolderArt from './FolderArt.svelte';
  let { name, index, count, papers = [], problems = 0, updates = 0, tr = s => s } = $props();
  const note = $derived(problems ? tr("problems inside") : updates ? tr("updates inside") : "");
</script>

<button class="lf-tile" data-lg={index} data-lgroup={name}
        aria-label={(count === 1 ? tr("Folder {0}, 1 product", name) : tr("Folder {0}, {1} products", name, count)) + (note ? ", " + note : "")}>
  <span class="fold" aria-hidden="true"><FolderArt {count} {papers} square /></span>
  <span class="nm" translate="no">{name}</span>
  <span class="cr">{tr(count === 1 ? "1 product" : "{0} products", count)}{#if note}{" · "}<span class:bad={problems}>{note}</span>{/if}</span>
</button>

<style>
  /* as a product's tile is (library.html's .slot): its picture square, its name under it, then how many */
  button { display: flex; flex-direction: column; gap: 7px; min-width: 0; padding: 0; border: 0; background: none;
    color: inherit; font: inherit; text-align: left; cursor: pointer; }
  button:focus-visible { outline: none; }
  .fold { position: relative; display: block; aspect-ratio: 1 / 1; transition: transform .15s ease-out; }
  /* (lifted and ringed as a product's picture is; in Workbench's list the row is, below) */
  :global(html:not([data-style="workbench"])) button:hover .fold { transform: translateY(-3px); }
  :global(html:not([data-style="workbench"])) button:focus-visible .fold { outline: 3px solid var(--gold); outline-offset: 3px; border-radius: 12px; }
  .bad { color: var(--warn); }
  .nm { font-weight: 700; font-size: 14.5px; line-height: 1.3; overflow-wrap: anywhere; display: -webkit-box;
    -webkit-line-clamp: 2; -webkit-box-orient: vertical; overflow: hidden; }
  .cr { margin-top: -3px; font-size: 13px; color: var(--dust); }
  :global(body.less-motion) .fold { transition: none; }
  @media (prefers-reduced-motion: reduce) { .fold { transition: none; } }
  /* Workbench's grid is a list: the folder is a row, as a product is there (looks.css) */
  :global([data-style="workbench"]) button { --wb-pic: clamp(40px, calc(var(--slot-size, 172px) * .4), var(--wb-pic-max, 120px));
    display: grid; grid-template-columns: var(--wb-pic) minmax(0, 1fr); grid-template-areas: "art nm" "art cr";
    align-items: center; gap: 0 12px; min-height: calc(var(--wb-pic) + 12px); padding: 6px 12px; border-top: 1px solid var(--seam); }
  :global([data-style="workbench"]) button:first-child { border-top: 0; }
  :global([data-style="workbench"]) button:hover { background: var(--stone); }
  :global([data-style="workbench"]) button:focus-visible { outline: 2px solid var(--gold); outline-offset: -2px; }
  :global([data-style="workbench"]) .fold { grid-area: art; width: var(--wb-pic); }
  :global([data-style="workbench"]) .nm { grid-area: nm; align-self: end; font-size: 14px; -webkit-line-clamp: 1; }
  :global([data-style="workbench"]) .cr { grid-area: cr; align-self: start; margin-top: 0; font-size: 12.5px; }
</style>
