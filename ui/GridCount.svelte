<script>
  // How many things the grid shows: of how many, when something narrows it; else how many there are in the view (and,
  // in Disk space, the room they take); or the page's own words (Sets', Local's).
  let { m } = $props();
</script>

{#if m.text != null}{m.text}{:else if m.of != null}{m.of} <span class="of">of {m.total} {m.total === 1 ? "thing" : "things"}</span
>{:else}{m.total} {m.total === 1 ? "thing" : "things"} {m.where}{m.size ? ", " + m.size : ""}{/if}
