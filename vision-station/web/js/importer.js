// Open a game pack (made by Send to Game / Download Game Pack) back into editable creations: the round trip.
import { tmrEntry, RARITIES } from './model.js';
const dec = new TextDecoder();
const STATS = ['HP', 'MP', 'ATK', 'DEF', 'MAG', 'SPR'], TOK = ['em5hx4FX', 'L0MX7edB', 'o7Ynu1XP', '6tyb58Kc', 'Y9H6TWnv', 'sa8Ewx3H'];
const dataUrl = (b, type = 'image/png') => { let s = ''; for (let i = 0; i < b.length; i += 0x8000) s += String.fromCharCode(...b.subarray(i, i + 0x8000)); return 'data:' + type + ';base64,' + btoa(s); };
export function isPack(z) { return Object.keys(z).some(n => /(^|\/)manifest\.json$/.test(n) && dec.decode(z[n]).includes('"vision-pack/')); }
export function fromPack(z, cat) {
  const pre = Object.keys(z).find(n => /(^|\/)manifest\.json$/.test(n)).replace(/manifest\.json$/, '');
  const get = p => z[pre + p], txt = p => get(p) ? dec.decode(get(p)) : '';
  const nd = p => txt(p).split('\n').filter(l => l.trim()).map(l => JSON.parse(l));
  const vu = JSON.parse(txt('vision_units.json') || '{"units":[]}');
  const units = Object.fromEntries(nd('tables/engine/F_UNIT_MST.ndjson').map(r => [r['3HriTp6B'], r]));
  const lbs = Object.fromEntries(nd('tables/engine/F_LIMITBURST_MST.ndjson').map(r => [r.PR2HIc71, r]));
  const T = {}; for (const n of Object.keys(z)) { const m = n.match(/text\/(F_TEXT_[A-Z_]+)\.ndjson$/); if (m) for (const r of nd('text/' + m[1] + '.ndjson')) T[r.key] = r.v[0]; }
  const learn = nd('tables/engine/F_UNIT_SERIES_LV_ACQUIRE_MST.ndjson');
  const longs = {}; for (const r of nd('tables/engine/F_ABILITY_EXPLAIN_MST.ndjson')) longs[r.Ga5V42LZ] = r.T7aEx3Mj; for (const r of nd('tables/engine/F_MAGIC_EXPLAIN_MST.ndjson')) longs[r.QV1HE7Wq] = r.T7aEx3Mj;
  const byNo = {}; for (const u of vu.units) (byNo[u.creation_no] = byNo[u.creation_no] || []).push(u);
  const out = [];
  for (const [no, list] of Object.entries(byNo)) {
    list.sort((a, b) => RARITIES.findIndex(r => r.key === a.rarity) - RARITIES.findIndex(r => r.key === b.rarity));
    const top = list[list.length - 1], tid = top.unit_id, id = (top.rarity === 'NV+' && (list.find(u => u.rarity === 'NV') || {}).unit_id) || top.unit_id, row = units[tid], lb = lbs[tid] || {};
    const c = { schema: 'vision-creation/1', no: Number(no), createdBy: 'sinzero311', created: new Date().toISOString(), name: row.G4L0YIB2, rarity: top.rarity,
      template: top.template_unit ? { id: top.template_unit, name: (cat.units.find(u => u.id === top.template_unit) || {}).n || top.template_unit } : null,
      crossover: top.crossover || null, stats: {}, maxLevel: Number(row.aU3o2D4t), feel: 'custom',
      abilities: [], lb: { basedOn: top.lb_based_on || '100000107', name: T['MST_LIMITBURST_NAME_' + tid] || lb.G4L0YIB2 || '', desc: T['MST_LIMITBURST_DESCRIPTION_' + tid] || lb['6uvHX2JG'] || '' },
      resist: row.hn42BL3Q.split(',').map(Number), ailments: row.D9Nb7jgd.split(',').map(Number), equip: row.yY7U9TsP.split(',').filter(Boolean).map(Number),
      tmr: null, stmr: null, story: T['MST_UNIT_EXPLAIN_DESCRIPTION_' + tid] || '', summonLine: T['MST_UNIT_EXPLAIN_SUMMON_' + tid] || '',
      lines: { evo: T['MST_UNIT_EXPLAIN_EVOLUTION_' + tid] || '', fusion: T['MST_UNIT_EXPLAIN_FUSION_' + tid] || '', affinity: T['MST_UNIT_EXPLAIN_AFFINITY_' + tid] || '' },
      chainFrom: list.length > 1 ? list[0].rarity : null, prism: top.prism_item && top.prism_custom_name ? { name: T['MST_ITEM_NAME_' + top.prism_item] || '' } : null,
      flags: { custom: true, era: top.era || 'vision', include_in_randomizer: !!top.include_in_randomizer, include_in_era_lock: !!top.include_in_era_lock },
      art: { flip: false, cutout: false, tolerance: 40, outline: false, height: Number(top.art_height) || 66 }, importedFrom: 'vision-pack' };
    TOK.forEach((k, i) => { const [base, max, pots] = row[k].split(',').map(Number); c.stats[STATS[i]] = { base, max, pots }; });
    for (const [f, key] of [['9mu4boy7', 'tmr'], ['C74EmZ1I', 'stmr']]) if (row[f]) { const [kind, item] = row[f].split(':'); c[key] = tmrEntry(cat, kind === '22' ? 'materia' : 'equip', item); }
    const renamed = top.renamed || {};
    for (const r of learn.filter(r => r.woghJa61 === top.series_root)) {
      const t = r['1Zsh27mS'] ? 'a' : 'm', sid = r['1Zsh27mS'] || r.i6kc1jN0, orig = renamed[sid] || sid, nm = (t === 'a' ? cat.abil : cat.magic)[orig] || ['#' + orig, ''];
      const a = { type: t, id: orig, name: nm[0], desc: nm[1], level: Number(r['7wV3QZ80']) || 1, rar: Number(r['2EusAP6T']) || 0 };
      if (t === 'a' && (top.traits || []).map(String).includes(String(orig))) a.trait = true;
      if (renamed[sid]) { a.custom = { name: T[(t === 'a' ? 'MST_ABILITY_NAME_' : 'MST_MAGIC_NAME_') + sid] || '', desc: T[(t === 'a' ? 'MST_ABILITY_SHORTDESCRIPTION_' : 'MST_MAGIC_SHORTDESCRIPTION_') + sid] || '' };
        const lg = (longs[sid] || ''); if (lg && (top.custom_long || {})[sid]) a.custom.long = lg; }
      c.abilities.push(a);
    }
    // what the Vision maker chose (vision_units.json), so sending the pack again rebuilds the same rows
    c.role = top.role || null; c.roleName = top.role_name || null; c.vecRoles = top.vec_roles || [];
    if (Array.isArray(top.magic_level)) c.magicLevel = top.magic_level;
    const cats = (top.categories || []).map(x => (x && typeof x === 'object') ? x : { id: String(x), name: '' }).filter(x => String(x.id) !== '770800001');
    c.categories = cats.map(x => String(x.id)); c.categoryNames = cats.map(x => x.name || '');
    if (top.fill_mode) c.fill = { mode: top.fill_mode, tier: top.fill_tier || null };
    for (const w of ['tmr', 'stmr']) if (c[w] || top[w + '_copied_from']) { const src = top[w + '_copied_from'], kind = top[w + '_kind'] === 'materia' ? 'materia' : 'equip';
      // a real item the station's pick list does not carry (e.g. Sawtooth 1100000482): rebuild the entry from the pack's own copy of its row
      if (src) { let e = tmrEntry(cat, kind, src); if (!e) { const own = nd('tables/engine/' + (kind === 'materia' ? 'F_MATERIA_MST' : 'F_EQUIP_ITEM_MST') + '.ndjson').find(rw => rw.J1YX9kmM === top[w + '_item']);
          if (own) e = { kind, id: String(src), name: top[w + '_name'] || own.G4L0YIB2 || '', type: kind === 'equip' ? Number(own['8DZGF4Nn'] || 0) : 0 }; }
        c[w] = e || c[w]; }
      if (c[w] && top[w + '_name'] && top[w + '_name'] !== c[w].name) c[w].customName = top[w + '_name'];
      if (c[w] && top[w + '_icon_from']) c[w].iconFrom = top[w + '_icon_from']; if (c[w] && top[w + '_desc']) c[w].customDesc = top[w + '_desc']; }
    if (top.game_title_set && top.game_title_id) c.gameTitle = String(top.game_title_id);
    { const xr = list.find(u => u.nv_ex_pattern_from); if (xr) c.nvExFrom = String(xr.nv_ex_pattern_from); }
    { const nvn = top.nv_names || (list.find(u => u.nv_names) || {}).nv_names; if (nvn) c.nv = nvn; }
    // NV item names and descriptions (shard, Vision Card and its skills, EX+3 materia) so sending the pack again keeps them
    if (!c.nv && list.some(u => u.rarity === 'NV')) { const t1 = Object.assign({}, ...list.filter(u => u.vision_card || u.shard_item || u.ex3_materia));
      const nv = {};
      if (t1.shard_item) { nv.shardName = T['MST_ITEM_NAME_' + t1.shard_item] || t1.shard_name || ''; nv.shardDesc = T['MST_ITEM_LONGDESCRIPTION_' + t1.shard_item] || T['MST_ITEM_SHORTDESCRIPTION_' + t1.shard_item] || ''; }
      if (t1.vision_card) { nv.cardName = T['MST_VISION_CARD_NAME_' + t1.vision_card] || t1.vision_card_name || ''; nv.cardDesc = T['MST_VISION_CARD_EXPLAIN_LONG_' + t1.vision_card] || '';
        const ren = t1.card_skills_renamed || {}, ids = [];
        for (const r of nd('tables/engine/F_VISION_CARD_LV_ACQUIRE_MST.ndjson')) if (String(r['5giCMUd2']) === String(t1.vision_card)) for (const x of String(r['1Zsh27mS'] || '').split(',')) if (x && x !== '0') ids.push(x);
        if (ids.length && ids.some(x => ren[x])) nv.cardSkills = ids.map(x => ren[x] ? (T['MST_ABILITY_NAME_' + x] || '') : ''); }
      if (t1.ex3_materia) { nv.matName = T['MST_MATERIA_NAME_' + t1.ex3_materia] || t1.ex3_materia_name || ''; nv.matDesc = T['MST_MATERIA_LONGDESCRIPTION_' + t1.ex3_materia] || ''; }
      if (Object.keys(nv).length) c.nv = nv; }
    // its own summon banner: same id, name and pictures
    for (const n of Object.keys(z)) { const m = n.match(/rules\/summon\/full\/(777\d{4})\.json$/); if (!m) continue;
      const bj = JSON.parse(dec.decode(z[n])); if (!(bj.pool || []).some(p => list.some(u => u.unit_id === p.unit_id))) continue;
      c.banner = { id: Number(bj.id), name: bj.name };
      const sm = get('rules/assets/banner_art/' + ((bj.art || {}).banner || '')), bg = get('rules/assets/banner_art/' + ((bj.art || {}).detail_banner || ''));
      if (sm && bg) c.bannerArt = { small: dataUrl(sm), big: dataUrl(bg) }; }
    const sheet = { cgs: {} };
    if (get('art/unit/unit_anime_' + id + '.png')) {
      sheet.atlas = dataUrl(get('art/unit/unit_anime_' + id + '.png')); sheet.cgg = txt('art/unit/unit_cgg_' + id + '.csv');
      for (const n of Object.keys(z)) { const m = n.match(new RegExp('art/unit/unit_(.+)_cgs_' + id + '\\.csv$')); if (m) sheet.cgs[m[1]] = dec.decode(z[n]); }
      for (const k of ['icon', 'ills']) if (get('art/unit/unit_' + k + '_' + id + '.png')) sheet[k] = dataUrl(get('art/unit/unit_' + k + '_' + id + '.png'));
      c.sheet = sheet;
    }
    if (get('art/vision/summon_art_' + id + '.png')) c.picture = dataUrl(get('art/vision/summon_art_' + id + '.png'));
    // NVA form with its own art (awakened look or its own pose sheet): keep those files as they are, and the awakened settings
    const nvu = list.find(u => u.rarity === 'NV+'), nvid = (list.find(u => u.rarity === 'NV') || {}).unit_id;
    if (nvu && nvid && get('art/unit/unit_anime_' + nvu.unit_id + '.png')) {
      const same = (a, b) => { const x = get(a), y = get(b); if (!x || !y) return !x && !y; if (x.length !== y.length) return false; for (let i = 0; i < x.length; i++) if (x[i] !== y[i]) return false; return true; };
      const names = Object.keys(z).map(n => n.slice(pre.length)).filter(n => n.startsWith('art/unit/') && n.includes('_' + nvid + '.'));
      const differs = names.some(n => !same(n, n.replace('_' + nvid + '.', '_' + nvu.unit_id + '.'))) || !same('art/vision/summon_art_' + nvid + '.png', 'art/vision/summon_art_' + nvu.unit_id + '.png');
      if (differs) { const nid = nvu.unit_id, ns = { cgs: {} };
        ns.atlas = dataUrl(get('art/unit/unit_anime_' + nid + '.png')); ns.cgg = txt('art/unit/unit_cgg_' + nid + '.csv');
        for (const n of Object.keys(z)) { const m = n.match(new RegExp('art/unit/unit_(.+)_cgs_' + nid + '\\.csv$')); if (m) ns.cgs[m[1]] = dec.decode(z[n]); }
        for (const k of ['icon', 'ills']) if (get('art/unit/unit_' + k + '_' + nid + '.png')) ns[k] = dataUrl(get('art/unit/unit_' + k + '_' + nid + '.png'));
        if (get('art/vision/summon_art_' + nid + '.png')) ns.summon = dataUrl(get('art/vision/summon_art_' + nid + '.png'));
        c.nvaSheet = ns; }
      if (nvu.nva_awakened) c.awakened = nvu.nva_awakened;
    }
    out.push(c);
  }
  return out;
}
