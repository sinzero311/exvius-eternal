// Vision Creation Station: main app (screens, editor, pickers, preview, export).
import * as M from './model.js';
import * as PM from './poses.js';
import { makePoseBodies, POSE_KEYS, cutout, trim, makeBody, buildArtPack, makeIcon, makeIlls, makeSummonArt, SpritePlayer, loadImage, ANIMS, ANIM_LABELS } from './sprite.js';
import * as LD from './ldod.js';
import { buildPackFiles, hitFramesOf, prismId, prismName, isEnglish, DISP_ORDER_BASE } from './exporter.js';
import * as store from './store.js';
import { makeZip } from './zip.js';
import { initPad } from './pad.js';
import { sound } from './sound.js';
import * as VM from './vmaker.js';
import * as AW from './awakened.js';

const $ = s => document.querySelector(s);
const esc = s => String(s ?? '').replace(/[&<>"]/g, ch => ({ '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;' }[ch]));
const S = { screen: 'home', tab: 'look', cat: null, byId: {}, lib: [], c: null, art: null, tpl: {}, lbRows: {}, server: false, picker: { q: '', r: 'all', src: 'all', n: 80 }, stack: [] };
const UI = 'assets/ui/';
const TABS = [['look', 'Look', 'att7.png'], ['stats', 'Stats', 'eq_harmor.png'], ['skills', 'Skills', 'eq_rod.png'], ['gear', 'Gear', 'eq_msword.png'], ['trust', 'Trust', 'eq_accessory.png'], ['finish', 'Finish', 'check_on.png']];
const SRC = { gl: 'Global', jp: 'JP', cm: 'Community' };

function fit() { const k = Math.min(innerWidth / 640, innerHeight / 1136); $('#stage').style.transform = 'translateX(-50%) scale(' + k + ')'; }
function toast(msg, ms = 2600) { const t = $('.toast'); t.innerHTML = msg; t.style.display = 'block'; clearTimeout(toast.h); toast.h = setTimeout(() => t.style.display = 'none', ms); }
function starsHtml(key) { if (key === 'NV') return '<span class="stars"><img class="nv" src="' + UI + 'nv.png"></span>'; if (key === 'NV+') return '<span class="stars"><img class="nv" src="' + UI + 'nv.png"><b class="gold o">+</b></span>';
  return '<span class="stars">' + Array.from({ length: Number(key) }, () => '<img src="' + UI + 'star.png">').join('') + '</span>'; }
let HAS_ICON = null; await fetch('data/icons.json').then(r => r.json()).then(a => { HAS_ICON = new Set(a); }).catch(() => {});
const iconSrc = id => (HAS_ICON && !HAS_ICON.has(+id) && !String(id).startsWith('777')) ? 'assets/ui/unknown.png' : 'art/units/' + id + '.png';
const unitRk = u => M.rarityKeyFromUnit(u);

async function api(path, body) {
  const r = await fetch('api/' + path, body ? { method: 'POST', headers: { 'Content-Type': 'application/json' }, body: JSON.stringify(body) } : {});
  if (!r.ok) throw new Error((await r.text()) || r.status); return r.json();
}
async function template(id) { if (!S.tpl[id]) S.tpl[id] = await api('unit/' + id); return S.tpl[id]; }
async function lbRow(id) { if (!S.lbRows[id]) S.lbRows[id] = await api('lb/' + id); return S.lbRows[id]; }
const rowTemplateId = c => (c.template && c.template.id) || '100000107';

// ---------------- art ----------------
// Summon picture (optional): a separate full picture for the summon art, banner and Vision Card; else the sprite picture is used.
async function summonCut(c, fallback) { if (!c.summonPicture) return fallback; try { return cutout(await loadImage(c.summonPicture), { enabled: true, tolerance: c.art.tolerance }); } catch (e) { console.warn('summon picture', e); return fallback; } }
async function rebuildArt() {
  const c = S.c;
  if (c.sheet) { // real sprite files swapped in: use them as-is
    const at = await loadImage(c.sheet.atlas), cv = document.createElement('canvas'); cv.width = at.width; cv.height = at.height; cv.getContext('2d').drawImage(at, 0, 0);
    const pack = { atlas: cv, cgg: c.sheet.cgg, cgs: c.sheet.cgs }, player = new SpritePlayer(cv, pack.cgg, pack.cgs);
    const snap = document.createElement('canvas'); snap.width = 300; snap.height = 300; player.draw(snap.getContext('2d'), 150, 200, 2);
    const src = c.picture ? cutout(await loadImage(c.picture), { enabled: c.art.cutout, tolerance: c.art.tolerance }) : trim(snap);
    const body = makeBody(src, { height: c.art.height, flip: c.art.flip, outline: c.art.outline });
    const asCanvas = async d => { const im = await loadImage(d), k = document.createElement('canvas'); k.width = im.width; k.height = im.height; k.getContext('2d').drawImage(im, 0, 0); return k; };
    const icon = c.sheet.icon ? await asCanvas(c.sheet.icon) : makeIcon(body), ills = c.sheet.ills ? await asCanvas(c.sheet.ills) : makeIlls(body);
    S.art = { cut: src, body, pack, icon, ills, summon: makeSummonArt(await summonCut(c, src)), player }; await buildNvaArt(); return;
  }
  if (!c.picture) { S.art = null; return; }
  const img = await loadImage(c.picture);
  const cut = cutout(img, { enabled: c.art.cutout, tolerance: c.art.tolerance });
  const body = makeBody(cut, { height: c.art.height, flip: c.art.flip, outline: c.art.outline });
  let hits = [15, 36], lbh = [3, 42];
  if (S.server) { try { const t = await template(rowTemplateId(c)); hits = hitFramesOf(t.unit.a9DvZ70c); const l = await lbRow(c.lb.basedOn); lbh = hitFramesOf(l.lb.a9DvZ70c); } catch (e) { console.warn(e); } }
  // optional pose pictures: each is cut out the same way, then sized to Ready's character height and feet spot
  const cuts = {};
  for (const k of POSE_KEYS) { const v = (c.poses || {})[k], list = !v ? [] : Array.isArray(v) ? v : [v]; if (k === 'ready' && list.length < 2) continue;
    try { cuts[k] = []; for (const u of list.slice(0, 8)) cuts[k].push(cutout(await loadImage(u), { enabled: c.art.cutout, tolerance: c.art.tolerance })); } catch (e) { console.warn('pose picture', k, e); delete cuts[k]; } }
  let pb = { poses: {}, shrunk: {} }, pack;
  const mk = poses => buildArtPack(body, { hitFrames: hits.length ? hits : [15], lbFrames: lbh.length ? lbh : [20], poses });
  if (Object.keys(cuts).length) { pb = makePoseBodies(body, cuts, { flip: c.art.flip, outline: c.art.outline, adjust: c.art.poseAdj || {} }); try { pack = mk(pb.poses); } catch (e) { toast(esc(e.message), 7000); pb = { poses: {}, shrunk: {} }; pack = mk({}); } } else pack = mk({});
  S.art = { cut, body, pack, icon: makeIcon(body), ills: makeIlls(body), summon: makeSummonArt(await summonCut(c, cut)), hits, lbh, shrunk: pb.shrunk };
  S.art.player = new SpritePlayer(pack.atlas, pack.cgg, pack.cgs);
  S.art.pv = {}; for (const k of POSE_KEYS) S.art.pv[k] = new SpritePlayer(pack.atlas, pack.cgg, pack.cgs); PM.reset();
  await buildNvaArt();
}
// NVA form art: its own pose sheet if one was added (c.nvaPoses / c.nvaPicture), then the awakened look (aura layers) if it is on.
async function buildNvaArt() {
  const c = S.c, a = S.art; if (!a) return; a.nva = null;
  const aw = AW.awakenedOf(c), own = !!(c.nvaPicture || (c.nvaPoses && Object.keys(c.nvaPoses).length));
  if (!own && !aw.on && !(c.nvaSheet && c.nvaSheet.atlas)) return;
  let base = { pack: a.pack, icon: a.icon, ills: a.ills, summon: a.summon };
  if (c.nvaSheet && c.nvaSheet.atlas) {   // NVA files kept from an opened pack: use them as they are
    const at = await loadImage(c.nvaSheet.atlas), cv = document.createElement('canvas'); cv.width = at.width; cv.height = at.height; cv.getContext('2d').drawImage(at, 0, 0);
    const asCanvas = async d => { const im = await loadImage(d), k = document.createElement('canvas'); k.width = im.width; k.height = im.height; k.getContext('2d').drawImage(im, 0, 0); return k; };
    const pk = { atlas: cv, cgg: c.nvaSheet.cgg, cgs: c.nvaSheet.cgs };
    base = { pack: pk, icon: c.nvaSheet.icon ? await asCanvas(c.nvaSheet.icon) : a.icon, ills: c.nvaSheet.ills ? await asCanvas(c.nvaSheet.ills) : a.ills, summon: c.nvaSheet.summon ? await asCanvas(c.nvaSheet.summon) : a.summon };
  } else if (own && !c.sheet) {
    try {
      const pic = await loadImage(c.nvaPicture || c.picture);
      const cut = cutout(pic, { enabled: c.art.cutout, tolerance: c.art.tolerance });
      const body = makeBody(cut, { height: c.art.height, flip: c.art.flip, outline: c.art.outline });
      const cuts = {};
      for (const k of POSE_KEYS) { const v = (c.nvaPoses || {})[k], list = !v ? [] : Array.isArray(v) ? v : [v]; if (k === 'ready' && list.length < 2) continue;
        try { cuts[k] = []; for (const u of list.slice(0, 8)) cuts[k].push(cutout(await loadImage(u), { enabled: c.art.cutout, tolerance: c.art.tolerance })); } catch (e) { delete cuts[k]; } }
      const poses = Object.keys(cuts).length ? makePoseBodies(body, cuts, { flip: c.art.flip, outline: c.art.outline, adjust: c.art.poseAdj || {} }).poses : {};
      base = { pack: buildArtPack(body, { hitFrames: a.hits && a.hits.length ? a.hits : [15], lbFrames: a.lbh && a.lbh.length ? a.lbh : [20], poses }), icon: null, ills: null, summon: makeSummonArt(cut) };
      base.icon = makeIcon(body); base.ills = makeIlls(body);
    } catch (e) { console.warn('NVA pose sheet', e); base = { pack: a.pack, icon: a.icon, ills: a.ills, summon: a.summon }; }
  }
  if (aw.on && !(c.nvaSheet && c.nvaSheet.atlas)) {
    const pack = AW.awakenPack(base.pack, aw);
    base = { pack, icon: AW.awakenPicture(base.icon, aw), ills: AW.awakenPicture(base.ills, aw), summon: aw.summon ? AW.awakenSummon(base.summon, aw) : base.summon };
  }
  base.player = new SpritePlayer(base.pack.atlas, base.pack.cgg, base.pack.cgs);
  a.nva = base;
}
function canvasBytes(cv) { const d = cv.toDataURL('image/png'); const s = atob(d.split(',')[1]); const b = new Uint8Array(s.length); for (let i = 0; i < s.length; i++) b[i] = s.charCodeAt(i); return b; }
function artFiles(c) {
  const id = M.unitId(c.no, c.rarity), a = S.art, f = {};
  f['unit_anime_' + id + '.png'] = canvasBytes(a.pack.atlas); f['unit_cgg_' + id + '.csv'] = a.pack.cgg;
  for (const k of ANIMS) f['unit_' + k + '_cgs_' + id + '.csv'] = a.pack.cgs[k];
  f['unit_icon_' + id + '.png'] = canvasBytes(a.icon); f['unit_ills_' + id + '.png'] = canvasBytes(a.ills);
  const out = { files: f, summon: canvasBytes(a.summon) };
  if (a.nva) { const n = a.nva, g = {};   // the NVA form's own files (named for the NV id here; the exporter renames them to the NVA id)
    g['unit_anime_' + id + '.png'] = canvasBytes(n.pack.atlas); g['unit_cgg_' + id + '.csv'] = n.pack.cgg;
    for (const k of ANIMS) g['unit_' + k + '_cgs_' + id + '.csv'] = n.pack.cgs[k] || a.pack.cgs[k];
    g['unit_icon_' + id + '.png'] = canvasBytes(n.icon); g['unit_ills_' + id + '.png'] = canvasBytes(n.ills);
    out.nvaFiles = g; out.nvaSummon = canvasBytes(n.summon); }
  return out;
}

// ---------------- frame ----------------
function frame({ title, sub = '', back = true, tabs = false, body }) {
  $('#hdr').innerHTML = (back ? '<button class="back f" data-act="back" aria-label="Back"></button>' : '') +
    '<div class="title o">' + esc(title) + '</div><div class="sub o dim">' + sub + '</div>';
  $('#main').innerHTML = body; $('#main').classList.toggle('nofoot', !tabs);
  $('#ftr').style.display = tabs ? 'flex' : 'none';
  if (tabs) $('#ftr').innerHTML = TABS.map(([k, l, ic]) => '<button class="tab f' + (S.tab === k ? ' on' : '') + '" data-tab="' + k + '"><img src="' + UI + ic + '"><span class="o">' + l + '</span></button>').join('');
}
function go(screen, push = true) { if (push && S.screen !== screen) S.stack.push(S.screen); S.screen = screen; render(); $('#main').scrollTop = 0; }
async function back() {
  if ($('#ov').classList.contains('show')) { closeOv(); sound('no'); return; }
  if (S.screen === 'home') return; sound('no');
  if (S.screen === 'editor') await autosave();
  S.screen = S.stack.pop() || 'home'; if (S.screen === 'editor' && !S.c) S.screen = 'home'; render();
}
function render() {
  const fn = { home: viewHome, start: viewStart, picker: viewPicker, crossovers: viewCrossovers, library: viewLibrary, backup: viewBackup, editor: viewEditor }[S.screen] || viewHome;
  fn(); if (S.screen === 'editor' && S.tab === 'look') startMini(); else stopMini();
  if (S.screen === 'editor' && S.tab === 'finish' && S.art && $('#bnr')) makeBanners(S.c).then(b => { const i = $('#bnr'); if (i) i.src = b.smallCanvas.toDataURL(); }).catch(() => {});
}

// ---------------- home / start ----------------
function viewHome() {
  frame({ title: 'Vision Creation Station', sub: 'The Vision maker · Exvius Ultimate · sinzero311', back: false, body:
    '<div class="win"><h3 class="o">Make Your Own Units</h3>' +
    '<p class="note">Build a unit, give it your own picture, then summon it like any other unit. Nothing here changes your story progress.</p>' +
    '<button class="btn big f" data-act="new">Create a New Unit</button>' +
    '<button class="btn big f" data-act="lib">My Units (' + S.lib.length + ')</button>' +
    '<button class="btn big f" data-act="cross">80s Crossover Templates</button>' +
    '<button class="btn big f" data-act="backup">Back Up / Restore</button></div>' +
    '<div class="win"><h3 class="o">How it works</h3><div class="note">1. Pick a unit to copy its skills, or start blank.<br>2. Add a picture. It becomes an animated battle sprite.<br>3. Set rarity, stats, skills and gear.<br>4. Press <b class="gold">Send to Game</b> on the Finish tab.</div>' +
    (S.server ? '' : '<p class="note red">The helper program is not running, so "Send to Game" is off. Everything else works.</p>') + '</div>' });
}
function viewStart() {
  frame({ title: 'Create a New Unit', sub: 'How do you want to start?', body:
    '<div class="win"><h3 class="o">Start From a Unit</h3><p class="note">Copy a real unit\'s stats, skills, Limit Burst, gear and elements. Then change anything you like.</p>' +
    '<button class="btn big f" data-act="pick">Choose a Unit</button></div>' +
    '<div class="win"><h3 class="o">Start Blank</h3><p class="note">An empty 7★ unit with typical 7★ stats. Add your own skills.</p>' +
    '<button class="btn big f" data-act="blank">Start Blank</button></div>' +
    '<div class="win"><h3 class="o">Crossover Template</h3><p class="note">Duke, Lion-O, Voltron, or Beavis and Butt-Head. You add the pictures.</p>' +
    '<button class="btn big f" data-act="cross">Choose a Template</button></div>' });
}
function pickerList() {
  const p = S.picker, q = p.q.trim().toLowerCase();
  return S.cat.units.filter(u => (p.r === 'all' || unitRk(u) === p.r) && (p.src === 'all' || u.src === p.src) && (!q || u.n.toLowerCase().includes(q)));
}
function tile(u, act) {
  return '<button class="tile f" data-act="' + act + '" data-id="' + u.id + '"><span class="rr o">' + esc(M.rarityOf(unitRk(u)).label) + '</span>' +
    '<img class="icon" loading="lazy" src="' + iconSrc(u.id) + '" onerror="this.src=\'' + UI + 'unknown.png\'"><span class="nm o">' + esc(u.n) + '</span></button>';
}
function viewPicker() {
  const p = S.picker, list = pickerList();
  frame({ title: 'Choose a Unit', sub: list.length + ' units · tap one to copy its kit', body:
    '<input class="search f" id="q" placeholder="Search by name" value="' + esc(p.q) + '">' +
    '<div class="row wrap" style="margin:8px 0">' + ['all', '5', '6', '7', 'NV', 'NV+'].map(r => '<button class="chip f' + (p.r === r ? ' on' : '') + '" data-act="pr" data-v="' + r + '">' + (r === 'all' ? 'All' : M.rarityOf(r).label) + '</button>').join('') +
    '<span class="grow"></span>' + ['all', 'gl', 'jp', 'cm'].map(s => '<button class="chip f' + (p.src === s ? ' on' : '') + '" data-act="ps" data-v="' + s + '">' + (s === 'all' ? 'Any' : SRC[s]) + '</button>').join('') + '</div>' +
    '<div class="grid" id="pgrid">' + list.slice(0, p.n).map(u => tile(u, 'kit')).join('') + '</div>' +
    (list.length > p.n ? '<button class="btn wide f" data-act="more" style="margin-top:10px">Show more</button>' : '') });
}
function viewCrossovers() {
  frame({ title: '80s Crossover Templates', sub: 'For the 80s Saturday Morning banner', body:
    M.CROSSOVERS.map(x => '<button class="li f" data-act="xo" data-v="' + x.key + '"><img src="' + UI + 'unknown.png" style="width:64px;height:64px"><span class="t o">' + esc(x.name) +
      ' ' + starsHtml(x.rarity) + '<span class="d">' + esc(x.show) + ' · ' + esc(x.story) + '</span></span></button>').join('') +
    '<p class="note">No official art is included. Add your own picture on the Look tab. These units stay on your devices only.</p>' });
}
function viewLibrary() {
  frame({ title: 'My Units', sub: S.lib.length + ' saved', body: S.lib.length ? '<div class="grid">' + S.lib.map(c =>
    '<button class="tile f" data-act="open" data-no="' + c.no + '"><span class="rr o">' + esc(M.rarityOf(c.rarity).label) + '</span>' +
    (c.picture ? '<img class="icon" src="' + c.picture + '" style="image-rendering:auto">' : '<img class="icon" src="' + UI + 'unknown.png">') +
    '<span class="nm o">' + esc(c.name) + '</span></button>').join('') + '</div>' : '<div class="win"><p class="note">No units yet. Make one from the main screen.</p></div>' });
}
function viewBackup() {
  frame({ title: 'Back Up / Restore', sub: 'Your units in one file', body:
    '<div class="win"><h3 class="o">Back Up</h3><p class="note">Saves every unit you made (pictures included) into one <b>.vision</b> file. Keep it with your save backups.</p>' +
    '<button class="btn big f" data-act="bakall"' + (S.lib.length ? '' : ' disabled') + '>Back Up All (' + S.lib.length + ')</button></div>' +
    '<div class="win"><h3 class="o">Restore</h3><p class="note">Pick a .vision file. Units are added to My Units; nothing is deleted.</p>' +
    '<button class="btn big f" data-act="restore">Restore From File</button></div>' });
}


// Awakened look panel (NVA form only)
function awakenedHtml(c) {
  if (!M.chainKeys(c).includes('NV+')) return '';
  const aw = AW.awakenedOf(c), ck = on => '<img src="' + UI + (on ? 'check_on' : 'check_off') + '.png">';
  const own = !!(c.nvaPicture || (c.nvaPoses && Object.keys(c.nvaPoses).length));
  const nvaP = S.art && S.art.nva && S.art.nva.player;
  return '<div class="win"><h3 class="o">Awakened Look (NVA form)</h3>' +
    '<p class="note">In the real game the NVA form usually keeps the NV sprite; the game marks it with its NV+ badge. This adds a glow and a ground ring built from your own art to the NVA form only (777' + String(c.no).padStart(4, '0') + '27), plus a glow and gold frame on its summon art. The NV form stays as it is.</p>' +
    '<button class="toggle f" data-act="awk">' + ck(aw.on) + '<span class="o">Awakened look for the NVA form</span></button>' +
    (aw.on ? '<div class="row wrap" style="margin-top:6px">' + Object.entries(AW.AURA_COLORS).map(([k, v]) => '<button class="chip f' + (aw.color === k ? ' on' : '') + '" data-act="awkcol" data-v="' + k + '"><span style="display:inline-block;width:14px;height:14px;border-radius:7px;margin-right:6px;vertical-align:-2px;background:rgb(' + v.rgb.join(',') + ')"></span>' + v.label + '</button>').join('') + '</div>' +
      '<button class="toggle f" data-act="awkglow">' + ck(aw.glow) + '<span class="o">Glow around the body</span></button>' +
      '<button class="toggle f" data-act="awkring">' + ck(aw.ring) + '<span class="o">Glowing ring on the ground</span></button>' +
      '<button class="toggle f" data-act="awksum">' + ck(aw.summon) + '<span class="o">Glow and gold frame on the NVA summon art</span></button>' : '') +
    '<div class="sect o">Separate NVA Pose Sheet</div>' +
    '<p class="note">' + (own ? 'The NVA form uses its own pose sheet.' : 'Optional: give the NVA form its own pose sheet (same layout as yours: Ready, Attack, Cast, Hurt, Knocked Out, Victory). Without one it uses the NV poses.') + '</p>' +
    '<div class="row wrap"><button class="btn f" data-act="nvasheet">' + (own ? 'Change NVA Pose Sheet' : 'Add NVA Pose Sheet') + '</button>' + (own ? '<button class="btn f" data-act="nvaclear">Remove NVA Pose Sheet</button>' : '') + '</div>' +
    (nvaP || S.art ? '<div class="row" style="margin-top:8px"><div><canvas id="awkA" width="200" height="170"></canvas><div class="o dim" style="text-align:center">NV</div></div><div><canvas id="awkB" width="200" height="170"></canvas><div class="o dim" style="text-align:center">NVA</div></div></div>' : '') +
    '</div>';
}
function drawAwakenedPreview() {
  const A = $('#awkA'), B = $('#awkB'); if (!A || !B || !S.art) return;
  for (const [cvv, pl] of [[A, S.art.player], [B, (S.art.nva && S.art.nva.player) || S.art.player]]) { const x = cvv.getContext('2d'); x.imageSmoothingEnabled = false; x.clearRect(0, 0, cvv.width, cvv.height); pl.play('idle'); pl.step(); pl.draw(x, 100, 150, 2); }
}
// ---------------- editor ----------------
function viewEditor() {
  const c = S.c, id = M.unitId(c.no, c.rarity);
  const body = { look: tabLook, stats: tabStats, skills: tabSkills, gear: tabGear, trust: tabTrust, finish: tabFinish }[S.tab]();
  frame({ title: c.name || 'New Unit', sub: starsHtml(c.rarity) + ' <span class="dim">No. ' + (DISP_ORDER_BASE + (c.no - 1) * 8 + M.slotOf(c.rarity)) + '</span>', tabs: true, body });
}
function tabLook() {
  const c = S.c;
  return '<div class="win"><h3 class="o">Name and Picture</h3>' +
    '<input class="field f" id="name" maxlength="40" value="' + esc(c.name) + '" placeholder="Unit name">' +
    '<div class="look" style="margin-top:12px"><div class="pic">' + (c.picture ? '<img src="' + (S.art ? S.art.summon.toDataURL() : c.picture) + '">' : '') + '</div>' +
    '<div><canvas class="mini" id="mini" width="300" height="250"></canvas><button class="btn wide f" data-act="preview" style="margin-top:8px">Watch in Battle</button></div></div>' +
    '<div class="row wrap" style="margin-top:10px"><button class="btn f" data-act="pic">' + (c.picture ? 'Change Picture' : 'Add Picture') + '</button>' +
    '<button class="btn f" data-act="spic">' + (c.summonPicture ? 'Change Summon Picture' : 'Add Summon Picture') + '</button>' + (c.summonPicture ? '<button class="btn f" data-act="spicclear">Summon Picture: Use Sprite</button>' : '') +
    '<button class="btn f" data-act="flip">Face the Other Way</button><button class="btn f" data-act="sheet">Use Real Sprite Files</button></div>' +
    '<div class="sect o">Picture Tidy-Up</div>' +
    '<button class="toggle f" data-act="cut"><img src="' + UI + (c.art.cutout ? 'check_on' : 'check_off') + '.png"><span class="o">Remove the plain background</span></button>' +
    '<button class="toggle f" data-act="outline"><img src="' + UI + (c.art.outline ? 'check_on' : 'check_off') + '.png"><span class="o">Dark outline (looks like game sprites)</span></button>' +
    '<div class="row" style="margin-top:6px"><span class="o" style="font-size:19px">Size in battle</span><span class="grow"></span>' +
    [['Small', 60], ['Normal', 66], ['Big', 74], ['Huge', 92]].map(([l, h]) => '<button class="chip f' + (c.art.height === h ? ' on' : '') + '" data-act="size" data-v="' + h + '">' + l + '</button>').join('') + '</div>' +
    '<p class="note">Sizes match drawn game sprites: Normal = typical unit (67 px idle median of 29 units), Small/Big = the middle half, Huge = the biggest seen. One picture becomes the full sprite set the game uses: standing, attack, magic, Limit Burst, victory and knocked out. Add pose pictures below to give each move its own art.</p></div>' +
    PM.view() + awakenedHtml(c) + '<div class="win"><h3 class="o">Story</h3><textarea class="field f" id="story" maxlength="400" placeholder="A few lines about your unit (shown in the unit info)">' + esc(c.story) + '</textarea>' +
    '<input class="field f" id="summonLine" maxlength="120" style="margin-top:8px" placeholder="What they say when summoned" value="' + esc(c.summonLine) + '">' +
    '<input class="field f" id="ln_evo" maxlength="120" style="margin-top:8px" placeholder="What they say when they awaken" value="' + esc((c.lines || {}).evo) + '">' +
    '<input class="field f" id="ln_fusion" maxlength="120" style="margin-top:8px" placeholder="What they say after a fusion" value="' + esc((c.lines || {}).fusion) + '">' +
    '<input class="field f" id="ln_affinity" maxlength="120" style="margin-top:8px" placeholder="What they say at 100% trust" value="' + esc((c.lines || {}).affinity) + '">' +
    '<p class="note">Use &lt;br&gt; for a new line, like the game does.</p></div>';
}
function tabStats() {
  const c = S.c, cat = S.cat, tierKey = (c.feel || '').split(':')[0];
  const tier = cat.presets.tiers[M.rarityOf(c.rarity).tier];
  return '<div class="win"><h3 class="o">Rarity</h3><div class="rarity">' + M.RARITIES.map(r => '<button class="chip f' + (c.rarity === r.key ? ' on' : '') + '" data-act="rar" data-v="' + r.key + '">' +
    (r.key.startsWith('NV') ? '<img src="' + UI + 'nv.png">' : '<span class="stars">' + Array.from({ length: Math.min(3, r.digit - 4) }, () => '<img src="' + UI + 'star.png" style="height:22px">').join('') + '</span>') +
    '<span class="o">' + r.label + '</span></button>').join('') + '</div>' +
    '<p class="note">Max level: <b class="gold">' + c.maxLevel + '</b>. Your unit\'s ID number changes with rarity (777…).</p>' +
    (['6', '7', 'NV+'].includes(c.rarity) ? '<div class="sect o">Awakening</div><div class="row wrap">' + [[null, 'Only ' + M.rarityOf(c.rarity).label]].concat(c.rarity === '7' ? [['6', '6★ → 7★'], ['5', '5★ → 6★ → 7★']] : c.rarity === 'NV+' ? [['NV', 'NV → NVA (NV Awakening)']] : [['5', '5★ → 6★']]).map(([k, l]) =>
      '<button class="chip f' + ((c.chainFrom || null) === k ? ' on' : '') + '" data-act="chain" data-v="' + (k || '') + '">' + l + '</button>').join('') + '</div>' +
      '<p class="note">Awakening makes the lower rarities too, with stats scaled like real units, and copies the awakening steps (materials and gil) from ' + esc(c.template ? c.template.name : 'Rain') + '.</p>' +
      (c.rarity === '7' && c.chainFrom ? '<div class="sect o">Your Awakening Item (6★ → 7★)</div><input class="field f" id="prism_name" maxlength="40" placeholder="' + esc(prismName(c)) + '" value="' + esc((c.prism || {}).name || '') + '">' +
        '<p class="note">Your unit gets its own prism, made like ' + esc(c.template ? c.template.name : 'Rain') + '\'s real one (same look and rules). ID ' + prismId(c) + '. Give it out with Save Forge.</p>' : '') : '') + '</div>' +
    '<div class="win"><h3 class="o">Make It Feel Like…</h3><p class="note">Sets all six stats to what real units of that rarity have (from the game\'s own unit table). No limits: you can still type any number below.</p>' +
    '<div class="row wrap">' + M.RARITIES.map(r => '<button class="chip f' + (tierKey === r.key ? ' on' : '') + '" data-act="feelr" data-v="' + r.key + '">' + r.label + '</button>').join('') + '</div>' +
    '<div class="row wrap" style="margin-top:6px">' + [['max_p25', 'A bit weaker'], ['max_median', 'Typical'], ['max_p75', 'A bit stronger']].map(([k, l]) => '<button class="chip f' + ((c.feel || '').endsWith(k) ? ' on' : '') + '" data-act="feels" data-v="' + k + '">' + l + '</button>').join('') + '</div></div>' +
    '<div class="win"><h3 class="o">Stats at Max Level</h3>' + M.STATS.map(s => {
      const v = c.stats[s].max, t = tier.stats[s], top = t.max_p75 * 1.6, step = s === 'HP' ? 100 : 10;
      return '<div class="stat"><span class="lab o">' + s + '</span><div class="bar"><i style="width:' + Math.min(100, v / top * 100) + '%"></i><b style="left:' + (t.max_median / top * 100) + '%"></b></div>' +
        '<button class="btn small f" data-act="st-" data-s="' + s + '" data-step="' + step + '">−</button><input class="f" type="number" inputmode="numeric" data-stat="' + s + '" value="' + v + '">' +
        '<button class="btn small f" data-act="st+" data-s="' + s + '" data-step="' + step + '">+</button></div>';
    }).join('') + '<p class="note">The gold mark is a typical ' + esc(M.rarityOf(c.rarity).label) + ' unit. Starting stats (level 1) follow automatically.</p></div>';
}
function tabSkills() {
  const c = S.c;
  return VM.skillsTab('<div class="win"><h3 class="o">Limit Burst</h3><input class="field f" id="lbname" maxlength="40" value="' + esc(c.lb.name) + '" placeholder="Limit Burst name">' +
    '<input class="field f" id="lbdesc" maxlength="120" style="margin-top:8px;font-size:18px" value="' + esc(c.lb.desc) + '" placeholder="What it does, in plain words">' +
    '<div class="ab" style="margin-top:10px"><img src="' + UI + 'limit_crystal.png" style="width:64px"><span class="t o">Works like: ' + esc((S.cat.lbs[c.lb.basedOn] || ['?'])[0]) +
    '<span class="d">' + esc((S.cat.lbs[c.lb.basedOn] || ['', ''])[1]) + '</span></span><button class="btn small f" data-act="lbpick">Change</button></div>' +
    '<p class="note">Your Limit Burst uses the effect and animation timing of the one it "works like". The name and words are yours.</p></div>' +
    (LD.isNv(c, M) ? LD.windows(c, { esc, UI, iconSrc }) : ''));
}
function tabGear() {
  const c = S.c, cat = S.cat;
  return '<div class="win"><h3 class="o">What Can They Equip?</h3><div class="icons">' + cat.equip_types.map(e => '<button class="ic f' + (c.equip.includes(e.id) ? '' : ' off') + '" data-act="eq" data-v="' + e.id + '">' +
    '<img src="' + UI + 'eq_' + e.icon + (c.equip.includes(e.id) ? '_on' : '') + '.png"><span class="o">' + esc(e.name) + '</span></button>').join('') + '</div></div>' +
    '<div class="win"><h3 class="o">Elements</h3><p class="note">Plus = takes less damage from that element. Minus = weak to it.</p><div class="res">' + M.ELEMENT_WORDS.map((w, i) => resCell('res', i, 'att' + (i + 1) + '.png', w, c.resist[i])).join('') + '</div></div>' +
    '<div class="win"><h3 class="o">Status Protection</h3><div class="res">' + M.AILMENT_WORDS.map((w, i) => resCell('ail', i, 'bad' + (i + 1) + '.png', w, c.ailments[i])).join('') + '</div></div>';
}
function resCell(kind, i, img, word, v) {
  const txt = v > 0 ? '+' + v + '%' : v < 0 ? 'Weak ' + v + '%' : '—';
  return '<div class="cell"><img src="' + UI + img + '"><span class="o" style="font-size:15px">' + word + '</span><span class="val o ' + (v > 0 ? 'green' : v < 0 ? 'red' : 'dim') + '">' + txt + '</span>' +
    '<div class="row"><button class="btn small f" data-act="' + kind + '-" data-i="' + i + '">−</button><button class="btn small f" data-act="' + kind + '+" data-i="' + i + '">+</button></div></div>';
}
function trustWin(w) {
  const c = S.c, e = c[w], sup = w === 'stmr', iid = '776' + String(c.no).padStart(4, '0') + (sup ? '02' : '01');
  const fall = UI + (e && e.kind === 'materia' ? 'eq_accessory.png' : 'eq_' + (((S.cat.equip_types.find(x => x.id === (e || {}).type) || {}).icon) || 'accessory') + '.png');
  return '<div class="win"><h3 class="o">' + (sup ? 'Super Trust Reward (STMR)' : 'Trust Reward (TMR)') + '</h3><p class="note">' + (sup ? 'The second gift, at 100% super trust. Real 7★, NV and NV+ units all have one.' : 'The gift at 100% trust. Every real unit has one, so every Vision unit does too.') + '</p>' +
    (e ? '<div class="ab"><img class="itemicon" src="art/item/' + e.kind + '/' + e.id + '.png" onerror="this.onerror=null;this.src=\'' + fall + '\'" style="width:64px;height:64px;object-fit:contain"><span class="t o">' + esc((e.customName || '').trim() || e.name) +
      '<span class="d">' + (e.kind === 'materia' ? 'Ability (materia)' : esc(((S.cat.equip_types.find(x => x.id === e.type) || {}).name) || 'Equipment')) + ' · your own item ' + iid + '</span><span class="d">Same stats, effects and picture as the real ' + esc(e.name) + '.' + (e.auto ? ' Picked for you from real ' + esc(c.roleName || '') + ' units\' rewards.' : '') + '</span></span></div>' +
      '<input class="field f" id="tw_' + w + '" maxlength="40" style="margin-top:8px" placeholder="Name it (leave empty to keep ' + esc(e.name) + ')" value="' + esc(e.customName || '') + '">' : '<p class="note gold">Choose one below.</p>') +
    '<div class="row" style="margin-top:8px"><button class="btn f grow" data-act="' + w + 'pick">Choose ' + (sup ? 'Super Reward' : 'Reward') + '</button></div></div>';
}
function tabTrust() {
  const c = S.c, era = M.ERAS.find(e => e.key === c.flags.era) || M.ERAS[0];
  return trustWin('tmr') + (M.rarityOf(c.rarity).digit === 7 ? trustWin('stmr') : '<div class="win"><h3 class="o">Super Trust Reward (STMR)</h3><p class="note">Only 7★, NV and NV+ units have one. Set the rarity to 7★ or higher to add it.</p></div>') +
    '<div class="win"><h3 class="o">Game Modes</h3>' +
    '<button class="toggle f" data-act="flag" data-v="include_in_randomizer"><img src="' + UI + (c.flags.include_in_randomizer ? 'check_on' : 'check_off') + '.png"><span class="o">Can show up in Randomizer mode</span></button>' +
    '<button class="toggle f" data-act="flag" data-v="include_in_era_lock"><img src="' + UI + (c.flags.include_in_era_lock ? 'check_on' : 'check_off') + '.png"><span class="o">Allowed when Era Lock is on</span></button>' +
    '<div class="sect o">Series</div><div class="row wrap">' + M.ERAS.map(e => '<button class="chip f' + (e.key === era.key ? ' on' : '') + '" data-act="era" data-v="' + e.key + '">' + esc(e.name) + '</button>').join('') + '</div>' +
    '<p class="note">Every unit you make is marked as a custom unit (ID starts with 777), so these modes can include or skip it.</p></div>';
}
function tabFinish() {
  const c = S.c, id = M.unitId(c.no, c.rarity), checks = M.quickChecks(c), ready = checks.every(x => x[0]);
  return '<div class="win"><h3 class="o">Your Unit</h3><div class="card"><div class="art">' + (S.art ? '<img src="' + S.art.summon.toDataURL() + '">' : '<img src="' + UI + 'unknown.png" style="width:80px;margin:auto">') + '</div>' +
    '<div><div class="o" style="font-size:26px">' + esc(c.name) + '</div>' + starsHtml(c.rarity) + '<div class="note">ID ' + id + '</div>' +
    '<span class="tag">Custom unit</span><span class="tag">' + esc((M.ERAS.find(e => e.key === c.flags.era) || M.ERAS[0]).name) + '</span>' + (c.template ? '<span class="tag">Kit: ' + esc(c.template.name) + '</span>' : '') + '</div></div></div>' +
    (S.art ? '<div class="win"><h3 class="o">Summon Banner</h3><img id="bnr" style="width:100%;border-radius:6px" alt=""><p class="note">Made from your picture. It goes with the summon banner in the game pack.</p></div>' : '') +
    '<div class="win"><h3 class="o">Checklist</h3>' + checks.map(([ok, t]) => '<div class="check"><img src="' + UI + (ok ? 'check_on' : 'check_off') + '.png"><span class="o">' + esc(t) + '</span></div>').join('') + '</div>' +
    '<div class="win"><h3 class="o">Save and Send</h3>' +
    '<button class="btn big f" data-act="save">Save to My Units</button>' +
    '<button class="btn big f" data-act="bak1">Back Up This Unit (.vision file)</button>' +
    '<button class="btn big f" data-act="export"' + (ready && S.server ? '' : ' disabled') + '>Send to Game</button>' +
    '<button class="btn wide f" data-act="dlpack"' + (ready && S.server ? '' : ' disabled') + '>Download "' + esc(packFileName(S.c.name)) + '"</button>' +
    '<p class="note">"Send to Game" builds the files the game reads and checks them against the real game tables. Re:BORN\'s loader adds them when the game starts. Your story progress is never touched.</p>' +
    '<button class="btn wide red f" data-act="del" style="margin-top:14px">Delete This Unit</button></div>';
}

// ---------------- mini preview + battle preview ----------------
let miniT = 0, battle = null;
const bgImg = new Image(); bgImg.src = 'assets/battle/battle_bg_0503_01.jpg';
function startMini() {
  stopMini(); const cv = $('#mini'); if (!cv) return; const x = cv.getContext('2d'); x.imageSmoothingEnabled = false;
  const loop = () => { x.drawImage(bgImg, 0, bgImg.height * 0.42, bgImg.width, bgImg.height * 0.5, 0, 0, 300, 250);
    if (S.art) { S.art.player.step(); S.art.player.draw(x, 160, 200, 2); } else { x.fillStyle = '#fff'; x.font = '18px FFBE'; x.textAlign = 'center'; x.fillText('Add a picture to see', 150, 115); x.fillText('your battle sprite', 150, 140); }
    PM.tick(); drawAwakenedPreview(); miniT = requestAnimationFrame(loop); };
  loop();
}
function stopMini() { cancelAnimationFrame(miniT); }
// Size references: real game sprites drawn at the game's StandScale (F_UNIT_MST b42ICFMc third value = 150 on 3925 of 3937 rows).
const STAND_SCALE = 1.5;
const REFS = [null, { id: '100000102', label: 'Rain (2★ sprite)' }, { id: '100031207', label: 'Bruce (7★, a bit above typical)' }];
const refCache = {};
async function refPlayer(i) { const r = REFS[i]; if (!r) return null; if (refCache[r.id]) return refCache[r.id];
  const at = await loadImage('art/sample/unit_anime_' + r.id + '.png'); const g = await (await fetch('art/sample/unit_cgg_' + r.id + '.csv')).text(); const cg = {};
  for (const k of ANIMS) cg[k] = await (await fetch('art/sample/unit_' + k + '_cgs_' + r.id + '.csv')).text(); return (refCache[r.id] = new SpritePlayer(at, g, cg)); }
async function openPreview() {
  if (!S.art) { toast('Add a picture first.'); return; }
  sound('open'); if (S.ref === undefined) S.ref = 2; let rp = await refPlayer(S.ref).catch(() => null); S.refSet = async () => { rp = await refPlayer(S.ref).catch(() => null); if (rp) rp.play('idle'); };
  openOv('<div class="win" style="margin:0"><h3 class="o">Battle Preview: ' + esc(S.c.name) + '</h3><div class="battle"><canvas id="bcv" width="612" height="640"></canvas></div>' +
    '<div class="anims">' + ['idle', 'atk', 'magic_atk', 'limit_atk', 'win_before', 'dying', 'dead', 'move', 'jump'].map(a => '<button class="btn small f" data-act="anim" data-v="' + a + '">' + ANIM_LABELS[a] + '</button>').join('') + '</div>' +
    '<div class="row" style="margin-top:8px"><button class="btn f grow" data-act="rain" id="refbtn"><span class="o" style="font-size:16px">Size check: ' + (REFS[S.ref] ? REFS[S.ref].label : 'off') + '</span></button>' +
    '<button class="btn f" data-act="close">Close</button></div></div>');
  const cv = $('#bcv'), x = cv.getContext('2d'); x.imageSmoothingEnabled = false; S.art.player.play('idle'); if (rp) rp.play('idle');
  const draw = () => {
    if (!$('#bcv')) return; x.drawImage(bgImg, 0, 0, bgImg.width, bgImg.height, 0, 0, 612, 640);
    const g = x.createLinearGradient(0, 470, 0, 640); g.addColorStop(0, 'rgba(0,0,20,0)'); g.addColorStop(1, 'rgba(0,0,20,.75)'); x.fillStyle = g; x.fillRect(0, 470, 612, 170);
    for (const [px, py] of [[450, 440], ...(rp ? [[290, 440]] : [])]) { x.fillStyle = 'rgba(0,0,0,.35)'; x.beginPath(); x.ellipse(px - 16, py + 22, 46, 10, 0, 0, 7); x.fill(); }
    if (rp) { rp.step(); rp.draw(x, 290, 440, STAND_SCALE); }
    S.art.player.step(); S.art.player.draw(x, 450, 440, STAND_SCALE);
    x.font = '22px FFBE'; x.fillStyle = '#fff'; x.strokeStyle = '#0a0f24'; x.lineWidth = 5; x.strokeText(S.c.name, 24, 600); x.fillText(S.c.name, 24, 600);
    x.fillStyle = '#0b1a44'; x.fillRect(300, 584, 280, 14); x.fillStyle = '#5be37a'; x.fillRect(302, 586, 276, 10);
    x.fillStyle = '#0b1a44'; x.fillRect(300, 604, 280, 10); x.fillStyle = '#4aa8ff'; x.fillRect(302, 606, 276, 6);
    battle = requestAnimationFrame(draw); };
  draw();
}
function openOv(html) { $('#ov').innerHTML = '<div class="panel"><div class="scroll">' + html + '</div></div>'; $('#ov').classList.add('show'); const f = $('#ov .f'); if (f) f.focus({ preventScroll: true }); }
function closeOv() { cancelAnimationFrame(battle); $('#ov').classList.remove('show'); $('#ov').innerHTML = ''; if (S.screen === 'editor') render(); }

// ---------------- search pickers (abilities, LB, trust reward) ----------------
async function ldPicker(kind, filt) {
  if (!S.server) { toast('Start the Vision Forge helper to choose this.'); return; }
  try { S.ldcat = await LD.catalog(api); } catch (e) { toast('Could not load the list. Is the helper running?'); return; }
  sound('open'); openOv(LD.picker(kind, S.ldcat, { esc, UI, iconSrc }, filt || 'all'));
}
function searchOv(kind) {
  S.sk = kind; if (kind !== 'ab') S.skKind = null; const title = { ab: S.skKind ? 'Search ' + ({ magic: 'Magic', special: 'Special Abilities', trait: 'Traits' }[S.skKind]) : 'Add an Ability or Spell', lb: 'Limit Burst Works Like…', tmr: 'Choose a Trust Reward', stmr: 'Choose a Super Trust Reward' }[kind];
  openOv('<div class="win" style="margin:0"><h3 class="o">' + title + '</h3><input class="search f" id="sq" placeholder="Type a name or what it does"><div id="sres"></div><button class="btn wide f" data-act="close" style="margin-top:8px">Close</button></div>');
  fillSearch('');
}
function fillSearch(q) {
  q = q.trim().toLowerCase(); const cat = S.cat, out = []; const hit = (n, d) => !q || (n || '').toLowerCase().includes(q) || (d || '').toLowerCase().includes(q);
  if (S.sk === 'ab') { const kk = S.skKind, okk = key => !kk || VM.kindOfKey(key) === kk;
    for (const [id, v] of Object.entries(cat.magic)) if (v[0] && okk('m' + id) && hit(v[0], v[1])) out.push(['m', id, v[0], v[1]]);
    for (const [id, v] of Object.entries(cat.abil)) { if (out.length > 400) break; if (v[0] && okk('a' + id) && hit(v[0], v[1])) out.push(['a', id, v[0], v[1]]); } }
  if (S.sk === 'lb') for (const [id, v] of Object.entries(cat.lbs)) { if (out.length > 400) break; if (v[0] && hit(v[0], v[1])) out.push(['lb', id, v[0], v[1]]); }
  if ((S.sk === 'tmr' || S.sk === 'stmr') && !q) { const seen = new Set();
    for (const d of VM.trustSuggest(S.c, S.sk)) { const [kd, id] = d.split(':'); const e = M.tmrEntry(cat, kd === '22' ? 'materia' : 'equip', id); if (!e || seen.has(d)) continue; seen.add(d);
      out.push([e.kind, e.id, e.name, (S.c.roleName ? 'A real ' + S.c.roleName + ' unit\'s ' : 'A real unit\'s ') + (S.sk === 'stmr' ? 'STMR' : 'TMR') + ' · ' + (e.kind === 'materia' ? 'Ability (materia)' : ((cat.equip_types.find(x => x.id === e.type) || {}).name || 'Equipment'))]); if (out.length >= 60) break; } }
  else if (S.sk === 'tmr' || S.sk === 'stmr') { for (const e of cat.equipment) { if (out.length > 400) break; if (hit(e[1])) out.push(['equip', e[0], e[1], ((cat.equip_types.find(t => t.id === e[2]) || {}).name || 'Equipment')]); }
    for (const m of cat.materia) { if (out.length > 800) break; if (hit(m[1])) out.push(['materia', m[0], m[1], 'Ability (materia)']); } }
  $('#sres').innerHTML = out.slice(0, 60).map(r => '<button class="li f" data-act="spick" data-k="' + r[0] + '" data-id="' + r[1] + '">' + (r[0] === 'equip' || r[0] === 'materia' ? '<img src="art/item/' + r[0] + '/' + r[1] + '.png" onerror="this.style.visibility=\'hidden\'" style="width:56px;height:56px;object-fit:contain">' : '') + '<span class="t o">' + esc(r[2]) + '<span class="d">' + esc(r[3]) + '</span></span></button>').join('') +
    (out.length > 60 ? '<p class="note">Showing 60 of ' + (out.length > 400 ? 'many' : out.length) + '. Type more to narrow it down.</p>' : '') + (out.length ? '' : '<p class="note">Nothing found.</p>');
}

// ---------------- actions ----------------
// The pack name the owner sees (the server makes the same name for its readable copy; never an ID).
function packFileName(name) { const n = String(name || '').replace(/[^\p{L}\p{N}_ '&(),.!-]+/gu, '').replace(/\s+/g, ' ').trim().replace(/^\.+|\.+$/g, '').slice(0, 60); return (n || 'Vision') + ' Pack.zip'; }
function download(blob, name) { const a = document.createElement('a'); a.href = URL.createObjectURL(blob); a.download = name; document.body.appendChild(a); a.click(); setTimeout(() => { URL.revokeObjectURL(a.href); a.remove(); }, 2000); }
function pickFile(accept, multiple = false) { return new Promise(ok => { const i = $('#file'); i.accept = accept; i.multiple = multiple; i.value = ''; i.onchange = () => ok([...i.files]); i.click(); }); }
const readAs = (f, how) => new Promise((ok, bad) => { const r = new FileReader(); r.onload = () => ok(r.result); r.onerror = bad; r['readAs' + how](f); });
function b64(v) { const b = typeof v === 'string' ? new TextEncoder().encode(v) : v; let s = ''; for (let i = 0; i < b.length; i += 0x8000) s += String.fromCharCode(...b.subarray(i, i + 0x8000)); return btoa(s); }
async function autosave() { if (!S.c) return; await store.put(S.c); S.lib = await store.listAll(); }
async function openCreation(c) { VM.ensure(c); S.vundo = null; S.c = c; S.tab = 'look'; S.art = null; go('editor'); await rebuildArt(); render(); }
async function newFrom(kind, arg) {
  const no = await store.nextNo(); let c;
  if (kind === 'kit') c = M.fromKit(S.cat, no, arg); else if (kind === 'xo') c = M.fromCrossover(S.cat, no, arg); else c = M.blank(S.cat, no);
  sound('ok'); await store.put(c); S.lib = await store.listAll(); S.stack = ['home']; await openCreation(c);
}
function setFeel(tierKey, strength) {
  const c = S.c; const p = M.presetStats(S.cat, tierKey, strength); c.stats = p.stats; c.feel = tierKey + ':' + strength; sound('up');
  toast('Stats now feel like a ' + (strength === 'max_median' ? 'typical' : strength === 'max_p25' ? 'slightly weaker' : 'slightly stronger') + ' ' + M.rarityOf(tierKey).label + ' unit.');
}
function setStat(s, v) { const c = S.c, st = c.stats[s], old = st.max || 1; v = Math.max(0, Math.round(Number(v) || 0)); st.base = Math.max(0, Math.round(st.base * v / old)) || Math.round(v / 3); st.max = v; c.feel = 'custom'; }
function opaqueBox(cv) { const d = cv.getContext('2d').getImageData(0, 0, cv.width, cv.height).data; let x0 = cv.width, y0 = cv.height, x1 = -1, y1 = -1;
  for (let y = 0; y < cv.height; y++) for (let x = 0; x < cv.width; x++) if (d[(y * cv.width + x) * 4 + 3] > 16) { if (x < x0) x0 = x; if (x > x1) x1 = x; if (y < y0) y0 = y; if (y > y1) y1 = y; }
  return x1 < 0 ? { x: 0, y: 0, w: cv.width, h: cv.height } : { x: x0, y: y0, w: x1 - x0 + 1, h: y1 - y0 + 1 }; }
async function makeBanners(c) { // banner art: 640x160 list banner + 640x392 detail banner (sizes of the game's rules/assets/banner_art files)
  const bg = await loadImage('assets/battle/battle_bg_0516_01.jpg'), frame = await loadImage(UI + 'window9.png').catch(() => null);
  const mk = (w, h) => { const cv = document.createElement('canvas'); cv.width = w; cv.height = h; const x = cv.getContext('2d');
    const k = Math.max(w / bg.width, h / bg.height); x.drawImage(bg, (w - bg.width * k) / 2, (h - bg.height * k) / 2, bg.width * k, bg.height * k);
    const g = x.createLinearGradient(0, 0, w, 0); g.addColorStop(0, 'rgba(6,10,40,.92)'); g.addColorStop(.55, 'rgba(6,10,40,.55)'); g.addColorStop(1, 'rgba(6,10,40,.05)'); x.fillStyle = g; x.fillRect(0, 0, w, h);
    const art = S.art.summon, bb = opaqueBox(art), k2 = (h - 10) / bb.h, dw = bb.w * k2; // whole figure, feet on the bottom edge
    x.drawImage(art, bb.x, bb.y, bb.w, bb.h, Math.min(w - dw - 14, w * 0.62 + (w * 0.38 - dw) / 2), h - 4 - bb.h * k2, dw, bb.h * k2);
    x.textBaseline = 'alphabetic'; x.lineJoin = 'round';
    const txt = (t, px, X, Y, fill) => { x.font = px + 'px FFBE'; x.lineWidth = Math.max(4, px / 5); x.strokeStyle = '#050a24'; x.strokeText(t, X, Y); x.fillStyle = fill; x.fillText(t, X, Y); };
    const big = h > 200;
    txt('VISION CREATION STATION', big ? 22 : 16, 20, big ? 46 : 30, '#9fd8ff');
    txt(c.name, big ? 54 : 40, 20, big ? 116 : 82, '#ffffff');
    txt(M.rarityOf(c.rarity).label + ' Featured Summon', big ? 26 : 20, 20, big ? 156 : 116, '#ffd76a');
    if (big) { x.font = '19px FFBE'; x.fillStyle = '#e8eefc'; const words = String(c.story || '').replace(/<br>/g, ' ').split(' '); let line = '', y = 200;
      for (const wd of words) { if (x.measureText(line + wd).width > 330) { x.fillText(line, 22, y); line = ''; y += 26; if (y > 330) break; } line += wd + ' '; } if (y <= 330) x.fillText(line, 22, y); }
    x.strokeStyle = 'rgba(160,200,255,.85)'; x.lineWidth = 3; x.strokeRect(1.5, 1.5, w - 3, h - 3);
    return cv; };
  return { small: canvasBytes(mk(640, 160)), big: canvasBytes(mk(640, 392)), smallCanvas: mk(640, 160) };
}
async function makeCardArt(c) { // Vision Card pictures from the unit's own summon art (your picture), on a plain card background
  const art = S.art.summon, bb = opaqueBox(art);
  const mk = (w, h, pad) => { const cv = document.createElement('canvas'); cv.width = w; cv.height = h; const x = cv.getContext('2d');
    const g = x.createLinearGradient(0, 0, 0, h); g.addColorStop(0, '#1b2f6b'); g.addColorStop(1, '#070d2a'); x.fillStyle = g; x.fillRect(0, 0, w, h);
    const k = Math.min((w - pad * 2) / bb.w, (h - pad * 2) / bb.h), dw = bb.w * k, dh = bb.h * k; x.imageSmoothingEnabled = true;
    x.drawImage(art, bb.x, bb.y, bb.w, bb.h, (w - dw) / 2, h - pad - dh, dw, dh);
    x.strokeStyle = 'rgba(255,215,106,.9)'; x.lineWidth = Math.max(2, w / 64); x.strokeRect(x.lineWidth / 2, x.lineWidth / 2, w - x.lineWidth, h - x.lineWidth); return cv; };
  const { CARD_CGG, CARD_CGS } = await import('./nv.js');
  return { 'vc_vignette_anime_ID.png': canvasBytes(mk(192, 256, 6)), 'vc_vignette_icon_s_ID.png': canvasBytes(mk(192, 256, 6)), 'vc_vignette_item_icon_ID.png': canvasBytes(mk(112, 112, 4)),
    'vc_cgg_ID.csv': CARD_CGG, 'vc_cgs_ID.csv': CARD_CGS };
}
// Everything one creation needs for the pack: template rows, renamed-skill sources, trust/prism copies, NV kit, art and banner pictures.
// Works on S.c / S.art, so the caller points those at the creation first.
async function gatherCreation(c) {
  const tid = rowTemplateId(c);
  const [t, l, ex, cu] = await Promise.all([template(tid), lbRow(c.lb.basedOn), api('explain/' + tid), api('classup/' + tid)]);
  const skills = {};
  for (const a of c.abilities) if (a.custom && a.custom.name) skills[a.type + ':' + a.id] = await api((a.type === 'm' ? 'magic/' : 'ability/') + a.id).catch(() => null);
  let prism = null; // the kit unit's own 6★→7★ prism, copied as your unit's awakening item
  const step7 = (cu.rows || []).find(r => String(r._to_rarity) === '7'); const pm = step7 && step7.KCk8u0am.split(',').map(m => m.split(':')[1]).find(x => /^3000\d{5}$/.test(x || ''));
  if (pm && c.rarity === '7' && c.chainFrom) prism = await api('item/' + pm).catch(() => null);
  const trust = {}; for (const w of ['tmr', 'stmr']) if (c[w]) trust[w] = await api('trust/' + c[w].kind + '/' + c[w].id).catch(() => null);
  // banner pictures: the ones the creation came with (an opened game pack keeps its own), else drawn from your picture
  const banners = c.bannerArt ? { small: dataBytes(c.bannerArt.small), big: dataBytes(c.bannerArt.big) } : await makeBanners(c);
  // Neo Vision chain: EX steps, shard, Vision Card and EX+3 materia copied from the kit NV unit (server /api/nvkit), card art from your own picture
  let nv = null; const art = artFiles(c);
  if (M.chainKeys(c)[0] === 'NV') { nv = await api('nvkit/' + tid).catch(() => null);
    // EX pattern source (optional): when the kit NV unit has no EX awakening (e.g. community imports), copy the EX steps, shard, Vision Card and EX+3
    // materia pattern from another real NV unit (c.nvExFrom); the NV/NVA rows, class-up and LB still come from the kit unit.
    if (nv && c.nvExFrom) { const src = await api('nvkit/' + c.nvExFrom).catch(() => null);
      if (src) { for (const k of ['ex', 'ex_nva', 'shard', 'cards', 'ex3_materia', 'piece']) nv[k] = src[k]; nv.exSrc = { nv: String(src.unit['3HriTp6B']), nva: src.nva ? String(src.nva['3HriTp6B']) : null }; } }
    if (nv) { nv.lblv = (nv.nva_lb && M.chainKeys(c).includes('NV+')) ? (await lbRow(nv.nva_lb.PR2HIc71)).lblv : null; art.card = await makeCardArt(c);
      nv.cardSkills = {}; const card = nv.cards && nv.cards[0];
      for (const r of (card ? card.lv : [])) for (const a of String(r['1Zsh27mS'] || '').split(',')) if (a && a !== '0') nv.cardSkills[a] = await api('ability/' + a).catch(() => null); } }
  return { tpl: { unit: t.unit, lb: l.lb, lblv: l.lblv, explain: ex.row, classup: cu.rows, skills, prism, trust, nv }, art, banners };
}
const dataBytes = d => { const s = atob(String(d).split(',')[1]); const b = new Uint8Array(s.length); for (let i = 0; i < s.length; i++) b[i] = s.charCodeAt(i); return b; };
// Send to Game: when the station holds more than one creation, ONE pack carries all of them ("Vision Pack.zip"), because the loader keeps
// a single installed pack and installing another would remove the first one's units from the game.
async function doExport(asZip) {
  const cur = S.c; if (!S.art) { toast('Add a picture first.'); return; }
  const lacking = (S.lib.length > 1 ? [...S.lib].map(c => c.no === cur.no ? cur : c) : [cur]).filter(c => LD.isNv(c, M)).map(c => [c, LD.missing(c).concat(c.ls && !(c.ls.name || '').trim() ? ['Leader Skill name'] : [], c.od && !(c.od.name || '').trim() ? ['Overdrive name'] : [])]).filter(x => x[1].length);
  if (lacking.length) { sound('no'); toast(esc(lacking[0][0].name || 'This unit') + ' is a Neo Vision unit, so it needs: ' + lacking[0][1].join(', ') + '. Add ' + (lacking[0][1].length > 1 ? 'them' : 'it') + ' on the Skills tab.', 6000); return; }
  const curArt = S.art;
  try {
    toast('Building game files…', 8000); await autosave();
    const all = S.lib.length > 1 ? [...S.lib].sort((a, b) => a.no - b.no).map(c => c.no === cur.no ? cur : c) : [cur];
    const templates = {}, arts = {}, banners = {};
    for (const c of all) {
      if (c !== cur) { VM.ensure(c); S.c = c; S.art = null; await rebuildArt(); }
      const g = await gatherCreation(c); templates[c.no] = g.tpl; arts[c.no] = g.art; banners[c.no] = g.banners;
      if (c !== cur) { S.c = cur; S.art = curArt; }
    }
    S.c = cur; S.art = curArt;
    const files = buildPackFiles(all, templates, { arts, banners });
    const id = M.unitId(cur.no, cur.rarity), multi = all.length > 1;
    const res = await api('export', { name: multi ? 'Vision' : cur.name, unit: id, ldod: LD.payload(all, M), files: Object.fromEntries(Object.entries(files).map(([k, v]) => [k, b64(v)])) });
    if (asZip) { const a = document.createElement('a'); a.href = 'api/zip/' + res.name; a.download = res.readable || packFileName(multi ? 'Vision' : cur.name); document.body.append(a); a.click(); a.remove(); toast('Downloaded "' + esc(res.readable || '') + '".'); }
    sound(res.report.ok ? 'done' : 'no'); showReport(res);
  } catch (e) { S.c = cur; S.art = curArt; sound('no'); let m = String(e.message || e); try { const j = JSON.parse(m); if (j.friendly) { toast(esc(j.error), 6000); return; } m = j.error || m; } catch (_) {} toast('Could not build the files: ' + esc(m), 6000); }
}
function showReport(res) {
  const r = res.report;
  openOv('<div class="win" style="margin:0"><h3 class="o">' + (r.ok ? 'Ready for the Game!' : 'Needs Fixing') + '</h3>' +
    '<p class="note">' + (r.ok ? 'Every check against the real game tables passed. Re:BORN\'s loader can add this unit.' : 'The files were saved but some checks failed, so the loader would refuse them.') + '</p>' +
    r.checks.map(x => '<div class="check"><img src="' + UI + (x.ok ? 'check_on' : 'check_off') + '.png"><span class="o">' + esc(x.text) + '</span></div>').join('') +
    (r.asset_audit ? '<div class="sect o">Missing-asset check</div><p class="note">' + r.asset_audit.total + ' files the game looks up: ' + r.asset_audit.shipped + ' shipped, ' + r.asset_audit.local + ' already in the game, ' + r.asset_audit.registered + ' registered, <b class="' + (r.asset_audit.missing ? 'red' : 'gold') + '">' + r.asset_audit.missing + ' missing</b></p>' +
      r.asset_audit.missing_items.map(m => '<p class="note red">' + esc(m.group + ' · ' + m.file + ' · ' + m.used_by + (m.note ? ' — ' + m.note : '')) + '</p>').join('') : '') +
    (r.warnings.length ? '<div class="sect o">Good to know</div>' + r.warnings.map(w => '<p class="note gold">' + esc(w) + '</p>').join('') : '') +
    '<p class="note">Saved as: <span class="gold">' + esc(res.readable || '') + '</span> (in your Vision Forge exports folder)</p><button class="btn wide f" data-act="close">OK</button></div>');
}
async function useSheet() {
  const files = await pickFile('.png,.csv', true); if (!files.length) return;
  const sheet = { cgs: {} };
  for (const f of files) { const n = f.name.toLowerCase();
    if (/unit_anime_\d+\.png$/.test(n)) sheet.atlas = await readAs(f, 'DataURL'); else if (/unit_cgg_\d+\.csv$/.test(n)) sheet.cgg = await readAs(f, 'Text');
    else { const m = n.match(/^unit_(.+)_cgs_\d+\.csv$/); if (m) sheet.cgs[m[1]] = await readAs(f, 'Text'); } }
  const miss = ANIMS.filter(a => !sheet.cgs[a]);
  if (!sheet.atlas || !sheet.cgg || miss.length) { sound('no'); toast('Need unit_anime_*.png, unit_cgg_*.csv and all 12 unit_*_cgs_*.csv files. Missing: ' + [!sheet.atlas && 'picture sheet', !sheet.cgg && 'frame list', ...miss].filter(Boolean).join(', '), 7000); return; }
  S.c.sheet = sheet; sound('ok'); await rebuildArt(); render(); toast('Real sprite files in use. They get your unit\'s ID when sent to the game.');
}
const acts = {
  back, new: () => { sound('ok'); go('start'); }, lib: () => { sound('ok'); go('library'); }, cross: () => { sound('ok'); go('crossovers'); }, backup: () => { sound('ok'); go('backup'); },
  pick: () => { sound('ok'); go('picker'); }, blank: () => newFrom('blank'), more: () => { S.picker.n += 80; render(); },
  pr: e => { S.picker.r = e.dataset.v; S.picker.n = 80; sound('pick'); render(); }, ps: e => { S.picker.src = e.dataset.v; S.picker.n = 80; sound('pick'); render(); },
  kit: e => newFrom('kit', S.byId[e.dataset.id]), xo: e => newFrom('xo', M.CROSSOVERS.find(x => x.key === e.dataset.v)),
  open: async e => { sound('ok'); await openCreation(S.lib.find(c => c.no === Number(e.dataset.no))); },
  awk: async () => { const c = S.c; c.awakened = AW.awakenedOf(c); c.awakened.on = !c.awakened.on; delete c.nvaSheet; sound('pick'); await rebuildArt(); render(); },
  awkcol: async e => { const c = S.c; c.awakened = AW.awakenedOf(c); c.awakened.color = e.dataset.v; delete c.nvaSheet; sound('pick'); await rebuildArt(); render(); },
  awkglow: async () => { const c = S.c; c.awakened = AW.awakenedOf(c); c.awakened.glow = !c.awakened.glow; delete c.nvaSheet; sound('pick'); await rebuildArt(); render(); },
  awkring: async () => { const c = S.c; c.awakened = AW.awakenedOf(c); c.awakened.ring = !c.awakened.ring; delete c.nvaSheet; sound('pick'); await rebuildArt(); render(); },
  awksum: async () => { const c = S.c; c.awakened = AW.awakenedOf(c); c.awakened.summon = !c.awakened.summon; delete c.nvaSheet; sound('pick'); await rebuildArt(); render(); },
  nvasheet: async () => { const c = S.c; const [f] = await pickFile('image/*'); if (!f) return;
    toast('Looking for the figures…'); const img = await loadImage(await readAs(f, 'DataURL'));
    const figs = (await import('./sprite.js')).splitSheet(img, { enabled: c.art.cutout, tolerance: c.art.tolerance });
    if (figs.length < 2) { delete c.nvaSheet; sound('no'); toast('I could only find ' + figs.length + ' figure. The poses need white space between them and a plain background.', 6500); return; }
    const padded = (await import('./sprite.js')).padded; c.nvaPoses = {};
    figs.slice(0, 6).forEach((fg, i) => { const k = POSE_KEYS[i], url = padded(fg, 10).toDataURL('image/png'); if (k === 'ready') c.nvaPicture = url; else c.nvaPoses[k] = url; });
    if (!c.nvaPicture) c.nvaPicture = c.picture;
    sound('done'); toast('NVA pose sheet in use for the NVA form (' + Math.min(6, figs.length) + ' figures, order Ready, Attack, Cast, Hurt, Knocked Out, Victory).', 5000); await rebuildArt(); render(); },
  nvaclear: async () => { delete S.c.nvaPoses; delete S.c.nvaPicture; delete c.nvaSheet; sound('no'); await rebuildArt(); render(); },
  spic: async () => { const [f] = await pickFile('image/*'); if (!f) return; S.c.summonPicture = await readAs(f, 'DataURL'); delete S.c.bannerArt; toast('Making your summon picture…'); await rebuildArt(); sound('done'); render(); },
  spicclear: async () => { delete S.c.summonPicture; delete S.c.bannerArt; await rebuildArt(); sound('pick'); render(); },
  pic: async () => { const [f] = await pickFile('image/*'); if (!f) return; S.c.picture = await readAs(f, 'DataURL'); delete S.c.sheet; if (S.c.poses) delete S.c.poses.ready; toast('Making your sprite…'); await rebuildArt(); sound('done'); render(); },
  sheet: useSheet,
  flip: async () => { S.c.art.flip = !S.c.art.flip; await rebuildArt(); sound('pick'); render(); },
  cut: async () => { S.c.art.cutout = !S.c.art.cutout; await rebuildArt(); sound('pick'); render(); },
  outline: async () => { S.c.art.outline = !S.c.art.outline; await rebuildArt(); sound('pick'); render(); },
  size: async e => { S.c.art.height = Number(e.dataset.v); await rebuildArt(); sound('pick'); render(); },
  preview: openPreview, close: () => { sound('no'); closeOv(); },
  anim: e => { const a = e.dataset.v; S.art.player.play(a); if (S.ref && refCache[(REFS[S.ref] || {}).id]) refCache[REFS[S.ref].id].play(a); sound({ atk: 'slash', magic_atk: 'magic', limit_atk: 'flash', win_before: 'up', dead: 'no' }[a] || 'pick'); },
  rain: async e => { S.ref = (S.ref + 1) % REFS.length; await S.refSet(); e.querySelector('span').textContent = 'Size check: ' + (REFS[S.ref] ? REFS[S.ref].label : 'off'); sound('pick'); },
  rar: async e => { const old = S.c.rarity; S.c.rarity = e.dataset.v; S.c.maxLevel = Number(S.cat.presets.tiers[M.rarityOf(S.c.rarity).tier].max_level) || S.c.maxLevel; sound('pick'); render(); if (old !== S.c.rarity) toast('Rarity set to ' + M.rarityOf(S.c.rarity).label + '. Stats kept; use "Make it feel like" to match.'); },
  feelr: e => { const s = (S.c.feel || '').split(':')[1]; setFeel(e.dataset.v, ['max_p25', 'max_median', 'max_p75'].includes(s) ? s : 'max_median'); render(); },
  feels: e => { const t = (S.c.feel || '').split(':')[0]; setFeel(M.RARITIES.some(r => r.key === t) ? t : S.c.rarity, e.dataset.v); render(); },
  'st-': e => { setStat(e.dataset.s, S.c.stats[e.dataset.s].max - Number(e.dataset.step)); sound('move'); render(); },
  'st+': e => { setStat(e.dataset.s, S.c.stats[e.dataset.s].max + Number(e.dataset.step)); sound('move'); render(); },
  lspick: () => ldPicker('ls'), odpick: () => ldPicker('od'), ldfilt: e => ldPicker(e.dataset.k, e.dataset.v),
  ldsel: e => { const k = e.dataset.k, x = (k === 'ls' ? S.ldcat.leader_skills : S.ldcat.overdrives)[Number(e.dataset.i)]; LD.choose(S.c, k, x); sound('ok'); closeOv();
    toast((k === 'ls' ? 'Leader Skill' : 'Overdrive') + ' picked. Now give it your own name.'); setTimeout(() => { const f = $(k === 'ls' ? '#lsname' : '#odname'); if (f) f.focus(); }, 50); },
  abadd: () => { S.skKind = null; searchOv('ab'); }, lbpick: () => searchOv('lb'), tmrpick: () => searchOv('tmr'),
  abdel: e => { S.c.abilities.splice(Number(e.dataset.i), 1); sound('no'); render(); },
  tmrnone: () => { S.c.tmr = null; sound('no'); render(); },
  stmrpick: () => searchOv('stmr'), stmrnone: () => { S.c.stmr = null; sound('no'); render(); },
  chain: e => { S.c.chainFrom = e.dataset.v || null; sound('pick'); render(); },
  abren: e => { const i = Number(e.dataset.i), a = S.c.abilities[i]; S.rn = i; a.custom = a.custom || { name: '', desc: '' }; sound('open');
    openOv('<div class="win" style="margin:0"><h3 class="o">Rename: ' + esc(a.name) + '</h3><p class="note">It keeps working exactly like ' + esc(a.name) + ' in battle. Only the name and words change.</p>' +
      '<input class="field f" id="rn_name" maxlength="40" placeholder="New name" value="' + esc(a.custom.name) + '"><input class="field f" id="rn_desc" maxlength="120" style="margin-top:8px;font-size:18px" placeholder="What it does, in plain words" value="' + esc(a.custom.desc || a.desc) + '">' +
      '<textarea class="field f" id="rn_long" rows="4" maxlength="600" style="margin-top:8px;font-size:17px;height:auto" placeholder="Full description (the skill\'s detail page). One effect per line.">' + esc((a.custom.long || '').replace(/<br>/g, '\n')) + '</textarea>' +
      '<p class="note" id="rn_hint">Short text shows in lists; the full description shows when you open the skill.</p>' +
      '<div class="row" style="margin-top:10px"><button class="btn red f" data-act="rnclear">Use Game Name</button><span class="grow"></span><button class="btn f" data-act="close">Done</button></div></div>');
    if (!a.custom.long && S.server) api((a.type === 'm' ? 'magic/' : 'ability/') + a.id).then(d => { const g = d && d.explain && d.explain.T7aEx3Mj, el = $('#rn_long');
      if (el && !el.value && isEnglish(g)) { el.placeholder = g.replace(/<br>/g, '\n'); $('#rn_hint').textContent = 'Leave it empty to keep the game\'s full description (shown greyed above).'; } }).catch(() => {}); },
  rnclear: () => { const a = S.c.abilities[S.rn]; if (a) delete a.custom; sound('no'); closeOv(); },
  spick: async e => { const k = e.dataset.k, id = e.dataset.id, c = S.c;
    if (k === 'a' || k === 'm') { const v = (k === 'a' ? S.cat.abil : S.cat.magic)[id]; if (c.abilities.some(a => a.type === k && a.id === id)) { toast('Already has that one.'); return; } const got = VM.addFromSearch(c, k, id); if (got.error) { toast(esc(got.error), 4000); sound('no'); return; } toast('Added ' + esc(v[0]) + '.'); }
    else if (k === 'lb') { c.lb.basedOn = id; toast('Limit Burst now works like ' + esc(S.cat.lbs[id][0]) + '.'); await rebuildArt(); }
    else if (S.sk === 'stmr') c.stmr = M.tmrEntry(S.cat, k, id); else c.tmr = M.tmrEntry(S.cat, k, id);
    sound('ok'); closeOv(); },
  eq: e => { const v = Number(e.dataset.v), q = S.c.equip; const i = q.indexOf(v); i >= 0 ? q.splice(i, 1) : q.push(v); sound('equip'); render(); },
  'res-': e => { S.c.resist[e.dataset.i] -= 10; sound('move'); render(); }, 'res+': e => { S.c.resist[e.dataset.i] += 10; sound('move'); render(); },
  'ail-': e => { S.c.ailments[e.dataset.i] -= 10; sound('move'); render(); }, 'ail+': e => { S.c.ailments[e.dataset.i] += 10; sound('move'); render(); },
  flag: e => { const k = e.dataset.v; S.c.flags[k] = !S.c.flags[k]; sound('pick'); render(); },
  era: e => { S.c.flags.era = e.dataset.v; sound('pick'); render(); },
  save: async () => { await autosave(); sound('save'); toast('Saved to My Units.'); },
  bak1: async () => { await autosave(); download(store.backupOne(S.c), (S.c.name || 'unit').replace(/[^\w\- ]+/g, '').trim().replace(/ +/g, '_') + '.vision'); sound('save'); toast('Backup file made.'); },
  bakall: async () => { const d = new Date().toISOString().slice(0, 10); download(store.backupAll(S.lib), 'sinzero311-visions-' + d + '.vision'); sound('save'); toast('Backed up ' + S.lib.length + ' units.'); },
  restore: async () => { const [f] = await pickFile('.vision,.zip'); if (!f) return;
    try { const got = await store.importFile(await readAs(f, 'ArrayBuffer'), S.cat); let n = 0;
      for (const c of got) { if (S.lib.some(x => x.no === c.no)) c.no = await store.nextNo(); await store.put(c); S.lib = await store.listAll(); n++; }
      sound('done'); toast('Restored ' + n + ' unit' + (n === 1 ? '' : 's') + '.'); render(); } catch (e) { sound('no'); toast(esc(e.message), 6000); } },
  export: () => doExport(false), dlpack: () => doExport(true),
  del: async () => { if (!confirm('Delete ' + S.c.name + '? Make a backup first if you might want it again.')) return; await store.remove(S.c.no); S.lib = await store.listAll(); S.c = null; sound('no'); S.stack = []; go('library', false); },
};
Object.assign(acts, VM.acts, PM.acts);
function wire() {
  $('#stage').addEventListener('click', e => { const t = e.target.closest('[data-act],[data-tab]'); if (!t || t.disabled) return;
    if (t.dataset.tab) { if (S.tab !== t.dataset.tab) { S.tab = t.dataset.tab; sound('pick'); autosave(); render(); $('#main').scrollTop = 0; } return; }
    const fn = acts[t.dataset.act]; if (fn) fn(t); });
  $('#stage').addEventListener('input', e => { const t = e.target, c = S.c;
    if (t.id === 'q') { S.picker.q = t.value; S.picker.n = 80; clearTimeout(wire.h); wire.h = setTimeout(() => { const pos = t.selectionStart; render(); const q = $('#q'); q.focus(); q.setSelectionRange(pos, pos); }, 250); }
    else if (t.id === 'cq') VM.catFilter(t.value);
    else if (t.id === 'sq') { clearTimeout(wire.h); wire.h = setTimeout(() => fillSearch(t.value), 200); }
    else if (PM.typed(t.id, t.value)) { /* help prompt text */ } else if (!c) return; else if (t.id === 'name') { c.name = t.value; $('#hdr .title').textContent = t.value || 'New Unit'; }
    else if (t.id === 'story') c.story = t.value; else if (t.id === 'summonLine') c.summonLine = t.value;
    else if (t.id && t.id.startsWith('ln_')) { c.lines = c.lines || {}; c.lines[t.id.slice(3)] = t.value; }
    else if (t.id === 'prism_name') { c.prism = { name: t.value }; }
    else if (t.id === 'tw_tmr' || t.id === 'tw_stmr') { const e = c[t.id.slice(3)]; if (e) e.customName = t.value; }
    else if (t.id === 'rn_name' || t.id === 'rn_desc' || t.id === 'rn_long') { const a = c.abilities[S.rn]; if (a) { a.custom = a.custom || { name: '', desc: '' }; a.custom[t.id.slice(3)] = t.value; } }
    else if (t.id === 'lsname') { if (c.ls) c.ls.name = t.value; } else if (t.id === 'odname') { if (c.od) c.od.name = t.value; }
    else if (t.id === 'lbname') c.lb.name = t.value; else if (t.id === 'lbdesc') c.lb.desc = t.value; });
  $('#stage').addEventListener('change', e => { const t = e.target; if (t.dataset.stat) { setStat(t.dataset.stat, t.value); render(); } });
}
async function boot() {
  fit(); addEventListener('resize', fit); wire();
  S.cat = await (await fetch('data/catalog.json')).json(); for (const u of S.cat.units) S.byId[u.id] = u; M.setPresets(S.cat.presets);
  VM.setup({ S, esc, UI, openOv, closeOv, render, sound, toast, searchOv }); PM.setup({ S, esc, openOv, closeOv, render, sound, toast, rebuildArt, pickFile, readAs }); await VM.loadPool();
  try { await api('ping'); S.server = true; } catch (e) { S.server = false; }
  S.lib = await store.listAll();
  initPad({ onBack: back, onTab: d => { if (S.screen !== 'editor') return; const i = TABS.findIndex(t => t[0] === S.tab); S.tab = TABS[(i + d + TABS.length) % TABS.length][0]; sound('pick'); render(); },
    onStart: () => { if (S.screen === 'editor') { S.tab = 'finish'; render(); } }, sound });
  render(); window.VF = S; document.body.dataset.ready = '1';
}
boot();
