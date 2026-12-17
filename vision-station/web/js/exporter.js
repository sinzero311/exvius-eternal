// Vision Forge exporter: creations -> a "vision pack" in the game's own formats.
// Table rows are cloned from a real template row, then our fields are set. Field names are the game's own,
// read from libgame.so (UnitMstResponse::readParam -> UnitMst getters; research/F_UNIT_MST_FIELD_MAP.md).
import { rarityOf, unitId, ERAS, STATS, chainKeys, chainStats, slotOf, PLAYER_CAT, curveFor } from './model.js';
import { buildNvExtras } from './nv.js';
const U = { id: '3HriTp6B', name: 'G4L0YIB2', phonetic: 'cnLF6Cz1', rarity: '9fW0TePj', series: 'woghJa61', game: 'taQ69cIx',
  maxLv: 'aU3o2D4t', equip: 'yY7U9TsP', summonable: 'Fzmtn2Q5', lb: 'PR2HIc71', tmr: '9mu4boy7', stmr: 'C74EmZ1I',
  resist: 'hn42BL3Q', ailments: 'D9Nb7jgd', dispOrder: 'Z0EN6jSh', index: 'QLfe23bu', maxLbLv: 'ENwn42DV',
  superTrust: 'hr2noe4M', nvType: '5Mgpv8hJ', nvSeries: 'JPW8Vs40', character: 'p7esQ2y3', crownItem: 'Ew8e6BAc',
  visionCard: '5giCMUd2', nvShiftTurn: 'rZhG3M4b', nvShiftOrder: 'I3SKJ4q0', nvSublimation: 'k9GFaWm1',
  subCategories: 'GPUkhv72', leaderSkill: 'Uv6Rj1b0' };
const STAT_TOKENS = ['em5hx4FX', 'L0MX7edB', 'o7Ynu1XP', '6tyb58Kc', 'Y9H6TWnv', 'sa8Ewx3H'];
export const PACK_VERSION = 2;
export const BANNER_BASE = 7770001;
// DispOrder (Z0EN6jSh) is the "No." the unit page shows (device test 1: "No.7770012" ran into the stars).
// Real units: 4 digits for 2851 of 3937 rows (Rain 7★ = 2570), and 9000-9999 is unused by any real unit, so Vision units get 9000 + slot like Index.
export const DISP_ORDER_BASE = 9000;
export const INDEX_BASE = 9000;           // real Index (library bit) values run up to 8476; 8 slots per creation
export function hitFramesOf(row) { // "15:60:3:2-36:40:3:2" -> [15, 36]
  return String(row || '').split('-').map(s => parseInt(s.split(':')[0], 10)).filter(n => n > 0);
}
// Trust strings: TMR shape "21:<id>:1:1000:10:30:50" (3795 of 3795 rows); STMR "21:<id>:1:1000:0:0:1000" (most common, 1806 rows)
export const tmrString = t => t ? (t.kind === 'materia' ? '22' : '21') + ':' + t.id + ':1:1000:10:30:50' : '';
export const stmrString = t => t ? (t.kind === 'materia' ? '22' : '21') + ':' + t.id + ':1:1000:0:0:1000' : '';
// Own awakening item (7★ prism): 776 SSSS 03 (776 = Vision gear/item range; 01 TMR, 02 STMR, 03 awakening item).
// Real prisms (343 used by 6★→7★ steps) share one layout: only id, name, list order and index differ (index = list order).
// Own trust rewards: 776 SSSS 01 (TMR) and 02 (STMR), copies of the real item you picked (same stats, effects and icon), with your name.
export function trustId(c, which) { return String(776000000 + c.no * 100 + (which === 'stmr' ? 2 : 1)); }
export const TRUST_INDEX_BASE = 95000;   // real equipment index goes up to 90843, materia to 90279
export function prismId(c) { return String(776000000 + c.no * 100 + 3); }
export const PRISM_INDEX_BASE = 30000; // game items: highest index 10562
export function prismName(c) { return ((c.prism && c.prism.name) || '').trim() || c.name + "'s Prism"; }
const isPrism = id => /^3000\d{5}$/.test(id);
export function customSkillId(c, a, n) { return String((a.type === 'm' ? 772000000 : 771000000) + c.no * 100 + n); }

