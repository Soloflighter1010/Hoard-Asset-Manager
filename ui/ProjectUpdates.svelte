<script>
  // A project's update marks (issue #253), two ways apart: its packages with newer versions, and products from your
  // library in it with updates (Hoard for Unity's report of it).
  let { packages = 0, products = 0, tr = s => s } = $props();
</script>

{#if packages || products}<span class="pj-ups">{#if packages}<span class="pj-up pkg" title={tr(packages === 1 ? '1 package has a newer version' : '{0} packages have newer versions', packages)}>{tr(packages === 1 ? '1 package update' : '{0} package updates', packages)}</span>{/if}{#if products}<span class="pj-up prod" title={tr(products === 1 ? '1 product in it has an update' : '{0} products in it have updates', products)}>{tr(products === 1 ? '1 product updated' : '{0} products updated', products)}</span>{/if}</span>{/if}
