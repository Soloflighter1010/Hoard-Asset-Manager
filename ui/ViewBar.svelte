<script>
  // The note above the grid for the view you're in (the Library's Archive, Removed and Hidden; Downloads' Asset
  // updates, Problems, Archive, Removed, Hidden and Disk space; and Local's: Add your own, and its sync folder), with
  // its buttons, each by its data attribute (data-privacy, data-upd, data-local-do). Disk space's is its own
  // (ui/SpaceBar.svelte).
  import SpaceBar from './SpaceBar.svelte';
  import Icon from './Icon.svelte';
  let { m, tr } = $props();
</script>

{#if m.kind === "archive"}<p>Your archive: older products you've set aside. They're out of your main library but still yours. Purchases you archived on Gumroad start out here too.</p
>{:else if m.kind === "removed"}<p>Removed items stay out of your library, even after a refresh. Restore them, or delete them from Hoard for good. Their downloaded files stay on disk unless you choose <b>Delete downloaded files</b>.</p
>{:else if m.kind === "hidden"}<p>Hidden products only show here, and only in this browser while it's unlocked. It's a privacy screen, not encryption.</p>
  <button class="ghost sm" data-privacy="lock">Lock now</button><button class="ghost sm" data-privacy="change">Change PIN</button>
  <button class="ghost sm" data-privacy="phrase">{m.phrase ? "New recovery phrase" : "Create a recovery phrase"}</button
  >{#if m.adult}<button class="ghost sm" data-privacy="adult">Bring in all 18+ products</button>{/if
}{:else if m.kind === "updates"}<p>{m.say}</p><button class="ghost sm" data-upd="check">Check for updates</button
  >{#if m.n}<button class="primary sm" data-upd="all">Update all</button>{/if
}{:else if m.kind === "problems"}<p>{tr("Downloads with a problem: files missing or changed on disk, a download that didn't finish, or a Local folder that's gone. Open one to see what to do.")}</p
>{:else if m.kind === "dlArchive"}<p>Downloads of what you archived in the Library. Their files stay where they are.</p
>{:else if m.kind === "dlRemoved"}<p>Downloads of what you removed from the Library. The files stay on disk until you delete them: open one and choose <b>Delete downloaded files</b>.</p
>{:else if m.kind === "dlHidden"}<p>Downloads of your hidden items, shown while the hidden library is unlocked. Change your PIN in the Library.</p>
  <button class="ghost sm" data-privacy="lock">Lock now</button
  >{#if m.adult}<button class="ghost sm" data-privacy="adult">Bring in all 18+ products</button>{/if
}{:else if m.kind === "local"}<button class="primary vb-ic" data-local-do="add"><Icon name="plus" size={17} />{tr("Add your own")}</button
  ><button class="ghost vb-ic" data-local-do="sync" disabled={m.busy}><Icon name="refresh" size={16} />{tr(m.folder ? "Refresh sync folder" : "Set up a sync folder")}</button
  >{#if m.folder}<p class="vb-sync">{tr("Sync folder:")} <button class="linkish" data-local-do="open" title={tr("Open the sync folder")} translate="no">{m.folder}</button
    >{#if m.error}<span class="vb-wrong">{m.error}</span>{:else if m.skipped}{" "}<button class="linkish vb-wrong" data-local-do="skipped">{tr(m.skipped === 1 ? "1 thing in it wasn't added" : "{0} things in it weren't added", m.skipped.toLocaleString())}</button>{/if}</p
  >{:else}<p>{tr("Your own files, right where you keep them. You can also drop folders and files anywhere on this page.")}</p>{/if
}{:else if m.kind === "space"}<SpaceBar m={m.space} {tr} />{/if}

<style>
  .vb-ic { display: inline-flex; align-items: center; gap: 7px; }
  .vb-sync, .vb-ic ~ p { margin: 0; }
  .vb-sync { overflow-wrap: anywhere; color: var(--dust); }
  .vb-sync .linkish { font-size: inherit; text-align: left; overflow-wrap: anywhere; }
  .vb-wrong { color: var(--warn); }
</style>
