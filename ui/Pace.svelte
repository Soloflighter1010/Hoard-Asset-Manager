<script>
  // A task's own count (issue #475, HoardUI.tasks): "7 of 40" as a bar, and about how long is left; dimmed while it
  // waits. p, from shared.js's paceModel: {of, done, total, waiting, left}.
  let { p } = $props();
</script>

<div class="xfer pace" class:waiting={p.waiting}><div class="xfer-bar" role="progressbar" aria-label={p.of} aria-valuemin="0" aria-valuemax={p.total} aria-valuenow={p.done}><span style="width: {Math.min(100, p.done * 100 / p.total).toFixed(1)}%"></span></div><div class="xfer-stats"><span>{p.of}</span><span>{p.left}</span></div></div>
