<script>
  // Share's window (issues #162 and #444): a set's short link to copy, open, update or delete, and the messages to
  // paste where it's shared; or, with none yet, Make a short link; or, for a set too big for one, splitting it.
  // shared.js's showShare gives what the server said and act(what, short, busy), which does what a button says: it
  // answers with the short link as it is then ({link, code, expires, changed}, or null once deleted), or undefined when
  // nothing changed; busy(true) and busy(false) turn the button off while the server is asked. copy(how, short) copies
  // the link ("short") or a message ("discord", "message"), and says whether it could. Every value is shown as text.
  import { tick, untrack } from 'svelte';
  let { short = null, days = 14, big = false, why = '', parts = 0, leftOut = 0, day, href = u => u, act, copy, tr = s => s } = $props();
  let now = $state(untrack(() => short)), doing = $state(''), box = $state();

  let running = false;   // (one thing at a time: a second click while a link is being locked makes no second one)

  // Do what a button says; a link made or updated is selected, ready to copy.
  async function go(what) {
    if (running) return;
    running = true;
    let got;
    try { got = await act(what, now, on => { doing = on ? what : ''; }); } finally { running = false; }
    if (got === undefined) return;
    now = got;
    await tick();
    if (now && box) box.select();
  }
  // Copy the link or a message; where the browser won't, the link is selected, to copy by hand.
  async function take(how) { if (!await copy(how, now) && box) box.select(); }
</script>

{#snippet split()}
  {#if why}
    <p class="share-big"><b>{tr('This set is too big for one short link.')}</b> {why}</p>
  {:else}
    <p class="share-big"><b>{tr('This set is too big for one short link.')}</b> {tr('A short link holds about 500 products, depending on their names and links. Split it into {0} sets that each fit, and share each one. This set stays as it is.', parts)}</p>
    <div class="ask-row"><button class="primary" type="button" data-short="split" disabled={doing === 'split'} onclick={() => go('split')}>{tr('Split into {0} sets', parts)}</button></div>
  {/if}
{/snippet}

{#if leftOut}<p class="hint">{tr(leftOut === 1 ? "1 product isn't included, because your own packages (Local) and hidden products stay on this computer." : "{0} products aren't included, because your own packages (Local) and hidden products stay on this computer.", leftOut)}</p>{/if}
<section class="shortlink" aria-label={tr('Short link')}>
  {#if now}
    <p><input readonly value={now.link} aria-label={tr("The set's short link")} translate="no" bind:this={box}></p>
    <p class="hint">{tr('It works until {0}.', day(now.expires))} {tr("Until then, a locked copy of the set is kept on Hoard's share server, and only this link opens it.")}{#if !big}{' '}{tr(now.changed ? 'The set has changed since then. Update the link to share it as it is now.' : 'Updating it keeps it {0} days from today.', days)}{/if}</p>
    <div class="ask-row"><button class="ghost danger" type="button" data-short="delete" disabled={doing === 'delete'} onclick={() => go('delete')}>{tr('Delete the short link')}</button><a
      class="ghost" href={href(now.link)} target="_blank" rel="noopener noreferrer">{tr('Open it')}</a>{#if !big}<button class={now.changed ? 'primary' : 'ghost'} type="button"
      data-short="update" disabled={doing === 'update'} onclick={() => go('update')}>{tr('Update the link')}</button>{/if}<button class={now.changed || big ? 'ghost' : 'primary'} type="button"
      data-copy="short" onclick={() => take('short')}>{tr('Copy the short link')}</button></div>
    <div class="ask-row share-msg"><span class="hint">{tr("A message to paste into a chat, with the set's name and when the link expires:")}</span><button class="ghost sm" type="button"
      data-copy="discord" onclick={() => take('discord')}>{tr('Copy a message for Discord')}</button><button class="ghost sm" type="button" data-copy="message"
      onclick={() => take('message')}>{tr('Copy a message')}</button></div>
    {#if big}{@render split()}{/if}
  {:else if big}
    {@render split()}
  {:else}
    <p class="hint">{tr('A set is shared as a short link, which you can update to keep it going.')} {tr("A short link keeps a locked copy of the set on Hoard's share server for {0} days. Only the link opens it, because the key is in the link and is never sent to the server. You can delete it whenever you like.", days)}</p>
    <div class="ask-row"><button class="primary" type="button" data-short="make" disabled={doing === 'make'} onclick={() => go('make')}>{tr('Make a short link')}</button></div>
  {/if}
</section>
