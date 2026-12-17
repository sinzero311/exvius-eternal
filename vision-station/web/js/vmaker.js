// The Vision maker: role picker, categories, skill pool (Magic / Special / Traits), unlock levels, presets and auto-fill.
// Data: web/data/skillpool.json, built from the game's real tables by tools/build_skill_pool.py (sources listed there).
import * as M from './model.js';
const PLAYER = M.PLAYER_CAT;
let X = null, P = null; const SK = {};
export function setup(ctx) { X = ctx; }
export async function loadPool() {
  P = await (await fetch('data/skillpool.json')).json();
  for (const s of P.skills) SK[s[0]] = { key: s[0], k: s[1], g: s[2], e: s[3], el: s[4], n: s[5], fit: s[6], lv: s[7], rar: s[8], mr: s[9], x: s[10] };
  P.catById = {}; for (const c of P.categories) P.catById[c.id] = c;
  P.catById[PLAYER.id] = { ...(P.player_category || {}), id: PLAYER.id, name: PLAYER.name }; return P;
}
export const pool = () => P;
export const kindOfKey = key => (SK[key] || {}).k || (key[0] === 'm' ? 'magic' : 'special');
const KIND = { magic: 'Magic', special: 'Special', trait: 'Traits' }, ONE = { magic: 'Magic', special: 'Special Ability', trait: 'Trait' };
const esc = s => X.esc(s), S = () => X.S;
const isRole = id => P.roles.some(r => r.id === id);
const roleOf = c => P.roles.find(r => r.id === c.role);
const roleIx = c => P.roles.findIndex(r => r.id === c.role);
const nameOf = key => ((key[0] === 'm' ? S().cat.magic : S().cat.abil)[key.slice(1)] || ['#' + key.slice(1), '']);
const tierFor = c => c.rarity.startsWith('NV') ? 'high' : c.rarity === '5' ? 'low' : 'mid';

// ---- unlock rules (F_UNIT_SERIES_LV_ACQUIRE_MST: 2EusAP6T = rarity needed, 0 = from the start; 7wV3QZ80 = level)
export function allowedRar(c) { const d = [...new Set(M.chainKeys(c).map(k => M.rarityOf(k).digit))]; return [0, ...d.slice(1)]; }
export function maxLvFor(c, rar) {
  const keys = M.chainKeys(c), k = rar ? keys.find(x => M.rarityOf(x).digit === rar) || keys[0] : keys[0];
  const t = S().cat.presets.tiers[M.rarityOf(k).tier]; const cap = Number(t && t.max_level) || 100;
  return k === c.rarity ? Math.min(cap, Number(c.maxLevel) || cap) : cap;
}
function clampUnlock(c, a) {
  const ar = allowedRar(c), s = SK[a.type + a.id], base = M.rarityOf(M.chainKeys(c)[0]).digit;
  if (!ar.includes(a.rar || 0)) a.rar = 0;
  if (s && s.mr && (a.rar || base) < s.mr) { const up = ar.find(r => r && r >= s.mr); if (up) a.rar = up; }   // real units learn it from s.mr★: unlock it there
  if (s && s.k === 'trait' && s.x && P) {   // trait totals must stay within real units of each rarity it is active at: move the unlock up if needed
    const lim = d => (P.rules.traits.limits[String(d)] || P.rules.traits.limits['7']);
    const over = d => { const pct = [0, 0, 0, 0, 0, 0], flat = [0, 0, 0, 0, 0, 0]; let evo = 0;
      for (const b of c.abilities) { const t = SK[b.type + b.id]; if (!t || t.k !== 'trait' || !t.x || ((b.rar || base) > d)) continue; t.x.pct.forEach((x, i) => pct[i] += x); t.x.flat.forEach((x, i) => flat[i] += x); evo += t.x.evo; }
      const L = lim(d); return Math.max(...pct) > L.pct.max || Math.max(...flat) > L.flat.max || evo > L.evo.max; };
    const digs = ar.filter(Boolean); let k = 0;
    while (over(a.rar || base) && k < digs.length) { const nx = digs.find(d => d > (a.rar || base)); if (!nx) break; a.rar = nx; k++; }
  }
  a.level = Math.max(1, Math.min(maxLvFor(c, a.rar || 0), Math.round(Number(a.level) || 1)));
}
function newEntry(c, key) {
  const s = SK[key] || {}, t = c.fill ? c.fill.tier : tierFor(c), nm = nameOf(key);
  const a = { type: key[0], id: key.slice(1), name: nm[0], desc: nm[1], level: (s.lv && (s.lv[t] || s.lv.mid || s.lv.high || s.lv.low)) || 1, rar: (s.rar && s.rar[t]) || 0 };
  a.trait = s.k === 'trait'; clampUnlock(c, a); return a;
}
// ---- build rules from the real data (skillpool.json "rules"): rarity floors, castable magic, traits that fit the build
const limKey = c => c.rarity.startsWith('NV') ? 'NV' : String(M.rarityOf(c.rarity).digit);
const topDig = c => M.rarityOf(c.rarity).digit;
const SCH = () => P.rules.magic.schools;
export function magicCap(c) { const k = String(M.rarityOf(M.chainKeys(c)[0]).digit); return (P.rules.magic.aff_caps[k] || P.rules.magic.aff_caps['7']).max; }
export function magicNeed(c) { const need = [0, 0, 0, 0]; for (const a of c.abilities) { const s = SK[a.type + a.id]; if (s && s.k === 'magic' && s.x) need[s.x[0] - 1] = Math.max(need[s.x[0] - 1], s.x[1]); } return need; }
function stat(c, k) { const v = c.stats && c.stats[k]; return v ? Number(v.max) || 0 : 0; }
const ESPER_BOOST = /EVO MAG|Esper stat reflection/, EVOKER = /Evocation|evocation|Summoner/;
// Creator rule (stricter than the game data): esper boosts only on a magic or esper user
export function magicUser(c) { return stat(c, 'MAG') >= stat(c, 'ATK') || (c.categories || []).some(x => ['20000002', '20000005'].includes(x)) ||
  c.abilities.some(a => { const s = SK[a.type + a.id]; return s && !ESPER_BOOST.test((s.e || []).join(' ')) && EVOKER.test((s.e || []).join(' ')); }); }
