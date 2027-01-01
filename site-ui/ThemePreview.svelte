<script>
  // A picture of Hoard, drawn in a theme's colours (its own custom properties, set on .pv) for the theme builder
  // (ThemeBuilder.svelte): one for each mode shown. Made-up products only.
  import { LANG } from "./say.js";
  let { colours, mode, screen, shapes = "rounded" } = $props();
  const keys = window.HoardThemeCore.rules.keys;
  // The theme's colours, as the picture's custom properties, and its mode (only checked colours and percentages).
  const look = $derived(keys.map(k => `--${k}:${colours[k]}`).join(";") + `;color-scheme:${mode}`);
</script>

<div class="pv {shapes}" data-mode={mode} style={look}>
  <div class="pv-bar">
    <span class="pv-logo" aria-hidden="true"><i class="b1"></i><i class="b2"></i><i class="b3"></i></span>
    <span class="pv-tabs"><span class="pv-tab on">Library</span><span class="pv-tab">Downloads</span><span class="pv-tab">Projects</span></span>
    <span class="pv-search">Search your hoard</span>
    <span class="pv-btn primary">Sync</span><span class="pv-btn">Menu</span>
  </div>
  <div class="pv-screen" data-screen="library" hidden={screen !== "library"}>
    <aside class="pv-side">
      <p class="pv-sidehead">Stores</p>
      <p class="pv-store on"><i class="dot all"></i>Everything<small>{(1034).toLocaleString(LANG)}</small></p>
      <p class="pv-store"><i class="dot" data-store="booth"></i>Booth<small>412</small></p>
      <p class="pv-store"><i class="dot" data-store="gumroad"></i>Gumroad<small>230</small></p>
      <p class="pv-store"><i class="dot" data-store="jinxxy"></i>Jinxxy<small>98</small></p>
      <p class="pv-store"><i class="dot" data-store="payhip"></i>Payhip<small>141</small></p>
      <p class="pv-store"><i class="dot" data-store="itch"></i>itch.io<small>64</small></p>
      <p class="pv-store"><i class="dot" data-store="local"></i>Local<small>89</small></p>
      <p class="pv-sidehead">Your tags</p>
      <p class="pv-chips"><span class="pv-chip">avatars</span><span class="pv-chip on">outfits</span><span class="pv-chip">shaders</span></p>
    </aside>
    <div class="pv-main">
      <p class="pv-title">Library <small>{(1034).toLocaleString(LANG)} products</small></p>
      <p class="pv-chips"><span class="pv-chip on">All</span><span class="pv-chip">Avatars</span><span class="pv-chip">Clothes</span><span class="pv-chip">New</span></p>
      <div class="pv-grid">
        <span class="pv-tile" data-store="booth"><i class="pv-art h1"></i><b translate="no">Rusk</b><small translate="no">Kitsu Studio</small><em class="pv-new">New</em></span>
        <span class="pv-tile chosen" data-store="gumroad"><i class="pv-art h2"></i><b translate="no">Mochi</b><small translate="no">Anko Works</small></span>
        <span class="pv-tile" data-store="payhip"><i class="pv-art h3"></i><b translate="no">Yuzu Hoodie</b><small translate="no">Kinako</small><em class="pv-warn">Update</em></span>
        <span class="pv-tile" data-store="itch"><i class="pv-art h4"></i><b translate="no">Fluffy Shader</b><small translate="no">Moss</small></span>
        <span class="pv-tile" data-store="jinxxy"><i class="pv-art h5"></i><b translate="no">Ears Pack</b><small translate="no">Tama</small></span>
        <span class="pv-tile" data-store="local"><i class="pv-art h6"></i><b>My Textures</b><small>You</small></span>
        <span class="pv-tile" data-store="booth"><i class="pv-art h7"></i><b translate="no">Sneakers</b><small translate="no">Kitsu Studio</small></span>
        <span class="pv-tile" data-store="gumroad"><i class="pv-art h8"></i><b translate="no">Tail Physics</b><small translate="no">Anko Works</small></span>
      </div>
    </div>
    <span class="pv-toast">Downloaded Rusk.</span>
  </div>
  <div class="pv-screen" data-screen="details" hidden={screen !== "details"}>
    <div class="pv-detail">
      <i class="pv-art big h2"></i>
      <div class="pv-dbody">
        <p class="pv-eyebrow" data-store-text="gumroad">Gumroad</p>
        <p class="pv-title" translate="no">Mochi</p>
        <p class="pv-dust">by Anko Works · bought 3 March</p>
        <p class="pv-row"><span class="pv-btn primary">Download</span><span class="pv-btn">Open folder</span><span class="pv-link">Store page</span></p>
        <p class="pv-notice"><b>A newer version is out.</b> Download it to have both.</p>
        <p class="pv-chips"><span class="pv-chip on">avatars</span><span class="pv-chip">favourites</span><span class="pv-chip">+ Add a tag</span></p>
        <p class="pv-file"><span translate="no">Mochi_v2.1.unitypackage</span><small>182 MB</small></p>
        <p class="pv-file"><span translate="no">Mochi_textures.zip</span><small>64 MB</small></p>
      </div>
    </div>
  </div>
  <div class="pv-screen" data-screen="downloads" hidden={screen !== "downloads"}>
    <div class="pv-dl">
      <p class="pv-title">Downloads <small>3 going, 1 couldn't</small></p>
      <p class="pv-dlrow"><i class="dot" data-store="booth"></i><span translate="no">Rusk <small>rusk_v3.unitypackage</small></span><span class="pv-bar-track"><i class="pv-fill f70"></i></span><small>70%</small></p>
      <p class="pv-dlrow"><i class="dot" data-store="payhip"></i><span translate="no">Yuzu Hoodie <small>yuzu.zip</small></span><span class="pv-bar-track"><i class="pv-fill f35"></i></span><small>35%</small></p>
      <p class="pv-dlrow"><i class="dot" data-store="itch"></i><span translate="no">Fluffy Shader <small>fluffy.unitypackage</small></span><span class="pv-bar-track"><i class="pv-fill f10"></i></span><small>Waiting</small></p>
      <p class="pv-dlrow pv-bad"><i class="dot" data-store="gumroad"></i><span>Tail Physics <small>The store said no: sign in again.</small></span><span class="pv-btn">Try again</span></p>
      <p class="pv-sidehead">What takes up space</p>
      <p class="pv-kinds"><i class="k1"></i><i class="k2"></i><i class="k3"></i><i class="k4"></i></p>
    </div>
  </div>
  <div class="pv-screen" data-screen="settings" hidden={screen !== "settings"}>
    <div class="pv-win">
      <p class="pv-title">Settings</p>
      <p class="pv-search">Find a setting</p>
      <p class="pv-sidehead">Appearance</p>
      <p class="pv-opt"><i class="pv-radio on"></i>Match my computer <i class="pv-radio"></i>Light <i class="pv-radio"></i>Dark</p>
      <p class="pv-opt"><i class="pv-box on"></i>Coloured glow behind the page</p>
      <p class="pv-opt"><i class="pv-box"></i>Pause moving pictures</p>
      <p class="pv-dust">Make a theme of your own in the <span class="pv-link">theme builder</span>.</p>
      <p class="pv-sidehead">Downloads</p>
      <p class="pv-opt">Keep previous versions <span class="pv-select">2</span></p>
      <p class="pv-notice warn">Hoard couldn't reach Booth. It'll try again in 5 minutes.</p>
      <p class="pv-row"><span class="pv-btn primary">Make a backup</span><span class="pv-btn">Restore a backup...</span></p>
    </div>
  </div>
</div>
