// Leader Skill + Overdrive for the Vision Maker app: port of tools/ldod_maker.py (catalogs, apply, check).
// Standing rule: every Neo Vision unit (NV and NVA forms) needs a Leader Skill and an Overdrive, and no Brave Shift link.
// Rows are kept as Maps (pyjson) so key order and number text stay as Python writes them. sinzero311, personal use.
import { parse, dumps, splitlines, pystrip, get } from './pyjson.mjs';
const te = new TextEncoder(), td = new TextDecoder();
export const PLAYER_CAT = '770800001';
export class LdOdError extends Error {}
const REF_POS = new Set(['130,0', '157,0', '103,0', '1014,0', '100,0', '100,1', '132,0', '132,5', '136,0', '10007,0', '73,0', '73,1', '73,2',
  '56,0', '1026,0', '1026,1', '1026,2', '168,2', '168,4', '71,0', '49,2', '50,2', '66,0', '1023,10', '160,0', ...Array.from({ length: 11 }, (_, i) => '102,' + (i + 1))]);
const JP = /[\u3040-\u30ff\u4e00-\u9fff]/;
const OVERRIDE = { '918680': 'Boost ATK, DEF, MAG and SPR by 200% for all allies for 2 turns', '918681': 'Boost ATK, DEF, MAG and SPR by 300% for all allies for 2 turns' };
const S = (m, k, d = undefined) => { const v = get(m, k, d); return v === undefined || v === null ? v : String(v); };
const pyInt = s => { const t = String(s ?? '').trim(); return /^-?\d+$/.test(t) ? parseInt(t, 10) : 0; };
const ndText = t => splitlines(t || '').filter(l => pystrip(l)).map(parse);
const dump = rows => rows.map(r => dumps(r, { ensureAscii: false, separators: [',', ':'] }) + '\n').join('');
const clone = v => v instanceof Map ? new Map([...v].map(([k, x]) => [k, clone(x)])) : Array.isArray(v) ? v.map(clone) : v;
function cmpPy(a, b) { // Python ordering for str / bool / int tuples
  if (Array.isArray(a)) { for (let i = 0; i < a.length; i++) { const c = cmpPy(a[i], b[i]); if (c) return c; } return 0; }
  if (typeof a === 'string') return a < b ? -1 : a > b ? 1 : 0;
  const x = +a, y = +b; return x < y ? -1 : x > y ? 1 : 0;
}
function pySorted(arr, key, reverse = false) { // stable
  const k = arr.map((x, i) => [key(x), i, x]);
  k.sort((a, b) => { const c = cmpPy(a[0], b[0]); return c ? (reverse ? -c : c) : a[1] - b[1]; });
  return k.map(e => e[2]);
}
const cmpStr = (a, b) => a < b ? -1 : a > b ? 1 : 0;
// like Python n.isascii(): every code point < 128 (codepoints, not UTF-16 units)
const isAscii = n => [...n].every(c => c.codePointAt(0) < 128);
const isGlobal = u => { const n = S(u, 'G4L0YIB2', '') || ''; return Boolean(pystrip(n)) && isAscii(n) && !n.endsWith(' JP'); };

