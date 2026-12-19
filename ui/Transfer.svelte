<script>
  // A file's transfer (HoardUI.tasks): its name, a bar, how much of it, how fast and how long is left. t, from
  // shared.js's transferModel: {file, pct (null while its size isn't known: a bar that moves), stats}.
  let { t } = $props();
</script>

<div class="xfer"><div class="xfer-file" title={t.file} translate="no">{t.file}</div>{#if t.pct == null}<div class="xfer-bar unknown" role="progressbar" aria-label={t.file}><span></span></div>{:else}<div class="xfer-bar" role="progressbar" aria-label={t.file} aria-valuemin="0" aria-valuemax="100" aria-valuenow={Math.floor(t.pct)}><span style="width: {t.pct.toFixed(1)}%"></span></div>{/if}<div class="xfer-stats"><span>{t.pct == null ? '' : Math.floor(t.pct) + '%'}</span><span>{t.stats}</span></div></div>
