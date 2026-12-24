<script>
  // What went wrong (issue #444): the list the mascot opens when something has, newest first, with a support report to
  // make, Hoard's logs folder, and Clear. mascot.js makes the model: face is its own drawing (a node), show's list is
  // [{what, detail, when, id}], and act(what) does what a button says: "clear", "logs" or "report". What Hoard said is
  // drawn as text, never as markup.
  let { face, act, tr = s => s } = $props();
  let shown = $state.raw([]), dialog;
  // Show the list as it is now, opened when it's closed.
  export function show(list) { shown = list; if (!dialog.open) dialog.showModal(); }
  export function element() { return dialog; }
  // Put the mascot's face in the heading.
  const drawn = box => { box.append(face); };
</script>

<!-- svelte-ignore a11y_click_events_have_key_events, a11y_no_noninteractive_element_interactions -->
<dialog id="mascotLog" class="support-dialog mascot-log" aria-labelledby="mascotLogTitle" bind:this={dialog} onclick={e => { if (e.target === dialog) dialog.close(); }}>
  <h2 id="mascotLogTitle"><span class="mascot-log-face" {@attach drawn}></span><span>{tr('What went wrong')}</span></h2>
  <p class="muted">{tr("The problems Hoard ran into since it opened, newest first. A support report gathers them with Hoard's logs, so they can be looked into. It's made on this computer, and nothing is uploaded.")}</p>
  <ul class="mascot-log-list">
    {#each shown as p, i (i)}
      <li><b>{p.what}</b><span>{p.detail}</span><span class="muted">{p.when}{p.id ? ` · ${tr('Incident ID: {0}', p.id)}` : ''}</span></li>
    {:else}
      <li class="none">{tr('Nothing has gone wrong since Hoard opened.')}</li>
    {/each}
  </ul>
  <div class="support-actions"><button class="ghost" data-log="clear" disabled={!shown.length} onclick={() => act('clear')}>{tr('Clear the list')}</button><button class="ghost"
    data-log="logs" onclick={() => act('logs')}>{tr('Open logs folder')}</button><span class="spacer"></span><button class="ghost" data-log="close"
    onclick={() => dialog.close()}>{tr('Close')}</button><button class="primary" data-log="report" onclick={() => { dialog.close(); act('report'); }}>{tr('Create a support report')}</button></div>
</dialog>
