<script>
  // Settings' Notifications through Apprise (issues #230, #287; HoardUI.fields): each address kept, by its service and
  // the detail that tells it apart (never its token), with Send a test, Change... and Remove. shared.js makes the rows
  // (fillApprise) and answers the buttons (data-apprise-do).
  let { rows = [], tr = s => s } = $props();
</script>

{#each rows as x, i (i)}
  <li data-apprise-id={x.id}><b>{x.service}</b>{#if x.label}{' '}<span class="muted" translate="no">{x.label}</span>{/if}<span class="row"><button class="ghost sm" data-apprise-do="test">{tr("Send a test")}</button><button class="ghost sm" data-apprise-do="replace">{tr("Change...")}</button><button class="ghost sm" data-apprise-do="remove">{tr("Remove")}</button></span></li>
{/each}
