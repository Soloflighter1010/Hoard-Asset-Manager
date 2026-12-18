<script>
  // The Tasks window's list (HoardUI.tasks.panel): what's running in each lane, with Stop and Force stop, its progress
  // and its log; what's waiting; and what's finished, with what it found. shared.js makes the model (tasksModel), keeps
  // each open log open and scrolled where it was, adds the background work under it, and answers the buttons
  // (data-task). The words stay here, so the page's translator finds them as before.
  import Transfer from './Transfer.svelte';
  import Pace from './Pace.svelte';
  let { m, tr = s => s } = $props();
</script>

{#snippet running(c)}
  <div class="task run"><div class="task-top"><span class="spin" aria-hidden="true"></span><b>{c.label}</b>{#if c.lane === 'projects'}<button class="ghost sm" data-task="stop" data-lane={c.lane} title={tr("Stop it at its next step. Anything it was changing is put back as it was")}>Stop</button>{:else}{#if c.stoppable}<button class="ghost sm" data-task="stop" data-lane={c.lane}>Stop</button>{/if}<button class="ghost sm" data-task="force" data-lane={c.lane} title="End it now, whatever it's doing">Force stop</button>{/if}</div>{#if c.transfer}<Transfer t={c.transfer} />{:else}<p class="task-msg">{c.message || 'Starting'}</p>{/if}{#if c.pace}<Pace p={c.pace} />{/if}<details class="live" data-id={c.id} open={c.open} data-kept={c.open ? '' : undefined}><summary>Progress</summary><pre>{c.log}</pre></details></div>
{/snippet}

<h3>Running</h3>{#each m.running as c, i (i)}{@render running(c)}{:else}<p class="none">Nothing is running.</p>{/each}
<h3>Waiting <span class="n">{m.queue.length || ''}</span>{#if m.queue.length > 1}<button class="linkish" data-task="clear-queue">Clear</button>{/if}</h3>
{#if m.queue.length}
  <ol class="tasklist">{#each m.queue as q, i (i)}<li class="task"><span>{q.label}</span><button class="untag" data-task="remove" data-id={q.id} aria-label="Take {q.label} off the queue">×</button></li>{/each}</ol>
{:else}
  <p class="none">Nothing is waiting. Anything you start while something else is running waits here for its turn.</p>
{/if}
<h3>Finished{#if m.history.length}<button class="linkish" data-task="clear-history">Clear</button>{/if}</h3>
{#each m.history as h, i (i)}
  <details class="task done-{h.outcome}" data-id={h.id} open={h.open}><summary><span class="outcome">{h.said}</span><b>{h.label}</b><span class="when">{h.when}</span></summary>{#if h.message}<p class="task-msg">{h.message}</p>{/if}{#if h.problems.length}<ul class="problems">{#each h.problems as p, j (j)}<li>{p}</li>{/each}</ul>{/if}{#if h.log}<pre>{h.log}</pre>{/if}</details>
{:else}
  <p class="none">Nothing yet. Each refresh, sync and download is listed here when it's done.</p>
{/each}
