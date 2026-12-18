<script>
  // Logs' lines that match what's looked for (shared.js, pjLogRows): when, its level and the message.
  let { m } = $props();
</script>

{#each m.rows as e, i (i)}<tr class="lv-{e.level}"><td class="t">{e.time}</td><td class="lv">{e.levelName}</td><td class="m" translate="no">{e.message}</td></tr>{/each}
