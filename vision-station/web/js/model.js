// Vision Forge: the creation model, ID rules, presets and crossover templates.
// ID rule (ID_RANGES.md): unit = 777 SSSS F R  (SSSS creation no., F form digit, R rarity digit)
export const RARITIES = [
  { key: '5', label: '5★', form: 0, digit: 5, tier: '5' }, { key: '6', label: '6★', form: 0, digit: 6, tier: '6' },
  { key: '7', label: '7★', form: 0, digit: 7, tier: '7' }, { key: 'NV', label: 'NV', form: 1, digit: 7, tier: 'NV' },
  { key: 'NV+', label: 'NV+', form: 2, digit: 7, tier: 'NV+ (EX, Lv130)' }];
export const STATS = ['HP', 'MP', 'ATK', 'DEF', 'MAG', 'SPR'];
export const STAT_WORDS = { HP: 'Health', MP: 'Magic points', ATK: 'Attack', DEF: 'Defense', MAG: 'Magic', SPR: 'Spirit' };
export const ELEMENT_WORDS = ['Fire', 'Ice', 'Lightning', 'Water', 'Wind', 'Earth', 'Light', 'Dark'];
export const AILMENT_WORDS = ['Poison', 'Blind', 'Sleep', 'Silence', 'Paralyze', 'Confuse', 'Disease', 'Petrify'];
export const ERAS = [{ key: 'vision', name: 'Vision Creation Station' }, { key: '80s', name: '80s Saturday Morning' }]; // era is kept in vision_units.json only
export const DEFAULT_LB = '100000107'; // Rain 7★ "Shining Nova": a plain one-target physical LB from the game, used for blank units