// src: text of LS (F_LEADER_SKILL_MST), OD (F_OVER_DRIVE_MST), NVS (F_NV_SHIFT_MST), AB (real F_ABILITY_MST), UN (real F_UNIT_MST),
//      AN (F_TEXT_ABILITY_NAME), AS (F_TEXT_ABILITY_EXPLAIN_SHORT); icons: Set of unit ids the maker can show a picture for
export function loadLdod(src) {
  const D = {};
  D.RA = new Map(ndText(src.AB).map(r => [S(r, 'Ga5V42LZ'), r]));
  D.RU = new Map(ndText(src.UN).map(r => [S(r, '3HriTp6B'), r]));
  D.RLS = new Map(ndText(src.LS).map(r => [S(r, 'Uv6Rj1b0'), r]));
  D.ROD = ndText(src.OD);
  const tx = (t, pre) => new Map(ndText(t).map(r => [String(get(r, 'key')).slice(pre.length), get(r, 'v')[0]]));
  D.RN = tx(src.AN, 'MST_ABILITY_NAME_'); D.RS = tx(src.AS, 'MST_ABILITY_SHORTDESCRIPTION_');
  D.REAL = new Set([...D.RN.values()].map(v => pystrip(String(v)).toLowerCase()));
  D.NVS = new Map(ndText(src.NVS).map(r => [S(r, 'rZhG3M4b'), r]));
  D.IC = src.icons || new Set();
  return D;
}
function refs(row, RA) {
  const out = []; const ts = S(row, '2kq0BpnD', '').split('@'), ps = S(row, 'Ha9G5sCS', '').split('@');
  const n = Math.min(ts.length, ps.length);
  for (let i = 0; i < n; i++) ps[i].split(',').forEach((v, pi) => { if (REF_POS.has(ts[i] + ',' + pi)) for (const x of v.split(/[&:]/)) if (/^\d+$/.test(x) && RA.has(x)) out.push(x); });
  return out;
}
function remap(row, m) {
  const ts = S(row, '2kq0BpnD', '').split('@'), ps0 = S(row, 'Ha9G5sCS', '').split('@'), effs = [];
  const n = Math.min(ts.length, ps0.length);
  for (let i = 0; i < n; i++) {
    const ps = ps0[i].split(',');
    ps.forEach((v, pi) => { if (REF_POS.has(ts[i] + ',' + pi)) ps[pi] = v.replace(/\d+/g, d => m.has(d) ? m.get(d) : d); });
    effs.push(ps.join(','));
  }
  row.set('Ha9G5sCS', effs.join('@'));
}
function closure(ids, RA) {
  const seen = new Set(), todo = [...ids];
  while (todo.length) { const i = todo.pop(); if (seen.has(i)) continue; seen.add(i); if (RA.has(i)) todo.push(...refs(RA.get(i), RA)); }
  return seen;
}
function lsWords(p) {
  const q = [...p, 0, 0, 0, 0].slice(0, 4); const [a, d, m, s] = q.map(x => pyInt(x || 0)); const byv = new Map();
  for (const [k, v] of [['ATK', a], ['DEF', d], ['MAG', m], ['SPR', s]]) if (v) { if (!byv.has(v)) byv.set(v, []); byv.get(v).push(k); }
  const parts = [...byv].sort((x, y) => y[0] - x[0]).map(([v, ks]) => (ks.length < 3 ? ks.join(' and ') : ks.slice(0, -1).join(', ') + ' and ' + ks[ks.length - 1]) + ' by ' + v + '%');
  return parts.length ? 'Boost ' + parts.join(', ') + ' for Player Created units' : '';
}
function odText(rid, D) {
  if (Object.prototype.hasOwnProperty.call(OVERRIDE, rid)) return OVERRIDE[rid];
  let e = D.RS.has(rid) ? D.RS.get(rid) : '';
  if (!e || JP.test(e) || String(e).toLowerCase().includes('refer to long') || pystrip(String(e)).toLowerCase() === pystrip(String(D.RN.has(rid) ? D.RN.get(rid) : '')).toLowerCase()) return null;
  e = String(e).replace(/(by|for) (?!all )[A-Z][\w' -]*? allies/g, '$1 Player Created allies');
  e = e.replace(/allies in the (?:specified|target|same) category/g, 'Player Created allies');
  return e.toLowerCase().includes('category') ? null : e;
}
function odTemplate(series, ex, D) {
  return D.ROD.find(r => S(r, 'woghJa61') === series && S(r, 'f8vk4JrD') === ex && D.RA.has(S(r, 'Ga5V42LZ')) && !S(D.RA.get(S(r, 'Ga5V42LZ')), '2kq0BpnD').split('@').includes('160')) || null;
}
function pic(cands, ic) {
  const s = pySorted(cands, x => [ic.has(String(S(x, '3HriTp6B'))), pyInt(S(x, '9fW0TePj') || 0), S(x, '3HriTp6B')], true);
  return s.length ? s[0] : null;
}
const jget = (m, k, d) => get(m, k, d) === undefined ? d : get(m, k, d);
export function catalogs(D) {
  const RA = D.RA, RU = D.RU, ic = D.IC;
  const byLs = new Map();
  for (const u of RU.values()) { const l = S(u, 'Uv6Rj1b0', '0'); if (isGlobal(u) && D.RLS.has(l)) { if (!byLs.has(l)) byLs.set(l, []); byLs.get(l).push(u); } }
  const ls = [], seen = new Set();
  for (const [lid, us] of byLs) {
    const a = RA.get(S(D.RLS.get(lid), 'Ga5V42LZ'));
    if (!a || S(a, '2kq0BpnD') !== '1001') continue;
    const p = S(a, 'Ha9G5sCS').split(','), key = JSON.stringify(p.slice(0, 4));
    if (seen.has(key) || !p.slice(0, 4).some(x => pyInt(x || 0))) continue;
    seen.add(key); const u = pic(us, ic);
    ls.push({ id: lid, ability: S(a, 'Ga5V42LZ'), real_name: D.RN.has(S(a, 'Ga5V42LZ')) ? D.RN.get(S(a, 'Ga5V42LZ')) : '', stats: p.slice(0, 4).map(x => pyInt(x || 0)),
      plain: lsWords(p), pic: S(u, '3HriTp6B'), has_pic: ic.has(S(u, '3HriTp6B')), unit: S(u, 'G4L0YIB2') });
  }
  // the owner's rule: Leader Skills copy real Global numbers with ATK = MAG and DEF = SPR, so a template that breaks it is not offered
  const lsOk = ls.filter(x => x.stats[0] === x.stats[2] && x.stats[1] === x.stats[3]);
  const lsSorted = pySorted(lsOk, x => [-x.stats.reduce((s, v) => s + v, 0), x.unit]);
  const od = [];
  for (const s of [...new Set(D.ROD.map(r => S(r, 'woghJa61')))].sort(cmpStr)) {
    const t0 = odTemplate(s, '0', D), t1 = odTemplate(s, '1', D);
    if (!(t0 && t1)) continue;
    const fam = [...RU.values()].filter(x => S(x, 'woghJa61') === s && isGlobal(x));
    if (!fam.length) continue;
    const u = pic(fam, ic);
    const texts = []; for (const t of [t0, t1]) for (const i of [...closure([S(t, 'Ga5V42LZ')], RA)].sort(cmpStr)) texts.push(odText(i, D));
    if (!texts.every(x => x !== null && x !== undefined && x !== '')) continue;
    od.push({ series: s, pic: S(u, '3HriTp6B'), has_pic: ic.has(S(u, '3HriTp6B')), unit: S(u, 'G4L0YIB2'), real_name: D.RN.has(S(t0, 'Ga5V42LZ')) ? D.RN.get(S(t0, 'Ga5V42LZ')) : '',
      plain: odText(S(t0, 'Ga5V42LZ'), D).replaceAll('<br>', ' '), plain_plus: odText(S(t1, 'Ga5V42LZ'), D).replaceAll('<br>', ' '), gauge: jget(t0, '7LIoPpG9', null), turns: jget(t0, '1ovyP04j', null) });
  }
  return { leader_skills: lsSorted, overdrives: od };
}

const rd = (pack, t) => pack.has('tables/engine/' + t + '.ndjson') ? ndText(td.decode(pack.get('tables/engine/' + t + '.ndjson'))) : [];
export const nvForms = units => units.filter(u => S(u, '3HriTp6B').startsWith('777') && ['1', '2'].includes(S(u, '5Mgpv8hJ')));
export function apply(pack, choices, D) {
  const RA = D.RA; const UN = rd(pack, 'F_UNIT_MST'); const forms = nvForms(UN);
  if (!forms.length) return [];
  let AB = rd(pack, 'F_ABILITY_MST'); const ABX = rd(pack, 'F_ABILITY_EXPLAIN_MST'); let LSR = rd(pack, 'F_LEADER_SKILL_MST'), ODR = rd(pack, 'F_OVER_DRIVE_MST');
  const tn = 'text/F_TEXT_ABILITY_NAME.ndjson', ts = 'text/F_TEXT_ABILITY_EXPLAIN_SHORT.ndjson';
  const TN = pack.has(tn) ? ndText(td.decode(pack.get(tn))) : [], TS = pack.has(ts) ? ndText(td.decode(pack.get(ts))) : [];
  const used = new Set([...AB.map(r => S(r, 'Ga5V42LZ')), ...RA.keys()]); const log = [];
  const REN = new Map();
  const add = (row0, name, expl, src, ser) => {
    if (!REN.has(ser)) REN.set(ser, new Map()); REN.get(ser).set(S(row0, 'Ga5V42LZ'), src);
    const row = new Map([['Ga5V42LZ', get(row0, 'Ga5V42LZ')], ...[...row0].filter(([k]) => k !== 'Ga5V42LZ')]); row.set('G4L0YIB2', name);
    AB.push(row); TN.push(new Map([['key', 'MST_ABILITY_NAME_' + S(row, 'Ga5V42LZ')], ['v', [name, name]]]));
    TS.push(new Map([['key', 'MST_ABILITY_SHORTDESCRIPTION_' + S(row, 'Ga5V42LZ')], ['v', [expl, expl]]])); ABX.push(new Map([['Ga5V42LZ', get(row, 'Ga5V42LZ')], ['T7aEx3Mj', expl]]));
    return row;
  };
  for (const ser of [...new Set(forms.map(u => S(u, 'woghJa61')))].sort(cmpStr)) {
    const fs = forms.filter(u => S(u, 'woghJa61') === ser), no = parseInt(String(ser).slice(4, 7), 10), ch = (choices || {})[ser] || {};
    const named = fs.find(u => S(u, 'G4L0YIB2')); const label = named ? S(named, 'G4L0YIB2') : ser;
    const ls = ch.ls || {}, od = ch.od || {};
    if (!ls.from) throw new LdOdError(label + ' is a Neo Vision unit, so it needs a Leader Skill. Open the Skills tab and pick one.');
    if (!od.from) throw new LdOdError(label + ' is a Neo Vision unit, so it needs an Overdrive. Open the Skills tab and pick one.');
    for (const [k, w] of [[ls, 'Leader Skill'], [od, 'Overdrive']]) {
      const nm = pystrip(String(k.name || ''));
      if (!nm) throw new LdOdError('Give ' + label + "'s " + w + ' a name.');
      if (D.REAL.has(nm.toLowerCase())) throw new LdOdError('"' + nm + '" is the name of a real game skill. Give ' + label + "'s " + w + ' your own name.');
    }
    const seq = { 2: 0, 3: 0 };
    const newid = band => { while (true) { seq[band] += 1; const i = '771' + String(no % 100).padStart(2, '0') + band + String(seq[band]).padStart(3, '0'); if (!used.has(i)) { used.add(i); return i; } } };
    const rl = D.RLS.get(String(ls.from)); const ra = rl ? RA.get(S(rl, 'Ga5V42LZ')) : null;
    if (!ra || S(ra, '2kq0BpnD') !== '1001') throw new LdOdError('That Leader Skill template is not one the maker can copy. Pick another.');
    { const p = S(ra, 'Ha9G5sCS').split(',').slice(0, 4).map(x => pyInt(x || 0));
      if (p[0] !== p[2] || p[1] !== p[3]) throw new LdOdError('That Leader Skill does not have ATK = MAG and DEF = SPR. Pick another Leader Skill for ' + label + '.'); }
    const lid = '77180' + String(no % 100).padStart(2, '0') + '01'; const aid = newid(2); const row = clone(ra); row.set('Ga5V42LZ', aid);
    const txt = lsWords(S(ra, 'Ha9G5sCS').split(','));
    add(row, pystrip(String(ls.name)), pystrip(String(ls.desc || '')) || txt, S(ra, 'Ga5V42LZ'), ser);
    LSR = [...LSR.filter(r => S(r, 'Uv6Rj1b0') !== lid), new Map([['Uv6Rj1b0', lid], ['SVT5aU9n', PLAYER_CAT], ['Ga5V42LZ', aid]])];
    log.push({ series: ser, leader_skill: lid, ability: aid, name: pystrip(String(ls.name)), effect: txt, copied_from: ls.from + ' (' + (D.RN.has(S(ra, 'Ga5V42LZ')) ? D.RN.get(S(ra, 'Ga5V42LZ')) : '') + ')' });
    ODR = ODR.filter(r => S(r, 'woghJa61') !== ser);
    for (const ex of ['0', '1']) {
      const tr = odTemplate(String(od.from), ex, D);
      if (!tr) throw new LdOdError('That Overdrive template has no NV and NV+ version. Pick another.');
      const ids = [...closure([S(tr, 'Ga5V42LZ')], RA)].sort(cmpStr); const m = new Map(ids.map(i => [i, newid(3)]));
      for (const i of ids) {
        const r2 = clone(RA.get(i)); r2.set('Ga5V42LZ', m.get(i)); remap(r2, m);
        const cat = S(tr, 'SVT5aU9n');
        if (cat) r2.set('Ha9G5sCS', S(r2, 'Ha9G5sCS').replace(new RegExp('(?<!\\d)' + cat.replace(/[.*+?^\${}()|[\]\\]/g, '\\$&') + '(?!\\d)', 'g'), PLAYER_CAT));
        const nm = pystrip(String(od.name)) + (ex === '0' ? '' : '+');
        add(r2, i === S(tr, 'Ga5V42LZ') ? nm : nm + ' Field', odText(i, D) || pystrip(String(od.name)), i, ser);
      }
      const form = fs.find(u => S(u, '5Mgpv8hJ') === (ex === '0' ? '1' : '2'));
      const uid = form ? S(form, '3HriTp6B') : S(fs[0], '3HriTp6B');
      ODR.push(new Map([['woghJa61', ser], ['f8vk4JrD', ex], ['Ga5V42LZ', m.get(S(tr, 'Ga5V42LZ'))], ['SVT5aU9n', PLAYER_CAT], ['7LIoPpG9', get(tr, '7LIoPpG9')], ['1ovyP04j', get(tr, '1ovyP04j')],
        ['q4f9IdMs', 'unit_anime_' + uid + '_OD.png,unit_cgg_' + uid + '_OD.csv,unit_overdrive_cgs_' + uid + '_OD.csv']]));
      log.push({ series: ser, overdrive_ex: ex, ability: m.get(S(tr, 'Ga5V42LZ')), name: pystrip(String(od.name)) + (ex === '0' ? '' : '+'), copied_from: od.from + ' ' + S(tr, 'Ga5V42LZ') });
    }
    for (const u of fs) {
      const uid = S(u, '3HriTp6B'); u.set('Uv6Rj1b0', lid); u.set('rZhG3M4b', '92'); u.set('JPW8Vs40', uid); u.set('I3SKJ4q0', '0');
      const src = n => pack.has('art/unit/' + n.replace('%s', uid));
      const pairs = [['unit_anime_%s_OD.png', 'unit_anime_%s.png'], ['unit_cgg_%s_OD.csv', 'unit_cgg_%s.csv'],
        ['unit_overdrive_cgs_%s_OD.csv', src('unit_limit_atk_cgs_%s.csv') ? 'unit_limit_atk_cgs_%s.csv' : 'unit_atk_cgs_%s.csv'],
        ['unit_overdrive_before_cgs_%s.csv', src('unit_standby_cgs_%s.csv') ? 'unit_standby_cgs_%s.csv' : 'unit_idle_cgs_%s.csv']];
      for (const [dst, s_] of pairs) {
        if (!src(s_)) throw new LdOdError(label + ' has no battle sprite yet (' + s_.replace('%s', uid) + '). Add a picture on the Look tab first.');
        pack.set('art/unit/' + dst.replace('%s', uid), pack.get('art/unit/' + s_.replace('%s', uid)).slice());
      }
    }
  }
  const logAb = new Set(log.map(x => x.ability));
  const clash = TN.filter(r => String(get(r, 'key')).startsWith('MST_ABILITY_NAME_771') && D.REAL.has(pystrip(String(get(r, 'v')[0])).toLowerCase()) && logAb.has(String(get(r, 'key')).slice(17))).map(r => get(r, 'v')[0]);
  if (clash.length) throw new LdOdError('These names belong to real game skills: ' + clash.join(', '));
  for (const [t, rows] of [['F_UNIT_MST', UN], ['F_ABILITY_MST', AB], ['F_ABILITY_EXPLAIN_MST', ABX], ['F_LEADER_SKILL_MST', LSR], ['F_OVER_DRIVE_MST', ODR]]) pack.set('tables/engine/' + t + '.ndjson', te.encode(dump(rows)));
  pack.set(tn, te.encode(dump(TN))); pack.set(ts, te.encode(dump(TS)));
  if (pack.has('manifest.json')) {
    const man = parse(td.decode(pack.get('manifest.json')));
    man.set('min_loader', Math.max(17, pyInt(get(man, 'min_loader') || 0)));
    const nt = get(man, 'needs_tables', []) || []; man.set('needs_tables', [...new Set([...nt, 'F_LEADER_SKILL_MST', 'F_OVER_DRIVE_MST'])].sort(cmpStr));
    const files = new Set(get(man, 'files', []) || []); for (const p of pack.keys()) if (p.split('/').pop() !== 'manifest.json') files.add(p);
    man.set('files', [...files].sort(cmpStr));
    pack.set('manifest.json', te.encode(dumps(man, { indent: 1, ensureAscii: false })));
  }
  if (pack.has('vision_units.json')) {
    const vu = parse(td.decode(pack.get('vision_units.json')));
    for (const u of get(vu, 'units', [])) {
      const f = forms.find(x => S(x, '3HriTp6B') === String(get(u, 'unit_id'))); const ser = f ? S(f, 'woghJa61') : null;
      if (ser) {
        const ren = get(u, 'renamed', null); const rm = ren instanceof Map ? new Map(ren) : new Map(Object.entries(ren || {}));
        for (const [k, v] of REN.get(ser) || []) rm.set(k, v);
        u.set('renamed', rm);
        u.set('leader_skill', new Map(Object.entries(log.find(x => x.series === ser && 'leader_skill' in x))));
        u.set('overdrive', log.filter(x => x.series === ser && 'overdrive_ex' in x).map(x => new Map(Object.entries(x))));
      }
    }
    pack.set('vision_units.json', te.encode(dumps(vu, { indent: 1, ensureAscii: false })));
  }
  return log;
}

export function check(pack, D) {
  const UN = rd(pack, 'F_UNIT_MST'), forms = nvForms(UN), bad = [];
  if (!forms.length) return bad;
  const AB = new Map(rd(pack, 'F_ABILITY_MST').map(r => [S(r, 'Ga5V42LZ'), r]));
  const LS = new Map(rd(pack, 'F_LEADER_SKILL_MST').map(r => [S(r, 'Uv6Rj1b0'), r])); const OD = rd(pack, 'F_OVER_DRIVE_MST');
  const tx = (f, pre) => new Map((pack.has('text/' + f) ? ndText(td.decode(pack.get('text/' + f))) : []).map(r => [String(get(r, 'key')).slice(pre.length), get(r, 'v')[0]]));
  const TN = tx('F_TEXT_ABILITY_NAME.ndjson', 'MST_ABILITY_NAME_'), TS = tx('F_TEXT_ABILITY_EXPLAIN_SHORT.ndjson', 'MST_ABILITY_SHORTDESCRIPTION_');
  const ids = new Set(UN.map(u => S(u, '3HriTp6B')));
  for (const u of forms) {
    const uid = S(u, '3HriTp6B'); const nm = S(u, 'G4L0YIB2') || uid;
    const l = LS.get(S(u, 'Uv6Rj1b0', '0'));
    if (!l) bad.push(nm + ' (' + uid + ') has no Leader Skill');
    else if (!(AB.has(S(l, 'Ga5V42LZ')) && TN.get(S(l, 'Ga5V42LZ')) && TS.get(S(l, 'Ga5V42LZ')))) bad.push(uid + ' Leader Skill has no ability, name or description');
    else if (D.REAL.has(pystrip(String(TN.get(S(l, 'Ga5V42LZ')))).toLowerCase())) bad.push(uid + ' Leader Skill keeps a real skill name');
    const ex = S(u, '5Mgpv8hJ') === '1' ? '0' : '1';
    const o = OD.filter(r => S(r, 'woghJa61') === S(u, 'woghJa61') && S(r, 'f8vk4JrD') === ex);
    if (!o.length) bad.push(nm + ' (' + uid + ') has no Overdrive for its form (EX ' + ex + ')');
    for (const r of o) {
      const a = S(r, 'Ga5V42LZ');
      if (!(AB.has(a) && TN.get(a) && TS.get(a))) bad.push(uid + ' Overdrive has no ability, name or description');
      else if (D.REAL.has(pystrip(String(TN.get(a))).toLowerCase())) bad.push(uid + ' Overdrive keeps a real skill name');
      for (const f of S(r, 'q4f9IdMs').split(',')) if (!pack.has('art/unit/' + f)) bad.push(uid + ' Overdrive art missing: ' + f);
    }
    const jp = S(u, 'JPW8Vs40', '0'), nv = D.NVS.get(S(u, 'rZhG3M4b', '0'));
    if (!(((jp !== '0' && jp !== uid) && ids.has(jp)) || ((jp === '0' || jp === uid) && S(u, 'I3SKJ4q0', '0') === '0' && nv !== undefined && S(nv, '4fbM3gWc') === '4')))
      bad.push(uid + ' has a Brave Shift link but no Brave Shift form (JPW8Vs40=' + jp + ', rZhG3M4b=' + S(u, 'rZhG3M4b') + ')');
  }
  return bad;
}

