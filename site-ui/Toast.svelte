<script>
  // The note toast() shows at the foot of the window (toast.svelte.js), read out as it changes.
  import { note } from "./toast.svelte.js";
</script>

<div class="toast" class:show={note.shown} role="status">{note.text}</div>