export function buildUnitRow(c, t, rk, root, lblvCount, st) {
  const r = { ...t.unit }, id = unitId(c.no, rk), rr = rarityOf(rk), top = rk === c.rarity;
  r[U.id] = id; r[U.name] = c.name; r[U.phonetic] = c.name; r[U.rarity] = String(rr.digit); r[U.series] = root;
  // GameTitleId must have an F_GAME_TITLE_MST row or the series title/icon cannot resolve: keep the template's real id (Rain: 11001 FFBE).
  // The era (vision / 80s) lives in vision_units.json, never in this field.
  r[U.game] = String(c.gameTitle || t.unit[U.game] || '11001'); /* c.gameTitle: optional real F_GAME_TITLE_MST id (11001 FFBE) when the kit's series has no local icon */ r[U.maxLv] = String(st.maxLevel);
  r[U.equip] = [...c.equip].sort((a, b) => a - b).join(','); r[U.summonable] = '1'; r[U.lb] = id;
  STATS.forEach((s, i) => { const v = st.stats[s]; r[STAT_TOKENS[i]] = [v.base, v.max, v.pots, Math.floor(v.pots / 2)].map(n => String(Math.max(0, Math.round(n)))).join(','); });
  r[U.resist] = c.resist.map(n => String(Math.round(n))).join(','); r[U.ailments] = c.ailments.map(n => String(Math.round(n))).join(',');
  const own = w => c[w] ? { kind: c[w].kind, id: (t.trust && t.trust[w]) ? trustId(c, w) : c[w].id } : null;  // your own 776 copy of the real item
  r[U.tmr] = tmrString(own('tmr'));
  const stmr = (top && rr.digit === 7) || rk.startsWith('NV') ? stmrString(own('stmr')) : '';   // NV rows carry the STMR too (563 of 570 NV, 153 of 153 NVA)
  // MagicLevel per school (white, black, green, blue): set by the Vision maker so every spell can be cast (F_MAGIC_MST 52KBR9qV level <= this).
  if (Array.isArray(c.magicLevel) && c.magicLevel.length === 4) r['5VtY0SIU'] = c.magicLevel.map(n => String(Math.max(0, Math.min(9, n | 0)))).join(',');
  r[U.stmr] = stmr; r[U.superTrust] = stmr ? '1' : '0';   // IsEnableSuperTrust: 1 on 1810 of 1813 rows that have it, all with an STMR
  r[U.dispOrder] = String(DISP_ORDER_BASE + (c.no - 1) * 8 + slotOf(rk));
  r[U.index] = String(INDEX_BASE + (c.no - 1) * 8 + slotOf(rk));
  r[U.maxLbLv] = String(lblvCount);                       // MaxLimitBurstLv = LB level row count on 3617 of 3873 rows
  const nv = rk.startsWith('NV');
  // NvType 5Mgpv8hJ: 1 = NV (1085 rows, MaxLv 120, 4 materia), 2 = NV+/NVA (251 rows, MaxLv 130, 5 materia: 251 of 251).
  r[U.nvType] = rk === 'NV+' ? '2' : rk === 'NV' ? '1' : '0';
  // NvSeriesId JPW8Vs40 = the row's own id on every non-shift NV/NVA row (723 of 723); F_NV_EX_CLASS_UP_MST is keyed by it.
  r[U.nvSeries] = nv ? id : (String(t.unit[U.nvSeries]) === String(t.unit[U.id]) ? id : '0');
  if (nv) r['19ykfMgL'] = rk === 'NV+' ? '5' : '4';
  // Level curve: the template's own pair only fits the template's MaxLv; use the real pair for this row's MaxLv and NvType (e.g. 130 NVA: 40 / 7 on 251 of 251).
  const cv = curveFor(String(st.maxLevel), r[U.nvType]); if (cv) { r['0W7g6YXS'] = String(cv.exp); r['uk6Wh8mw'] = String(cv.grow); }
  for (const k of ['character', 'crownItem', 'visionCard', 'nvShiftTurn', 'nvShiftOrder', 'nvSublimation', 'leaderSkill']) r[U[k]] = '0';
  // Categories you tapped in the Vision maker: GPUkhv72 SubCategoryIdList (ids from the client F_UNIT_SUB_CATEGORY_MST, Ver26_jqv20D3o.dat).
  r[U.subCategories] = [...new Set([...(c.categories || []).map(String), PLAYER_CAT.id])].sort((a, b) => Number(a) - Number(b)).join(',');   // every created unit also carries Player Created
  // 27GkYdEu VecIdRole (F_UNIT_ROLE_MST ids 1-8): from the chosen role categories, mapped the way real units pair them; else the kit unit's own value.
  if (c.vecRoles && c.vecRoles.length) r['27GkYdEu'] = c.vecRoles.join(',');
  return r;
}
function explainRow(c, t, id) {
  const r = { ...(t.explain || {}) };
  for (const k of ['fYhnz5N9', 'J5QKLzW7', 'SAh4cnW2', 'BGWpF0i2', 'Q1d8m7yt', 'ShTbN3q9', 'q4mpoKz2']) r[k] = '';
  r['3HriTp6B'] = id; const L = c.lines || {};
  r.fYhnz5N9 = c.story || ''; r.J5QKLzW7 = L.fusion || ''; r.SAh4cnW2 = L.evo || ''; r.BGWpF0i2 = c.summonLine || ''; r.Q1d8m7yt = L.affinity || '';
  return r;
}
// Awakening steps: copy the kit unit's own step for the same rarity jump; 5->6 falls back to the most common real step.
const COMMON_5_6 = { '7UR4J2SE': '4000', KCk8u0am: '20:290060300:20,20:290060000:10,20:290060100:10,20:290060200:5,20:290050500:5', '9kzo8vjW': 'null' };
export function classUpRows(c, t) {
  const keys = chainKeys(c), out = [], warn = []; let prism = null;
  for (let i = 0; i + 1 < keys.length; i++) {
    const a = keys[i], b = keys[i + 1], src = (t.classup || []).find(r => String(r._from_key || r._from_rarity) === a && String(r._to_key || r._to_rarity) === b);
    const base = src || (a === '5' ? COMMON_5_6 : null);
    if (!base) { warn.push('No ' + a + '→' + b + ' awakening found to copy.'); continue; }
    let mats = base.KCk8u0am;
    if (b === '7' && t.prism) mats = mats.split(',').map(m => { const p = m.split(':'); if (p.length === 3 && isPrism(p[1])) { prism = p[1]; p[1] = prismId(c); } return p.join(':'); }).join(',');
    const row = { '3HriTp6B': unitId(c.no, a), t74crqAL: unitId(c.no, b), '7UR4J2SE': base['7UR4J2SE'], KCk8u0am: mats, '9kzo8vjW': base['9kzo8vjW'] ?? 'null' };
    out.push(row);
  }
  return { rows: out, warn, prism };
}
export function bannerJson(units, opt = {}) {
  // never pool an NVA (NV+, NvType 2): 0 of 1572 real banners do; it is reached by awakening the NV
  units = units.filter(u => u.rarity !== 'NV+');
  const bid = Number(opt.id) || BANNER_BASE, rate = 1 / Math.max(1, units.length);
  return { id: String(bid), detail_id: String(bid * 10 + 1), type: 'normal', name: opt.name || 'Vision Creation Station Summon',
    name_override: true, exe_type: 'primary', draws: 1, tab: 'limited', season: 'vision',
    schedule: { disp_order: bid, banner_type: 0, window: { from: '2026-01-01 00:00:00', to: '2099-12-31 23:59:59' } },
    art: { banner: 'vision_banner_' + bid + '.png', detail_banner: 'vision_banner_' + bid + '_1.png', anime_file: 'gacha_animation', anime_name: 'gacha_moogle_rare/anime', img_btn: 'gacha_btn_n' },
    cost: { kind: 'lapis', amount: 500 }, pool: units.map(u => ({ unit_id: u.unit_id, rarity: u.digit, rate })),
    preview_units: units.map(u => u.unit_id), source: 'vision-creation-station', provenance: 'player-created units (personal use, sinzero311)' };
}

