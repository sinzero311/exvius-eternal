// Vision Maker (Windows app shell). The maker page runs from vm://app/, and this process answers its api/ calls with the
// shared Vision Maker engine (core/engine.mjs: game table rows, pack finish, merge into the full Vision Pack, checks). Fully offline. sinzero311, personal use.
import { app, BrowserWindow, protocol, dialog, shell, Menu } from 'electron';
import fs from 'node:fs'; import path from 'node:path'; import zlib from 'node:zlib'; import { fileURLToPath } from 'node:url';
import { readZip, packView } from '../core/zipio.mjs'; import { nodeEnv } from '../core/node-env.mjs'; import { createEngine, stamp } from '../core/engine.mjs';
const HERE = path.dirname(fileURLToPath(import.meta.url)), ROOT = path.join(HERE, '..'), WEB = path.join(ROOT, 'web'), DATA = path.join(ROOT, 'data');
protocol.registerSchemesAsPrivileged([{ scheme: 'vm', privileges: { standard: true, secure: true, supportFetchAPI: true, corsEnabled: true, stream: true } }]);
if (!app.requestSingleInstanceLock()) app.quit();
app.setName('Vision Maker');
if (process.env.VM_USER_DIR) app.setPath('userData', process.env.VM_USER_DIR);   // tests only
const userDir = () => app.getPath('userData');
const outDir = () => process.env.VM_OUT_DIR || app.getPath('downloads');
const log = (...a) => { try { fs.mkdirSync(userDir(), { recursive: true }); fs.appendFileSync(path.join(userDir(), 'vision-maker.log'), new Date().toISOString() + ' ' + a.join(' ') + '\n'); } catch {} };
const json = f => JSON.parse(fs.readFileSync(f, 'utf8'));
const pickedBase = () => path.join(userDir(), 'base', 'Vision Pack.zip');
let lastSaved = null;
const engine = createEngine({
  env: nodeEnv, log,
  tableText: async name => zlib.gunzipSync(fs.readFileSync(path.join(DATA, 'tables', name + '.ndjson.gz'))).toString('utf8'),
  pool: async () => json(path.join(WEB, 'data', 'skillpool.json')), effects: async () => json(path.join(DATA, 'effect_rules.json')),
  builtInBase: async () => new Uint8Array(fs.readFileSync(path.join(ROOT, 'base', 'Vision Pack.zip'))),
  pickedBase: async () => fs.existsSync(pickedBase()) ? new Uint8Array(fs.readFileSync(pickedBase())) : null,
  savePicked: async bytes => { fs.mkdirSync(path.dirname(pickedBase()), { recursive: true });
    if (fs.existsSync(pickedBase())) fs.renameSync(pickedBase(), pickedBase().replace(/\.zip$/, ' (before ' + stamp() + ').zip'));
    fs.writeFileSync(pickedBase(), bytes); },
  setAsidePicked: async () => { if (fs.existsSync(pickedBase())) fs.renameSync(pickedBase(), pickedBase().replace(/\.zip$/, ' (set aside ' + stamp() + ').zip')); },
  work: async (st, name, bytes) => { const w = path.join(userDir(), 'work', st); fs.mkdirSync(w, { recursive: true }); fs.writeFileSync(path.join(w, name), bytes); },
  savePack: async (zip, st) => {
    const dir = outDir(); fs.mkdirSync(dir, { recursive: true });
    const dst = path.join(dir, 'Vision Pack.zip');
    if (fs.existsSync(dst)) fs.renameSync(dst, path.join(dir, 'Vision Pack (before ' + st + ').zip'));   // the older file is kept, never deleted
    fs.writeFileSync(dst + '.part', zip); fs.renameSync(dst + '.part', dst);
    lastSaved = dst; return { path: dst, folder: dir };
  },
});

