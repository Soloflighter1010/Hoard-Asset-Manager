<script>
  // The asset manifest maker (manifest.html): asset-manifest.json in four steps. Your files (a folder or zip you sell,
  // read by name here; its picture, to show it; or a manifest you have, to check or change), about it, check and save
  // (manifest-rules.js: hoard/asset_manifest.py's checks, docs/ASSET-MANIFEST.md), and try it in Hoard's demo, which
  // shows it in Local as a buyer's Hoard does (site/demo/demo.js: handed over in localStorage for a moment). Nothing is
  // sent anywhere, and nothing chosen or typed becomes page markup: every value is shown as text.
  // manifest-rules.js and manifest-zip.js are plain scripts the page loads first (the extension and the demo carry
  // copies of them): their functions are on HoardManifest.
  import { untrack } from "svelte";
  import { copyText } from "./copy.js";
  import { UP, demo, tr } from "./say.js";

  const { checkManifest, readManifest, assetFrom, manifestOf, pictureKind } = window.HoardManifest;
  const SITE = "https://hoard.furryup.link";   // (where the badge's Markdown shows it from, and links to)
  const TRY = "hoard-demo-try";               // (what the demo reads, once: site/demo/demo.js)
  const PICTURE_MAX = 20 * 1024 * 1024;        // the biggest picture shown here (local.MAX_PICTURE: Hoard keeps no bigger)
  const HANDED_PICTURE_MAX = 2 * 1024 * 1024;  // ...and handed to the demo (it goes through localStorage)
  const IMAGE = /\.(png|jpe?g|webp|gif)$/i;
  const EXAMPLE_PICTURE = `${UP}examples/hoard-mascot-sticker.png`;
  const BADGE_WORDS = "Hoard Ready: this asset comes with an asset-manifest.json Hoard reads";
  const CATEGORIES = ["Avatar", "Clothing", "Accessory", "Hair", "Texture", "Shader", "Gimmick", "Script", "Tool", "Animation", "World", "Other"];
  // Hoard's example product's manifest (examples/hoard-mascot-sticker/asset-manifest.json: tests/test_asset_manifest.py
  // keeps them the same), to start from
  const EXAMPLE = { schema_version: 1, asset_id: "hoard.mascot-sticker", name: "Hoard Mascot Sticker", creator: "Hoard",
                    version: "1.0.0", category: "Texture", thumbnail: "preview.png",
                    files: ["HoardMascotSticker.unitypackage", "preview.png", "README.txt"] };

  // The fields of step 2
  let name = $state(""), creator = $state(""), id = $state(""), version = $state(""), category = $state("");
  let avatars = $state(""), needs = $state(""), files = $state(""), thumb = $state(""), links = $state("");
  let pictures = $state([]);   // the pictures among the files, offered for Its picture
  // What's said beside each step's buttons, and where the manifest goes
  let filesSaid = $state(""), said = $state(""), trySaid = $state(""), embedSaid = $state("");
  let where = $state("Put it at the top of your asset's folder, or of its zip (or in the zip's one folder, when its files are in one), beside the files it lists.");
  let look = $state("hoard-ready");
  // Its picture, as shown under its field: its address ("" for none) and words
  let shownSrc = $state(""), shownAlt = $state("");
  let folderIn, zipIn, jsonIn, outBox, embedBox, thumbShown;

  // What was chosen in step 1: the asset (assetFrom's, with base: where the manifest goes in it), or the example;
  // chosenAt counts the choices, so a picture shown is known by the choice it's from; pictureAsked, its reads
  let chosen = null, chosenAt = $state(0), shownPicture = "", pictureAsked = 0;

  // A part of an ID: lower case letters, digits and -, from a name (accents taken off).
  function idPart(text) {
    return String(text || "").normalize("NFKD").replace(/[\u0300-\u036f]/g, "").toLowerCase()
      .replace(/[^a-z0-9]+/g, "-").replace(/^-+|-+$/g, "").slice(0, 63).replace(/-+$/, "");
  }
  // The ID its name and yours suggest (yours, then the asset's), or "".
  const suggestedId = $derived(idPart(creator) && idPart(name) ? `${idPart(creator)}.${idPart(name)}` : "");
  // The manifest from the fields, and what's wrong with it ([] when it checks out): manifest-rules.js's checks, and
  // a file it lists that isn't in the folder or zip chosen too, as Hoard says.
  const built = $derived.by(() => {
    chosenAt;   // (a new choice is checked against its own files)
    let { m, problems } = checkManifest({ id: id || suggestedId, name, creator, version, category, avatars, needs, links, files, thumb });
    if (!problems.length && chosen && chosen.asset) problems = readManifest(JSON.stringify(m), chosen.names).problems;
    return { m, problems };
  });
  const out = $derived(JSON.stringify(built.m, null, 2) + "\n");
  const ok = $derived(!built.problems.length);
  // The Hoard Ready badge's Markdown, in the look chosen: its SVG from Hoard's website, with its words for people who
  // can't see it, linked to the website.
  const embed = $derived(`[![${BADGE_WORDS}](${SITE}/img/${look}.svg)](${SITE}/)`);

  // Its picture shown again whenever its name or the choice changes.
  $effect(() => { const file = thumb.trim(), at = chosenAt; untrack(() => showPicture(file, at)); });

  // Its picture, shown under its field: the file it names in what was chosen (or the example's), when it's a picture
  // Hoard keeps for a tile (PNG, JPEG or WebP, by its bytes), else none. Only the newest read is shown.
  async function showPicture(file, at) {
    const key = `${at}\n${file}`, asked = ++pictureAsked;
    if (key === shownPicture) return;   // (shown already)
    let src = "";
    if (chosen && chosen.example && file === EXAMPLE.thumbnail) src = EXAMPLE_PICTURE;
    else if (chosen && chosen.asset && IMAGE.test(file)) {
      const bytes = await chosen.asset.read(chosen.base + file, PICTURE_MAX);
      if (asked !== pictureAsked) return;   // (another was asked for since)
      const kind = pictureKind(bytes);
      if (kind) src = URL.createObjectURL(new Blob([bytes], { type: kind }));
    }
    if (shownSrc.startsWith("blob:")) URL.revokeObjectURL(shownSrc);
    shownPicture = src ? key : "";
    shownSrc = src;
    shownAlt = src ? tr("Its picture: {0}", file) : "";
  }

  // Step 1's choice (null for a manifest alone, which has no files beside it).
  function choose(value) {
    chosen = value;
    chosenAt++;
  }

  // The highest version in file names (Jacket_v2.4.unitypackage: 2.4), or "".
  function versionIn(names) {
    let best = "";
    // Two versions compared by their numbers, part by part.
    const newer = (a, b) => { const x = a.split(".").map(Number), y = b.split(".").map(Number);
                              for (let i = 0; i < Math.max(x.length, y.length); i++) if ((x[i] || 0) !== (y[i] || 0)) return (x[i] || 0) > (y[i] || 0);
                              return false; };
    for (const n of names)
      for (const hit of n.split("/").pop().matchAll(/(?:^|[^0-9A-Za-z])v?(\d{1,4}(?:\.\d{1,4}){1,3})(?![0-9])/gi))
        if (!best || newer(hit[1], best)) best = hit[1];
    return best;
  }

  // Put a manifest's values in the fields (given: what it says, checked or not).
  function fill(given) {
    // a list's text entries, one to a line
    const lines = v => (Array.isArray(v) ? v : []).filter(x => typeof x === "string").join("\n");
    // a value that's text, or nothing
    const text = v => typeof v === "string" ? v : "";
    name = text(given.name);
    creator = text(given.creator);
    id = text(given.asset_id);
    version = text(given.version);
    category = CATEGORIES.includes(given.category) ? given.category : "";
    avatars = lines(given.compatible_avatars);
    needs = lines(given.dependencies);
    files = lines(given.files);
    thumb = text(given.thumbnail);
    links = given.store_links && typeof given.store_links === "object" ? Object.values(given.store_links).filter(x => typeof x === "string").join("\n") : "";
    said = "";
  }

  // The pictures among the files, offered for Its picture.
  function offerPictures(names) { pictures = names.filter(n => IMAGE.test(n)).slice(0, 200); }

  // The first few of what's wrong with a manifest, in one line (each in the page's language).
  const firstOf = problems => problems.slice(0, 3).map(p => tr(p)).join(" ") + (problems.length > 3 ? " …" : "");

  // Step 1: a folder or zip you chose. Its files listed from where the manifest goes (a zip's one top folder, when its
  // files are all in one), its picture and version suggested, or its own manifest put in the fields.
  async function useAsset(chosenFiles) {
    filesSaid = "Reading its file names, here in your browser…";
    let asset;
    try { asset = await assetFrom(chosenFiles); } catch (e) { asset = { error: "notzip" }; }
    if (asset.error) {
      filesSaid = asset.error === "empty" ? "That folder has no files in it."
        : asset.error === "names" ? "That zip's file names aren't saved as UTF-8, so Hoard would read them differently. Make it again with a tool that saves names as UTF-8."
        : asset.error === "toobig" ? "That zip can't be read here: it's too big, or keeps its list of files elsewhere. List its files below by hand."
        : "That isn't a zip Hoard can read.";
      return;
    }
    // (a zip of one folder, without a manifest yet: the manifest goes in that folder, as Hoard looks for it there)
    let names = asset.names, base = "";
    const tops = new Set(names.map(n => n.split("/")[0]));
    if (asset.zip && !asset.base && asset.manifest === null && !asset.manifestProblem && tops.size === 1 && names.every(n => n.includes("/"))) {
      base = `${[...tops][0]}/`;
      names = names.map(n => n.slice(base.length));
    }
    choose({ asset, base, names });
    offerPictures(names);
    const folder = asset.base || base;
    where = asset.zip
      ? folder ? `Put it in the zip's “${folder.replace(/\/$/, "")}” folder, beside its files.` : "Put it at the top of your zip, beside its files."
      : `Put it at the top of your “${asset.name}” folder, beside its files.`;
    if (asset.manifest !== null || asset.manifestProblem) {
      const { m, problems } = asset.manifestProblem ? { m: null, problems: [asset.manifestProblem] } : readManifest(asset.manifest, names);
      let given = m;
      if (!given && asset.manifest !== null) try { given = JSON.parse(asset.manifest.replace(/^\uFEFF/, "")); } catch (e) { given = null; }
      // (what it says, to fix; or, for one that can't be read as a manifest, its files alone, to start again from)
      fill(given && typeof given === "object" && !Array.isArray(given) ? given : { files: names });
      filesSaid = !problems.length ? `It has an asset-manifest.json already, and it checks out: here's what it says. Change what you like and save it again.`
        : tr("It has an asset-manifest.json, which doesn't check out: {0}", firstOf(problems));
      return;
    }
    files = names.join("\n");
    if (!name.trim()) name = (asset.name || "").replace(/[_]+/g, " ").trim().slice(0, 300);
    if (!version.trim()) version = versionIn(names);
    if (!thumb.trim()) {
      const found = names.filter(n => IMAGE.test(n));
      thumb = found.find(n => /(preview|thumb|cover|icon)/i.test(n.split("/").pop())) || found.find(n => !n.includes("/")) || found[0] || "";
    }
    said = "";
    filesSaid = `${names.length} file${names.length === 1 ? "" : "s"} listed in step 2${thumb ? ", its picture chosen" : ""}${version ? `, and version ${version} from its file names` : ""}. Fill in the rest there.`;
  }

  // Step 1: a manifest you have, opened to check or change (one that isn't JSON leaves the fields empty).
  async function useManifest(file) {
    const taken = manifestOf(file.size <= 64 * 1024 ? new Uint8Array(await file.arrayBuffer()) : null, file.size);
    const { m, problems } = taken.problem ? { m: null, problems: [taken.problem] } : readManifest(taken.text, null);
    let given = m;
    if (!given && !taken.problem) try { given = JSON.parse(taken.text.replace(/^\uFEFF/, "")); } catch (e) { given = null; }
    if (Array.isArray(given) || typeof given !== "object") given = null;
    choose(null);
    fill(given || {});
    filesSaid = !problems.length ? "It checks out: here's what it says, to change if you like."
      : firstOf(problems) + (given ? " " + tr("What it says is in step 2, to fix.") : "");
  }

  // Start from the example: its manifest in the fields, and step 2 in view.
  function useExample() {
    choose({ example: true });
    offerPictures(EXAMPLE.files);
    where = "Put it at the top of the product's folder, beside its files, as the example's zip has it.";
    fill(EXAMPLE);
    filesSaid = "The example's manifest is in step 2. Change it to make it yours, or try it in step 4.";
    document.getElementById("make").scrollIntoView({ behavior: matchMedia("(prefers-reduced-motion: reduce)").matches ? "auto" : "smooth" });
  }

  // A file input's choice, used (and the input emptied, so choosing the same again is a new choice).
  function picked(event, use) {
    const input = event.currentTarget;
    if (input.files.length) use(input.files);
    input.value = "";
  }

  // Bytes as a data: address (a picture handed to the demo).
  function dataUrl(bytes, type) {
    let text = "";
    for (let i = 0; i < bytes.length; i += 0x8000) text += String.fromCharCode(...bytes.subarray(i, i + 0x8000));
    return `data:${type};base64,${btoa(text)}`;
  }

  // The picture to hand to the demo: the file it names in what was chosen, or the example's (drawn from its picture on
  // the page), as a data: address; "" when there's none or it's too big to hand over.
  async function pictureForDemo(file) {
    if (!file) return "";
    if (chosen && chosen.example && file === EXAMPLE.thumbnail) {
      const img = thumbShown;
      if (!img.complete || !img.naturalWidth) return "";
      const canvas = Object.assign(document.createElement("canvas"), { width: img.naturalWidth, height: img.naturalHeight });
      canvas.getContext("2d").drawImage(img, 0, 0);
      return canvas.toDataURL("image/png");
    }
    if (!chosen || !chosen.asset) return "";
    const bytes = await chosen.asset.read(chosen.base + file, HANDED_PICTURE_MAX);
    const kind = pictureKind(bytes);   // (as Hoard keeps one: PNG, JPEG or WebP, by its bytes)
    return kind ? dataUrl(bytes, kind) : "";
  }

  // Step 4: try it in Hoard's demo, in this tab: the manifest, the names of the files beside it in what was chosen (so
  // the demo checks they're there, as Hoard does) and its picture, handed over in localStorage, read once by the demo
  // and taken away.
  async function tryIt() {
    const { m, problems } = built;
    if (problems.length) return;
    trySaid = "Opening Hoard's demo…";
    const names = chosen && chosen.asset ? chosen.names : null;   // (the example's: not chosen, so not checked)
    const handed = { text: out, names, name: (chosen && chosen.asset && chosen.asset.name) || m.name, at: Date.now(),
                     picture: await pictureForDemo(m.thumbnail || "") };
    try {
      localStorage.setItem(TRY, JSON.stringify(handed));
    } catch (e) {
      try { localStorage.setItem(TRY, JSON.stringify({ ...handed, picture: "" })); }
      catch (e2) { trySaid = "Your browser won't keep it for the demo (its storage is off or full). Use Add your own in the demo instead."; return; }
    }
    location.href = demo("downloads#store=Local&try");
  }

  // Save the manifest as a file, in the browser's downloads.
  function save() {
    const link = document.createElement("a");
    link.href = URL.createObjectURL(new Blob([out], { type: "application/json" }));
    link.download = "asset-manifest.json";
    document.body.appendChild(link);
    link.click();
    setTimeout(() => { URL.revokeObjectURL(link.href); link.remove(); }, 10000);
    said = "Saved, as asset-manifest.json. " + where;
  }

  // Copy the manifest, saying so beside its button.
  async function copyOut() { said = await copyText(out, outBox) ? "Copied." : "Select it and copy with Ctrl+C (Cmd+C on a Mac)."; }
  // Copy the badge's Markdown, saying so beside its button.
  async function copyEmbed() { embedSaid = await copyText(embed, embedBox) ? "Copied." : "Select it and copy with Ctrl+C (Cmd+C on a Mac)."; }