export const rarityOf = k => RARITIES.find(r => r.key === k) || RARITIES[2];
export function unitId(no, rarityKey) { const r = rarityOf(rarityKey); return String(777000000 + no * 100 + r.form * 10 + r.digit); }
export function rarityKeyFromUnit(u) { // map a game unit to our rarity keys using Save Forge form tags
  if (u.ml >= 130) return 'NV+'; if (u.f === 'nv' || u.f === 'nva') return 'NV'; return String(Math.min(7, Math.max(5, u.r)));
}
// slot of a rarity inside a creation (used for DispOrder / Index numbering): 5,6,7 -> 0,1,2; NV 3; NV+ 4
export const slotOf = k => ({ '5': 0, '6': 1, '7': 2, 'NV': 3, 'NV+': 4 })[k] ?? 2;
// Rarity chain (awakening): the rarities a creation is exported at, lowest first. Only 5/6/7-star units can have one.
export function chainKeys(c) {
  // Neo Vision: NV -> NV+ (NVA). Real step: F_UNIT_CLASS_UP_MST from an NvType 1 row to an NvType 2 row (153 rows, all 3,000,000 gil + one item x300).
  if (c.rarity === 'NV+' && c.chainFrom === 'NV') return ['NV', 'NV+'];
  if (!c.chainFrom || !['6', '7'].includes(c.rarity)) return [c.rarity];
  const all = ['5', '6', '7'], a = all.indexOf(c.chainFrom), b = all.indexOf(c.rarity);
  return a >= 0 && a < b ? all.slice(a, b + 1) : [c.rarity];
}
// Stats for a lower rarity in the chain: the creation's stats scaled by the real per-rarity medians (research/rarity_stat_presets.json).
let PRESETS = null; export function setPresets(p) { PRESETS = p; }
// Level curve for a row: ExpPatternID (0W7g6YXS) and GrowthType (uk6Wh8mw) the real units with the same MaxLv and NvType use most
// (research/unit_curves.json from F_UNIT_MST; every pick has an F_UNIT_GROW_MST curve and an F_UNIT_EXP_PATTERN_MST pattern reaching that level).
export function curveFor(maxLv, nvType) {
  const m = PRESETS && PRESETS.curves && PRESETS.curves.by_maxlv_nvtype; if (!m) return null;
  return m[maxLv + ':' + nvType] || Object.entries(m).filter(([k]) => k.startsWith(maxLv + ':')).map(([, v]) => v).sort((a, b) => b.units - a.units)[0] || null;
}
export function chainStats(c, rk) {
  if (rk === c.rarity || !PRESETS) return { stats: c.stats, maxLevel: c.maxLevel || 120 };
  const hi = PRESETS.tiers[rarityOf(c.rarity).tier], lo = PRESETS.tiers[rarityOf(rk).tier], out = {};
  // NV in an NV -> NVA chain: scale by the real NV/NVA ratio of the same unit (median over the game's 153 NvType 1 -> 2 awakenings, F_UNIT_CLASS_UP_MST + F_UNIT_MST),
  // not by the NV tier median, which mixes every NV unit of every role.
  const nr = rk === 'NV' && c.rarity === 'NV+' && PRESETS.nv_to_nva;
  if (nr) { for (const s of STATS) { const v = c.stats[s]; out[s] = { max: Math.round(v.max * nr.max[s]), base: Math.round(v.base * nr.base[s]), pots: lo.stats[s].pots_median }; } return { stats: out, maxLevel: Number(lo.max_level) || 120 }; }
  for (const s of STATS) {
    const k = lo.stats[s].max_median / (hi.stats[s].max_median || 1), v = c.stats[s];
    out[s] = { max: Math.round(v.max * k), base: Math.round(v.base * k), pots: lo.stats[s].pots_median };
  }
  return { stats: out, maxLevel: Number(lo.max_level) || 80 };
}
export function presetStats(cat, rarityKey, feel = 'max_median') {
  const tier = cat.presets.tiers[rarityOf(rarityKey).tier]; const out = {};
  for (const s of STATS) { const t = tier.stats[s]; out[s] = { max: t[feel], base: Math.round(t[feel] * t.base_median / t.max_median), pots: t.pots_median }; }
  return { stats: out, maxLevel: Number(tier.max_level) || 100, count: tier.count };
}
export function blank(cat, no) {
  const p = presetStats(cat, '7');
  return { schema: 'vision-creation/1', no, createdBy: 'sinzero311', created: new Date().toISOString(), name: 'New Hero', rarity: '7',
    template: null, crossover: null, stats: p.stats, maxLevel: p.maxLevel, feel: '7:max_median',
    abilities: [], lb: { basedOn: DEFAULT_LB, name: 'Vision Strike', desc: 'Deal physical damage to one enemy' },
    resist: [0, 0, 0, 0, 0, 0, 0, 0], ailments: [0, 0, 0, 0, 0, 0, 0, 0], equip: [2, 30, 40, 50, 51, 60],
    tmr: null, stmr: null, story: '', summonLine: '', lines: { evo: '', fusion: '', affinity: '' }, chainFrom: null, prism: null,
    flags: { custom: true, era: 'vision', include_in_randomizer: true, include_in_era_lock: false },
    art: { flip: false, cutout: true, tolerance: 40, outline: true, height: 66 } };
}
export function fromKit(cat, no, u) {
  const c = blank(cat, no), rk = rarityKeyFromUnit(u);
  c.template = { id: u.id, name: u.n }; c.name = u.n + ' (Vision)'; c.rarity = rk;
  c.stats = {}; STATS.forEach((s, i) => c.stats[s] = { max: u.m[i], base: u.b[i], pots: u.p[i] });
  c.maxLevel = u.ml || 120; c.feel = 'kit';
  c.equip = [...u.eq]; c.resist = [...u.res]; c.ailments = [...u.ail];
  if (u.lb && cat.lbs[u.lb]) c.lb = { basedOn: u.lb, name: cat.lbs[u.lb][0] || 'Limit Burst', desc: cat.lbs[u.lb][1] || '' };
  const learn = cat.learn[u.line] || [];
  const want = rk === '5' ? 5 : rk === '6' ? 6 : 7; const seen = new Set();
  for (const [t, id, lv, rar] of learn) {
    if (rar && rar > want && !(rk.startsWith('NV'))) continue; const k = t + id; if (seen.has(k)) continue; seen.add(k);
    const nm = t === 'a' ? cat.abil[id] : cat.magic[id]; if (!nm) continue;
    c.abilities.push({ type: t, id, name: nm[0] || ('#' + id), desc: nm[1] || '', level: lv || 1, rar: rar || 0 });   // the kit's own unlock rarity (2EusAP6T)
  }
  c.abilities = c.abilities.slice(0, 40);
  if (u.tmr) { const [kind, id] = u.tmr.split(':'); c.tmr = tmrEntry(cat, kind === '22' ? 'materia' : 'equip', id); }
  if (u.stmr) { const [kind, id] = u.stmr.split(':'); c.stmr = tmrEntry(cat, kind === '22' ? 'materia' : 'equip', id); }
  return c;
}
export function tmrEntry(cat, kind, id) {
  const row = kind === 'materia' ? cat.materia.find(m => m[0] === id) : cat.equipment.find(e => e[0] === id);
  return row ? { kind, id, name: row[1], type: kind === 'equip' ? row[2] : 0 } : null;
}
const eqByName = (cat, names) => names.map(n => (cat.equip_types.find(e => e.name.toLowerCase() === n) || {}).id).filter(Boolean);
// Crossover kits: names, look and gear choices only. No official art is bundled; you add your own picture.
export const CROSSOVERS = [
  { key: 'duke', name: 'Duke', show: 'G.I. Joe', rarity: 'NV', feel: 'NV:max_median', equip: ['gun', 'dagger', 'throwing', 'hat', 'clothes', 'light armor', 'accessory'],
    lb: { name: 'Yo Joe!', desc: 'Deal physical damage to one enemy' }, story: 'Leader of the field team. Calm under fire.' },
  { key: 'liono', name: 'Lion-O', show: 'ThunderCats', rarity: 'NV', feel: 'NV:max_median', equip: ['sword', 'light shield', 'helm', 'light armor', 'clothes', 'accessory'],
    lb: { name: 'Sword of Omens', desc: 'Deal physical damage to one enemy' }, story: 'Lord of the ThunderCats. Sight beyond sight.' },
  { key: 'voltron', name: 'Voltron', show: 'Voltron', rarity: 'NV+', feel: 'NV+ (EX, Lv130):max_p75', equip: ['great sword', 'heavy shield', 'helm', 'heavy armor', 'accessory'],
    lb: { name: 'Blazing Sword', desc: 'Deal physical damage to one enemy' }, story: 'Five lions form one giant defender. One unit: the combine is shown in its art.' },
  { key: 'bnb', name: 'Beavis and Butt-Head', show: 'Beavis and Butt-Head', rarity: '6', feel: '6:max_median', equip: ['fist', 'throwing', 'hat', 'clothes', 'accessory'],
    lb: { name: 'Fire! Fire!', desc: 'Deal physical damage to one enemy' }, story: 'A duo unit: both of them in one picture.' }];
