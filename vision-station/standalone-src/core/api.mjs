// Port of server.py's GET api (game table rows for the maker), over table texts held in memory. Vision Maker core.
// loadText(name) -> Promise<string> for the files listed in TABLE_FILES.
export const TABLE_FILES = ['F_UNIT_MST', 'F_LIMITBURST_MST', 'F_LIMITBURST_LV_MST', 'F_ABILITY_MST', 'F_ABILITY_EXPLAIN_MST', 'F_MAGIC_MST', 'F_MAGIC_EXPLAIN_MST',
  'F_UNIT_EXPLAIN_MST', 'F_UNIT_CLASS_UP_MST', 'F_ITEM_MST', 'F_ITEM_EXPLAIN_MST', 'F_EQUIP_ITEM_MST', 'F_MATERIA_MST', 'F_EQUIP_ITEM_EXPLAIN_MST',
  'F_TEXT_ITEM_EQUIP_NAME', 'F_TEXT_MATERIA_NAME', 'F_TEXT_ITEM_EQUIP_SHORT', 'F_TEXT_ITEM_EQUIP_LONG', 'F_TEXT_MATERIA_EXPLAIN_SHORT', 'F_TEXT_MATERIA_EXPLAIN_LONG',
  'F_TEXT_ITEM_NAME', 'F_TEXT_ITEM_EXPLAIN_SHORT', 'F_TEXT_ITEM_EXPLAIN_LONG',
  'NV_EX', 'NV_PIECE', 'VC', 'VC_LV', 'VC_ACT', 'VC_EX'];