</script>

<section id="example" class="mf-example">
  <!-- (its words say whose picture it is, as the page always has) -->
  <!-- svelte-ignore a11y_img_redundant_alt -->
  <img src={EXAMPLE_PICTURE} width="120" height="120" alt={tr("Hoard Mascot Sticker's picture: Hoard's box mascot")}>
  <div>
    <h2>See one first</h2>
    <p>Hoard Mascot Sticker is a real product with its <code>asset-manifest.json</code>: Hoard's box mascot as a
      sticker for Unity. Open its zip to see where the manifest goes, beside the files it lists, or start yours
      from it.</p>
    <p class="sv-buttons"><a class="button ghost" href="{UP}examples/hoard-mascot-sticker.zip" download>Download the example</a>
      <button class="button ghost" id="mfExample" type="button" onclick={useExample}>Start from the example</button>
      <a class="button ghost" href={demo("downloads#store=Local")}>See it in Hoard's demo</a></p>
  </div>
</section>
<section id="files">
  <h2>1. Your files</h2>
  <p>Choose the folder or zip you sell. Hoard's maker lists its files, finds its picture and a version in its file
    names, and says where the manifest goes. Only names are read, and the picture you pick, to show it: nothing is
    uploaded. Already have a manifest? Open it to check or change it.</p>
  <!-- (the pickers open from buttons, which a keyboard reaches: a file input that's hidden is never focused) -->
  <p class="sv-buttons"><button class="button primary" id="mfChooseFolder" type="button" onclick={() => folderIn.click()}>Choose a folder</button>
    <button class="button ghost" id="mfChooseZip" type="button" onclick={() => zipIn.click()}>Choose a zip</button>
    <button class="button ghost" id="mfChooseJson" type="button" onclick={() => jsonIn.click()}>Open a manifest you have</button></p>
  <input type="file" id="mfFolderIn" webkitdirectory multiple hidden tabindex="-1" bind:this={folderIn} onchange={e => picked(e, useAsset)}>
  <input type="file" id="mfZipIn" accept=".zip,application/zip" hidden tabindex="-1" bind:this={zipIn} onchange={e => picked(e, useAsset)}>
  <input type="file" id="mfJsonIn" accept=".json,application/json" hidden tabindex="-1" bind:this={jsonIn} onchange={e => picked(e, f => useManifest(f[0]))}>
  <p id="mfFilesSaid" class="mf-said" role="status">{#if filesSaid}{filesSaid}{/if}</p>
</section>
<section id="make">
  <h2>2. About it</h2>
  <p class="small">Each field is what you'd say on its store page. Its name, your name, its ID, its version and
    its files are needed; the rest helps buyers find it.</p>
  <!-- (anything typed: what was said of the last save or copy no longer holds) -->
  <div class="sv-form mf-form" oninput={() => (said = "")}>
    <label for="mfName">Its name</label>
    <input id="mfName" maxlength="300" autocomplete="off" placeholder="Cyberpunk Jacket" bind:value={name}>
    <label for="mfCreator">Your name, as a creator</label>
    <input id="mfCreator" maxlength="200" autocomplete="off" placeholder="Example Creator" bind:value={creator}>
    <label for="mfId">Its ID <span class="small">(lower case, with a dot: yours, then the asset's. It stays the same in every version)</span></label>
    <input id="mfId" maxlength="120" autocomplete="off" spellcheck="false" placeholder={suggestedId || "example-creator.cyberpunk-jacket"} bind:value={id}>
    <label for="mfVersion">Its version</label>
    <input id="mfVersion" maxlength="40" autocomplete="off" spellcheck="false" placeholder="2.4.0" bind:value={version}>
    <label for="mfCategory">What it is</label>
    <select id="mfCategory" bind:value={category}>
      <option value="">(not said)</option>
      {#each CATEGORIES as c}<option>{c}</option>{/each}
    </select>
    <label for="mfAvatars">Avatars it fits <span class="small">(one a line; Hoard suggests them as tags)</span></label>
    <textarea id="mfAvatars" rows="3" placeholder={"Novabeast\nRexouium"} bind:value={avatars}></textarea>
    <label for="mfNeeds">What it needs <span class="small">(shaders, tools, other assets: one a line)</span></label>
    <textarea id="mfNeeds" rows="2" placeholder="Poiyomi Toon Shader" bind:value={needs}></textarea>
    <label for="mfFiles">Its files <span class="small">(as they are in the folder or zip, from where the manifest goes, with /: one a line)</span></label>
    <textarea id="mfFiles" rows="4" spellcheck="false" placeholder="CyberpunkJacket.unitypackage" bind:value={files}></textarea>
    <label for="mfThumb">Its picture <span class="small">(a PNG, JPEG, WebP or GIF file among them: its tile in Hoard)</span></label>
    <input id="mfThumb" maxlength="1000" autocomplete="off" spellcheck="false" placeholder="preview.png" list="mfPictures" bind:value={thumb}>
    <datalist id="mfPictures">{#each pictures as p}<option value={p}></option>{/each}</datalist>
    <img id="mfThumbShown" class="mf-thumb" alt={shownAlt} hidden={!shownSrc} src={shownSrc || null} bind:this={thumbShown}>
    <label for="mfLinks">Its pages on the stores <span class="small">(product pages, one a line: Booth, Gumroad, Payhip, itch.io, Jinxxy. Hoard keeps them as links and never reads them)</span></label>
    <textarea id="mfLinks" rows="3" spellcheck="false" placeholder="https://booth.pm/en/items/1234567" bind:value={links}></textarea>
  </div>
</section>
<section id="check">
  <h2>3. Check and save</h2>
  <p class="small">Checked as Hoard checks one. What it says below is what to fix.</p>
  <ul id="mfProblems" class="mf-problems" aria-live="polite">{#each built.problems as p}<li>{p}</li>{/each}</ul>
  <p id="mfOk" class="mf-ok" hidden={!ok}>It checks out: Hoard reads it as you describe it.</p>
  <div class="sv-form mf-form">
    <label for="mfOut">asset-manifest.json</label>
    <textarea id="mfOut" rows="16" readonly spellcheck="false" value={out} bind:this={outBox}></textarea>
  </div>
  <p class="sv-buttons"><button class="button primary" id="mfSave" type="button" disabled={!ok} onclick={save}>Save asset-manifest.json</button>
    <button class="button ghost" id="mfCopy" type="button" disabled={!ok} onclick={copyOut}>Copy it</button>
    <span id="mfSaid" class="small" role="status">{said}</span></p>
  <p id="mfWhere" class="mf-where">{where}</p>
</section>
<section id="try">
  <h2>4. Try it in Hoard</h2>
  <p>See your product in Hoard's demo as a buyer's Hoard shows it, from this manifest: its name, picture,
    version and Hoard ready, in Local. The demo runs in your browser, so nothing is sent anywhere.</p>
  <p class="sv-buttons"><button class="button primary" id="mfTry" type="button" disabled={!ok} onclick={tryIt}>Try it in Hoard's demo</button>
    <span id="mfTrySaid" class="small" role="status">{trySaid}</span></p>
  <p class="small">Or, once your manifest is in the folder or zip, open the demo's Local and choose
    <strong>Add your own</strong> with it, as a buyer adds it to Hoard.</p>
</section>
<!-- (the Hoard Ready badge: for a manifest that checks out) -->
<section id="badge" hidden={!ok}>
  <h2>The Hoard Ready badge</h2>
  <p>Your manifest checks out. Once it's at the top of the folder or zip you sell, you can show this on the
    product's page, so buyers know Hoard reads it as you describe it.</p>
  <p class="mf-badges"><img src="{UP}img/hoard-ready.png" width="388" height="80" alt={tr(BADGE_WORDS)}>
    <img src="{UP}img/hoard-ready-light.png" width="388" height="80" alt={tr(BADGE_WORDS)}></p>
  <p class="sv-buttons"><a class="button primary" href="{UP}img/hoard-ready.png" download>Save it (dark)</a>
    <a class="button ghost" href="{UP}img/hoard-ready-light.png" download>Save it (light)</a>
    <a class="button ghost" href="{UP}img/hoard-ready.svg" download>SVG (dark)</a>
    <a class="button ghost" href="{UP}img/hoard-ready-light.svg" download>SVG (light)</a></p>
  <h3>Or show it with Markdown</h3>
  <p>For a README, or a store page that takes Markdown: it shows the badge, linked to Hoard's website.</p>
  <div class="sv-form mf-embed">
    <label for="mfLook">Its look</label>
    <select id="mfLook" bind:value={look} onchange={() => (embedSaid = "")}>
      <option value="hoard-ready">Dark</option>
      <option value="hoard-ready-light">Light</option>
    </select>
    <label for="mfEmbed">Its Markdown</label>
    <textarea id="mfEmbed" rows="3" readonly spellcheck="false" value={embed} bind:this={embedBox}></textarea>
    <p class="sv-buttons"><button class="button ghost" id="mfEmbedCopy" type="button" onclick={copyEmbed}>Copy the Markdown</button>
      <span id="mfEmbedSaid" class="small" role="status">{embedSaid}</span></p>
  </div>
  <p class="small">Only on a product whose files carry an asset-manifest.json that checks out, here or with
    <code>hoard-server manifest</code>. It says Hoard reads your manifest: it isn't Hoard vouching for the product,
    and no store's. Its words for people who can't see it: “Hoard Ready: this asset comes with an asset-manifest.json Hoard reads”.
    The Markdown shows the badge from Hoard's website and links to it, so the website's hosts (GitHub Pages, through
    Cloudflare) see the IP address of whoever views your page, as with any picture from another site. To keep it
    all on your own page, save the badge and put your copy's address in its place.</p>
</section>
