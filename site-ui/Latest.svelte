<script>
  // Which release the download buttons are from (index.html's #latest), once latest.json has said: its version, and
  // a link to its release on GitHub.
  let { repo, tag } = $props();
</script>

Hoard {tag.replace(/^v/, "")}, from the <a href="https://github.com/{repo}/releases/tag/{encodeURIComponent(tag)}">release on GitHub</a>.
