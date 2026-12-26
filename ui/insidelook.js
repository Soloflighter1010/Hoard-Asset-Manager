// What Look inside reads besides names (hoard/insides.py): a picture of each image Unity left none of, asked for as it
// comes into view, and what a prefab is made of. One of these goes with each file that's looked inside.
const SMALL = 512, AT_ONCE = 24;

// A small copy of a picture, as a data: address ("" when it can't be shown). One see-through is kept so.
async function small(url) {
  const img = new Image();
  img.src = url;
  try { await img.decode(); } catch (e) { return ""; }
  const share = Math.min(1, SMALL / Math.max(img.naturalWidth, img.naturalHeight, 1));
  const c = Object.assign(document.createElement("canvas"), { width: Math.max(1, Math.round(img.naturalWidth * share)), height: Math.max(1, Math.round(img.naturalHeight * share)) });
  const g = c.getContext("2d");
  if (!g || !img.naturalWidth) return "";
  g.imageSmoothingQuality = "high";
  g.drawImage(img, 0, 0, c.width, c.height);
  const px = g.getImageData(0, 0, c.width, c.height).data;
  let clear = false;
  for (let n = 3; n < px.length && !clear; n += 4) clear = px[n] < 255;
  const kinds = clear ? ["image/png", "image/webp", "image/jpeg"] : ["image/jpeg"];   // (a system that can't write a kind writes a .png)
  return kinds.map(kind => c.toDataURL(kind, 0.86)).find(data => data.length < 900000) || "";
}

// path and id: the file, and what Hoard calls what it read of it. post(address, body): {ok, data}. address(name): where
// a picture of it is.
export function looker({ path, id, post, address }) {
  const known = new Map(), asked = new Map(), seen = new WeakMap(), prefabs = new Map();   // known: a key's address, or "" for none
  let timer = 0, busy = false, over = false;

  // Tell everything waiting for a picture what came of it.
  function tell(key, url) {
    known.set(key, url);
    for (const got of asked.get(key) || []) got(url);
    asked.delete(key);
  }
  // Ask for the next few, make small copies of those that are large, one at a time, and carry on until none is left.
  async function next() {
    timer = 0;
    if (busy || over || !asked.size) return;
    busy = true;
    const want = [...asked.keys()].slice(0, AT_ONCE);
    const r = await post("/api/look-inside/pictures", { path, want });
    const got = (r.ok && r.data.pictures) || {};
    for (const key of want) {
      if (over) break;
      let name = got[key] || "";
      if (name && !name.startsWith("small-")) {
        const data = await small(address(name));
        const kept = data && !over ? await post("/api/look-inside/small", { id, name, data }) : null;
        name = kept && kept.ok ? kept.data.name : "";
      }
      tell(key, name && address(name));
    }
    busy = false;
    if (asked.size && !over) soon();
  }
  // Ask in a moment, for everything that came into view together.
  function soon() { if (!timer && !busy) timer = setTimeout(next, 80); }

  const watcher = new IntersectionObserver(entries => {
    for (const e of entries) {
      const { key, got } = seen.get(e.target) || {};
      if (!key) continue;
      if (known.has(key)) { if (e.isIntersecting) got(known.get(key)); continue; }
      const waiting = asked.get(key);
      if (e.isIntersecting) {
        if (waiting) waiting.add(got); else asked.set(key, new Set([got]));
        soon();
      } else if (waiting && waiting.delete(got) && !waiting.size) asked.delete(key);   // (scrolled past before it was asked for)
    }
  }, { rootMargin: "150px" });

  return {
    // The picture for key, once el is in view: got(its address, or ""). Returns what stops it.
    watch(el, key, got) {
      if (known.has(key)) { got(known.get(key)); return () => {}; }
      seen.set(el, { key, got: url => { watcher.unobserve(el); got(url); } });
      watcher.observe(el);
      return () => { watcher.unobserve(el); const w = asked.get(key), s = seen.get(el); if (w && s) { w.delete(s.got); if (!w.size && !busy) asked.delete(key); } };
    },
    // What a prefab is made of: {ok, data}, read once.
    prefab(n, guid) {
      const key = `${n}:${guid}`;
      if (!prefabs.has(key)) prefabs.set(key, post("/api/look-inside/prefab", { path, n, guid }).then(r => { if (!r.ok) prefabs.delete(key); return r; }));
      return prefabs.get(key);
    },
    stop() { over = true; clearTimeout(timer); watcher.disconnect(); asked.clear(); },
  };
}
