<script>
  // The setup assistant's steps, as dots, each one done to the step you're on (HoardUI.setup.dots).
  let { count = 0, at = 0 } = $props();
</script>

{#each Array.from({ length: count }) as _, i (i)}<span class={i <= at ? 'done' : ''}></span>{/each}
