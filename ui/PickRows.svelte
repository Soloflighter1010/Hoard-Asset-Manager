<script>
  // The downloads dialog's products (shared.js, drawPick): each to tick, with its files to choose from, or, among those
  // always skipped, with Stop skipping. With nothing to download, it says so.
  let { m, tr } = $props();
</script>

{#each m.rows as e, i (i)}<li
  >{#if e.skipped}<span class="dot {e.store}"></span><span class="pk-nm" translate="no">{e.name}</span><span class="muted" translate="no">{e.creator}</span
    ><button class="linkish" data-unskip={e.key}>Stop skipping</button
  >{:else}<label><input type="checkbox" data-pick={e.key} checked={e.on}>{" "}<span class="dot {e.store}"></span
      ><span class="pk-nm" translate="no">{e.name}</span><span class="muted" translate="no">{e.creator}</span></label
    ><button class="linkish" data-skip={e.key}>Always skip</button
    >{#if e.files}{#if e.files.reading}<p class="pk-files">{tr("Looking at what it contains...")}</p
      >{:else if e.files.read}<p class="pk-files"><button class="linkish" data-pick-read={e.key}>{tr("Choose files...")}</button></p
      >{:else if e.files.contains}<p class="pk-files muted">{e.files.contains}</p
      >{:else}<details class="pk-files" data-files-of={e.key} open={e.files.open}
        ><summary>{e.files.summary + " "}<span class="muted">{e.files.kinds}</span></summary
        >{#each e.files.names as f, j (j)}<label><input type="checkbox" data-file-of={e.key} data-file={f.name} checked={f.on}
          >{" "}<span>{f.name}{#if f.count > 1}{" "}<span class="muted">({f.count} files)</span>{/if}</span></label
        >{/each}</details
      >{/if}{/if}{/if}</li
>{:else}{#if m.none}<li class="muted">Nothing here to download, apart from what you always skip.</li>{/if}{/each}
