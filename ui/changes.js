// Changes that show the moment you make them (HoardUI.changes): what you did to your products is put on both pages at
// once, Hoard keeps it behind that, and only then is anything read again. One that isn't kept is put back as it was.
// (Every change used to wait for Hoard to read its whole library and downloads again before the page showed it.)
// Here is what each change does to the products a page has; app.js sends it, and shared.js draws and says it.

/* What a change touched, as it was before it: put(thing, fields) changes a thing, and undo() puts them all back. */
export function patch() {
  const was = [], things = new Set();
  return {
    things,
    put(thing, fields) {
      was.push([thing, Object.fromEntries(Object.keys(fields).map(k => [k, thing[k]]))]);
      things.add(thing);
      Object.assign(thing, fields);
    },
    undo() {
      for (const [thing, fields] of was.reverse()) Object.assign(thing, fields);
      was.length = 0;
    },
  };
}

// A tag as Hoard keeps it, or "" when only Hoard can say (hoard/tags.py's clean_tag: letters, digits and a few marks):
// one it would change is shown once it has.
export const plainTag = t => {
  const tag = String(t || '').normalize('NFKC').toLowerCase().replace(/\s+/g, ' ').trim();
  return /^[\p{L}\p{N}](?:[\p{L}\p{N} _.+&'-]{0,38}[\p{L}\p{N}])?$/u.test(tag) ? tag : '';
};

// A product's tags with some added and some taken off, in order; its suggestions are what isn't one of them.
const retag = (put, a, add, off) => {
  const tags = [...new Set([...a.tags.filter(t => !off.includes(t)), ...add])].sort();
  if (tags.join('\n') !== a.tags.join('\n')) put(a, { tags, suggested: (a.suggested || []).filter(t => !add.includes(t)) });
};

/* A tag change (POST /api/tags), on lists of products and on each page's tagset (your tags, as the Tags panel and the
   filters have them). Returns whether all of it could be shown: false when the rest is Hoard's to work out (its guess at a
   type, the names a word matches), which the page waits for. */
export function tags(put, products, tagsets, body) {
  const name = plainTag(body.name), keys = new Set(body.keys || []);
  const mine = products.filter(a => keys.has(a.tag_key));
  // Each page's own tags, changed.
  const yours = change => { for (const t of tagsets) put(t, { tags: change(t.tags || []) }); };
  switch (body.action) {
    case 'assign': {
      const add = (body.add || []).map(plainTag), off = (body.remove || []).map(plainTag);
      if ([...add, ...off].includes('')) return false;
      for (const a of mine) retag(put, a, add, off);
      yours(list => [...list, ...add.filter(t => !list.some(x => x.name === t)).map(t => ({ name: t, match: null, count: mine.length }))]);
      return true;
    }
    case 'create':
      if (!name) return false;
      yours(list => list.some(x => x.name === name) ? list : [...list, { name, match: null, count: 0 }]);
      return true;
    case 'set-type':
      if (!body.type) return false;
      for (const a of mine) put(a, { type: body.type, type_from: 'yours' });
      return true;
    case 'note':
      for (const a of mine) put(a, { your_note: String(body.note || '').trim() });
      return true;
    case 'hide':
      for (const a of products) if ((a.suggested || []).includes(name)) put(a, { suggested: a.suggested.filter(t => t !== name) });
      for (const t of tagsets) put(t, { suggestions: (t.suggestions || []).filter(x => x.name !== name), hidden: [...new Set([...(t.hidden || []), name])].sort() });
      return !!name;
    case 'delete':
      for (const a of products) if (a.tags.includes(name)) retag(put, a, [], [name]);
      yours(list => list.filter(x => x.name !== name));
      return !!name;
    case 'rename': {
      const to = plainTag(body.to);
      if (!name || !to) return false;
      for (const a of products) if (a.tags.includes(name)) retag(put, a, [to], [name]);
      yours(list => {
        const old = list.find(x => x.name === name), rest = list.filter(x => x.name !== name);
        return !old || name === to ? list : rest.some(x => x.name === to) ? rest : [...rest, { ...old, name: to }];
      });
      return true;
    }
    default:   // (keep, match and unhide: which names have the word is Hoard's to say)
      return false;
  }
}

/* Products archived, hidden or removed, or that undone (POST /api/marks), as "mark" has it: the one shown when a product
   has more than one is removed, then hidden, then archived. Returns whether all of it could be shown: one that's restored
   may be archived or hidden besides, which only Hoard knows, so it goes from where it was until Hoard says where it is. */
export function marks(put, products, keys, kind, on) {
  if (kind === 'apart') return false;   // (which copies stack together is Hoard's to work out)
  const want = new Set(keys), over = { removed: 3, hidden: 2, archived: 1 };
  let all = true;
  for (const a of products) {
    if (!want.has(a.tag_key)) continue;
    if (kind === 'unarchived' ? on : !on) {
      const was = kind === 'unarchived' ? 'archived' : kind;
      if (a.mark !== was) continue;
      if (was === 'archived') put(a, { mark: null });
      else { put(a, { mark: 'moving' }); all = false; }   // (in no view: a hidden one is never shown in the Library meanwhile)
    } else if (kind in over && (over[a.mark] || 0) < over[kind]) put(a, { mark: kind });
  }
  return all;
}

/* The order things are kept in: each change is sent once the one before it has been answered, so two made quickly (a tag
   put on, then taken off) reach Hoard in that order; and what reads everything again waits until all are (idle). */
export function line() {
  let last = Promise.resolve(), waiting = 0;
  return {
    get waiting() { return waiting; },
    // Do something once everything before it is done; its answer (or its failure) is the caller's.
    async send(it) {
      waiting += 1;
      const turn = last.then(it);
      last = turn.catch(() => {}).then(() => { waiting -= 1; });
      return turn;
    },
    // Wait until nothing is.
    async idle() { while (waiting) await last; },
  };
}
