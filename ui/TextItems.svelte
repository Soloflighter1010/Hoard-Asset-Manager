<script>
  // A list's lines, each its text (what an import or a download couldn't do, the recovery phrase's words).
  let { m } = $props();
</script>

{#each m.items as t, i (i)}<li>{t}</li>{/each}
