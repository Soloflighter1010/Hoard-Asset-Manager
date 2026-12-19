<script>
  // An Apprise service's fields, and its page in Apprise's documentation (HoardUI.fields): Settings' builder and the
  // setup assistant's notifications step. shared.js names the services (APPRISE_SERVICES) and reads the fields back
  // (appriseBuilt, by data-apprise-field).
  let { fields = [], doc = '', name = '', tr = s => s } = $props();
</script>

{#each fields as f, i (i)}<label class="field-row"><span>{tr(f.label)}</span><input data-apprise-field={f.key} type={f.kind || 'text'} autocomplete="off" spellcheck="false" placeholder={f.eg || undefined}></label>{/each}<p class="hint"><a href={doc} target="_blank" rel="noopener noreferrer">{tr("{0} in Apprise's documentation", tr(name))}</a></p>
