<script>
  // The setup assistant's steps (HoardUI.setup.step): one at a time, by its name, from what library.js knows of
  // Hoard (m, the step's model: setupModel). library.js wires each step's boxes and buttons once it's drawn
  // (SETUP_WIRES), by the ids and data attributes here, and fills the boxes it keeps (the features, the addresses
  // kept, a service's fields). Words written here are translated as the page is; tr() for those made with a value.
  import StyleChoices from './StyleChoices.svelte';
  import MascotTeacher from './MascotTeacher.svelte';
  let { name, m = {}, tr = s => s } = $props();
  // The mascot teaching each step (issue #634): a pose for what it's about (mascot.js's)
  const POSES = { welcome: 'new', language: 'idle', access: 'idle', features: 'working', look: 'new', stores: 'reading',
                  signin: 'waiting', payhip: 'reading', browser: 'working', folder: 'catch', notifications: 'new',
                  closing: 'sleep', done: 'success' };
  // the languages, each in its own words
  const LANGUAGES = [['en', 'English'], ['ja', '日本語'], ['ko', '한국어'], ['pt-BR', 'Português (Brasil)']];
</script>

<MascotTeacher pose={POSES[name] || 'idle'} />

{#if name === 'language'}
  <h2 id="setupTitle">Choose your language</h2>
  <p class="muted" translate="no"><span lang="en">Choose your language</span> · <span lang="ja">言語を選んでください</span> · <span lang="ko">언어를 선택하세요</span> · <span lang="pt-BR">Escolha o seu idioma</span></p>
  <div class="closepick langpick">
    <label><input type="radio" name="setupLang" value="system" checked={m.now === 'system'}><span><strong>Match my computer</strong>{' '}<span class="muted" translate="no">{tr("Follows your computer's language. Now: {0}", m.here)}</span></span></label>
    {#each LANGUAGES as [v, label], i (i)}<label><input type="radio" name="setupLang" value={v} checked={m.now === v}><span><strong translate="no" lang={v}>{label}</strong></span></label>{/each}
  </div>
  <p class="muted">The Japanese, Korean and Brazilian Portuguese translations were made with AI help, so some wording may be off. <a href="https://github.com/Soloflighter1010/Hoard-Asset-Manager/issues/new?template=translation.yml" target="_blank" rel="noopener noreferrer">Tell us what reads wrong</a>.</p>
  <p class="muted">You can change it later in Settings, under Appearance.</p>
{:else if name === 'access'}
  <h2 id="setupTitle">Make Hoard easier to use</h2>
  <p>Choose whatever helps. You see each one as you choose it.</p>
  <div class="access-pick">
    <label><span>Text size</span><select id="setupTextSize"><option value="100" selected={String(m.text_size) === '100'}>Normal</option><option value="115" selected={String(m.text_size) === '115'}>Slightly larger</option><option value="130" selected={String(m.text_size) === '130'}>Large</option><option value="150" selected={String(m.text_size) === '150'}>Largest</option></select></label>
    <label><span>Font</span><select id="setupFont"><option value="standard" selected={m.font === 'standard'}>Standard</option><option value="dyslexic" selected={m.font === 'dyslexic'}>OpenDyslexic, for dyslexia</option></select></label>
    <label><span>Light or dark</span><select id="setupMode"><option value="system" selected={m.mode === 'system'}>Match my computer</option><option value="light" selected={m.mode === 'light'}>Light</option><option value="dark" selected={m.mode === 'dark'}>Dark</option></select></label>
    <label><span>Store colours</span><select id="setupColours"><option value="standard" selected={m.colours === 'standard'}>Standard</option><option value="colourblind" selected={m.colours === 'colourblind'}>Easier to tell apart (colour blindness)</option></select></label>
    <label class="tick"><input type="checkbox" id="setupSpacing" checked={m.spacing}> More space between letters, words and lines</label>
    <label class="tick"><input type="checkbox" id="setupCardOutlines" checked={m.card_outlines}> Give product cards an outline and a faint background</label>
    <label class="tick"><input type="checkbox" id="setupMotion" checked={m.reduce_motion}> Reduce motion</label>
    <label class="tick"><input type="checkbox" id="setupPause" checked={m.pause_animations}> Pause animated pictures</label>
  </div>
  <p class="muted">There's more, and you can change these later, in Settings, under Appearance and Accessibility.</p>
{:else if name === 'features'}
  <h2 id="setupTitle">What will you use Hoard for?</h2>
  <p>Choose a preset, or turn each part on or off. A part that's off disappears from the menus and pages, but nothing in it is deleted, and turning it on again brings it all back.</p>
  <div id="setupFeatures"></div>
  <p class="muted">You can change these later in Settings, under Features.</p>
{:else if name === 'look'}
  <h2 id="setupTitle">Choose a style</h2>
  <p>How Hoard lays out your library, downloads and everything else. You see each one as you choose it.</p>
  <div class="style-choices" role="radiogroup" aria-labelledby="setupTitle"><StyleChoices name="setupStyle" now={m.style} styles={m.styles} {tr} /></div>
  <p class="muted">You can change it later in Settings, under Appearance.</p>
{:else if name === 'welcome'}
  <h2 id="setupTitle">Welcome to Hoard</h2>
  <p>Hoard keeps your asset files in order: the ones you made or already have, and the ones you buy. This gets it ready in a few minutes, and you can run it again from Settings.</p>
  <p class="muted">Hoard runs only on this computer. It never sees your passwords: you sign in on each store's own page, in a browser window that belongs to Hoard alone.</p>
{:else if name === 'browser'}
  <h2 id="setupTitle">The browser Hoard signs in with</h2>
  <p>Hoard reads your stores through a browser it controls, kept apart from the one you browse with.</p>
  {#if m.browsers.length}
    <label class="setup-browser">Sign in with <select id="setupBrowser">{#each m.browsers as b, i (i)}<option value={b.value} selected={b.value === m.chosen} translate={b.value !== 'chromium' ? 'no' : undefined}>{b.label}</option>{/each}</select></label>
    <p class="muted">Any browser built on Chromium works. To pick another one by its program, go to Settings, under Browser for store sign-ins.</p>
  {/if}
  <div class="status" class:ok={m.ready}>{m.name} {m.ready ? 'is ready.' : "isn't installed yet."}</div>
  {#if !m.ready && m.failed}
    <div class="setup-failed" role="alert"><p><strong>Hoard's browser didn't install.</strong></p>
      <p>{m.failed.error}</p>
      {#if m.failed.reason}<p class="muted">What the download said: <code translate="no">{m.failed.reason}</code></p>{/if}</div>
  {/if}
  {#if !m.ready && m.canInstall}
    <button class="primary" id="installBrowser">{m.failed ? 'Try again' : "Install Hoard's browser"}</button>
    <span class="muted">About 150 MB, downloaded once.</span><div class="progress" id="installProgress" aria-live="polite"></div>
  {/if}
  {#if m.note}<p class="muted">{m.note}</p>{/if}
{:else if name === 'stores'}
  <h2 id="setupTitle">Which stores have you bought from?</h2>
  <p>Hoard only shows and reads the stores you pick. You can change this later in Settings.</p>
  <p>Only have your own files? Leave these unticked and choose Next. Hoard works without a store too.</p>
  <div class="storepick">{#each m.stores as s, i (i)}<label><input type="checkbox" data-pick={s.store} checked={s.picked}>{' '}<span class="dot {s.store}"></span>{s.label}</label>{/each}</div>
  <p class="muted">Hoard lists what you own on each one and keeps copies of everything except Payhip purchases. For
    Payhip, it lists what you bought and where to download it, and you download it from Payhip yourself.</p>
  {#each m.retired as s, i (i)}<p class="muted retired-pick" data-retired={s.store}><span class="dot {s.store}"></span>{s.text}</p>{/each}
{:else if name === 'payhip'}
  <h2 id="setupTitle">Your Payhip shops</h2>
  <p>Payhip keeps your purchases in each shop you bought from rather than in one library. Add each shop's address, one
    per line. You'll find it in your purchase email: either the shop's own address, such as <code>myshop.store</code>,
    or <code>payhip.com/ShopName</code>.</p>
  <textarea id="setupShops" spellcheck="false" aria-label="Payhip shops" placeholder="myshop.store" value={m.shops}></textarea>
  <p class="muted">Rather not sign in to Payhip? Save each shop's library from your usual browser and import them all
    from the Stores panel. The Save for Hoard bookmark there saves every page of a shop in one go, and importing a
    shop's page adds that shop for you too.</p>
{:else if name === 'signin'}
  <h2 id="setupTitle">Sign in to your stores</h2>
  <p>Each store opens in Hoard's own window. Sign in as usual, then close the window, and Hoard will read what you own.</p>
  {#each m.stores as s, i (i)}<div class="signrow"><span class="who"><span class="dot {s.store}"></span>{s.label}</span>{' '}<span class="state" class:ok={s.signedIn}>{s.signedIn ? 'Signed in' : 'Not signed in yet'}</span>{' '}<button class="ghost sm" data-signin={s.store}>{s.button}</button></div>{:else}<p class="muted">You haven't picked any stores. Go back a step to choose some.</p>{/each}
  <div class="progress" id="signinProgress" aria-live="polite"></div>
  <div id="linkBox" hidden><p class="muted">Did the store email you a link to sign in, or to confirm it's you? Paste it here instead of clicking it, and Hoard opens it in its window.</p>
    <div class="field"><input id="signinLink" placeholder="Paste the link from the email" aria-label="Link from the email"><button class="ghost" id="openLink">Open</button></div></div>
  <details><summary>Where are my saved passwords?</summary>
    <p class="muted">Hoard's window is its own browser, so it doesn't have the passwords your usual browser saved. Copy yours from there:</p>
    <ul><li><strong>Chrome:</strong> type <code>chrome://password-manager</code> in Chrome's address bar and search for the store.</li>
    <li><strong>Edge:</strong> go to <code>edge://settings/passwords</code> in Edge.</li>
    <li><strong>Firefox:</strong> go to <code>about:logins</code>.</li>
    <li><strong>Safari or iPhone:</strong> open the Passwords app.</li>
    <li><strong>A password manager</strong> such as Bitwarden or 1Password: open it and search for the store.</li></ul>
    <p class="muted">Paste it into the store's page in Hoard's window. It goes straight to the store, and Hoard never reads or keeps it.</p></details>
  <details><summary>Other ways to sign in</summary><ul>
    <li><strong>Forgot the password?</strong> Use the store's own "Forgot password" link in Hoard's window. The new password works everywhere.</li>
    <li><strong>Signed up with Google, Discord or X?</strong> Try the same button in Hoard's window. If it says the browser isn't supported, set a password for your store account in your usual browser, then sign in here with that.</li>
    <li><strong>Passkeys</strong> on Windows Hello or your phone work in Hoard's window too: choose the passkey option and follow the prompt.</li></ul></details>
{:else if name === 'folder'}
  <h2 id="setupTitle">Where should downloads go?</h2>
  <p>Hoard keeps local copies of what you own, in folders by store, creator and product.</p>
  <div class="field"><input id="setupRoot" spellcheck="false" aria-label="Downloads folder" value={m.root}><button class="ghost sm" id="setupRootBrowse" data-browse hidden={!m.canPick}>Browse…</button><button class="ghost sm" id="setupRootDefault">Default</button></div>
  <p class="muted">Pick a drive with plenty of room, as VRChat assets add up. You can change this later in Settings.</p>
  <p class="muted">Hoard keeps the files there as the stores sent them, and can replace one that was changed. To change a
    texture or anything else, open the product in Downloads and choose <strong>Make an editable copy</strong>.</p>
{:else if name === 'notifications'}
  <h2 id="setupTitle">Get Hoard's news where you are</h2>
  <p>Hoard can tell you what it finds on Discord, Telegram, ntfy, by email and more, through Apprise. Choose a
    service, fill in what it gives you, and add it. Hoard keeps the address as it keeps API keys, never in config.json.</p>
  <ul id="setupNotifyList" class="apprise-list" aria-label="Addresses kept"></ul>
  <div class="apprise-fields"><label class="field-row"><span>Service</span>
    <select id="setupNotifyService" aria-label="Service">{#each m.services as o, i (i)}<option value={o.value}>{o.label}</option>{/each}</select></label></div>
  <div id="setupNotifyFields" class="apprise-fields"></div>
  <div class="row"><button class="ghost sm" id="setupNotifyAdd">Add it</button></div>
  <p class="progress" id="setupNotifyNote" aria-live="polite"></p>
  <div class="apprise-events" role="group" aria-label="What to send">
    <label class="check"><input type="checkbox" data-setup-event="new" checked={m.events.includes('new')}> New products the routine check finds</label>
    <label class="check"><input type="checkbox" data-setup-event="updates" checked={m.events.includes('updates')}> Updates the routine check finds</label>
    <label class="check"><input type="checkbox" data-setup-event="prices" checked={m.events.includes('prices')}> Products on my wishlists that got cheaper</label>
    <label class="check"><input type="checkbox" data-setup-event="tasks" checked={m.events.includes('tasks')}> Tasks that finish or fail</label>
  </div>
  <p class="muted">Not now? Choose Next. Nothing is sent until you add an address. You can change this later in
    Settings, under Notifications through Apprise.</p>
{:else if name === 'closing'}
  <h2 id="setupTitle">When you close Hoard's window</h2>
  <div class="closepick" role="radiogroup" aria-labelledby="setupTitle">
    <label><input type="radio" name="setupClose" value="background" checked={m.background}>
      <span><strong>Keep Hoard running</strong><span class="muted">The window minimizes to the taskbar (the Dock on a
      Mac). Downloads, syncs and the routine check keep going, and the routine check can let you know what it finds.
      To quit, use <strong>Quit Hoard</strong> in Settings.</span></span></label>
    <label><input type="radio" name="setupClose" value="quit" checked={!m.background}>
      <span><strong>Quit Hoard</strong><span class="muted">Closing the window quits Hoard. If something's running,
      Hoard asks first.</span></span></label>
  </div>
  <p class="muted">You can change this later in Settings, under Closing Hoard.</p>
{:else if name === 'done'}
  <h2 id="setupTitle">Hoard's ready</h2>
  {#if m.stores}<p>When you choose Finish, Hoard reads what you own from your stores. After that, choose <strong>Sync</strong> to read your stores and download what's new. Stores and Downloads have finer controls.</p>
    {#if m.local}<p>Already have files on this computer? Add them in Local, with <strong>Add your own</strong>. Hoard can list them right where they are.</p>{/if}
  {:else if m.local}<p>When you choose Finish, Hoard opens Local. Choose <strong>Add your own</strong> there to add the files you already have. Hoard can list them right where they are.</p>
  {:else}<p>To add a store later, choose Stores in the Menu.</p>{/if}
  <p>After that, a short tour can show you what else Hoard does.</p>
  <details class="setup-kono" open={m.kono}><summary>Coming from KonoAsset?</summary>
    <p>Hoard can bring in your KonoAsset library once it has read your stores. Products already in your library are matched by their BOOTH item, and the rest come in as Local products, left where they are. Their tags and memos come too. Nothing in KonoAsset's folder is changed.</p>
    <div class="field"><input id="setupKono" spellcheck="false" aria-label="KonoAsset's data folder" placeholder="KonoAsset's data folder (its Settings say where)">
      <button class="ghost sm" id="setupKonoBrowse" data-browse hidden={!m.canPick}>Browse…</button><button class="ghost sm" id="setupKonoCheck">Check</button></div>
    <p class="progress" id="setupKonoResult" aria-live="polite"></p>
  </details>
  <p class="muted">Run this again any time from Settings.</p>
{/if}
