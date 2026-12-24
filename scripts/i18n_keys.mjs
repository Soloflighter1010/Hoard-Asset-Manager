// Parse translation calls with Acorn. Conditions, comments and argument values are
// never translation keys; only possible values of the first argument are returned.
import { parse } from 'acorn';
import { parse as parseSvelte } from 'svelte/compiler';
import { readFileSync } from 'node:fs';
import { fileURLToPath } from 'node:url';

// Walk syntax nodes, ignoring source locations and other scalar metadata.
function walk(node, visit) {
  if (!node || typeof node !== 'object') return;
  if (node.type) visit(node);
  for (const value of Object.values(node)) {
    if (Array.isArray(value)) value.forEach(child => walk(child, visit));
    else if (value && typeof value === 'object') walk(value, visit);
  }
}

// Enumerate statically knowable results, without visiting a conditional's test.
function strings(node) {
  if (!node) return [];
  if (node.type === 'Literal') return typeof node.value === 'string' ? [node.value] : [];
  if (node.type === 'TemplateLiteral' && !node.expressions.length) return [node.quasis[0].value.cooked];
  if (node.type === 'ConditionalExpression') return [...strings(node.consequent), ...strings(node.alternate)];
  if (node.type === 'LogicalExpression') return [...strings(node.left), ...strings(node.right)];
  if (node.type === 'BinaryExpression' && node.operator === '+') {
    return strings(node.left).flatMap(a => strings(node.right).map(b => a + b));
  }
  if (node.type === 'SequenceExpression') return strings(node.expressions.at(-1));
  return [];
}

// Return source locations too: they make changed English messages diagnosable.
export function collect(source, filename = '<script>') {
  const ast = filename.endsWith('.svelte') ? parseSvelte(source, { modern: true })
    : parse(source, { ecmaVersion: 'latest', sourceType: 'script', locations: true });
  const calls = [];
  walk(ast, node => {
    if (node.type !== 'CallExpression' || node.callee.type !== 'Identifier' ||
        !['tr', 'trParts'].includes(node.callee.name)) return;
    for (const value of strings(node.arguments[0])) {
      const key = value.replace(/\s+/gu, ' ').trim();
      if (key) calls.push({ key, file: filename, line: node.loc?.start.line ?? source.slice(0, node.start).split("\n").length });
    }
  });
  return calls;
}

// The words a Svelte part has in its markup, as the page's translator looks them up (hoard/web/shared.js, I18N): an
// element's own words, a sentence with its inline elements as <0>...</0>, and its titles, labels and placeholders.
// Words beside something that changes ({...}) aren't here: how those read is only known in the browser.
const KEPT = new Set(['script', 'style', 'pre', 'code', 'svg', 'canvas']);
const INLINE = new Set('strong b em i code kbd a span small br abbr mark sup sub u s q time button'.split(' '));
const LABELS = ['title', 'placeholder', 'aria-label', 'alt'];
export function written(source, filename) {
  const found = [], unsure = new Set(), tidy = s => s.replace(/\s+/gu, ' ').trim();
  // An attribute's value, when it's written out (not worked out as the page is drawn).
  const value = a => a?.value && a.value !== true && [a.value].flat().every(v => v.type === 'Text') ? [a.value].flat().map(v => v.data).join('') : null;
  // Note some words, and the line they're on.
  const add = (words, node) => {
    const key = tidy(words);
    if (/[A-Za-z]{2}/.test(key)) found.push({ key, file: filename, line: source.slice(0, node.start).split('\n').length });
  };
  walkMarkup(parseSvelte(source, { modern: true }).fragment);
  return found;
  // Go through the markup, leaving out what's never translated (translate="no", code, a drawing).
  function walkMarkup(node) {
    if (!node || typeof node !== 'object') return;
    if (Array.isArray(node)) { node.forEach(walkMarkup); return; }
    if (node.type === 'RegularElement') {
      const named = name => (node.attributes || []).find(a => a.type === 'Attribute' && a.name === name);
      if (KEPT.has(node.name) || value(named('translate')) === 'no') return;
      for (const label of LABELS) { const words = value(named(label)); if (words) add(words, node); }
      const kids = node.fragment.nodes.filter(k => k.type !== 'Comment'), says = k => k.type === 'Text' && k.data.trim();
      const plain = k => k.type === 'RegularElement' && k.fragment.nodes.every(x => x.type === 'Text');
      if (unsure.has(node)) return;
      if (node.name !== 'textarea' && kids.some(says) && kids.every(k => k.type === 'Text' || plain(k))) {
        const inside = kids.filter(k => k.type !== 'Text'), worded = inside.some(k => k.fragment.nodes.some(x => /[A-Za-z]/.test(x.data)));
        if (inside.length && inside.every(k => INLINE.has(k.name)) && (worded || kids.filter(says).length > 1)) {   // (one sentence)
          let i = 0;
          add(kids.map(k => k.type === 'Text' ? k.data : k.name === 'br' ? `<${i++}/>`
            : `<${i}>${k.fragment.nodes.map(x => x.data).join('')}</${i++}>`).join(''), node);
          return;
        }
        kids.filter(says).forEach(k => add(k.data, node));
      } else if (kids.some(k => k.type === 'ExpressionTag' || says(k))) {   // (perhaps a sentence, with what changes in it)
        kids.filter(k => plain(k) && INLINE.has(k.name)).forEach(k => unsure.add(k));
      }
    }
    for (const [name, part] of Object.entries(node)) if (!['attributes', 'expression', 'parent', 'loc'].includes(name) && part && typeof part === 'object') walkMarkup(part);
  }
}

// The Python caller extracts executable inline scripts with HTMLParser, not regex.
if (process.argv[1] === fileURLToPath(import.meta.url)) {
  const inputs = JSON.parse(readFileSync(0, 'utf8'));
  process.stdout.write(JSON.stringify(inputs.flatMap(({ source, file, words }) => (words ? written : collect)(source, file))));
}
