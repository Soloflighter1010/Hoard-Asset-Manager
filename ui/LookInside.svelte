<script>
  // Look inside's window: the file's name, then while it's read (or when it can't be) a line saying so (say); else its
  // code summary, search and extraction controls, and its file tree (InsideBlocks; a folder's own part is put in as
  // it's opened, by ui/inside.js's folder).
  import { untrack } from "svelte";
  import InsideBlocks from "./InsideBlocks.svelte";
  let { initial, tr } = $props();
  let model = $state.raw(untrack(() => initial));   // later changes arrive through the explicit update boundary

  // Refresh the window model without replacing its search field or losing keyboard focus.
  export function update(next) { model = next; }
  // Progress and selection update only the controls; the open folder tree stays mounted.
  export function updateBar(next) { model = { ...model, ...next }; }
</script>

<p class="file-name" translate="no">{model.name}</p>
{#if model.say}<p class={model.say.cls}>{model.say.text}</p>{:else}
{#if model.code}
  <div class:has={model.hasCode} class="code-sum">
    <p>{model.code}</p>
    {#if model.hasCode}
      <p class="hint">{tr("Hoard only says what's here. It doesn't judge whether a package is safe, and it never sends anything off to be checked.")}</p>
      <button class="ghost sm" data-only-code aria-pressed={!!model.onlyCode}>{tr("Only code")}</button>
    {/if}
  </div>
{/if}
{#if model.controls}
  <input type="search" id="insideQ" placeholder={tr("Search in it")} aria-label={tr("Search in it")} value={model.query}>
  <div class="inside-bar">
    <button class="primary sm" data-x="extract" data-what="chosen" disabled={!model.chosen || model.busy}>
      {model.busy ? tr("Taking them out...") : model.chosen ? tr(model.chosen === 1 ? "Extract the chosen file" : "Extract the {0} chosen files", model.chosen.toLocaleString()) : tr("Choose files to extract")}
    </button>
    <button class="ghost sm" data-x="extract" data-what="all" disabled={!!model.busy}>{tr("Extract everything")}</button>
    {#if model.packaged}
      <label class="check"><input type="checkbox" id="insideMetas" checked={!!model.metas}> {tr("With Unity's .meta files")}</label>
    {/if}
    {#if model.images}
      <label class="check"><input type="checkbox" id="insideImages" checked={model.images.on}> {tr("With the images their materials use")}</label>
      {#if model.images.said}<span class="said" role="status">{model.images.said}</span>{/if}
    {/if}
  </div>
{/if}
<!-- (drawn anew for each new tree: the folders opened in the last one were put in it as they were opened) -->
<div class="inside-content">{#key model.tree}<InsideBlocks m={model.tree} look={model.look} {tr} />{/key}</div>
{/if}
