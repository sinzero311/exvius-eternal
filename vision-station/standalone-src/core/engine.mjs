// Vision Maker engine shared by the Windows app (Electron main process) and the Android app (WebView page).
// Answers the maker page's api/ calls that the desktop helper used to answer, keeps the Vision Pack the app adds to, and makes the
// full merged "Vision Pack.zip": finish the new units, merge them into the base pack, check, then hand the zip to the platform to save.
// Platform pieces come in through io. sinzero311, personal use.
import { makeApi } from './api.mjs'; import { finish } from './finish.mjs'; import { merge } from './merge.mjs';
import { readZip, writeZip, packView } from './zipio.mjs'; import { checkPack } from './checks.mjs'; import { parse, get } from './pyjson.mjs';
import { lbSafe } from './lbsafe.mjs';
import { loadLdod, catalogs, apply as ldodApply, check as ldodCheck, LdOdError } from './ldod.mjs';
const td = new TextDecoder();
export const stamp = () => { const d = new Date(), p = n => String(n).padStart(2, '0'); return d.getFullYear() + '-' + p(d.getMonth() + 1) + '-' + p(d.getDate()) + ' ' + p(d.getHours()) + '-' + p(d.getMinutes()) + '-' + p(d.getSeconds()); };
// io: env, tableText(name)->string|Promise, pool()->obj, effects()->obj, builtInBase()->bytes, pickedBase()->bytes|null,
//     savePicked(bytes), setAsidePicked(), work(stamp, name, bytes)?, savePack(zip, stamp)->{path, folder, savedName?, renamed?}
export function createEngine(io) {
  const env = io.env, log = io.log || (() => {});
  let apiReady = null, ldodReady = null, ldCat = null, pool = null, effects = null, baseCache = null;
  const loadApi = () => apiReady || (apiReady = (async () => { const t0 = Date.now(); const a = await makeApi(async n => io.tableText(n)); log('tables ready', a.unitCount, 'units in', Date.now() - t0, 'ms'); return a; })());
  // Leader Skill / Overdrive data (real Global templates), loaded once
  const loadLdodD = () => ldodReady || (ldodReady = (async () => {
    const [LS, OD, NVS, AB, UN, AN, AS, IC] = await Promise.all(['LDOD_LS', 'LDOD_OD', 'LDOD_NVS', 'F_ABILITY_MST', 'F_UNIT_MST', 'LDOD_AN', 'LDOD_AS', 'LDOD_ICONS'].map(n => io.tableText(n)));
    return loadLdod({ LS, OD, NVS, AB, UN, AN, AS, icons: new Set(JSON.parse(IC).map(String)) });
  })());
  async function loadBase() {
    const picked = await io.pickedBase(); const builtIn = !picked;
    const bytes = picked || await io.builtInBase();
    if (baseCache && baseCache.builtIn === builtIn && baseCache.bytes === bytes) return baseCache;
    const pack = packView(await readZip(bytes, env));
    const man = parse(td.decode(pack.get('manifest.json'))), vu = pack.has('vision_units.json') ? get(parse(td.decode(pack.get('vision_units.json'))), 'units', []) : [];
    const creations = new Map();
    for (const u of vu) { const no = Number(get(u, 'creation_no')); if (!creations.has(no)) creations.set(no, { no, name: get(u, 'name'), forms: [] }); creations.get(no).forms.push({ id: String(get(u, 'unit_id')), rarity: get(u, 'rarity') }); }
    baseCache = { bytes, pack, sha256: await env.sha256(bytes), builtIn, made: get(man, 'made', ''), minLoader: get(man, 'min_loader', null),
      creations: [...creations.values()], bosses: get(man, 'bosses', []).length, events: get(man, 'events', []).length, banners: get(man, 'banners', []).length };
    return baseCache;
  }
  const baseInfo = b => ({ builtIn: b.builtIn, sha: b.sha256.slice(0, 8), made: b.made, minLoader: b.minLoader, creations: b.creations, bosses: b.bosses, events: b.events, banners: b.banners, nos: b.creations.map(c => c.no) });
  async function doExport(body) {
    const [api, base] = await Promise.all([loadApi(), loadBase()]);
    pool = pool || await io.pool(); effects = effects || await io.effects();
    const frag = new Map(); for (const [rel, b64] of Object.entries(body.files || {})) { const r = rel.replace(/\\/g, '/'); if (r.startsWith('/') || r.split('/').includes('..')) throw new Error('bad path ' + r); frag.set(r, env.unb64 ? env.unb64(b64) : io.unb64(b64)); }
    // Leader Skill + Overdrive on the raw new-unit files, before finish (as server.py does with ldod_maker.apply)
    let ldodLog = [];
    if (frag.size) {
      try { ldodLog = ldodApply(frag, body.ldod || {}, await loadLdodD()); }
      catch (e) { if (e instanceof LdOdError) return { __status: 400, error: e.message, friendly: true }; throw e; }
    }
    const lbNotes = lbSafe(frag, effects);   // preview-safe LB look (before the raw copy is kept, so the raw copy is what was finished)
    const st = stamp();
    if (frag.size && io.work) await io.work(st, 'my units (raw).zip', await writeZip([...frag].sort((a, b) => (a[0] < b[0] ? -1 : 1)).map(([k, v]) => ['vision-pack/' + k, v]), env));
    if (frag.size) await finish(frag, env);
    const sources = [{ name: 'base', pack: base.pack, file: base.builtIn ? 'Vision Pack (built in, ' + base.sha256.slice(0, 8) + ').zip' : 'Vision Pack (' + base.sha256.slice(0, 8) + ').zip', sha256: base.sha256 }];
    if (frag.size) sources.push({ name: 'mine', pack: frag, file: 'Vision Maker ' + st, sha256: '' });
    const mr = merge(sources);
    const report = checkPack({ frag, merged: mr.pack, base: base.pack, mergeResult: mr, api, pool, effects });
    if (frag.size) {   // standing rule on the finished pack: every new Neo Vision form has a Leader Skill and an Overdrive, no Brave Shift link
      const bad = ldodCheck(mr.pack, await loadLdodD());
      report.checks.push({ ok: !bad.length, text: bad.length ? 'Every new Neo Vision unit has a Leader Skill and an Overdrive (' + bad.slice(0, 4).join('; ') + ')' : 'Every new Neo Vision unit has a Leader Skill and an Overdrive, with no Brave Shift link' });
      report.ok = report.checks.every(c => c.ok);
    }
    const out = { report: { ...report, warnings: [...lbNotes, ...report.warnings] }, units: mr.summary.units, files: mr.summary.files };
    if (io.work) await io.work(st, 'report.json', new TextEncoder().encode(JSON.stringify(out, null, 1)));
    if (!report.ok) { log('export refused', JSON.stringify(report.checks.filter(c => !c.ok))); return { ...out, saved: false }; }
    const entries = [...mr.pack].sort((a, b) => (a[0] < b[0] ? -1 : a[0] > b[0] ? 1 : 0)).map(([k, v]) => ['vision-pack/' + k, v]);
    const zip = await writeZip(entries, env);
    const saved = await io.savePack(zip, st);
    log('saved', saved.path, zip.length, 'bytes', mr.summary.units, 'unit forms');
    return { ...out, saved: true, path: saved.path, folder: saved.folder, readable: saved.savedName || 'Vision Pack.zip', renamed: saved.renamed || null, sha: (await env.sha256(zip)).slice(0, 8), bytes: zip.length };
  }
  async function usePicked(bytes) {
    let pack; try { pack = packView(await readZip(bytes, env)); } catch (e) { return { error: 'That file is not a Vision Pack. ' + e.message }; }
    let man; try { man = parse(td.decode(pack.get('manifest.json'))); } catch { return { error: 'That zip is not a Vision Pack.' }; }
    if (!String(get(man, 'schema', '')).startsWith('vision-pack/')) return { error: 'That zip is not a Vision Pack.' };
    if (!pack.has('vision_units.json')) return { error: 'That Vision Pack has no units in it.' };
    await io.savePicked(bytes); baseCache = null;
    return baseInfo(await loadBase());
  }
  async function useBuiltIn() { await io.setAsidePicked(); baseCache = null; return baseInfo(await loadBase()); }
  // returns null when the route is not an engine route; otherwise [status, body, contentType]
  async function route(method, a, bodyJson) {
    if (method === 'POST' && a === 'export') { const r = await doExport(bodyJson()); if (r && r.__status) { const { __status, ...b } = r; return [__status, b]; } return [200, r]; }
    if (a === 'ldod/catalog') { ldCat = ldCat || catalogs(await loadLdodD()); return [200, ldCat]; }
    if (a === 'base/info') return [200, baseInfo(await loadBase())];
    if (a === 'base/zip') return [200, (await loadBase()).bytes, 'application/zip'];
    const m = /^base\/icon\/(\d+)\.png$/.exec(a);
    if (m) { const b = (await loadBase()).pack.get('art/unit/unit_icon_' + m[1] + '.png'); return b ? [200, b, 'image/png'] : [404, new Uint8Array(), 'image/png']; }
    if (method === 'POST' && a === 'base/builtin') return [200, await useBuiltIn()];
    if (!a.startsWith('base/') && a !== 'show') { const [code, obj] = (await loadApi()).get(a); return [code, obj]; }
    return null;
  }
  return { loadApi, loadBase, baseInfo, doExport, usePicked, useBuiltIn, route };
}
