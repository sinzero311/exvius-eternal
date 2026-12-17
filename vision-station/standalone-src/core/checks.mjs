// The app's own checks on a merged pack (plain English, like the maker's report). The full box checks
// (validate_pack.py, asset_audit.py, anim_check.py, run_combined.sh) stay on the Vision Forge box. Vision Maker core.
import { parse, splitlines, pystrip, get } from './pyjson.mjs';
import { cpkNames } from './cpk.mjs';
import { txt } from './finish.mjs';
const rows = (pack, t) => pack.has('tables/engine/' + t + '.ndjson') ? splitlines(txt(pack.get('tables/engine/' + t + '.ndjson'))).filter(l => pystrip(l)).map(l => JSON.parse(l)) : [];
const ANIMS = ['idle', 'atk', 'move', 'jump', 'standby', 'magic_standby', 'magic_atk', 'limit_atk', 'dying', 'dead', 'win_before', 'win'];
const groupsOf = s => String(s || '').split(/[@&]/).map(seg => seg.split(':')).filter(p => p.length >= 2 && /^\d+$/.test(p[1])).map(p => p[1]);
const same = (a, b) => a.length === b.length && a.every((x, i) => x === b[i]);
// frag: finished export of the new units, merged: result of merge(), base: base pack, r: {errs}, ctx: {api, pool, effects}
export function checkPack({ frag, merged, base, mergeResult, api, pool, effects }) {
  const checks = [], warnings = [];
  const check = (ok, text, err) => { checks.push({ ok: !!ok, text: ok || !err ? text : text + ' (' + err + ')' }); };
  const man = parse(txt(merged.get('manifest.json')));
  check(String(get(man, 'schema', '')).startsWith('vision-pack/') && Number(get(man, 'min_loader', 0)) >= 14, 'Pack label is right and asks for Exvius Ultimate\'s Vision loader 14 or newer');
  check(!mergeResult.errs.length, 'Nothing clashes with the units, bosses and events already in your Vision Pack', mergeResult.errs.slice(0, 4).join('; '));
  // base content unchanged
  const changed = [];
  for (const [rel, b] of base) {
    if (rel === 'manifest.json' || rel.startsWith('saveforge/') || rel.startsWith('art/cpk/') || rel === 'asset_audit.json' || rel === 'validation_report.json' || rel === 'vision_units.json' || rel === 'rules/nv_vision_cards.json' || rel === 'provenance.json' || rel.startsWith('rules/vision_e')) continue;
    const m = merged.get(rel); if (!m) { changed.push('missing ' + rel); continue; }
    if (/\.(ndjson|rows\.json|lines|txt)$/.test(rel) && /^(tables\/|text\/|rules\/vision_battle_index\/)/.test(rel)) { const bt = txt(b), mt = txt(m); if (!mt.startsWith(bt)) changed.push(rel); }
    else if (!same(b, m)) changed.push(rel);
  }
  const vuB = get(parse(txt(base.get('vision_units.json'))), 'units', []), vuM = get(parse(txt(merged.get('vision_units.json'))), 'units', []);
  const key = u => JSON.stringify([...u]);
  const mset = new Set(vuM.map(key)); for (const u of vuB) if (!mset.has(key(u))) changed.push('unit ' + get(u, 'unit_id'));
  for (const f of ['art/cpk/vision_unit_art.cpk', 'art/cpk/vision_card_art.cpk', 'art/cpk/vision_monster_art.cpk']) if (base.has(f)) {
    const nm = new Set(cpkNames(merged.get(f))); for (const n of cpkNames(base.get(f))) if (!nm.has(n)) changed.push(f + ':' + n); }
  check(!changed.length, 'Every unit, boss and event already in your Vision Pack is kept exactly as it was (' + vuB.length + ' unit forms)', changed.slice(0, 4).join('; '));
  // new units
  const units = rows(frag, 'F_UNIT_MST'), ids = units.map(u => String(u['3HriTp6B'])), baseIds = new Set(vuB.map(u => String(get(u, 'unit_id'))));
  if (!units.length) { checks.push({ ok: true, text: 'No new units this time: your Vision Pack is rebuilt as it is' }); return { ok: checks.every(c => c.ok), checks, warnings }; }
  check(ids.every(i => /^777\d{6}$/.test(i)) && !ids.some(i => api.unitExists(i)) && !ids.some(i => baseIds.has(i)) && new Set(ids).size === ids.length,
    'New units use their own Vision IDs (' + ids.join(', ') + '), not used by the game or your pack');
  const names = new Set(rows(frag, 'F_TEXT_UNITS_NAME').map(r => r.key));
  const nameText = frag.has('text/F_TEXT_UNITS_NAME.ndjson') ? splitlines(txt(frag.get('text/F_TEXT_UNITS_NAME.ndjson'))).filter(l => pystrip(l)).map(l => JSON.parse(l).key) : [];
  check(ids.every(i => nameText.some(k => k.endsWith('_' + i))), 'Every new unit has its name (the summon screen needs it)');
  const lbs = new Map(rows(frag, 'F_LIMITBURST_MST').map(r => [String(r.PR2HIc71), r])), lbl = new Set(rows(frag, 'F_LIMITBURST_LV_MST').map(r => String(r.PR2HIc71)));
  check(units.every(u => String(u.PR2HIc71) === String(u['3HriTp6B']) && lbs.has(String(u.PR2HIc71)) && lbl.has(String(u.PR2HIc71))), 'Every new unit has its Limit Burst and its Limit Burst levels');
  const artMiss = []; for (const i of ids) { const need = ['unit_anime_' + i + '.png', 'unit_cgg_' + i + '.csv', 'unit_icon_' + i + '.png', 'unit_ills_' + i + '.png', ...ANIMS.map(a => 'unit_' + a + '_cgs_' + i + '.csv')];
    for (const n of need) if (!merged.has('art/unit/' + n)) artMiss.push(n); }
  check(!artMiss.length, 'Battle sprite files complete for every new unit (sheet, frame list, 12 animations, icon, picture)', artMiss.slice(0, 4).join(', '));
  const loose = [...merged.keys()].filter(k => k.startsWith('art/unit/') && !k.slice(9).includes('/')).map(k => k.slice(9)).sort();
  const inCpk = merged.has('art/cpk/vision_unit_art.cpk') ? cpkNames(merged.get('art/cpk/vision_unit_art.cpk')) : [];
  check(same(loose, inCpk), 'Sprite files packed into the game-style art file (' + inCpk.length + ' files, read back)');
  const vuF = get(parse(txt(frag.get('vision_units.json'))), 'units', []);
  check(vuF.length === ids.length && vuF.every(u => get(u, 'custom') === true), 'New units are marked as custom units (for Era Lock and Randomizer)');
  const roots = [...new Set(vuF.map(u => String(get(u, 'creation_no'))))], bannerMiss = [];
  for (const no of roots) { const bid = '777' + no.padStart(4, '0');
    for (const f of ['rules/summon/full/' + bid + '.json', 'rules/assets/banner_art/vision_banner_' + bid + '.png', 'rules/assets/banner_art/vision_banner_' + bid + '_1.png']) if (!merged.has(f)) bannerMiss.push(f); }
  check(!bannerMiss.length, 'Every new unit has its summon banner and banner pictures', bannerMiss.slice(0, 3).join(', '));
  // skill rules (port of validate_pack.py: unlocks, spells castable, skills fit rarity, traits fit)
  const acq = rows(frag, 'F_UNIT_SERIES_LV_ACQUIRE_MST'), ownM = new Map(rows(frag, 'F_MAGIC_MST').map(r => [String(r.QV1HE7Wq), r])), ownA = new Set(rows(frag, 'F_ABILITY_MST').map(r => String(r.Ga5V42LZ)));
  const PS = new Map(pool.skills.map(x => [x[0], x])), RU = pool.rules, limAll = RU.traits.limits, srcOf = new Map();
  for (const u of vuF) for (const [k, v] of (get(u, 'renamed') || new Map())) srcOf.set(String(k), String(v));
  const labelsOf = l => { const x = String(l.i6kc1jN0 || l['1Zsh27mS'] || ''), k = (l.i6kc1jN0 ? 'm' : 'a') + (srcOf.get(x) ?? x); return (PS.get(k) || [0, 0, 0, []])[3].join(' '); };
  const evoker = l => { const t = labelsOf(l); return /Evocation|evocation|Summoner/.test(t) && !/EVO MAG|Esper stat reflection/.test(t); };
  const byRoot = new Map(); for (const r of units) { const k = String(r.woghJa61); if (!byRoot.has(k)) byRoot.set(k, []); byRoot.get(k).push(r); }
  const ub = [], mb = [], rb = [], tb = [];
  for (const [root, rs] of byRoot) {
    rs.sort((a, b) => parseInt(a['9fW0TePj'], 10) - parseInt(b['9fW0TePj'], 10)); const digs = [...new Set(rs.map(r => parseInt(r['9fW0TePj'], 10)))].sort((a, b) => a - b);
    const learn = acq.filter(l => String(l.woghJa61) === root);
    for (const l of learn) { const rq = parseInt(l['2EusAP6T'] || 0, 10), lv = parseInt(l['7wV3QZ80'] || 1, 10), at = rs.filter(r => !rq || parseInt(r['9fW0TePj'], 10) >= rq);
      if (rq && !digs.includes(rq)) { ub.push('unlock rarity ' + rq + ' is not in the chain'); continue; }
      if (!at.length || lv > parseInt(at[0].aU3o2D4t, 10)) ub.push('unlock level ' + lv + ' is above the max level at that rarity'); }
    for (const r of rs) {
      const rr = parseInt(r['9fW0TePj'], 10), ml = String(r['5VtY0SIU']).split(',').map(Number), st = ['o7Ynu1XP', 'Y9H6TWnv'].map(k => parseInt(String(r[k]).split(',')[1], 10)), subs = new Set(String(r.GPUkhv72 || '').split(','));
      const magicUser = st[1] >= st[0] || subs.has('20000002') || subs.has('20000005') || learn.some(evoker);
      let pct = [0, 0, 0, 0, 0, 0], flat = [0, 0, 0, 0, 0, 0], evo = 0;
      for (const l of learn) {
        const rq = parseInt(l['2EusAP6T'] || 0, 10); if (rq && rq > rr) continue;
        const m = String(l.i6kc1jN0 || ''), a = String(l['1Zsh27mS'] || '');
        if (m) { const row = ownM.get(m) || api.magicRow(m); if (row) { const sc = parseInt(row['6X0fxsdw'], 10), need = parseInt(row['52KBR9qV'], 10); if (ml[sc - 1] < need) mb.push(r['3HriTp6B'] + ' spell ' + m + ' needs ' + RU.magic.schools[sc - 1] + ' magic level ' + need + ', the unit has ' + ml[sc - 1]); } }
        const k = m ? 'm' + (srcOf.get(m) ?? m) : 'a' + (srcOf.get(a) ?? a), ps = PS.get(k);
        if (ps && ps[9] && ps[9] > rr && !ownA.has(m || a)) rb.push(r['3HriTp6B'] + ' has ' + k + ', which real units only learn from ' + ps[9] + '★');
        if (a && ps && ps[1] === 'trait') { if (/EVO MAG|Esper stat reflection/.test(ps[3].join(' ')) && !magicUser) tb.push(r['3HriTp6B'] + ': esper boost on a unit that is not a magic or esper user');
          const v = ps[10] || {}; pct = pct.map((x, i) => x + ((v.pct || [])[i] || 0)); flat = flat.map((x, i) => x + ((v.flat || [])[i] || 0)); evo += v.evo || 0; }
      }
      const kk = String(r['5Mgpv8hJ'] || '0') !== '0' ? 'NV' : String(rr), L = limAll[kk] || limAll['7'];
      for (const [nm, val, mk] of [['stat-up %', Math.max(...pct), 'pct'], ['flat stat-up', Math.max(...flat), 'flat'], ['EVO MAG', evo, 'evo']]) {
        if (val > L[mk].max) tb.push(r['3HriTp6B'] + ': ' + nm + ' total ' + val + ' is above every real ' + kk + ' unit (max ' + L[mk].max + ')');
        else if (val > L[mk].p95 && mk !== 'evo') warnings.push(r.G4L0YIB2 + ': ' + nm + ' total ' + val + ' is high for ' + kk + ' (95% of real units have ' + L[mk].p95 + ' or less)'); }
    }
  }
  check(!ub.length, 'Skill unlocks follow the game\'s rule (rarity in the chain, level within that rarity\'s max level)', [...new Set(ub)].slice(0, 3).join('; '));
  check(!mb.length, 'Every spell can be cast (the unit\'s magic level is high enough for each spell)', mb.slice(0, 3).join('; '));
  check(!rb.length, 'Skills fit the unit\'s rarity (real units learn each one at this rarity or lower)', rb.slice(0, 3).join('; '));
  check(!tb.length, 'Passives fit the build (esper boosts only on magic or esper users, totals like real units)', tb.slice(0, 3).join('; '));
  // attack and Limit Burst effects: only effects Global units use; the banner preview plays the LB, so LB effects must be ones a real previewed LB uses
  const G = new Set(effects.global), P = new Set(effects.proven), EMPTY = new Set(effects.empty), atkBad = [], lbBad = [];
  for (const u of units) { for (const g of groupsOf(u['5A8SmwyC'])) if (g !== '99999999' && !G.has(g)) atkBad.push(u.G4L0YIB2 + ' attack effect ' + g);
    const lb = lbs.get(String(u.PR2HIc71)); if (lb) for (const g of groupsOf(lb['5A8SmwyC'])) if (g !== '99999999' && (!G.has(g) || !P.has(g) || EMPTY.has(g))) lbBad.push(u.G4L0YIB2 + ' Limit Burst effect ' + g); }
  check(!atkBad.length, 'Normal attack effects are ones real Global units use', atkBad.slice(0, 3).join('; '));
  check(!lbBad.length, 'Limit Burst effects are safe for the summon banner preview (real previewed Limit Bursts use them)', lbBad.slice(0, 3).join('; ') + (lbBad.length ? '. Pick a different Limit Burst on the Skills tab' : ''));
  return { ok: checks.every(c => c.ok), checks, warnings };
}
