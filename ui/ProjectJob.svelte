<script>
  // What Projects' own lane is doing now, above every view (in #pjJob): its task, with Stop (what it was changing is
  // put back), and how many more wait. shared.js's pjShowJob makes the model, and hides #pjJob when there's nothing.
  let { running = false, message = '', waiting = 0, tr = s => s } = $props();
</script>

{#if running}<span class="spin" aria-hidden="true"></span><span class="pj-job-msg">{message}</span><button class="ghost sm" data-pj="stopjob">{tr('Stop')}</button>{/if}{#if waiting}<span class="muted">{tr('{0} more waiting', waiting)}</span>{/if}