// Long description = the skill's explain row (client F_ABILITY_EXPLAIN_MST / F_MAGIC_EXPLAIN_MST T7aEx3Mj, lines split by <br>;
// "Refer to long description for full details" in short texts points there). Yours, else the game's English one, else the short text.
export const isEnglish = v => !!v && [...v].filter(ch => ch.charCodeAt(0) < 128).length > 0.9 * v.length;
export function longText(a, src) {
  const own = ((a.custom && a.custom.long) || '').trim().replace(/\r?\n/g, '<br>');
  if (own) return own;
  const g = src && src.explain && src.explain.T7aEx3Mj;
  return isEnglish(g) ? g : (a.custom.desc || a.desc);
}
// Elvlin tags some recovered rows with 'provenance' / 'source'; the copies keep only the real table fields.
const plain = r => { const o = { ...r }; delete o.provenance; delete o.source; return o; };
const keysHave7 = keys => keys.length > 1 && keys[keys.length - 1] === '7';
export function buildPackFiles(list, templates, { arts, banners }) {
  // templates[c.no] = {unit, lb, lblv, explain, classup, skills: {'a:ID'|'m:ID': {row, explain}}}
  const T = { F_UNIT_MST: [], F_LIMITBURST_MST: [], F_LIMITBURST_LV_MST: [], F_UNIT_SERIES_LV_ACQUIRE_MST: [], F_UNIT_EXPLAIN_MST: [],
    F_UNIT_CLASS_UP_MST: [], F_ABILITY_MST: [], F_ABILITY_EXPLAIN_MST: [], F_MAGIC_MST: [], F_MAGIC_EXPLAIN_MST: [], F_ITEM_MST: [], F_ITEM_EXPLAIN_MST: [], F_EQUIP_ITEM_MST: [], F_EQUIP_ITEM_EXPLAIN_MST: [], F_MATERIA_MST: [], F_UNIT_SUB_CATEGORY_MST: [] };
  const X = { F_TEXT_UNITS_NAME: [], F_TEXT_LIMIT_BURST_NAME: [], F_TEXT_LIMIT_BURST_DES: [], F_TEXT_UNIT_DESCRIPTION: [], F_TEXT_UNIT_SUMMON: [],
    F_TEXT_UNIT_EVO: [], F_TEXT_UNIT_FUSION: [], F_TEXT_UNIT_AFFINITY: [], F_TEXT_ABILITY_NAME: [], F_TEXT_ABILITY_EXPLAIN_SHORT: [],
    F_TEXT_MAGIC_NAME: [], F_TEXT_MAGIC_EXPLAIN_SHORT: [], F_TEXT_ITEM_NAME: [], F_TEXT_ITEM_EXPLAIN_SHORT: [], F_TEXT_ITEM_EXPLAIN_LONG: [],
    F_TEXT_ITEM_EQUIP_NAME: [], F_TEXT_ITEM_EQUIP_SHORT: [], F_TEXT_ITEM_EQUIP_LONG: [], F_TEXT_MATERIA_NAME: [], F_TEXT_MATERIA_EXPLAIN_SHORT: [], F_TEXT_MATERIA_EXPLAIN_LONG: [], F_TEXT_UNIT_SUB_CATEGORY_NAME: [] };
  const files = {}, units = [], warnings = [];
  const txt = (tab, key, v) => { if (v) X[tab].push({ key, v: [v, v] }); };
  for (const c of list) {
    const t = templates[c.no], keys = chainKeys(c), root = unitId(c.no, keys[0]);
    for (const rk of keys) {
      const id = unitId(c.no, rk), st = chainStats(c, rk);
      // NV chain: the template's NV LB carries 50 level rows; real NV rows cap it at 40 (ENwn42DV, 156 NV units) and NVA rows at 50 (153 of 153).
      const lblv = (t.nv && t.nv.lblv && t.nv.lblv.length) ? t.nv.lblv : t.lblv;
      const lbMax = rk === 'NV' && keys.includes('NV+') ? Math.min(40, lblv.length) : lblv.length;
      T.F_UNIT_MST.push(buildUnitRow(c, t, rk, root, lbMax, st));
      T.F_LIMITBURST_MST.push({ ...t.lb, PR2HIc71: id, G4L0YIB2: c.lb.name, '6uvHX2JG': c.lb.desc });
      for (const lv of lblv) T.F_LIMITBURST_LV_MST.push({ ...lv, PR2HIc71: id });
      T.F_UNIT_EXPLAIN_MST.push(explainRow(c, t, id));
      txt('F_TEXT_UNITS_NAME', 'MST_UNIT_NAME_' + id, c.name);
      txt('F_TEXT_LIMIT_BURST_NAME', 'MST_LIMITBURST_NAME_' + id, c.lb.name);
      txt('F_TEXT_LIMIT_BURST_DES', 'MST_LIMITBURST_DESCRIPTION_' + id, c.lb.desc);
      txt('F_TEXT_UNIT_DESCRIPTION', 'MST_UNIT_EXPLAIN_DESCRIPTION_' + id, c.story);
      txt('F_TEXT_UNIT_SUMMON', 'MST_UNIT_EXPLAIN_SUMMON_' + id, c.summonLine);
      txt('F_TEXT_UNIT_EVO', 'MST_UNIT_EXPLAIN_EVOLUTION_' + id, (c.lines || {}).evo);
      txt('F_TEXT_UNIT_FUSION', 'MST_UNIT_EXPLAIN_FUSION_' + id, (c.lines || {}).fusion);
      txt('F_TEXT_UNIT_AFFINITY', 'MST_UNIT_EXPLAIN_AFFINITY_' + id, (c.lines || {}).affinity);
      const nvaArt = rk === 'NV+' && arts[c.no].nvaFiles;
      for (const [n, b] of Object.entries(nvaArt ? arts[c.no].nvaFiles : arts[c.no].files)) files['art/unit/' + n.replace(/_\d{9}\./, '_' + id + '.')] = b;
      files['art/vision/summon_art_' + id + '.png'] = nvaArt && arts[c.no].nvaSummon ? arts[c.no].nvaSummon : arts[c.no].summon;
      units.push({ unit_id: id, creation_no: c.no, name: c.name, rarity: rk, digit: rarityOf(rk).digit, custom: true, era: c.flags.era, game_title_id: String(c.gameTitle || t.unit[U.game] || '11001'), game_title_set: !!c.gameTitle,
        include_in_randomizer: !!c.flags.include_in_randomizer, include_in_era_lock: !!c.flags.include_in_era_lock, series_root: root,
        template_unit: c.template ? c.template.id : null, crossover: c.crossover || null, lb_based_on: c.lb.basedOn, role: c.role || null, magic_level: c.magicLevel || null, role_name: c.roleName || null, vec_roles: c.vecRoles || [], categories: (c.categories || []).map((id, k) => ({ id, name: (c.categoryNames || [])[k] || '' })),
        fill_mode: c.fill ? c.fill.mode : 'pick', fill_tier: c.fill ? c.fill.tier : null, traits: c.abilities.filter(a => a.type === 'a' && a.trait).map(a => a.id), art_height: c.art.height, renamed: {}, custom_long: {}, made_by: 'sinzero311' });
      if (rk === 'NV+' && nvaArt) { const u = units[units.length - 1]; if (c.awakened) u.nva_awakened = c.awakened; u.nva_own_art = true; }
    }
    for (const w of ['tmr', 'stmr']) {
      const pick = c[w], src = t.trust && t.trust[w];
      if (!pick || !src) { if (pick) warnings.push('Trust reward ' + pick.name + ' kept as the real item (no copy data).'); continue; }
      if (w === 'stmr' && !(keys[keys.length - 1] === '7' || keys[keys.length - 1].startsWith('NV'))) continue;   // STMR only at 7★ / NV, like real units
      const iid = trustId(c, w), nm = (pick.customName || '').trim() || pick.name, ix = String(TRUST_INDEX_BASE + c.no * 2 + (w === 'stmr' ? 1 : 0)), tx = src.text || {};
      const shortD = (pick.customDesc || '').trim() || tx.SHORTDESCRIPTION, longD = (pick.customDesc || '').trim() || tx.LONGDESCRIPTION || shortD;   // your own description replaces the real item's lore text too
      if (pick.kind === 'equip') {
        T.F_EQUIP_ITEM_MST.push({ ...plain(src.row), J1YX9kmM: iid, G4L0YIB2: nm, Z0EN6jSh: ix, QLfe23bu: ix, ...(pick.iconFrom ? { '0HUPxDf1': String(pick.iconFrom) } : {}) });   // iconFrom: show another real item's icon (e.g. Kingdom Key (KH) 302008400), stats stay the picked item's
        for (const e of (src.explain || [])) T.F_EQUIP_ITEM_EXPLAIN_MST.push({ ...plain(e), J1YX9kmM: iid, T7aEx3Mj: shortD || e.T7aEx3Mj, VC9F3eJn: longD || e.VC9F3eJn });
        txt('F_TEXT_ITEM_EQUIP_NAME', 'MST_EQUIP_ITEM_NAME_' + iid, nm); txt('F_TEXT_ITEM_EQUIP_SHORT', 'MST_EQUIP_ITEM_SHORTDESCRIPTION_' + iid, shortD);
        txt('F_TEXT_ITEM_EQUIP_LONG', 'MST_EQUIP_ITEM_LONGDESCRIPTION_' + iid, longD);
      } else {
        T.F_MATERIA_MST.push({ ...plain(src.row), H5jBL0Vf: iid, G4L0YIB2: nm, Z0EN6jSh: ix, QLfe23bu: ix });
        txt('F_TEXT_MATERIA_NAME', 'MST_MATERIA_NAME_' + iid, nm); txt('F_TEXT_MATERIA_EXPLAIN_SHORT', 'MST_MATERIA_SHORTDESCRIPTION_' + iid, shortD);
        txt('F_TEXT_MATERIA_EXPLAIN_LONG', 'MST_MATERIA_LONGDESCRIPTION_' + iid, longD);
      }
      for (const u of units) if (u.creation_no === c.no) { u[w + '_item'] = iid; u[w + '_kind'] = pick.kind; u[w + '_copied_from'] = pick.id; u[w + '_name'] = nm; if (pick.iconFrom) u[w + '_icon_from'] = String(pick.iconFrom); if ((pick.customDesc || '').trim()) u[w + '_desc'] = pick.customDesc.trim(); }
    }
    const cu = classUpRows(c, t); T.F_UNIT_CLASS_UP_MST.push(...cu.rows); warnings.push(...cu.warn);
    if (t.nv && keys[0] === 'NV') {   // Neo Vision extras: EX steps, own shard, own Vision Card, own EX+3 materia (web/js/nv.js)
      const x = buildNvExtras(c, t.nv, keys, arts[c.no].card);
      for (const [k, rows] of Object.entries(x.tables)) (T[k] = T[k] || []).push(...rows);
      for (const [k, rows] of Object.entries(x.text)) (X[k] = X[k] || []).push(...rows);
      Object.assign(files, x.files); warnings.push(...x.warn);
      for (const u of units) if (u.creation_no === c.no) Object.assign(u, x.unitInfo);
    }
    if (cu.prism && t.prism) { // the 6★→7★ step uses your own prism, a copy of the kit unit's real one
      const pid = prismId(c), pn = prismName(c), ix = String(PRISM_INDEX_BASE + c.no), tx = t.prism.text || {};
      T.F_ITEM_MST.push({ ...t.prism.row, tL6G9egd: pid, G4L0YIB2: pn, Z0EN6jSh: ix, QLfe23bu: ix });
      for (const e of (t.prism.explain || [])) T.F_ITEM_EXPLAIN_MST.push({ ...e, tL6G9egd: pid, T7aEx3Mj: tx.SHORTDESCRIPTION || e.T7aEx3Mj, VC9F3eJn: tx.LONGDESCRIPTION || e.VC9F3eJn });
      txt('F_TEXT_ITEM_NAME', 'MST_ITEM_NAME_' + pid, pn); txt('F_TEXT_ITEM_EXPLAIN_SHORT', 'MST_ITEM_SHORTDESCRIPTION_' + pid, tx.SHORTDESCRIPTION);
      txt('F_TEXT_ITEM_EXPLAIN_LONG', 'MST_ITEM_LONGDESCRIPTION_' + pid, tx.LONGDESCRIPTION);
      for (const u of units) if (u.creation_no === c.no) { u.prism_item = pid; u.prism_copied_from = cu.prism; u.prism_custom_name = !!((c.prism && c.prism.name) || '').trim(); }
    } else if (keysHave7(keys)) warnings.push('The 6★→7★ step uses the kit unit\'s own prism (no prism found to copy).');
    let na = 0, nm = 0;
    for (const a of c.abilities) {
      let id = String(a.id);
      if (a.custom && a.custom.name) {
        const src = t.skills[a.type + ':' + a.id]; const n = a.type === 'm' ? ++nm : ++na;
        if (!src || n > 99) { warnings.push('Kept the game name for ' + a.name + ' (could not copy it).'); }
        else {
          id = customSkillId(c, a, n); for (const u of units) if (u.creation_no === c.no) { u.renamed[id] = String(a.id); if ((a.custom.long || '').trim()) u.custom_long[id] = true; }
          if (a.type === 'm') {
            T.F_MAGIC_MST.push({ ...src.row, QV1HE7Wq: id, G4L0YIB2: a.custom.name });
            if (src.explain) T.F_MAGIC_EXPLAIN_MST.push({ ...plain(src.explain), QV1HE7Wq: id, T7aEx3Mj: longText(a, src) });
            txt('F_TEXT_MAGIC_NAME', 'MST_MAGIC_NAME_' + id, a.custom.name); txt('F_TEXT_MAGIC_EXPLAIN_SHORT', 'MST_MAGIC_SHORTDESCRIPTION_' + id, a.custom.desc || a.desc);
          } else {
            T.F_ABILITY_MST.push({ ...src.row, Ga5V42LZ: id, G4L0YIB2: a.custom.name });
            if (src.explain) T.F_ABILITY_EXPLAIN_MST.push({ ...plain(src.explain), Ga5V42LZ: id, T7aEx3Mj: longText(a, src) });
            txt('F_TEXT_ABILITY_NAME', 'MST_ABILITY_NAME_' + id, a.custom.name); txt('F_TEXT_ABILITY_EXPLAIN_SHORT', 'MST_ABILITY_SHORTDESCRIPTION_' + id, a.custom.desc || a.desc);
          }
        }
      }
      T.F_UNIT_SERIES_LV_ACQUIRE_MST.push({ woghJa61: root, '2EusAP6T': String(a.rar || 0), '7wV3QZ80': String(a.level || 1),
        i6kc1jN0: a.type === 'm' ? id : '', '1Zsh27mS': a.type === 'a' ? id : '', eAM5B1qt: '', '5Mgpv8hJ': '0', f8vk4JrD: '0', '59kRbpKz': '0' });
    }
  }
  // the Player Created category row + its English name (same row shape as the game's: SVT5aU9n id, G4L0YIB2 name, Z0EN6jSh sort order)
  if (list.length) { T.F_UNIT_SUB_CATEGORY_MST.push({ SVT5aU9n: PLAYER_CAT.id, G4L0YIB2: PLAYER_CAT.name, Z0EN6jSh: PLAYER_CAT.id }); txt('F_TEXT_UNIT_SUB_CATEGORY_NAME', 'MST_UNIT_SUB_CATEGORY_NAME_' + PLAYER_CAT.id, PLAYER_CAT.name); }
  const nd = rows => rows.map(r => JSON.stringify(r)).join('\n') + (rows.length ? '\n' : '');
  for (const [k, rows] of Object.entries(T)) if (rows.length) files['tables/engine/' + k + '.ndjson'] = nd(rows);
  for (const [k, rows] of Object.entries(X)) if (rows.length) files['text/' + k + '.ndjson'] = nd(rows);
  // One summon banner per creation (its own id, name and pictures), so a pack can hold several creations: Lion-O 7770002, ...
  const artIndex = [], bids = [];
  for (const c of list) {
    const opt = { id: BANNER_BASE + c.no - 1, name: c.no === 1 ? 'Vision Creation Station Summon' : c.name + ' Summon', ...(c.banner || {}) };
    const bj = bannerJson(units.filter(u => u.creation_no === c.no), opt), bid = bj.id; bids.push(bid);
    files['rules/summon/full/' + bid + '.json'] = JSON.stringify(bj, null, 1);
    const bn = banners && (banners[c.no] || (banners.small ? banners : null));
    if (bn) {
      // Two registrations, so the client never downloads (it would hit "Connection error" and return to title):
      //  1. loose files where FileDownloadManager looks first: files/en/sd/static_banner/gacha/main (list) and sub (detail), like every real banner;
      //  2. rules/assets/banner_art/<name> + manifest.banner_art_index, which the loader merges into rules:assets/banner_art/index.json (engine route).
      const pics = [[bj.art.banner, bn.small], [bj.art.detail_banner, bn.big]];
      for (const [n, b] of pics) { files['rules/assets/banner_art/' + n] = b; artIndex.push(n);
        for (const d of ['main', 'sub']) files['native/en/sd/static_banner/gacha/' + d + '/' + n] = b; }
    }
  }
  // NV default Vision Card: entries the loader merges into game-assets rules/nv_vision_cards.json (the fork server's summon-time card, same shape as its rows)
  const nvc = {};
  for (const u of units) if ((u.rarity === 'NV' || u.rarity === 'NV+') && u.vision_card) nvc[u.unit_id] = { vision_card: u.vision_card, card_name: u.vision_card_name || '', unit_name: u.name, source: 'vision-creation-station' };
  if (Object.keys(nvc).length) files['rules/nv_vision_cards.json'] = JSON.stringify({ _meta: { what: 'Vision units: the Vision Card each NV unit comes with when summoned (merged into rules/nv_vision_cards.json by the loader)', made_by: 'sinzero311' }, units: nvc }, null, 1);
  files['vision_units.json'] = JSON.stringify({ schema: 'vision-units/2', id_prefix: 777, units }, null, 1);
  files['manifest.json'] = JSON.stringify({ schema: 'vision-pack/' + PACK_VERSION, made_by: 'sinzero311', made: new Date().toISOString(),
    game_data: 'exvius-offline v0.2.11 data r54', units: units.map(u => u.unit_id), banner: String(bids[0] || ''), banners: bids, banner_art_index: artIndex, warnings,
    apply_rules: ['append rows only; skip any id already present', 'never edit existing rows', 'never touch save progress or story fields',
      'client copies (tables/client, text/client) go into the installed native .dat files; art/cpk holds the sprite files',
      'native/X installs to files/X (loose banner pictures); merge banner_art_index names into rules:assets/banner_art/index.json'],
    files: Object.keys(files).sort() }, null, 1);
  return files;
}
