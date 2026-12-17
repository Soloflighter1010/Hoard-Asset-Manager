<script>
  // Settings' Files to leave out (issue #225; HoardUI.fields): each rule, what it leaves out and from which store, with
  // Remove, or that there are none. shared.js makes the rows (drawFileRules) and answers Remove (data-rule-out).
  let { rows = [], tr = s => s } = $props();
</script>

{#each rows as r, i (i)}
  <li><span>{r.text}</span><button class="linkish" data-rule-out={i}>{tr("Remove")}</button></li>
{:else}
  <li class="none">{tr("None: every file is downloaded.")}</li>
{/each}
