<script>
  // The tags you've made, offered as you type one (the #tagList datalist).
  let { m } = $props();
</script>

{#each m as t, i (i)}<option value={t}></option>{/each}