export function traitTotals(c, extra) {
  const t = { pct: 0, flat: 0, evo: 0, n: 0 }, pct = [0, 0, 0, 0, 0, 0], flat = [0, 0, 0, 0, 0, 0];
  for (const key of c.abilities.map(a => a.type + a.id).concat(extra ? [extra] : [])) { const s = SK[key]; if (!s || s.k !== 'trait') continue; t.n++;
    const v = s.x; if (!v) continue; v.pct.forEach((x, i) => pct[i] += x); v.flat.forEach((x, i) => flat[i] += x); t.evo += v.evo; }
  t.pct = Math.max(...pct); t.flat = Math.max(...flat); return t;
}
const LIMN = { pct: 'stat boost %', flat: 'flat stat boost', evo: 'EVO MAG' };
// null = fits; otherwise the plain-English reason it can't go on this unit
export function why(c, key, ignoreSelf) {
  const s = SK[key]; if (!s) return null;
  if (s.mr > topDig(c)) return 'Real units only learn this from ' + s.mr + '★; this unit is ' + M.rarityOf(c.rarity).label + '.';
  if (s.k === 'magic' && s.x) { const cap = magicCap(c)[s.x[0] - 1]; if (s.x[1] > cap) return 'Needs ' + SCH()[s.x[0] - 1] + ' magic level ' + s.x[1] + '; real ' + M.rarityOf(M.chainKeys(c)[0]).label + ' units go up to ' + cap + '.'; }
  if (s.k === 'trait') {
    if (ESPER_BOOST.test((s.e || []).join(' ')) && !magicUser(c)) return 'EVO MAG and other esper boosts only go on a magic or esper user (MAG at least ATK, a Mage or Healer category, or an evocation skill). Creator rule.';
    const L = P.rules.traits.limits[limKey(c)] || P.rules.traits.limits['7'], has = c.abilities.some(a => a.type + a.id === key);
    const t = traitTotals(c, has || ignoreSelf ? null : key);
    for (const k of ['pct', 'flat', 'evo']) if (t[k] > L[k].max) return 'Total ' + LIMN[k] + ' would be ' + t[k] + (k === 'pct' ? '%' : '') + ', above every real ' + limKey(c) + (limKey(c) === 'NV' ? '' : '★') + ' unit (max ' + L[k].max + ').';
  }
  return null;
}
export function problems(c) {
  const out = [], L = P.rules.traits.limits[limKey(c)] || P.rules.traits.limits['7'];
  c.abilities.forEach((a, i) => { const w = why(c, a.type + a.id, true); if (w) out.push({ i, name: (a.custom && a.custom.name) || a.name, why: w, block: true }); });
  const t = traitTotals(c);
  for (const k of ['pct', 'flat']) if (t[k] > L[k].p95 && t[k] <= L[k].max) out.push({ i: -1, name: 'Traits', why: 'Total ' + LIMN[k] + ' ' + t[k] + ' is high: 95% of real ' + limKey(c) + ' units have ' + L[k].p95 + ' or less.', block: false });
  if (t.n > L.traits.p95) out.push({ i: -1, name: 'Traits', why: t.n + ' traits is more than 95% of real ' + limKey(c) + ' units have (' + L.traits.p95 + ').', block: false });
  return out;
}
function fitMagic(c) {   // raise each school's magic level just enough for the chosen spells (never above the real cap)
  const need = magicNeed(c), cap = magicCap(c);
  c.magicLevel = (c.magicLevel || [0, 0, 0, 0]).map((v, i) => Math.min(Math.max(v, need[i]), Math.max(cap[i], v)));
}
// ---- trust rewards: every unit gets a real TMR (and STMR at 7★/NV), copied as its own 776 item
export function trustSuggest(c, w) { const L = P.tmrs[(w === 'stmr' ? 's:' : 't:') + (c.role || 'any')] || P.tmrs[(w === 'stmr' ? 's:' : 't:') + 'any'] || []; return L; }
function ensureTrust(c) {
  for (const w of ['tmr', 'stmr']) {
    if (c[w]) continue; if (w === 'stmr' && topDig(c) !== 7) continue;
    const L = trustSuggest(c, w); for (let k = 0; k < L.length; k++) { const [kind, id] = L[(c.no * 7 + k) % L.length].split(':'); const e = M.tmrEntry(S().cat, kind === '22' ? 'materia' : 'equip', id); if (e) { c[w] = e; c[w].auto = true; break; } }
  }
}
// ---- keep the creation's role / category fields in step (stored in the creation and in vision_units.json)
export function ensure(c) {
  if (!P || !c) return c;
  if (!Array.isArray(c.categories)) { const t = c.template && P.unit_cats[c.template.id]; c.categories = t ? t[0].split(',').filter(id => P.catById[id]) : []; }
  if (c.role === undefined) c.role = c.categories.find(isRole) || null;
  if (!c.fill) c.fill = { mode: 'pick', tier: tierFor(c), seed: 1 };
  for (const a of c.abilities) { if (a.rar === undefined) a.rar = 0; a.trait = kindOfKey(a.type + a.id) === 'trait'; clampUnlock(c, a); }
  sync(c);
  if (!Array.isArray(c.magicLevel)) { const t = c.template && P.unit_cats[c.template.id]; c.magicLevel = t ? t[2].split(',').map(Number) : [0, 0, 0, 0]; }
  if (c.rulesV !== 2) {   // first open under the build rules: take out skills that don't fit (said in the Skills tab)
    c.rulesRemoved = []; for (let i = c.abilities.length - 1; i >= 0; i--) { const a = c.abilities[i], w = why(c, a.type + a.id, true); if (w) { c.rulesRemoved.unshift({ name: (a.custom && a.custom.name) || a.name, why: w }); c.abilities.splice(i, 1); } }
    c.rulesV = 2;
  }
  fitMagic(c); ensureTrust(c); return c;
}
function sync(c) {
  c.categories = [...new Set([...c.categories, PLAYER.id].filter(id => P.catById[id]))].sort((a, b) => Number(a) - Number(b));   // every created unit is Player Created
  if (c.role && !c.categories.includes(c.role)) c.role = c.categories.find(isRole) || null;
  c.vecRoles = [...new Set(c.categories.filter(isRole).sort((a, b) => (a === c.role ? -1 : b === c.role ? 1 : 0)).map(id => P.roles.find(r => r.id === id).vec_role))];
  c.categoryNames = c.categories.map(id => P.catById[id].name); c.roleName = (roleOf(c) || {}).name || null;
}
// ---- Skills tab
export function skillsTab(lbHtml) { const c = S().c; ensure(c); return roleWin(c) + catWin(c) + fillWin(c) + listWin(c) + lbHtml; }
function roleWin(c) {
  const r = roleOf(c);
  return '<div class="win"><h3 class="o">Role</h3><div class="vgrid">' + P.roles.map(x => '<button class="chip f' + (c.role === x.id ? ' on' : '') + '" data-act="vrole" data-v="' + x.id + '">' + esc(x.name) + '</button>').join('') + '</div>' +
    '<p class="note">' + (r ? 'Skills that real ' + esc(r.name) + ' units learn most often are listed first.' : 'Pick a role and the skills that suit it are listed first.') + ' These are the game\'s own role names.</p>' +
    (r ? '<div class="sect o">Also Plays As</div><div class="vgrid">' + P.roles.filter(x => x.id !== c.role).map(x => '<button class="chip f' + (c.categories.includes(x.id) ? ' on' : '') + '" data-act="vrole2" data-v="' + x.id + '">' + esc(x.name) + '</button>').join('') + '</div>' +
      '<p class="note">Real units can have more than one role (the game lists every role as a category, main role first). Tap to add or take away extra roles.</p>' : '') + '</div>';
}
function catWin(c) {
  const ids = [PLAYER.id, ...c.categories.filter(id => id !== PLAYER.id)];
  return '<div class="win"><h3 class="o">Categories (' + ids.length + ')</h3><div>' + ids.map(id => '<span class="tag' + (id === PLAYER.id ? ' gold' : '') + '">' + esc(P.catById[id].name) + '</span>').join('') + '</div>' +
    '<button class="btn wide f" data-act="vcats" style="margin-top:8px">Choose Categories</button><p class="note">Every unit you make is "Player Created". Add the game\'s own tags too: element, role, series and group. Some quest challenges check them.</p></div>';
}
function fillWin(c) {
  const f = c.fill, r = roleOf(c), pr = r && P.presets[r.id + ':' + f.tier];
  const modes = [['pick', 'Pick Myself'], ['preset', 'Role Preset'], ['auto', 'Auto-fill']];
  let body = '<div class="vrow3">' + modes.map(([k, l]) => '<button class="chip f' + (f.mode === k ? ' on' : '') + '" data-act="vmode" data-v="' + k + '">' + l + '</button>').join('') + '</div>';
  if (f.mode !== 'pick') {
    body += '<div class="vrow3" style="margin-top:8px">' + ['low', 'mid', 'high'].map(t => '<button class="chip f' + (f.tier === t ? ' on' : '') + '" data-act="vtier" data-v="' + t + '">' + t[0].toUpperCase() + t.slice(1) + '</button>').join('') + '</div>';
    if (!r) body += '<p class="note gold">Pick a role first.</p>';
    else if (f.mode === 'preset') body += '<button class="btn wide f" data-act="vpreset" style="margin-top:8px">Use ' + esc(r.name) + ' · ' + P.tiers[f.tier].split(' ')[0] + ' Preset</button>' +
      '<p class="note"><span class="tag">Creator preset</span> The skills real ' + esc(r.name) + ' units of this tier (' + P.tiers[f.tier].replace(/^\w+ /, '') + ', ' + (pr ? pr.units : 0) + ' units) learn most often, spread over effect types. How many of each is the Vision maker\'s choice.</p>';
    else body += '<div class="row" style="margin-top:8px"><button class="btn f grow" data-act="vauto">Auto-fill</button><button class="btn f" data-act="vreroll">Re-roll</button></div>' +
      '<p class="note"><span class="tag">Creator preset</span> A random mix drawn from what real ' + esc(r.name) + ' units of this tier learn. Re-roll for another mix.</p>';
  } else body += '<p class="note">Add skills one at a time below.</p>';
  if (S().vundo) body += '<button class="btn small f" data-act="vundo" style="margin-top:6px">Undo Fill</button>';
  return '<div class="win"><h3 class="o">How to Fill Skills</h3>' + body + '<p class="note">Everything stays editable after a preset or auto-fill.</p></div>';
}
function listWin(c) {
  const kind = S().vkind || 'special', ar = allowedRar(c);
  const tabs = '<div class="vrow3">' + Object.entries(KIND).map(([k, l]) => '<button class="chip f' + (kind === k ? ' on' : '') + '" data-act="vkind" data-v="' + k + '">' + l + ' (' + c.abilities.filter(a => kindOfKey(a.type + a.id) === k).length + ')</button>').join('') + '</div>';
  const rows = c.abilities.map((a, i) => [a, i]).filter(([a]) => kindOfKey(a.type + a.id) === kind).map(([a, i]) => {
    const cn = a.custom && a.custom.name, s = SK[a.type + a.id] || {};
    const learned = (a.rar ? M.rarityOf(M.chainKeys(c).find(k => M.rarityOf(k).digit === a.rar) || c.rarity).label : 'From the start');
    return '<div class="ab vab"><div class="row"><span class="t o">' + esc(cn || a.name) + (cn ? ' <span class="tag">Renamed</span>' : '') + '<span class="d">' + esc((cn && a.custom.desc) || a.desc) + '</span>' +
      (s.e ? '<span class="vtags">' + s.e.slice(0, 2).map(x => '<span class="tag">' + esc(x) + '</span>').join('') + (s.el || []).map(e => '<span class="tag">' + M.ELEMENT_WORDS[e] + '</span>').join('') + '</span>' : '') + '</span>' +
      '<button class="btn small f" data-act="abren" data-i="' + i + '">Rename</button><button class="btn small red f" data-act="abdel" data-i="' + i + '">✕</button></div>' +
      '<div class="row vul"><span class="lv">Learned:</span><button class="chip f' + (ar.length > 1 ? '' : ' off') + '" data-act="vrar" data-i="' + i + '">' + learned + '</button><span class="grow"></span><span class="lv">Lv</span>' +
      '<button class="btn small f" data-act="vlv" data-i="' + i + '" data-d="-10">−10</button><button class="btn small f" data-act="vlv" data-i="' + i + '" data-d="-1">−</button><span class="val o">' + a.level + '</span>' +
      '<button class="btn small f" data-act="vlv" data-i="' + i + '" data-d="1">+</button><button class="btn small f" data-act="vlv" data-i="' + i + '" data-d="10">+10</button></div></div>';
  }).join('');
  const pr = problems(c), need = magicNeed(c), cap = magicCap(c);
  const probs = (pr.length ? '<div class="sect o red">Needs a look</div>' + pr.map(x => '<div class="row"><p class="note ' + (x.block ? 'red' : 'gold') + ' grow">' + esc(x.name) + ': ' + esc(x.why) + '</p>' + (x.i >= 0 ? '<button class="btn small red f" data-act="abdel" data-i="' + x.i + '">Remove</button>' : '') + '</div>').join('') : '') +
    ((c.rulesRemoved || []).length ? '<p class="note">Taken out because they don\'t fit this unit: ' + c.rulesRemoved.map(x => esc(x.name) + ' (' + esc(x.why) + ')').join('; ') + '</p>' : '');
  const mlv = kind === 'magic' ? '<div class="sect o">Magic Levels</div><div class="vml">' + SCH().map((nm, i) => '<div class="cell"><span class="o">' + nm + '</span><span class="val o">' + (c.magicLevel[i] || '—') + '</span><div class="row">' +
    '<button class="btn small f" data-act="vml" data-s="' + i + '" data-d="-1">−</button><button class="btn small f" data-act="vml" data-s="' + i + '" data-d="1">+</button></div></div>').join('') + '</div>' +
    '<p class="note">A spell needs its school\'s level at or above the spell level (Fire 1, Fira 3, Firaga 6). Levels rise on their own when you add a spell; real ' + M.rarityOf(M.chainKeys(c)[0]).label + ' units go up to ' + cap.join(' / ') + '.</p>' : '';
  return '<div class="win"><h3 class="o">Skills (' + c.abilities.length + ')</h3>' + probs + tabs + mlv + (rows || '<p class="note">No ' + KIND[kind] + ' yet.</p>') +
    '<button class="btn wide f" data-act="vbrowse" style="margin-top:8px">Add ' + ONE[kind] + '</button><button class="btn wide small f" data-act="vsearch" style="margin-top:6px">Search by Name Instead</button>' +
    '<p class="note">' + (kind === 'trait' ? 'Traits are passive abilities. Each one unlocks at the rarity and level you set, the same way the game unlocks them for real units.' : 'Each skill unlocks at the rarity and level you set.') + ' Every pick is a real game skill, so it already works in battle.</p></div>';
}
// ---- browse overlay: type → element → pick (search stays a secondary button)
function score(c, s) { const ri = roleIx(c), f = ri >= 0 ? Math.min(s.fit[ri], 8) : 1; return s.n > 0 ? Math.log(1 + s.n) * (0.4 + f) : -1; }
function browse() {
  const c = S().c, b = S().vb, r = roleOf(c), groups = b.kind === 'trait' ? P.trait_groups : P.active_groups;
  const all = Object.values(SK).filter(s => s.k === b.kind); let html;
  if (!b.group) {
    const fit = g => r ? (r.group_fit[g] || 0) : 0, cnt = g => all.filter(s => s.g[0] === g && !why(c, s.key)).length;
    const gs = groups.filter(cnt).sort((x, y) => fit(y) - fit(x) || cnt(y) - cnt(x));
    html = '<h3 class="o">Add ' + ONE[b.kind] + '</h3><p class="note">Step 1 of 2: what should it do?</p>' + gs.map(g => '<button class="li f" data-act="vgroup" data-v="' + g + '"><span class="t o">' + esc(P.groups[g]) +
      '<span class="d">' + cnt(g) + ' skills' + (r && fit(g) >= 1.3 ? ' · <span class="gold">Suits ' + esc(r.name) + '</span>' : '') + '</span></span></button>').join('');
  } else {
    let list = all.filter(s => s.g[0] === b.group); const before = list.length; list = list.filter(s => c.abilities.some(a => a.type + a.id === s.key) || !why(c, s.key)); const hidden = before - list.length; const els = new Set(list.flatMap(s => s.el));
    if (b.el === 'none') list = list.filter(s => !s.el.length); else if (b.el !== 'all') list = list.filter(s => s.el.includes(Number(b.el)));
    list.sort((x, y) => score(c, y) - score(c, x)); const have = new Set(c.abilities.map(a => a.type + a.id));
    const chip = (v, l, img) => '<button class="chip f' + (String(b.el) === String(v) ? ' on' : '') + '" data-act="vel" data-v="' + v + '">' + (img ? '<img src="' + X.UI + img + '" style="height:26px;vertical-align:middle"> ' : '') + l + '</button>';
    html = '<h3 class="o">' + esc(P.groups[b.group]) + '</h3><p class="note">Step 2 of 2: element, then tap to add. ' + (r ? 'Best fits for ' + esc(r.name) + ' first.' : 'Most used first.') + (hidden ? ' ' + hidden + ' hidden because they don\'t fit this unit\'s rarity or build.' : '') + '</p>' +
      '<div class="vels">' + chip('all', 'All') + chip('none', 'No element') + M.ELEMENT_WORDS.map((w, i) => els.has(i) ? chip(i, w, 'att' + (i + 1) + '.png') : '').join('') + '</div>' +
      list.slice(0, b.n).map(s => { const nm = nameOf(s.key), on = have.has(s.key), ri = roleIx(c);
        return '<button class="li f' + (on ? ' sel' : '') + '" data-act="vadd" data-k="' + s.key + '"><span class="t o">' + esc(nm[0]) + (on ? ' <span class="tag">Added</span>' : '') + '<span class="d">' + esc(nm[1]) + '</span>' +
          '<span class="vtags"><span class="tag">' + esc(s.e[0] || '') + '</span>' + (ri >= 0 && s.n > 0 && s.fit[ri] >= 1.5 ? '<span class="tag gold">Suits ' + esc(r.name) + '</span>' : '') + (s.n ? '<span class="tag">' + s.n + ' real units</span>' : '') + '</span></span></button>'; }).join('') +
      (list.length > b.n ? '<button class="btn wide f" data-act="vmore">Show More (' + (list.length - b.n) + ' left)</button>' : '') + (list.length ? '' : '<p class="note">Nothing here for that element.</p>') +
      '<button class="btn wide f" data-act="vgroup" data-v="" style="margin-top:8px">Back to Types</button>';
  }
  reopen('<div class="win" style="margin:0">' + html + '<button class="btn wide f" data-act="close" style="margin-top:8px">Done</button></div>');
}
function reopen(html, keep) {
  const sc = document.querySelector('#ov .scroll'), top = keep && sc ? sc.scrollTop : 0, foc = document.activeElement && document.activeElement.dataset ? [document.activeElement.dataset.act, document.activeElement.dataset.v || document.activeElement.dataset.k] : null;
  X.openOv(html); const sc2 = document.querySelector('#ov .scroll'); if (sc2) sc2.scrollTop = top;
  if (keep && foc) { const el = [...document.querySelectorAll('#ov .f')].find(e => e.dataset.act === foc[0] && (e.dataset.v || e.dataset.k) === foc[1]); if (el) el.focus({ preventScroll: true }); }
}
const CAT_GROUPS = { 'Element': 'Elements', 'Role': 'Roles', 'Series': 'Game series', 'Group and event': 'Groups and events', 'Clash of Wills': 'Clash of Wills' };
let catQ = '';
function catChip(c, x) {
  return '<button class="chip f' + (c.categories.includes(x.id) ? ' on' : '') + '" data-act="vcat" data-v="' + x.id + '" data-n="' + esc(x.name.toLowerCase()) + '">' + esc(x.name) + (x.units ? ' <span class="cn">' + x.units + '</span>' : '') + '</button>';
}
function catOv(keep) {
  const c = S().c, groups = [...new Set(P.categories.map(x => x.group))], picked = c.categories.filter(id => id !== PLAYER.id);
  reopen('<div class="win" style="margin:0"><h3 class="o">Choose Categories</h3>' +
    '<p class="note">Tap to add or remove. These are all ' + P.categories.length + ' of the game\'s own unit categories, with their English names. The small number is how many real units have it.</p>' +
    '<input class="search f" id="cq" placeholder="Search categories (try FFVII or Fire)" value="' + esc(catQ) + '" autocomplete="off">' +
    '<div class="sect o">Picked (' + (picked.length + 1) + ')</div><div class="vcats"><button class="chip f on" data-act="vcatlock" data-v="' + PLAYER.id + '">' + esc(PLAYER.name) + ' <span class="cn">always on</span></button>' +
    picked.map(id => catChip(c, P.catById[id])).join('') + '</div>' +
    groups.map(g => '<div class="cgrp" data-g="' + esc(g) + '"><div class="sect o">' + esc(CAT_GROUPS[g] || g) + ' (' + P.categories.filter(x => x.group === g).length + ')</div><div class="vcats">' + P.categories.filter(x => x.group === g).map(x => catChip(c, x)).join('') + '</div></div>').join('') +
    '<p class="note" id="cnone" style="display:none">Nothing matches. Try a shorter word.</p>' +
    '<button class="btn wide f" data-act="close" style="margin-top:10px">Done</button></div>', keep);
  catFilter(catQ);
}
export function catFilter(q) {
  catQ = String(q || ''); const w = catQ.trim().toLowerCase(); let shown = 0;
  document.querySelectorAll('#ov .cgrp').forEach(g => { let n = 0; g.querySelectorAll('.chip').forEach(b => { const ok = !w || (b.dataset.n || '').includes(w); b.style.display = ok ? '' : 'none'; if (ok) n++; }); g.style.display = n ? '' : 'none'; shown += n; });
  const none = document.getElementById('cnone'); if (none) none.style.display = shown ? 'none' : '';
}
// ---- presets and auto-fill
const SIZE = { low: { special: 4, trait: 4 }, mid: { special: 6, trait: 6 }, high: { special: 8, trait: 8 } };   // creator preset sizes (editorial)
const MAGIC = { '20000002': { low: 3, mid: 5, high: 6 }, '20000005': { low: 3, mid: 5, high: 6 }, '20000006': { low: 1, mid: 2, high: 2 } };
function rng(seed) { let a = seed >>> 0; return () => { a = (a + 0x6D2B79F5) >>> 0; let t = a; t = Math.imul(t ^ (t >>> 15), t | 1); t ^= t + Math.imul(t ^ (t >>> 7), t | 61); return ((t ^ (t >>> 14)) >>> 0) / 4294967296; }; }
export function makeSet(c, random, seed) {
  const t = c.fill.tier, pr = P.presets[c.role + ':' + t], mid = P.presets[c.role + ':mid'], rnd = rng(seed || 1), out = [], tmp = { ...c, abilities: [] };
  if (!pr) return out;
  for (const kind of ['magic', 'special', 'trait']) {
    const want = kind === 'magic' ? ((MAGIC[c.role] || {})[t] || 0) : Math.max(SIZE[t][kind], pr.median_counts[kind] || 0);
    const seen = new Set(), list = [];
    for (const x of [...pr.ranked[kind], ...((mid && mid !== pr) ? mid.ranked[kind] : [])]) if (!seen.has(x[0]) && SK[x[0]]) { seen.add(x[0]); list.push(x); }
    const cap = Math.max(1, Math.ceil(want / 2)), per = {}, got = [];
    const ok = x => (per[SK[x[0]].g[0]] || 0) < cap && !why(tmp, x[0]);
    const take = x => { got.push(x[0]); per[SK[x[0]].g[0]] = (per[SK[x[0]].g[0]] || 0) + 1; tmp.abilities.push({ type: x[0][0], id: x[0].slice(1) }); };
    if (!random) { for (const x of list) { if (got.length >= want) break; if (ok(x)) take(x); } }
    else { let pool = list.slice(0, 120); while (got.length < want && pool.length) { const ws = pool.map(x => ok(x) ? Math.pow(x[1], 0.6) : 0), tot = ws.reduce((p, q) => p + q, 0); if (!tot) break;
      let v = rnd() * tot, k = 0; while (k < ws.length - 1 && (v -= ws[k]) > 0) k++; take(pool[k]); pool.splice(k, 1); } }
    out.push(...got);
  }
  return out.slice(0, 40).map(key => newEntry(c, key));
}
function fill(random) {
  const c = S().c; if (!c.role) { X.toast('Pick a role first.'); return; }
  const set = makeSet(c, random, c.fill.seed); if (!set.length) { X.toast('No real units of that role and tier to learn from.'); return; }
  S().vundo = JSON.parse(JSON.stringify(c.abilities)); c.abilities = set; fitMagic(c); X.sound('ok');
  X.toast('Filled ' + set.length + ' skills (' + (random ? 'auto-fill' : 'creator preset') + '). Edit anything you like.'); X.render();
}
export const acts = {
  vrole: e => { const c = S().c, v = e.dataset.v; if (c.role) c.categories = c.categories.filter(x => x !== c.role); if (c.role === v) c.role = null; else { c.role = v; c.categories.push(v); } sync(c); X.sound('pick'); X.render(); },
  vrole2: e => { const c = S().c, v = e.dataset.v; if (!c.role || v === c.role) return; const i = c.categories.indexOf(v); if (i >= 0) c.categories.splice(i, 1); else c.categories.push(v); sync(c); X.sound('pick'); X.render(); },
  vcats: () => { X.sound('open'); catQ = ''; catOv(false); },
  vcatlock: () => { X.sound('no'); X.toast('Every unit you make is Player Created, so this one stays on.'); },
  vcat: e => { const c = S().c, v = e.dataset.v, i = c.categories.indexOf(v); if (i >= 0) c.categories.splice(i, 1); else { c.categories.push(v); if (!c.role && isRole(v)) c.role = v; } sync(c); X.sound('pick'); catOv(true); },
  vmode: e => { S().c.fill.mode = e.dataset.v; X.sound('pick'); X.render(); },
  vtier: e => { S().c.fill.tier = e.dataset.v; X.sound('pick'); X.render(); },
  vpreset: () => fill(false),
  vauto: () => fill(true),
  vreroll: () => { S().c.fill.seed = (S().c.fill.seed || 1) + 1; fill(true); },
  vundo: () => { if (S().vundo) { S().c.abilities = S().vundo; S().vundo = null; X.sound('no'); X.render(); } },
  vkind: e => { S().vkind = e.dataset.v; X.sound('pick'); X.render(); },
  vrar: e => { const c = S().c, a = c.abilities[Number(e.dataset.i)], ar = allowedRar(c); a.rar = ar[(ar.indexOf(a.rar || 0) + 1) % ar.length]; clampUnlock(c, a); X.sound('pick'); X.render(); },
  vlv: e => { const c = S().c, a = c.abilities[Number(e.dataset.i)]; a.level = (Number(a.level) || 1) + Number(e.dataset.d); clampUnlock(c, a); X.sound('move'); X.render(); },
  vbrowse: () => { S().vb = { kind: S().vkind || 'special', group: null, el: 'all', n: 40 }; X.sound('open'); browse(); },
  vgroup: e => { S().vb.group = e.dataset.v || null; S().vb.el = 'all'; S().vb.n = 40; X.sound('pick'); browse(); },
  vel: e => { S().vb.el = e.dataset.v; S().vb.n = 40; X.sound('pick'); browse(); },
  vmore: () => { S().vb.n += 40; X.sound('pick'); const sc = document.querySelector('#ov .scroll'), t = sc ? sc.scrollTop : 0; browse(); const s2 = document.querySelector('#ov .scroll'); if (s2) s2.scrollTop = t; },
  vadd: e => { const c = S().c, k = e.dataset.k, i = c.abilities.findIndex(a => a.type + a.id === k);
    if (i >= 0) { c.abilities.splice(i, 1); X.sound('no'); } else { if (c.abilities.length >= 40) { X.toast('That\'s the most a unit can have (40).'); return; } const w = why(c, k); if (w) { X.toast(esc(w), 4000); X.sound('no'); return; }
      const before = (c.magicLevel || []).slice(); c.abilities.push(newEntry(c, k)); fitMagic(c); const up = c.magicLevel.findIndex((v, j) => v > (before[j] || 0)); if (up >= 0) X.toast(SCH()[up] + ' magic level raised to ' + c.magicLevel[up] + ' so they can cast it.'); X.sound('ok'); }
    const sc = document.querySelector('#ov .scroll'), t = sc ? sc.scrollTop : 0; browse(); const s2 = document.querySelector('#ov .scroll'); if (s2) s2.scrollTop = t;
    const el = document.querySelector('#ov [data-k="' + k + '"]'); if (el) el.focus({ preventScroll: true }); },
  vml: e => { const c = S().c, i = Number(e.dataset.s), need = magicNeed(c)[i], cap = magicCap(c)[i]; const v = (c.magicLevel[i] || 0) + Number(e.dataset.d);
    if (v < need) { X.toast('A chosen spell needs ' + SCH()[i] + ' level ' + need + '.'); return; } if (v > cap) { X.toast('Real units of this rarity go up to ' + cap + '.'); return; }
    c.magicLevel[i] = Math.max(0, v); X.sound('move'); X.render(); },
  vsearch: () => { S().skKind = S().vkind || 'special'; X.searchOv('ab'); },
};
export function addFromSearch(c, k, id) { const w = why(c, k + id); if (w) return { error: w }; const a = newEntry(c, k + id); c.abilities.push(a); fitMagic(c); return { added: a }; }
