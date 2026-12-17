// Vision Maker for Android: runs the shared core inside the page. api/ calls are answered here (same engine as the Windows app),
// files are read from the APK through the app's vm:// handler, and packs are saved to the phone's Download folder by the Android side.
// sinzero311, personal use.
import { createEngine, stamp } from '../core/engine.mjs';
import { webEnv } from '../core/web-env.mjs';

const ready = (async () => {
  while (!window.VMNative) await new Promise(r => setTimeout(r, 20));
  return window.VMNative;
})();
const N = () => window.VMNative;
const bytesOf = async url => { const r = await nativeFetch(url); if (!r.ok) throw new Error('missing ' + url); return new Uint8Array(await r.arrayBuffer()); };
const nativeFetch = window.fetch.bind(window);
const IDB = 'vision-maker-android';
function idb(mode, fn) {
  return new Promise((ok, bad) => {
    const q = indexedDB.open(IDB, 1); q.onupgradeneeded = () => q.result.createObjectStore('kv');
    q.onerror = () => bad(q.error);
    q.onsuccess = () => { const db = q.result, tx = db.transaction('kv', mode), st = tx.objectStore('kv'); const rq = fn(st); tx.oncomplete = () => { db.close(); ok(rq ? rq.result : undefined); }; tx.onerror = () => bad(tx.error); };
  });
}
const engine = createEngine({
  env: webEnv, log: (...a) => { try { N() && N().log(a.join(' ')); } catch {} console.log('[vm]', ...a); },
  tableText: async name => new TextDecoder().decode(await webEnv.gunzip(await bytesOf('data/tables/' + name + '.ndjson.gz'))),
  pool: async () => (await nativeFetch('data/skillpool.json')).json(),
  effects: async () => (await nativeFetch('data/effect_rules.json')).json(),
  builtInBase: () => bytesOf('base/Vision%20Pack.zip'),
  pickedBase: async () => (await idb('readonly', st => st.get('picked'))) || null,
  savePicked: async bytes => { await idb('readwrite', st => st.put(bytes, 'picked')); },
  setAsidePicked: async () => { await idb('readwrite', st => st.delete('picked')); },
  savePack: async (zip) => {
    await idb('readwrite', st => st.put(zip, 'lastSaved'));
    const r = JSON.parse(N().savePack());   // {ok, path, folder, renamed}
    if (!r.ok) throw new Error(r.error || 'Could not save to the Download folder.');
    return { path: r.path, folder: r.folder, renamed: r.renamed };
  },
});
window.VMEngine = engine;

// files the Android side asks for (saving reads the finished pack from here in pieces)
window.VMFile = {
  size: async key => { const b = await idb('readonly', st => st.get(key)); return b ? b.length : -1; },
  chunk: async (key, off, len) => { const b = await idb('readonly', st => st.get(key)); return b ? webEnv.b64(b.subarray(off, off + len)) : ''; },
  
};

const jsonRes = (code, obj) => new Response(JSON.stringify(obj), { status: code, headers: { 'content-type': 'application/json' } });
function pickFile() {
  return new Promise(ok => {
    window.VMPickDone = async () => {
      if (!N().pickedExists()) { ok(JSON.stringify({ canceled: true })); return; }
      try { const buf = new Uint8Array(await (await nativeFetch('picked.zip?t=' + Date.now())).arrayBuffer()); ok(JSON.stringify(await engine.usePicked(buf))); }
      catch (e) { ok(JSON.stringify({ error: 'That file could not be opened. ' + (e.message || e) })); }
    };
    N().pickBase();
  });
}
async function apiResponse(method, a) {
  await ready;
  if (method === 'POST' && a === 'base/pick') {
    const s = await pickFile(); if (!s) return jsonRes(200, { canceled: true });
    return new Response(s, { headers: { 'content-type': 'application/json' } });
  }
  if (method === 'POST' && a === 'show') { N().showSaved(); return jsonRes(200, { ok: true }); }
  return null;
}
window.fetch = async (input, init) => {
  const url = typeof input === 'string' ? input : input.url;
  const u = new URL(url, location.href);
  const i = u.pathname.indexOf('/api/');
  if (u.origin === location.origin && i >= 0 && u.pathname.slice(i).startsWith('/api/')) {
    const a = decodeURIComponent(u.pathname.slice(i + 5)), method = ((init && init.method) || (typeof input !== 'string' && input.method) || 'GET').toUpperCase();
    try {
      const early = await apiResponse(method, a); if (early) return early;
      let body = null;
      if (method === 'POST' && a === 'export') { const raw = init && init.body ? init.body : await input.text(); body = typeof raw === 'string' ? JSON.parse(raw) : JSON.parse(await new Response(raw).text()); }
      const r = await engine.route(method, a, () => body);
      if (!r) return jsonRes(404, { error: 'unknown ' + a });
      if (r[2]) return new Response(r[1], { status: r[0], headers: { 'content-type': r[2] } });
      return jsonRes(r[0], r[1]);
    } catch (e) { console.error('[vm] api error', a, e); try { N().log('api error ' + a + ' ' + (e && e.stack || e)); } catch {} return jsonRes(500, { error: String(e && e.message || e) }); }
  }
  return nativeFetch(input, init);
};