export function fromCrossover(cat, no, x) {
  const c = blank(cat, no); c.crossover = x.key; c.name = x.name; c.rarity = x.rarity; c.flags.era = '80s';
  const [tierKey, feel] = x.feel.split(/:(?=[^:]+$)/); const rk = RARITIES.find(r => r.tier === tierKey)?.key || x.rarity;
  const p = presetStats(cat, rk, feel); c.stats = p.stats; c.maxLevel = p.maxLevel; c.feel = rk + ':' + feel;
  c.equip = eqByName(cat, x.equip); c.lb = { basedOn: DEFAULT_LB, ...x.lb }; c.story = x.story; return c;
}
export function quickChecks(c) { // plain-English problems shown on the Finish tab
  const out = [];
  if (!c.name || !c.name.trim()) out.push([false, 'Give your unit a name.']); else out.push([true, 'Has a name: ' + c.name]);
  out.push([!!c.picture, c.picture ? 'Has a picture (battle sprite made from it).' : 'Add a picture on the Look tab.']);
  out.push([c.equip.length > 0, c.equip.length ? 'Can equip ' + c.equip.length + ' kinds of gear.' : 'Pick at least one kind of gear.']);
  out.push([!!(c.lb && c.lb.name), 'Limit Burst: ' + (c.lb && c.lb.name || 'missing')]);
  out.push([true, c.abilities.length + ' abilities and spells' + (c.abilities.some(a => a.custom && a.custom.name) ? ' (' + c.abilities.filter(a => a.custom && a.custom.name).length + ' renamed)' : '') + '.']);
  const ch = chainKeys(c); if (ch.length > 1) out.push([true, 'Awakens ' + ch.map(k => k === 'NV+' ? 'NVA' : rarityOf(k).label).join(' → ') + '.']);
  if (ch[0] === 'NV') {   // standing rule: every Neo Vision unit has a Leader Skill and an Overdrive (picked on the Skills tab)
    out.push([!!(c.ls && c.ls.from && (c.ls.name || '').trim()), c.ls && c.ls.from ? ((c.ls.name || '').trim() ? 'Leader Skill: ' + c.ls.name : 'Name your Leader Skill on the Skills tab.') : 'Pick a Leader Skill on the Skills tab (Neo Vision units need one).']);
    out.push([!!(c.od && c.od.from && (c.od.name || '').trim()), c.od && c.od.from ? ((c.od.name || '').trim() ? 'Overdrive: ' + c.od.name : 'Name your Overdrive on the Skills tab.') : 'Pick an Overdrive on the Skills tab (Neo Vision units need one).']);
  }
  const big = STATS.filter(s => c.stats[s].max > 50000); if (big.length) out.push([true, 'Very high ' + big.join(', ') + ' (allowed, no caps).']);
  return out;
}

// The one category the Vision maker adds itself to every created unit. Not a game row: each pack carries its own F_UNIT_SUB_CATEGORY_MST row and
// F_TEXT_UNIT_SUB_CATEGORY_NAME line. 770800001 is inside the Vision 77x block (ID_RANGES.md); real category ids are 10000001-90000010.
export const PLAYER_CAT = { id: '770800001', name: 'Player Created' };
