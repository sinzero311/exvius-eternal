// Port of tools/pack_finish.py finish() + saveforge_entries(). A pack is a Map rel -> Uint8Array. Vision Maker core.
import { parse, dumps, splitlines, pystrip, get, PyFloat } from './pyjson.mjs';
import { buildCpk } from './cpk.mjs';
import { TOKENS, ENC_TABLES, IV } from './consts.mjs';
const te = new TextEncoder(), td = new TextDecoder();
export const txt = b => td.decode(b);
export const nd = (pack, rel) => pack.has(rel) ? splitlines(txt(pack.get(rel))).filter(l => pystrip(l)).map(parse) : [];
const cmp = (a, b) => (a < b ? -1 : a > b ? 1 : 0);
const children = (pack, dir, ext = '') => [...pack.keys()].filter(k => k.startsWith(dir + '/') && !k.slice(dir.length + 1).includes('/') && k.endsWith(ext)).sort(cmp);
const base = rel => rel.split('/').pop();
export function pyStr(x) { if (x === null || x === undefined) return 'None'; if (x === true) return 'True'; if (x === false) return 'False'; if (x instanceof PyFloat) return x.raw; return String(x); }
const truthy = x => !(x === null || x === undefined || x === '' || x === 0 || x === false || (Array.isArray(x) && !x.length) || (x instanceof Map && !x.size));
const I = (x, d = 0) => { const s = pyStr(x); return /^-*[0-9]+$/.test(s) && /[0-9]/.test(s) ? parseInt(s.replace(/^-+/, m => m.length > 1 ? '-' : '-'), 10) : d; };
function clientLine(row) {
  const v = Array.isArray(get(row, 'v')) ? get(row, 'v') : [get(row, 'v', ''), get(row, 'v', '')];
  for (const s of [get(row, 'key'), ...v]) if (typeof s === 'string' && (s.includes('^') || s.includes('\n'))) throw new Error('text may not contain ^ or line breaks (use <br>): ' + get(row, 'key'));
  return [get(row, 'key'), ...v.map(pyStr)].join('^');
}
const key16 = k => { const r = te.encode(k).slice(0, 16), o = new Uint8Array(16); o.set(r); return o; };
async function encLine(env, key, line) {
  const row = te.encode(dumps(parse(line), { ensureAscii: false, separators: [',', ':'] }));
  const pad = 16 - (row.length % 16), data = new Uint8Array(row.length + pad + 16); data.set(row); data.fill(pad, row.length, row.length + pad); data.fill(0x10, row.length + pad);
  return env.b64(await env.aesCbcNoPad(key16(key), te.encode(IV), data));
}
export async function finish(pack, env) {
  for (const f of children(pack, 'tables/engine', '.ndjson')) pack.set('tables/client/' + base(f).split('.')[0] + '.rows.json', pack.get(f));
  for (const f of children(pack, 'text', '.ndjson')) {
    const t = base(f).split('.')[0], tok = TOKENS[t]; if (!tok) throw new Error('no client token known for ' + t);
    pack.set('text/client/' + t + '__' + tok + '.txt', te.encode(nd(pack, f).map(r => clientLine(r) + '\n').join('')));
  }
  for (const [t, tok, key] of ENC_TABLES) {
    const f = 'tables/engine/' + t + '.ndjson'; if (!pack.has(f)) continue;
    const out = []; for (const l of splitlines(txt(pack.get(f)))) if (pystrip(l)) out.push(await encLine(env, key, l) + '\n');
    pack.set('tables/client_enc/' + t + '__' + tok + '.lines', te.encode(out.join('')));
  }
  const card = children(pack, 'art/visioncard'); if (card.length) pack.set('art/cpk/vision_card_art.cpk', buildCpk(card.map(k => [base(k), pack.get(k)])));
  const art = children(pack, 'art/unit'); if (art.length) pack.set('art/cpk/vision_unit_art.cpk', buildCpk(art.map(k => [base(k), pack.get(k)])));
  if (pack.has('vision_units.json')) writeSaveforge(pack, []);
  return pack;
}
export function writeSaveforge(pack, errs) {
  const sfe = saveforgeEntries(pack); pack.set('saveforge/vision_catalog.json', te.encode(dumps(sfe, { indent: 1 })));
  for (const [uid, rel] of get(get(sfe, 'icons'), 'units')) {
    const src = 'art/unit/unit_icon_' + uid + '.png';
    if (pack.has(src)) pack.set('saveforge/' + rel, pack.get(src)); else errs.push('no unit icon for saveforge ' + uid);
  }
}
const M = (...kv) => new Map(kv);
export function saveforgeEntries(pack) {
  const units = nd(pack, 'tables/engine/F_UNIT_MST.ndjson');
  const vuAll = get(parse(txt(pack.get('vision_units.json'))), 'units', []), vu = new Map(vuAll.map(u => [pyStr(get(u, 'unit_id')), u]));
  const lv = new Map(); for (const r of nd(pack, 'tables/engine/F_LIMITBURST_LV_MST.ndjson')) lv.set(get(r, 'PR2HIc71'), (lv.get(get(r, 'PR2HIc71')) || 0) + 1);
  const T = new Map(); for (const f of children(pack, 'text', '.ndjson')) for (const r of nd(pack, f)) { const v = get(r, 'v'); T.set(get(r, 'key'), Array.isArray(v) ? v[0] : v); }
  const Tg = (k, d) => (T.has(k) ? T.get(k) : d);
  const st = ['em5hx4FX', 'L0MX7edB', 'o7Ynu1XP', '6tyb58Kc', 'Y9H6TWnv', 'sa8Ewx3H'];
  const cat = [], det = new Map(), lbs = new Map();
  for (const r of units) {
    const uid = get(r, '3HriTp6B'), v = vu.get(uid) || new Map();
    const s = st.map(k => [...get(r, k).split(','), '0', '0', '0', '0'].slice(0, 4).map(x => I(x)));
    const rk = pyStr(get(v, 'rarity', get(r, '9fW0TePj')));
    const form = rk.startsWith('NV') ? 'nv' : (get(r, '9fW0TePj') === '7' ? '7' : 'base');
    const lbid = get(r, 'PR2HIc71'), ser = pyStr(truthy(get(r, 'JPW8Vs40')) ? get(r, 'JPW8Vs40') : '0');
    cat.push(M(['id', uid], ['n', get(r, 'G4L0YIB2')], ['r', I(get(r, '9fW0TePj'))], ['f', form], ['line', get(r, 'woghJa61')], ['k', I(get(r, 'a9qg8vnP'))],
      ['ml', I(get(r, 'aU3o2D4t'), 1)], ['xp', get(r, '0W7g6YXS')], ['lb', lv.has(lbid) ? Math.max(1, Math.min(lv.has(lbid) ? lv.get(lbid) : 1, I(get(r, 'ENwn42DV'), 1))) : 0],
      ['ms', I(get(r, '19ykfMgL'))], ['pc', s.map(x => x[2])], ['tmr', truthy(get(r, '9mu4boy7')) ? get(r, '9mu4boy7') : ''], ['stmr', truthy(get(r, 'C74EmZ1I')) ? get(r, 'C74EmZ1I') : ''], ['nvx', 0],
      ['ser', ser !== '0' ? ser : ''], ['src', 'vision'], ['sp', 0], ['custom', true]));
    det.set(uid, M(['b', s.map(x => x[0])], ['m', s.map(x => x[1])], ['lb', lbid], ['s', get(r, 'woghJa61')]));
    if (lv.has(lbid)) lbs.set(lbid, [Tg('MST_LIMITBURST_NAME_' + lbid, ''), Tg('MST_LIMITBURST_DESCRIPTION_' + lbid, '')]);
  }
  const learn = new Map();
  for (const r of nd(pack, 'tables/engine/F_UNIT_SERIES_LV_ACQUIRE_MST.ndjson')) {
    const lv_ = I(get(r, '7wV3QZ80')), rar = I(get(r, '2EusAP6T')), ex = I(get(r, 'f8vk4JrD'));
    for (const [t, col] of [['a', '1Zsh27mS'], ['m', 'i6kc1jN0']]) for (const x of pyStr(truthy(get(r, col)) ? get(r, col) : '').split(',').filter(Boolean)) {
      const k = pyStr(get(r, 'woghJa61')); if (!learn.has(k)) learn.set(k, []); learn.get(k).push([t, x, lv_, rar, ex]); }
  }
  const abil = new Map(); for (const r of nd(pack, 'tables/engine/F_ABILITY_MST.ndjson')) { const i = pyStr(get(r, 'Ga5V42LZ'));
    abil.set(i, [Tg('MST_ABILITY_NAME_' + i, ''), Tg('MST_ABILITY_SHORTDESCRIPTION_' + i, ''), I(get(r, '8cY9hejo')), pyStr(get(r, 'KosY4a18')) === '1' ? 1 : 0]); }
  const magic = new Map(); for (const r of nd(pack, 'tables/engine/F_MAGIC_MST.ndjson')) { const i = pyStr(get(r, 'QV1HE7Wq'));
    magic.set(i, [Tg('MST_MAGIC_NAME_' + i, ''), Tg('MST_MAGIC_SHORTDESCRIPTION_' + i, ''), I(get(r, '8cY9hejo'))]); }
  const CAT = { 1: 'consumable', 2: 'material', 3: 'awakening', 4: 'magicite' };
  const items = [], standins = new Map();
  const first = (fn) => { for (const u of vuAll) { const x = fn(u); if (x !== undefined) return x; } return undefined; };
  for (const r of nd(pack, 'tables/engine/F_ITEM_MST.ndjson')) {
    const iid = pyStr(get(r, 'tL6G9egd'));
    items.push(M(['id', iid], ['n', Tg('MST_ITEM_NAME_' + iid, get(r, 'G4L0YIB2', ''))], ['r', I(get(r, '52KBR9qV'))], ['c', CAT[I(get(r, 'H27Vr9UD'))] || 'other'], ['cap', I(get(r, '9J6uRe8f'), 999)], ['src', 'vision'], ['custom', true]));
    const src = first(u => (get(u, 'prism_item') === iid && truthy(get(u, 'prism_copied_from'))) ? get(u, 'prism_copied_from') : undefined);
    if (truthy(src)) standins.set(iid, pyStr(src));
  }
  const materia = [], cards = [];
  for (const r of nd(pack, 'tables/engine/F_MATERIA_MST.ndjson')) {
    const mid = pyStr(get(r, 'H5jBL0Vf'));
    materia.push(M(['id', mid], ['n', Tg('MST_MATERIA_NAME_' + mid, get(r, 'G4L0YIB2', ''))], ['r', I(get(r, '52KBR9qV'))], ['cap', 999], ['src', 'vision'], ['custom', true]));
    const src = first(u => { for (const k of ['ex3_materia', 'tmr', 'stmr']) if (get(u, k === 'ex3_materia' ? k : k + '_item') === mid && truthy(get(u, k + '_copied_from'))) return get(u, k + '_copied_from'); return undefined; });
    if (truthy(src)) standins.set(mid, pyStr(src));
  }
  for (const r of nd(pack, 'tables/engine/F_VISION_CARD_MST.ndjson')) {
    const cid = pyStr(get(r, '5giCMUd2'));
    cards.push(M(['id', cid], ['n', Tg('MST_VISION_CARD_NAME_' + cid, get(r, 'G4L0YIB2', ''))], ['r', I(get(r, '9fW0TePj'))], ['ml', I(get(r, 'aU3o2D4t'), 10)], ['src', 'vision'], ['custom', true]));
    const src = first(u => (get(u, 'vision_card') === cid && truthy(get(u, 'vision_card_copied_from'))) ? get(u, 'vision_card_copied_from') : undefined);
    if (truthy(src)) standins.set(cid, pyStr(src));
  }
  return M(['schema', 'saveforge-vision-catalog/3'], ['made_by', 'sinzero311'], ['units', cat], ['details', det], ['items', items], ['materia', materia], ['vision_cards', cards], ['item_standins', standins],
    ['icons', M(['units', new Map(cat.map(u => [u.get('id'), 'icons/units/' + u.get('id') + '.png']))])],
    ['unit_details', M(['units', det], ['learn', learn], ['abil', abil], ['magic', magic], ['lbs', lbs])]);
}