class Index { // offsets of each line by one key (like server.py Index: first match in the line, first line wins unless multi)
  constructor(text, key, multi = false) {
    this.t = text; this.multi = multi; this.off = new Map(); const re = new RegExp('"' + key + '": ?"([^"]*)"');
    let pos = 0; const n = text.length;
    while (pos < n) { let e = text.indexOf('\n', pos); if (e < 0) e = n; const line = text.slice(pos, e); const m = re.exec(line);
      if (m) { const k = m[1]; if (multi) { if (!this.off.has(k)) this.off.set(k, []); this.off.get(k).push(pos); } else if (!this.off.has(k)) this.off.set(k, pos); }
      pos = e + 1; }
  }
  row(p) { let e = this.t.indexOf('\n', p); if (e < 0) e = this.t.length; return JSON.parse(this.t.slice(p, e)); }
  get(k) { const o = this.off.get(String(k)); if (o === undefined) return this.multi ? [] : null; return this.multi ? o.map(p => this.row(p)) : this.row(o); }
}
const rowsOf = t => t.split('\n').filter(l => l.trim()).map(l => JSON.parse(l));
export async function makeApi(loadText) {
  const T = {}; for (const f of TABLE_FILES) T[f] = await loadText(f);
  const UNITS = new Index(T.F_UNIT_MST, '3HriTp6B'), FAMILY = new Index(T.F_UNIT_MST, 'woghJa61', true), LBS = new Index(T.F_LIMITBURST_MST, 'PR2HIc71'),
    LBLV = new Index(T.F_LIMITBURST_LV_MST, 'PR2HIc71', true), ABIL = new Index(T.F_ABILITY_MST, 'Ga5V42LZ'), ABIL_EX = new Index(T.F_ABILITY_EXPLAIN_MST, 'Ga5V42LZ', true),
    MAGIC = new Index(T.F_MAGIC_MST, 'QV1HE7Wq'), MAGIC_EX = new Index(T.F_MAGIC_EXPLAIN_MST, 'QV1HE7Wq', true), EXPLAIN = new Index(T.F_UNIT_EXPLAIN_MST, '3HriTp6B'),
    CLASSUP = new Index(T.F_UNIT_CLASS_UP_MST, '3HriTp6B', true), ITEMS = new Index(T.F_ITEM_MST, 'tL6G9egd'), ITEM_EX = new Index(T.F_ITEM_EXPLAIN_MST, 'tL6G9egd', true),
    EQUIP = new Index(T.F_EQUIP_ITEM_MST, 'J1YX9kmM'), MATERIA = new Index(T.F_MATERIA_MST, 'H5jBL0Vf'), EQUIP_EX = new Index(T.F_EQUIP_ITEM_EXPLAIN_MST, 'J1YX9kmM', true);
  const TRUST_TEXT = new Map(), ITEM_TEXT = new Map();
  for (const f of ['F_TEXT_ITEM_EQUIP_NAME', 'F_TEXT_MATERIA_NAME', 'F_TEXT_ITEM_EQUIP_SHORT', 'F_TEXT_ITEM_EQUIP_LONG', 'F_TEXT_MATERIA_EXPLAIN_SHORT', 'F_TEXT_MATERIA_EXPLAIN_LONG']) for (const r of rowsOf(T[f])) TRUST_TEXT.set(r.key, r.v[0]);
  for (const f of ['F_TEXT_ITEM_NAME', 'F_TEXT_ITEM_EXPLAIN_SHORT', 'F_TEXT_ITEM_EXPLAIN_LONG']) for (const r of rowsOf(T[f])) ITEM_TEXT.set(r.key, r.v[0]);
  const group = (rows, k) => { const m = new Map(); for (const r of rows) { const x = String(r[k]); if (!m.has(x)) m.set(x, []); m.get(x).push(r); } return m; };
  const last = (rows, k) => new Map(rows.map(r => [String(r[k]), r]));
  const NV_EX = group(rowsOf(T.NV_EX), 'JPW8Vs40'), NV_PIECE = last(rowsOf(T.NV_PIECE), 'woghJa61'), VC = last(rowsOf(T.VC), '5giCMUd2'),
    VC_LV = group(rowsOf(T.VC_LV), '5giCMUd2'), VC_ACT = group(rowsOf(T.VC_ACT), '5giCMUd2'), VC_EX = last(rowsOf(T.VC_EX), '5giCMUd2');
  for (const k of Object.keys(T)) delete T[k];
  const VC_EXP_CARD = '900020101';
  const english = (rows, field) => { for (const r of rows) { const v = r[field] || ''; if (v && [...v].filter(ch => ch.codePointAt(0) < 128).length > 0.9 * [...v].length) return r; } return rows.length ? rows[0] : null; };
  const pstr = x => (x === null || x === undefined ? 'None' : String(x));
  const txt3 = (map, pre, i) => ({ NAME: map.get(pre + 'NAME_' + i) || '', SHORTDESCRIPTION: map.get(pre + 'SHORTDESCRIPTION_' + i) || '', LONGDESCRIPTION: map.get(pre + 'LONGDESCRIPTION_' + i) || '' });
  function nvKit(uid) {
    const u = UNITS.get(uid); if (!u || pstr(u['5Mgpv8hJ']) !== '1') return null;
    const nvaStep = CLASSUP.get(uid).find(r => pstr((UNITS.get(r.t74crqAL) || {})['5Mgpv8hJ']) === '2') || null;
    const nva = nvaStep ? UNITS.get(nvaStep.t74crqAL) : null;
    const byStep = (a, b) => parseInt(a.f8vk4JrD, 10) - parseInt(b.f8vk4JrD, 10);
    const ex = [...(NV_EX.get(String(u.JPW8Vs40)) || [])].sort(byStep), exNva = nva ? [...(NV_EX.get(String(nva.JPW8Vs40)) || [])].sort(byStep) : [];
    const rew = []; for (const r of ex) for (const e of String(r.dX6cor8j || '').split(',')) if (e.trim()) rew.push(e.trim().split(':'));
    const uniq = a => [...new Set(a)];
    const cards = uniq(rew.filter(p => p[0].trim() === '27' && p[1].trim() !== VC_EXP_CARD).map(p => p[1].trim()));
    const mats = uniq(rew.filter(p => p[0].trim() === '22').map(p => p[1].trim()));
    const shard = [...new Set(ex.flatMap(r => r.KCk8u0am.split(',').filter(m => m.startsWith('20:250')).map(m => m.split(':')[1])))].sort();
    const item = i => ({ id: i, row: ITEMS.get(i), explain: ITEM_EX.get(i), text: txt3(ITEM_TEXT, 'MST_ITEM_', i) });
    const mat = i => ({ id: i, row: MATERIA.get(i), text: txt3(TRUST_TEXT, 'MST_MATERIA_', i) });
    return { unit: u, nva_step: nvaStep, nva, nva_lb: nva ? LBS.get(nva.PR2HIc71) : null, nva_lblv: nva ? LBLV.get(nva.PR2HIc71) : [], ex, ex_nva: exNva,
      piece: NV_PIECE.get(String(u.woghJa61)) || null, shard: shard.filter(i => ITEMS.get(i)).map(item),
      cards: cards.filter(c => VC.get(c)).map(c => ({ id: c, row: VC.get(c), lv: VC_LV.get(c) || [], act: VC_ACT.get(c) || [], explain: VC_EX.get(c) || null })),
      ex3_materia: mats.filter(i => MATERIA.get(i)).map(mat) };
  }
  const ok = o => [200, o], nf = msg => [404, { error: msg }];
  function get(path) { // path like 'unit/100000107' (no 'api/')
    if (path === 'ping') return ok({ ok: true, tool: 'Vision Maker', by: 'sinzero311' });
    let m = /^trust\/(equip|materia)\/(\d+)$/.exec(path);
    if (m) { const [, kind, i] = m; const row = (kind === 'equip' ? EQUIP : MATERIA).get(i); if (!row) return nf('unknown ' + kind);
      const pre = kind === 'equip' ? 'MST_EQUIP_ITEM_' : 'MST_MATERIA_', ex = kind === 'equip' ? EQUIP_EX.get(i) : [];
      return ok({ kind, row, explain: kind === 'equip' && ex.length ? [english(ex, 'T7aEx3Mj')] : [], text: txt3(TRUST_TEXT, pre, i) }); }
    m = /^nvkit\/(\d+)$/.exec(path); if (m) { const k = nvKit(m[1]); return k ? ok(k) : nf('not a Neo Vision unit'); }
    m = /^(unit|lb|ability|magic|explain|classup|item)\/(\d+)$/.exec(path);
    if (m) { const [, kind, i] = m;
      if (kind === 'unit') { const row = UNITS.get(i); return row ? ok({ unit: row }) : nf('unknown unit'); }
      if (kind === 'lb') { const row = LBS.get(i); return row ? ok({ lb: row, lblv: LBLV.get(i) }) : nf('unknown limit burst'); }
      if (kind === 'ability') { const row = ABIL.get(i); return row ? ok({ row, explain: english(ABIL_EX.get(i), 'T7aEx3Mj') }) : nf('unknown ability'); }
      if (kind === 'magic') { const row = MAGIC.get(i); return row ? ok({ row, explain: english(MAGIC_EX.get(i), 'T7aEx3Mj') }) : nf('unknown spell'); }
      if (kind === 'item') { const row = ITEMS.get(i); if (!row) return nf('unknown item'); return ok({ row, explain: ITEM_EX.get(i), text: txt3(ITEM_TEXT, 'MST_ITEM_', i) }); }
      if (kind === 'explain') return ok({ row: EXPLAIN.get(i) });
      if (kind === 'classup') {
        const u = UNITS.get(i), fam = u ? FAMILY.get(u.woghJa61).map(r => r['3HriTp6B']) : [i];
        const rows = fam.flatMap(f => CLASSUP.get(f)), rar = u ? new Map(FAMILY.get(u.woghJa61).map(r => [r['3HriTp6B'], r['9fW0TePj']])) : new Map();
        const key = x => { const uu = UNITS.get(x) || {}; return ({ 1: 'NV', 2: 'NV+' })[pstr(uu['5Mgpv8hJ'])] ?? (uu['9fW0TePj'] ?? null); };
        for (const r of rows) { r._from_rarity = rar.has(r['3HriTp6B']) ? rar.get(r['3HriTp6B']) : null; r._to_rarity = (UNITS.get(r.t74crqAL) || {})['9fW0TePj'] ?? null; r._from_key = key(r['3HriTp6B']); r._to_key = key(r.t74crqAL); }
        return ok({ rows });
      } }
    return nf('no such action');
  }
  return { get, unitExists: id => UNITS.off.has(String(id)), magicRow: id => MAGIC.get(id), unitCount: UNITS.off.size };
}
