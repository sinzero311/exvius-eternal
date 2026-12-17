// Port of combined/merge_packs.py: every source pack goes into ONE vision-pack (the game's loader keeps a single pack.zip).
// sources: [{name, pack: Map rel->bytes, override: bool, file, sha256}]  -> {pack, errs, notes, summary}. Vision Maker core.
import { parse, dumps, eq, splitlines, pystrip, get } from './pyjson.mjs';
import { buildCpk } from './cpk.mjs';
import { writeSaveforge, txt } from './finish.mjs';
import { MIN_LOADER } from './consts.mjs';
const te = new TextEncoder();
const LINE = /^(tables\/(engine|client|client_enc)\/|text\/|rules\/vision_battle_index\/)/;
const isLine = rel => LINE.test(rel) && ['.ndjson', '.rows.json', '.lines', '.txt'].some(e => rel.endsWith(e));
const JSONS = new Set(['manifest.json', 'vision_units.json', 'rules/nv_vision_cards.json', 'rules/vision_encounters.json', 'rules/vision_event_archive.json',
  'rules/vision_event_art.json', 'provenance.json', 'saveforge/vision_catalog.json', 'asset_audit.json', 'validation_report.json']);
const DERIVED = rel => rel.startsWith('art/cpk/') || rel.startsWith('saveforge/');
const cmp = (a, b) => (a < b ? -1 : a > b ? 1 : 0);
const same = (a, b) => a.length === b.length && a.every((x, i) => x === b[i]);
const J1 = (v) => te.encode(dumps(v, { indent: 1, ensureAscii: false }));
export function merge(sources, opts = {}) {
  const pk = new Map(), lines = new Map(), files = new Map(), owner = new Map(), js = new Map(), errs = [], notes = [];
  for (const { name, pack, override: ov } of sources) {
    for (const [rel, b] of pack) {
      if (JSONS.has(rel)) { if (!js.has(rel)) js.set(rel, []); js.get(rel).push([name, parse(txt(b))]); continue; }
      if (DERIVED(rel)) continue;
      if (isLine(rel)) { if (!lines.has(rel)) lines.set(rel, new Map()); const L = lines.get(rel);
        for (const l of splitlines(txt(b))) if (pystrip(l) && !L.has(l)) L.set(l, name); continue; }
      if (files.has(rel) && !same(files.get(rel), b)) {
        if (ov) notes.push(name + ' replaces ' + rel + ' from ' + owner.get(rel));
        else if (sources.some(s => s.name === owner.get(rel) && s.override)) continue;
        else { errs.push('file conflict ' + rel + ': ' + owner.get(rel) + ' vs ' + name); continue; }
      }
      files.set(rel, b); owner.set(rel, name);
    }
  }
  for (const [rel, L] of lines) {
    const seen = new Map();
    for (const [l, nm] of L) {
      let k;
      if (rel.endsWith('.txt')) k = l.split('^')[0]; else if (rel.endsWith('.lines')) continue;
      else { const o = parse(l); k = rel.startsWith('text/') ? get(o, 'key', null) : null; }
      if (k === null || k === undefined) continue;
      if (seen.has(k) && seen.get(k)[0] !== l) errs.push('line conflict ' + rel + ' key ' + k + ': ' + seen.get(k)[1] + ' vs ' + nm);
      if (!seen.has(k)) seen.set(k, [l, nm]);
    }
  }
  for (const rel of [...lines.keys()].sort(cmp)) pk.set(rel, te.encode([...lines.get(rel).keys()].map(l => l + '\n').join('')));
  for (const rel of [...files.keys()].sort(cmp)) pk.set(rel, files.get(rel));
  for (const [folder, cpk] of [['art/visioncard', 'vision_card_art.cpk'], ['art/unit', 'vision_unit_art.cpk'], ['art/monster', 'vision_monster_art.cpk']]) {
    const art = [...pk.keys()].filter(k => k.startsWith(folder + '/') && !k.slice(folder.length + 1).includes('/')).sort(cmp).map(k => [k.slice(folder.length + 1), pk.get(k)]);
    if (art.length) pk.set('art/cpk/' + cpk, buildCpk(art));
  }
  const J = rel => js.get(rel) || [];
  let vu = null;
  for (const [nm, o] of J('vision_units.json')) {
    if (vu === null) vu = new Map([['schema', get(o, 'schema')], ['id_prefix', get(o, 'id_prefix')], ['units', []]]);
    if (!eq(get(o, 'schema'), vu.get('schema')) || !eq(get(o, 'id_prefix'), vu.get('id_prefix'))) errs.push('vision_units schema/prefix differ in ' + nm);
    for (const u of get(o, 'units')) {
      const i = vu.get('units').findIndex(x => eq(get(x, 'unit_id'), get(u, 'unit_id')));
      if (i < 0) vu.get('units').push(u); else if (!eq(vu.get('units')[i], u)) errs.push('vision_units conflict ' + get(u, 'unit_id') + ' from ' + nm);
    }
  }
  pk.set('vision_units.json', J1(vu));
  let nvc = null;
  for (const [nm, o] of J('rules/nv_vision_cards.json')) {
    if (nvc === null) nvc = new Map([['_meta', get(o, '_meta')], ['units', new Map()]]);
    for (const [k, v] of get(o, 'units')) { if (nvc.get('units').has(k) && !eq(nvc.get('units').get(k), v)) errs.push('nv_vision_cards conflict ' + k); nvc.get('units').set(k, v); }
  }
  pk.set('rules/nv_vision_cards.json', J1(nvc));
  const dmerge = (rel, keys) => {
    let res = null;
    for (const [nm, o] of J(rel)) {
      if (res === null) { res = new Map([...o].filter(([k]) => !keys.includes(k))); for (const k of keys) if (o.has(k)) res.set(k, o.get(k) instanceof Map ? new Map() : []); }
      if (!eq(get(o, 'version', null), get(res, 'version', null))) errs.push(rel + ' version differs in ' + nm);
      for (const k of keys) {
        if (!o.has(k)) continue;
        if (o.get(k) instanceof Map) { for (const [i, v] of o.get(k)) { if (res.get(k).has(i) && !eq(res.get(k).get(i), v)) errs.push(rel + ' ' + k + ' conflict ' + i); res.get(k).set(i, v); } }
        else for (const v of o.get(k)) if (!res.get(k).some(x => eq(x, v))) res.get(k).push(v);
      }
      if (o.has('provenance') && typeof o.get('provenance') === 'string' && !res.get('provenance').includes(o.get('provenance'))) res.set('provenance', res.get('provenance') + ' | ' + o.get('provenance'));
    }
    if (res !== null) pk.set(rel, J1(res));
    return res;
  };
  dmerge('rules/vision_encounters.json', ['missions', 'local_monster_names']);
  dmerge('rules/vision_event_archive.json', ['events']);
  dmerge('rules/vision_event_art.json', ['events']);
  // provenance: one entry per fragment; an already combined pack hands its own fragment list on (no nesting)
  const prov = new Map();
  for (const [nm, o] of J('provenance.json')) { if (o instanceof Map && o.size === 1 && o.has('combined_fragments')) for (const [k, v] of o.get('combined_fragments')) prov.set(k, v); else prov.set(nm, o); }
  if (prov.size) pk.set('provenance.json', J1(new Map([['combined_fragments', prov]])));
  writeSaveforge(pk, errs);
  const mans = J('manifest.json'), baseM = mans[0][1];
  const units = [], banners = [], bai = [], bosses = [], events = [], needs = [], rules = []; let minL = MIN_LOADER;
  const addU = (arr, v) => { if (!arr.some(x => eq(x, v))) arr.push(v); };
  for (const [, m] of mans) {
    for (const u of get(m, 'units', [])) addU(units, u); for (const b of get(m, 'banners', [])) addU(banners, b); for (const b of get(m, 'banner_art_index', [])) addU(bai, b);
    for (const b of get(m, 'bosses', [])) bosses.push(b); for (const e of get(m, 'events', [])) events.push(e); for (const u of get(m, 'needs_units', [])) needs.push(u);
    for (const r of get(m, 'apply_rules', [])) addU(rules, r);
    const ml = Number(get(m, 'min_loader', 0)); if (ml > minL) minL = ml;
  }
  const miss = needs.filter(u => !units.some(x => eq(x, u))); if (miss.length) errs.push('fragment needs units not in the pack: ' + miss.join(','));
  const made = opts.made || new Date().toISOString().replace(/\.\d+Z$/, '.000Z');
  const man = new Map([['schema', get(baseM, 'schema')], ['kind', 'combined'], ['min_loader', minL], ['made_by', 'sinzero311'], ['made', made], ['game_data', get(baseM, 'game_data')],
    ['units', units], ['banner', banners[0]], ['banners', banners], ['banner_art_index', bai], ['bosses', bosses], ['events', events],
    ['combined_from', new Map(sources.map(s => [s.name, new Map([['file', s.file || s.name], ['sha256', s.sha256 || '']])]))],
    ['warnings', ['Boss/event content needs loader u14: VisionLoader-boss-events.patch (u13) then VisionLoader-trial-switches.patch (u14). An older loader skips those tables.']],
    ['apply_rules', rules]]);
  const skip = new Set(['manifest.json', 'validation_report.json', 'asset_audit.json']);
  man.set('files', [...pk.keys()].filter(k => !skip.has(k.split('/').pop())).sort(cmp));
  // extra label fields go after 'files', in the base pack's own order (so an empty-library rebuild keeps the base label as it was)
  // Leader Skill / Overdrive era: keep the base pack's needs_tables (and any other label fields the fixed list above does not know),
  // and never ask for an older loader than the base or a source pack does. min_loader is at least 17 once the pack needs those tables.
  for (const [k, v] of baseM) if (!man.has(k) && k !== 'needs_tables') man.set(k, v);
  const nt = []; for (const [, m] of mans) for (const t of get(m, 'needs_tables', []) || []) if (!nt.includes(t)) nt.push(t);
  if (baseM.has('needs_tables')) for (const [k, v] of baseM) if (!man.has(k)) man.set(k, v);
  if (nt.length) { man.set('needs_tables', [...nt].sort(cmp)); if (nt.includes('F_LEADER_SKILL_MST') || nt.includes('F_OVER_DRIVE_MST')) man.set('min_loader', Math.max(17, man.get('min_loader'))); }
  pk.set('manifest.json', J1(man));
  return { pack: pk, errs, notes, summary: { units: units.length, banners, files: man.get('files').length, lineFiles: lines.size, loose: files.size } };
}
