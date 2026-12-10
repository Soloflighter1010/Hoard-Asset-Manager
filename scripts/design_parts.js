// Issue #466: one part of a page, as the page draws it, written out as SVG for Figma: each box as a rectangle with
// its colour, corners, edges and outline, each line of words as text in its font, and each icon as its paths. Every
// size, colour and font is what the browser computed, so it's the component as it shows, not as it's described.
// scripts/export_design_parts.py runs it in the style guide's page; window.hoardSvg(root, {title, meta}) returns the
// SVG of root and everything in it. A part's layer name is its data-layer, or else its first class.
(() => {
  const NS = 'http://www.w3.org/2000/svg';
  const n = v => Math.round(v * 100) / 100;
  const esc = s => String(s).replace(/&/g, '&amp;').replace(/</g, '&lt;').replace(/>/g, '&gt;').replace(/"/g, '&quot;');
  const px = v => parseFloat(v) || 0;
  const unsupported = new Set();

  // A computed colour as #RRGGBB and its alpha (null when nothing shows).
  const canvas = document.createElement('canvas');
  canvas.width = canvas.height = 1;
  const ctx = canvas.getContext('2d', { willReadFrequently: true });
  const hex = (r, g, b) => '#' + [r, g, b].map(v => Math.round(v).toString(16).padStart(2, '0')).join('').toUpperCase();
  const colour = c => snap(rawColour(c));
  function rawColour(c) {
    if (!c || c === 'transparent' || c === 'none') return null;
    const m = c.match(/^rgba?\(\s*([\d.]+)[,\s]+([\d.]+)[,\s]+([\d.]+)(?:\s*[,/]\s*([\d.]+%?))?\s*\)$/);
    if (m) {
      const a = m[4] === undefined ? 1 : m[4].endsWith('%') ? px(m[4]) / 100 : px(m[4]);
      return a > 0 ? { hex: hex(+m[1], +m[2], +m[3]), a: n(a) } : null;
    }
    const ok = c.match(/^oklab\(\s*([-\d.e]+)\s+([-\d.e]+)\s+([-\d.e]+)(?:\s*\/\s*([\d.]+%?))?\s*\)$/);
    if (ok) {   // (color-mix's colours, as Chrome gives them: to sRGB exactly, not through a canvas's rounding)
      const [L, A, B] = [+ok[1], +ok[2], +ok[3]];
      const l = (L + 0.3963377774 * A + 0.2158037573 * B) ** 3, m = (L - 0.1055613458 * A - 0.0638541728 * B) ** 3,
        s = (L - 0.0894841775 * A - 1.2914855480 * B) ** 3;
      const lin = [4.0767416621 * l - 3.3077115913 * m + 0.2309699292 * s, -1.2684380046 * l + 2.6097574011 * m - 0.3413193965 * s,
        -0.0041960863 * l - 0.7034186147 * m + 1.7076147010 * s];
      const srgb = lin.map(v => 255 * Math.min(1, Math.max(0, v <= 0.0031308 ? 12.92 * v : 1.055 * v ** (1 / 2.4) - 0.055)));
      const a = ok[4] === undefined ? 1 : ok[4].endsWith('%') ? px(ok[4]) / 100 : px(ok[4]);
      return a > 0 ? { hex: hex(...srgb), a: n(a) } : null;
    }
    ctx.clearRect(0, 0, 1, 1);
    ctx.fillStyle = '#000';
    ctx.fillStyle = c;
    ctx.fillRect(0, 0, 1, 1);
    const [r, g, b, a] = ctx.getImageData(0, 0, 1, 1).data;
    return a ? { hex: hex(r, g, b), a: n(a / 255) } : null;
  }
  // The page's own colours (--gold and the rest): one computed a unit off them (a colour mixed with transparent comes
  // back through another colour space) is that colour, as it was set.
  let own = [];
  const ownColours = () => {
    const cs = getComputedStyle(document.documentElement);
    own = [...cs].filter(p => p.startsWith('--')).map(p => cs.getPropertyValue(p).trim()).filter(v => /^#[0-9a-f]{6}$/i.test(v))
      .map(v => v.toUpperCase());
  };
  const channels = h => [1, 3, 5].map(i => parseInt(h.slice(i, i + 2), 16));
  const snap = c => {
    if (!c) return c;
    const near = own.find(o => channels(o).every((v, i) => Math.abs(v - channels(c.hex)[i]) <= 2));
    return near ? { ...c, hex: near } : c;
  };
  const faded = (c, alpha) => c && alpha < 1 ? { ...c, a: n(c.a * alpha) } : c;
  const paint = (attr, c) => c ? ` ${attr}="${c.hex}"` + (c.a < 1 ? ` ${attr}-opacity="${c.a}"` : '') : ` ${attr}="none"`;

  // A rounded rectangle: rect when its corners are the same, a path when they aren't.
  function shape(x, y, w, h, radii, extra) {
    if (w <= 0 || h <= 0) return '';
    let [tl, tr, br, bl] = radii.map(r => Math.max(0, Math.min(r, w / 2, h / 2)));
    if (tl === tr && tr === br && br === bl) {
      return `<rect x="${n(x)}" y="${n(y)}" width="${n(w)}" height="${n(h)}"${tl ? ` rx="${n(tl)}"` : ''}${extra}/>`;
    }
    const d = `M${n(x + tl)} ${n(y)}H${n(x + w - tr)}` + (tr ? `A${n(tr)} ${n(tr)} 0 0 1 ${n(x + w)} ${n(y + tr)}` : '') +
      `V${n(y + h - br)}` + (br ? `A${n(br)} ${n(br)} 0 0 1 ${n(x + w - br)} ${n(y + h)}` : '') +
      `H${n(x + bl)}` + (bl ? `A${n(bl)} ${n(bl)} 0 0 1 ${n(x)} ${n(y + h - bl)}` : '') +
      `V${n(y + tl)}` + (tl ? `A${n(tl)} ${n(tl)} 0 0 1 ${n(x + tl)} ${n(y)}` : '') + 'Z';
    return `<path d="${d}"${extra}/>`;
  }
  function radiiOf(cs, w, h) {
    return ['Top-left', 'Top-right', 'Bottom-right', 'Bottom-left'].map(k => {
      const v = cs['border' + k.replace('-l', 'L').replace('-r', 'R') + 'Radius'].split(' ')[0];
      return v.endsWith('%') ? px(v) / 100 * Math.min(w, h) : px(v);
    });
  }
  // box-shadow's parts: [{colour, x, y, blur, spread, inset}]
  function shadows(v) {
    if (!v || v === 'none') return [];
    return v.split(/,(?![^()]*\))/).map(s => {
      const c = (s.match(/(rgba?|color|oklab|oklch|hsla?)\([^)]*\)|#[0-9a-f]+/i) || [''])[0];
      const nums = s.replace(c, '').match(/-?[\d.]+px|-?[\d.]+(?=\s|$)/g) || [];
      const [x, y, blur, spread] = [...nums.map(px), 0, 0, 0, 0];
      return { colour: colour(c), x, y, blur, spread, inset: /\binset\b/.test(s) };
    });
  }

  // A repeating-linear-gradient's stripes as polygons inside the box (Figma draws polygons; it has no repeat).
  function stripes(img, x, y, w, h) {
    const m = img.match(/^repeating-linear-gradient\((-?[\d.]+)deg,\s*(.*)\)$/);
    if (!m) { unsupported.add(img.slice(0, 40)); return ''; }
    const stops = m[2].split(/,(?![^()]*\))/).map(s => {
      const c = (s.match(/(rgba?)\([^)]*\)/) || [''])[0];
      return { colour: colour(c), at: px(s.replace(c, '')) };
    });
    const a = px(m[1]) * Math.PI / 180, dir = [Math.sin(a), -Math.cos(a)];
    const len = Math.abs(w * Math.sin(a)) + Math.abs(h * Math.cos(a));
    const start = [x + w / 2 - dir[0] * len / 2, y + h / 2 - dir[1] * len / 2];
    const period = stops[stops.length - 1].at;
    const box = [[x, y], [x + w, y], [x + w, y + h], [x, y + h]];
    // the part of the box between two lines across the gradient (Sutherland-Hodgman, two half-planes)
    const along = p => (p[0] - start[0]) * dir[0] + (p[1] - start[1]) * dir[1];
    const cut = (poly, keep) => {
      const out = [];
      poly.forEach((p, i) => {
        const q = poly[(i + 1) % poly.length], kp = keep(along(p)), kq = keep(along(q));
        if (kp) out.push(p);
        if (kp !== kq) {
          const f = (keep.edge - along(p)) / (along(q) - along(p));
          out.push([p[0] + (q[0] - p[0]) * f, p[1] + (q[1] - p[1]) * f]);
        }
      });
      return out;
    };
    let out = '';
    for (let k = -1; k * period < len + period; k++) {
      for (let i = 0; i + 1 < stops.length; i++) {
        const from = k * period + stops[i].at, to = k * period + stops[i + 1].at;
        if (to <= from || stops[i].colour?.hex !== stops[i + 1].colour?.hex) continue;
        const lo = Object.assign(v => v >= from, { edge: from }), hi = Object.assign(v => v <= to, { edge: to });
        const poly = cut(cut(box, lo), hi);
        if (poly.length >= 3) out += `<path d="M${poly.map(p => `${n(p[0])} ${n(p[1])}`).join('L')}Z"${paint('fill', stops[i].colour)}/>`;
      }
    }
    return out;
  }

  // The box of an element or one of its ::before and ::after: its ground, edges, inset rings and outline.
  // (A pseudo-element has no box to ask for: an absolutely placed one is placed from its parent's padding box.)
  function box(cs, x, y, w, h, defs, name) {
    const radii = radiiOf(cs, w, h);
    let out = '';
    for (const s of shadows(cs.boxShadow).reverse()) {
      if (s.inset || !s.colour) continue;
      // a glow: the shape, blurred as the browser blurs it (a CSS blur is twice the Gaussian's deviation)
      let blur = '';
      if (s.blur) {
        const f = `blur-${n(s.blur / 2)}`;
        if (!defs.some(d => d.includes(`id="${f}"`))) {
          defs.push(`<filter id="${f}" x="-50%" y="-50%" width="200%" height="200%"><feGaussianBlur stdDeviation="${n(s.blur / 2)}"/></filter>`);
        }
        blur = ` filter="url(#${f})"`;
      }
      out += shape(x + s.x - s.spread, y + s.y - s.spread, w + 2 * s.spread, h + 2 * s.spread,
                   radii.map(r => r + s.spread), paint('fill', s.colour) + blur);
    }
    out += shape(x, y, w, h, radii, paint('fill', colour(cs.backgroundColor)));
    if (cs.backgroundImage && cs.backgroundImage !== 'none') out += stripes(cs.backgroundImage, x, y, w, h);
    for (const s of shadows(cs.boxShadow)) {
      if (!s.inset || !s.colour || !s.spread) continue;
      const d = s.spread / 2;
      out += shape(x + d, y + d, w - s.spread, h - s.spread, radii.map(r => r - d), ` fill="none"${paint('stroke', s.colour)} stroke-width="${n(s.spread)}"`);
    }
    for (const side of ['Top', 'Right', 'Bottom', 'Left']) {
      const bw = px(cs[`border${side}Width`]), c = cs[`border${side}Style`] !== 'none' && colour(cs[`border${side}Color`]);
      if (!bw || !c) continue;
      const r = side === 'Top' ? [x, y, w, bw] : side === 'Bottom' ? [x, y + h - bw, w, bw] : side === 'Left' ? [x, y, bw, h] : [x + w - bw, y, bw, h];
      out += shape(...r, [0, 0, 0, 0], paint('fill', c));
    }
    const ow = px(cs.outlineWidth), oc = cs.outlineStyle !== 'none' && colour(cs.outlineColor);
    if (ow && oc) {
      const d = px(cs.outlineOffset) + ow / 2;
      out += shape(x - d, y - d, w + 2 * d, h + 2 * d, radii.map(r => r ? r + d : 0), ` fill="none"${paint('stroke', oc)} stroke-width="${n(ow)}"`);
    }
    return out;
  }

  // The words in one text node, a line at a time, each line where the page put it, on the font's baseline.
  function words(node, cs, ox, oy, alpha = 1) {
    const text = node.textContent;
    if (!text.trim()) return '';
    const range = document.createRange(), lines = [];
    for (let i = 0; i < text.length; i++) {
      range.setStart(node, i);
      range.setEnd(node, i + 1);
      const r = range.getClientRects()[0];
      if (!r || !r.width) continue;                            // whitespace the page collapsed
      const last = lines[lines.length - 1];
      if (!last || Math.abs(r.top - last.top) > 2) lines.push({ top: r.top, left: r.left, height: r.height, text: text[i] });
      else last.text += text[i];
    }
    const family = cs.fontFamily.split(',')[0].trim().replace(/^["']|["']$/g, '');
    ctx.font = `${cs.fontWeight} ${cs.fontSize} "${family}"`;
    const m = ctx.measureText('Hg'), ascent = m.fontBoundingBoxAscent, descent = m.fontBoundingBoxDescent;
    const up = cs.textTransform === 'uppercase' ? s => s.toUpperCase() : s => s;
    const spacing = cs.letterSpacing === 'normal' ? '' : ` letter-spacing="${n(px(cs.letterSpacing))}"`;
    return lines.map(l => {
      const base = l.top + (l.height - ascent - descent) / 2 + ascent;
      return `<text x="${n(l.left - ox)}" y="${n(base - oy)}" font-family="${esc(family)}" font-size="${n(px(cs.fontSize))}" ` +
        `font-weight="${cs.fontWeight}"${spacing}${paint('fill', faded(colour(cs.color), alpha))} xml:space="preserve">${esc(up(l.text.trim()))}</text>`;
    }).join('');
  }

  // An icon drawn in the page as SVG: its own shapes, scaled to where it shows, currentColor as the colour it is.
  function icon(svg, ox, oy) {
    const r = svg.getBoundingClientRect(), vb = svg.viewBox.baseVal, cs = getComputedStyle(svg);
    const s = r.width / (vb && vb.width || r.width);
    const c = colour(cs.color);
    let inner = svg.innerHTML.replace(/currentColor/g, c ? c.hex : 'none');
    const keep = ['fill', 'stroke', 'stroke-width', 'stroke-linecap', 'stroke-linejoin'].map(a => svg.getAttribute(a) !== null ?
      ` ${a}="${svg.getAttribute(a).replace('currentColor', c ? c.hex : 'none')}"` : '').join('');
    return `<g id="${uid('icon')}" transform="translate(${n(r.left - ox)} ${n(r.top - oy)}) scale(${n(s)})"${keep}>${inner}</g>`;
  }

  let ids = new Map();
  const uid = name => {
    const base = String(name).trim().replace(/[^A-Za-z0-9_.-]+/g, '-').replace(/^-+|-+$/g, '') || 'part';
    const k = (ids.get(base) || 0) + 1;
    ids.set(base, k);
    return k === 1 ? base : `${base}-${k}`;
  };
  const nameOf = el => el.dataset && el.dataset.layer || (typeof el.className === 'string' && el.className.split(' ').find(c => c && !c.startsWith('svelte-'))) || el.localName;

  function pseudo(el, which, rect, ox, oy, defs) {
    const ps = getComputedStyle(el, which);
    if (!ps || ps.content === 'none' || ps.display === 'none') return '';
    const cs = getComputedStyle(el), w = px(ps.width), h = px(ps.height);
    let x = rect.left + px(cs.borderLeftWidth) + px(ps.left), y = rect.top + px(cs.borderTopWidth) + px(ps.top);
    const t = ps.transform && ps.transform !== 'none' && ps.transform.match(/matrix\(([^)]+)\)/);
    if (t) { const v = t[1].split(',').map(px); x += v[4]; y += v[5]; }
    const name = el.dataset && el.dataset[which === '::after' ? 'layerAfter' : 'layerBefore'] || nameOf(el) + which.replace('::', '-');
    return `<g id="${uid(name)}">${box(ps, x - ox, y - oy, w, h, defs, name)}</g>`;
  }

  function draw(el, ox, oy, defs) {
    const cs = getComputedStyle(el);
    if (cs.display === 'none' || cs.visibility === 'hidden') return '';
    if (el.localName === 'svg') return icon(el, ox, oy);
    const r = el.getBoundingClientRect(), op = px(cs.opacity);
    // words alone, see-through: their colour is (a group's opacity would print them as pictures, not text, in a PDF)
    const wordsOnly = op < 1 && [...el.childNodes].every(c => c.nodeType === 3) && !box(cs, 0, 0, r.width, r.height, []).includes('fill="#') &&
      !['::before', '::after'].some(w => getComputedStyle(el, w).content !== 'none');
    let out = box(cs, r.left - ox, r.top - oy, r.width, r.height, defs, nameOf(el)) + pseudo(el, '::before', r, ox, oy, defs);
    let inner = '';
    for (const child of el.childNodes) {
      if (child.nodeType === 3) inner += words(child, cs, ox, oy, wordsOnly ? op : 1);
      else if (child.nodeType === 1) inner += draw(child, ox, oy, defs);
    }
    if (inner && cs.overflow !== 'visible') {
      const clip = uid('clip-' + nameOf(el));
      defs.push(`<clipPath id="${clip}">${shape(r.left - ox, r.top - oy, r.width, r.height, radiiOf(cs, r.width, r.height), '')}</clipPath>`);
      inner = `<g clip-path="url(#${clip})">${inner}</g>`;
    }
    out += inner + pseudo(el, '::after', r, ox, oy, defs);
    return `<g id="${uid(nameOf(el))}"${op < 1 && !wordsOnly ? ` opacity="${n(op)}"` : ''}>${out}</g>`;
  }

  // root as an SVG document. title: what it is; meta: what made it, as JSON in its <metadata>.
  window.hoardSvg = (root, { title = '', meta = {} } = {}) => {
    ids = new Map();
    unsupported.clear();
    ownColours();
    const r = root.getBoundingClientRect(), defs = [];
    const body = draw(root, r.left, r.top, defs);
    if (unsupported.size) throw new Error('Not drawn: ' + [...unsupported].join('; '));
    return `<svg xmlns="${NS}" width="${n(r.width)}" height="${n(r.height)}" viewBox="0 0 ${n(r.width)} ${n(r.height)}">\n` +
      `<title>${esc(title)}</title>\n<metadata>${esc(JSON.stringify(meta))}</metadata>\n` +
      (defs.length ? `<defs>${defs.join('')}</defs>\n` : '') + body + '\n</svg>\n';
  };
})();
