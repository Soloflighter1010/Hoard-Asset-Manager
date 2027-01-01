<script>
  // In the footer: send the mascot away, or have it back (kept in this browser).
  import { mind, setAway } from "./mind.svelte.js";
</script>

<button type="button" class="foot-mascot" onclick={() => setAway(!mind.away)}>{mind.away ? "Bring the mascot back" : "Send the mascot away"}</button>
