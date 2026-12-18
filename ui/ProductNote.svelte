<script>
  // A product's note in its details (issue #304, HoardUI.detail): the note, or the box to write it in. shared.js's
  // noteModel: {editing, note, text (as it's being written), name, max}.
  let { n, tr = s => s } = $props();
</script>

<h3>{tr("Note")}</h3>{#if n.editing}<textarea class="pnote-box" data-pnote maxlength={n.max} rows="4" placeholder={tr("What it's for, which avatar it's set up for, what you changed. Only you see it.")} aria-label={tr("Your note on {0}", n.name)} value={n.text}></textarea><div class="pnote-row"><button class="primary sm" data-act="notesave">{tr("Save")}</button><button class="ghost sm" data-act="notecancel">{tr("Cancel")}</button></div>{:else if n.note}<p class="pnote" translate="no">{n.note}</p><div class="pnote-row"><button class="ghost sm" data-act="noteedit">{tr("Edit")}</button></div>{:else}<div class="pnote-row"><button class="ghost sm" data-act="noteedit">{tr("Add a note...")}</button></div>{/if}
