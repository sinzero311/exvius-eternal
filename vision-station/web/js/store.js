// My Units library (IndexedDB on this device) + .vision backup files.
import { makeZip, readZip } from './zip.js';
import { isPack, fromPack } from './importer.js';
const DB = 'vision-creation-station', ST = 'creations';
function db() { return new Promise((ok, bad) => { const r = indexedDB.open(DB, 1); r.onupgradeneeded = () => r.result.createObjectStore(ST, { keyPath: 'no' }); r.onsuccess = () => ok(r.result); r.onerror = () => bad(r.error); }); }
async function tx(mode, fn) { const d = await db(); return new Promise((ok, bad) => { const t = d.transaction(ST, mode), s = t.objectStore(ST); const r = fn(s); t.oncomplete = () => ok(r && r.result); t.onerror = () => bad(t.error); }); }
export const listAll = () => tx('readonly', s => s.getAll());
export const put = c => tx('readwrite', s => s.put(c));
export const remove = no => tx('readwrite', s => s.delete(no));
export async function nextNo() { const all = await listAll(); return all.reduce((m, c) => Math.max(m, c.no), 0) + 1; }
const b64ToBytes = d => { const s = atob(d.split(',')[1]); const b = new Uint8Array(s.length); for (let i = 0; i < s.length; i++) b[i] = s.charCodeAt(i); return b; };
const bytesToDataUrl = (b, type = 'image/png') => { let s = ''; for (let i = 0; i < b.length; i += 0x8000) s += String.fromCharCode(...b.subarray(i, i + 0x8000)); return 'data:' + type + ';base64,' + btoa(s); };
function entry(c, prefix = '') { const f = {}; const { picture, poses, ...rest } = c; f[prefix + 'creation.json'] = JSON.stringify(rest, null, 1); if (picture) f[prefix + 'picture.png'] = b64ToBytes(picture);
  for (const k of Object.keys(poses || {})) { const v = poses[k]; if (Array.isArray(v)) v.forEach((u, i) => { f[prefix + 'pose_' + k + '_' + i + '.png'] = b64ToBytes(u); }); else if (v) f[prefix + 'pose_' + k + '.png'] = b64ToBytes(v); } return f; }
export function backupOne(c, extra = {}) { return makeZip({ ...entry(c), ...extra, 'README.txt': 'Vision Creation Station unit backup (personal use, sinzero311). Import it from Back Up / Restore.' }); }
export function backupAll(list) {
  let f = { 'manifest.json': JSON.stringify({ schema: 'vision-backup/1', made_by: 'sinzero311', made: new Date().toISOString(), count: list.length, units: list.map(c => ({ no: c.no, name: c.name })) }, null, 1) };
  for (const c of list) f = { ...f, ...entry(c, 'creations/' + String(c.no).padStart(4, '0') + '/') };
  return makeZip(f);
}
export async function importFile(buf, cat) { // returns creations found (single or full backup, or a game pack)
  const z = await readZip(buf), out = [], dec = new TextDecoder();
  if (cat && isPack(z)) return fromPack(z, cat);
  for (const name of Object.keys(z)) if (name.endsWith('creation.json')) {
    const pre = name.slice(0, -'creation.json'.length), c = JSON.parse(dec.decode(z[name]));
    if (!c.schema || !String(c.schema).startsWith('vision-creation/')) continue;
    if (z[pre + 'picture.png']) c.picture = bytesToDataUrl(z[pre + 'picture.png']);
    for (const k of ['ready', 'atk', 'cast', 'hurt', 'ko', 'win']) { const run = []; for (let i = 0; z[pre + 'pose_' + k + '_' + i + '.png']; i++) run.push(bytesToDataUrl(z[pre + 'pose_' + k + '_' + i + '.png']));
      if (run.length) (c.poses = c.poses || {})[k] = run; else if (z[pre + 'pose_' + k + '.png']) (c.poses = c.poses || {})[k] = bytesToDataUrl(z[pre + 'pose_' + k + '.png']); }
    out.push(c);
  }
  if (!out.length) throw new Error('No Vision units were found in that file.');
  return out;
}
