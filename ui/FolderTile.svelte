<script>
  // Issue #424: a folder of projects (projects dropped on each other, #281) drawn as a folder in Hoard's gold, with its
  // first projects' tiles tucked into it (each one's own picture, or its initials in its kind's colour:
  // ui/FolderArt.svelte), its name and how many it holds.
  // It opens and takes a project dropped on it as the plain tile did: the button keeps what Projects' clicks, Find and
  // drops read from it (data-pj, data-i, data-folder, data-hay). A project dragged over it opens it a little.
  import FolderArt from './FolderArt.svelte';
  let { name, index, hay, count, projects = [], updates = 0, tr } = $props();
</script>

<button class="pj-tile pj-folder-tile" data-pj="folderpick" data-i={index} data-folder={name} data-hay={hay}
        aria-label={count === 1 ? tr("Folder {0}, 1 project", name) : tr("Folder {0}, {1} projects", name, count)}>
  <span class="pj-tile-art folder" aria-hidden="true"><FolderArt {count} papers={projects} /></span>
  <span class="nm-t" translate="no">{name}</span>
  <span class="cr">{tr(count === 1 ? "1 project" : "{0} projects", count)}{#if updates}{" · "}{tr("updates inside")}{/if}</span>
</button>

<style>
  /* single wide: one of the grid's columns (a project's tile takes two), as wide as it's tall */
  button { grid-column: span 1; }
  .folder { aspect-ratio: 1 / 1; background: none; box-shadow: none; overflow: visible; }
</style>
