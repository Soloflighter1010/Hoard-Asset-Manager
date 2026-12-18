<script>
  // A task's count that's drawn again as it goes (HoardUI.tasks.pace): Downloads' panel.
  import Pace from './Pace.svelte';
  let p = $state.raw(null);
  export function set(next) { p = next; }
</script>

{#if p}<Pace {p} />{/if}
