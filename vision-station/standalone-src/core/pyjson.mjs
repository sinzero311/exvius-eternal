// Order-keeping JSON that writes exactly what Python's json.dumps writes (Vision Maker core, sinzero311).
// Objects parse to Map (keeps key order even for number-like keys such as unit ids), floats keep their source text.
export class PyFloat { constructor(raw) { this.raw = raw; } valueOf() { return Number(this.raw); } }
export function parse(text) {
  let i = 0; const s = text;
  const ws = () => { while (i < s.length) { const c = s.charCodeAt(i); if (c === 32 || c === 9 || c === 10 || c === 13) i++; else break; } };
  function val() {
    ws(); const c = s[i];
    if (c === '{') { i++; const m = new Map(); ws(); if (s[i] === '}') { i++; return m; }
      for (;;) { ws(); const k = str(); ws(); if (s[i++] !== ':') throw new SyntaxError('bad json at ' + i); m.set(k, val()); ws(); const d = s[i++]; if (d === '}') return m; if (d !== ',') throw new SyntaxError('bad json at ' + i); } }
    if (c === '[') { i++; const a = []; ws(); if (s[i] === ']') { i++; return a; }
      for (;;) { a.push(val()); ws(); const d = s[i++]; if (d === ']') return a; if (d !== ',') throw new SyntaxError('bad json at ' + i); } }
    if (c === '"') return str();
    if (s.startsWith('true', i)) { i += 4; return true; } if (s.startsWith('false', i)) { i += 5; return false; } if (s.startsWith('null', i)) { i += 4; return null; }
    if (s.startsWith('NaN', i)) { i += 3; return new PyFloat('NaN'); }
    const m = /^-?(?:Infinity|\d+(\.\d+)?([eE][+-]?\d+)?)/.exec(s.slice(i, i + 64)); if (!m) throw new SyntaxError('bad json at ' + i);
    i += m[0].length; if (m[1] || m[2] || m[0].includes('Infinity')) return new PyFloat(m[0]);
    const n = Number(m[0]); return Number.isSafeInteger(n) ? n : BigInt(m[0]);
  }
  function str() {
    if (s[i] !== '"') throw new SyntaxError('bad json string at ' + i);
    let j = i + 1, out = '';
    for (;;) { const k = s.indexOf('"', j); if (k < 0) throw new SyntaxError('open string');
      let b = 0, t = k - 1; while (s[t] === '\\') { b++; t--; }
      if (b % 2 === 0) { out = s.slice(i, k + 1); i = k + 1; break; } j = k + 1; }
    return JSON.parse(out);
  }
  const v = val(); ws(); if (i !== s.length) throw new SyntaxError('extra data at ' + i); return v;
}
const ESC_ALL = /[^\x20-\x7e]/g;
function qs(str, ascii) {
  let o = JSON.stringify(str);
  // JSON.stringify leaves U+007F raw and escapes lone surrogates, like Python with ensure_ascii=False
  if (ascii) o = o.replace(ESC_ALL, ch => '\\u' + ch.charCodeAt(0).toString(16).padStart(4, '0'));
  return o;
}
// dumps(value, {indent, ensureAscii=true, separators}) == Python json.dumps
export function dumps(v, opt = {}) {
  const ascii = opt.ensureAscii !== false, ind = opt.indent;
  const [isep, ksep] = opt.separators || (ind != null ? [',', ': '] : [', ', ': ']);
  function w(x, lvl) {
    if (x === null || x === undefined) return 'null';
    if (x === true) return 'true'; if (x === false) return 'false';
    if (typeof x === 'number') { if (!Number.isInteger(x)) return pyFloat(x); return String(x); }
    if (typeof x === 'bigint') return x.toString();
    if (x instanceof PyFloat) return x.raw;
    if (typeof x === 'string') return qs(x, ascii);
    const isArr = Array.isArray(x), ent = isArr ? x.map(e => [null, e]) : x instanceof Map ? [...x.entries()] : Object.entries(x);
    if (!ent.length) return isArr ? '[]' : '{}';
    const items = ent.map(([k, e]) => (isArr ? '' : qs(String(k), ascii) + ksep) + w(e, lvl + 1));
    if (ind == null) return (isArr ? '[' : '{') + items.join(isep) + (isArr ? ']' : '}');
    const pad = '\n' + ' '.repeat(ind * (lvl + 1)), end = '\n' + ' '.repeat(ind * lvl);
    return (isArr ? '[' : '{') + pad + items.join(isep + pad) + end + (isArr ? ']' : '}');
  }
  return w(v, 0);
}
function pyFloat(x) { // Python repr of a float
  if (Number.isNaN(x)) return 'NaN'; if (!Number.isFinite(x)) return x > 0 ? 'Infinity' : '-Infinity';
  let s = String(x); if (/e/.test(s)) { s = s.replace(/e([+-])(\d)$/, 'e$10$2'); if (!/\./.test(s.split('e')[0])) {} return s; }
  return s.includes('.') ? s : s + '.0';
}
// deep equality on parsed values (Map/array/primitive/PyFloat)
export function eq(a, b) { return dumps(a, { ensureAscii: false }) === dumps(b, { ensureAscii: false }); }
export const get = (m, k, d) => (m instanceof Map ? (m.has(k) ? m.get(k) : d) : (m && k in m ? m[k] : d));
// Python str.splitlines() then drop blank (l.strip()) lines handled by caller
const SPLIT = /\r\n|[\n\r\x0b\x0c\x1c\x1d\x1e\x85\u2028\u2029]/;
export function splitlines(t) { const a = t.split(SPLIT); if (a.length && a[a.length - 1] === '') a.pop(); return a; }
export const pystrip = s => s.replace(/^[\s\x1c-\x1f\x85]+|[\s\x1c-\x1f\x85]+$/g, '');
