<script>
  // A transfer that's drawn again as it goes (HoardUI.tasks.transfer): the same file's bar is changed in place, so it
  // slides rather than jumps; another file starts a bar of its own.
  import Transfer from './Transfer.svelte';
  let t = $state.raw(null);
  export function set(next) { t = next; }
</script>

{#if t}{#key t.file}<Transfer {t} />{/key}{/if}