// ---------- vm:// handler ----------
const MIME = { html: 'text/html', js: 'text/javascript', css: 'text/css', json: 'application/json', png: 'image/png', otf: 'font/otf', ogg: 'audio/ogg', csv: 'text/csv', svg: 'image/svg+xml', jpg: 'image/jpeg' };
const jres = (code, obj) => new Response(JSON.stringify(obj), { status: code, headers: { 'content-type': 'application/json', 'cache-control': 'no-store' } });
const fileRes = f => { try { const b = fs.readFileSync(f); return new Response(b, { headers: { 'content-type': MIME[f.split('.').pop().toLowerCase()] || 'application/octet-stream' } }); } catch { return new Response('', { status: 404 }); } };
async function handle(req) {
  const u = new URL(req.url); let p = decodeURIComponent(u.pathname).replace(/^\/+/, ''); if (!p) p = 'index.html';
  try {
    if (p.startsWith('api/')) {
      const a = p.slice(4);
      if (req.method === 'POST' && a === 'base/pick') return jres(200, await pickBase());
      if (req.method === 'POST' && a === 'show') { if (lastSaved) shell.showItemInFolder(lastSaved); return jres(200, { ok: true }); }
      const body = req.method === 'POST' && a === 'export' ? await req.json() : null;
      const r = await engine.route(req.method, a, () => body);
      if (!r) return jres(404, { error: 'unknown ' + a });
      if (r[2]) return new Response(r[1], { status: r[0], headers: { 'content-type': r[2] } });
      return jres(r[0], r[1]);
    }
    const m = /^art\/item\/(equip|materia)\/(\d+)\.png$/.exec(p);
    if (m) return fileRes(path.join(WEB, 'art', 'items', m[1] + '_' + m[2] + '.png'));
    const f = path.normalize(path.join(WEB, p)); if (!f.startsWith(WEB)) return new Response('', { status: 403 });
    return fileRes(f);
  } catch (e) { log('error', p, e && e.stack); return jres(500, { error: String(e && e.message || e) }); }
}
async function pickBase() {
  const r = await dialog.showOpenDialog(win, { title: 'Choose your newer Vision Pack', buttonLabel: 'Use this Vision Pack', filters: [{ name: 'Vision Pack', extensions: ['zip'] }], properties: ['openFile'] });
  if (r.canceled || !r.filePaths.length) return { canceled: true };
  return engine.usePicked(new Uint8Array(fs.readFileSync(r.filePaths[0])));
}

let win = null;
async function smoke() {   // VM_SMOKE=1: no window; load tables and the pack, make a base-only Vision Pack, log the result, quit (wine test)
  try { const a = await engine.loadApi(); const res = await engine.doExport({ files: {} }); log('smoke', JSON.stringify({ units: a.unitCount, ok: res.report.ok, saved: res.saved, path: res.path, sha: res.sha, bytes: res.bytes })); }
  catch (e) { log('smoke error', e && e.stack); }
  app.exit(0);
}
app.whenReady().then(async () => {
  protocol.handle('vm', handle);
  if (process.env.VM_SMOKE) return smoke();
  Menu.setApplicationMenu(null);
  win = new BrowserWindow({ width: 760, height: 1000, minWidth: 360, minHeight: 560, backgroundColor: '#050a18', title: 'Vision Maker', autoHideMenuBar: true,
    icon: path.join(ROOT, 'icon.png'), webPreferences: { contextIsolation: true, sandbox: true, spellcheck: false } });
  win.webContents.on('before-input-event', (e, i) => { if (i.type === 'keyDown' && i.key === 'F11') { win.setFullScreen(!win.isFullScreen()); e.preventDefault(); } });
  win.webContents.setWindowOpenHandler(() => ({ action: 'deny' }));
  win.webContents.on('will-navigate', (e, url) => { if (!url.startsWith('vm://')) e.preventDefault(); });
  win.loadURL('vm://app/index.html');
  engine.loadApi().catch(e => log('tables failed', e.stack)); engine.loadBase().catch(e => log('base failed', e.stack));
});
app.on('second-instance', () => { if (win) { if (win.isMinimized()) win.restore(); win.focus(); } });
app.on('window-all-closed', () => app.quit());
