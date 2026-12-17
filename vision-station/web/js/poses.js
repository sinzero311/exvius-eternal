// Pose pictures: slot cards with live previews, one-picture pose sheets, and the "How to make your pose pictures" help.
import { POSE_KEYS, MAX_FRAMES, cutout, loadImage, splitSheet, padded, decodeAnimation } from './sprite.js';
export const POSES = [
  { key: 'ready', label: 'Ready', demo: 'idle', then: 'idle', tip: 'Standing, ready to fight. The main picture.', pose: 'standing ready for battle, feet planted, weapon held ready' },
  { key: 'atk', label: 'Attack', demo: 'atk', then: 'idle', tip: 'Lunging with a swing.', pose: 'mid-attack, lunging forward and swinging the weapon' },
  { key: 'cast', label: 'Cast', demo: 'magic_atk', then: 'idle', tip: 'Casting magic.', pose: 'casting magic, one hand raised with a glowing ball of magic' },
  { key: 'hurt', label: 'Hurt / Low HP', demo: 'dying', then: 'dying', tip: 'Kneeling or hunched over.', pose: 'kneeling on one knee, hurt, head low, weapon resting on the ground' },
  { key: 'ko', label: 'Knocked Out', demo: 'dead', then: 'dead', tip: 'Lying flat on the ground.', pose: 'knocked out, lying flat on their back on the ground, eyes closed' },
  { key: 'win', label: 'Victory', demo: 'win_before', then: 'win', tip: 'Cheering.', pose: 'victory cheer, weapon raised high in one hand, mouth open in a cheer' },
];
const STYLE = 'in the style of Final Fantasy Brave Exvius (FFBE) unit sprites. Chibi proportions, about 3 heads tall, with a big readable head and simple shapes. Crisp hand-placed pixels with no blur, a dark outline, and few flat colors (a small palette). Facing LEFT, side-on. Plain solid white background, no shadow, no text, no frame.';
export const TIPS = ['Use the same character in every picture: same outfit, same colors, same size.', 'Always face LEFT, like the game\'s units.', 'Plain white background, nothing else in the picture.', 'Chibi, about 3 heads tall, with a big head. It stays readable when it shrinks to battle size.', 'Few flat colors. Tiny details turn into mush at battle size.', 'Keep the whole body in the picture, with a little white space around it.'];
export function promptFor(mode, poseKey, who) {
  const c = (who || '').trim() || '[CHARACTER]';
  if (mode === 'sheet') return 'Create ONE pose sheet of ' + c + ', ' + STYLE + ' The sheet holds six separate figures of the SAME character at the SAME size with the same outfit and colors, arranged in 2 rows of 3 with wide white gaps between them so nothing touches or overlaps. Row 1, left to right: (1) ' + POSES[0].pose + '; (2) ' + POSES[1].pose + '; (3) ' + POSES[2].pose + '. Row 2, left to right: (4) ' + POSES[3].pose + '; (5) ' + POSES[4].pose + '; (6) ' + POSES[5].pose + '.';
  const p = POSES.find(x => x.key === poseKey) || POSES[0];
  return 'Create a pixel-art battle sprite of ' + c + ', ' + STYLE + ' Pose: ' + p.pose + '. One figure only, whole body in view. Keep the same character, outfit, colors and size as my other pose pictures.';
}

let X = null, clock = {}; const P = { help: { mode: 'single', pose: 'ready', who: '' }, sheet: null };
export function setup(ctx) { X = ctx; }
const hasPic = k => k === 'ready' ? !!X.S.c.picture : !!((X.S.c.poses || {})[k]);
const framesOf = k => { const v = (X.S.c.poses || {})[k]; return Array.isArray(v) ? v.length : 0; };
const adjOf = k => ((X.S.c.art.poseAdj || {})[k]) || 100;

// ---------- the Pose Pictures window on the Look tab ----------
export function view() {
  const c = X.S.c, esc = X.esc;
  const card = p => {
    const filled = hasPic(p.key), isReady = p.key === 'ready', shr = X.S.art && X.S.art.shrunk && X.S.art.shrunk[p.key];
    return '<div class="pcard"><div class="pname o">' + p.label + (isReady ? ' <span class="dim" style="font-size:14px">(required)</span>' : '') + '</div>' +
      '<button class="pv f" data-act="' + (isReady ? 'pic' : 'ppic') + '" data-v="' + p.key + '" aria-label="' + p.label + ' picture"><canvas class="pvc" data-pose="' + p.key + '" width="190" height="160"></canvas>' +
      '<span class="pbadge o">' + (filled ? (framesOf(p.key) > 1 ? framesOf(p.key) + ' frames · tap to change' : 'Tap to change') : isReady ? 'Tap to add' : 'Tap to add (optional)') + '</span></button>' +
      '<div class="note" style="margin:2px 0 4px;text-align:center">' + (filled || isReady ? esc(p.tip) : 'Empty: this move uses the Ready picture.') + (shr ? ' <span class="red">Very wide, so it was shrunk to fit.</span>' : '') + '</div>' +
      (isReady ? '' : '<div class="row center">' + (filled ? '<button class="btn small f" data-act="psmall" data-v="' + p.key + '" aria-label="Smaller">−</button><span class="o" style="font-size:16px;min-width:56px;text-align:center">' + adjOf(p.key) + '%</span><button class="btn small f" data-act="pbig" data-v="' + p.key + '" aria-label="Bigger">+</button><button class="btn small f" data-act="pclear" data-v="' + p.key + '">Clear</button>' : '') + '</div>') + '</div>';
  };
  return '<div class="win"><h3 class="o">Pose Pictures</h3>' +
    '<p class="note">Optional. Give each move its own picture so the moves look drawn instead of one picture tilting. Every picture is sized to match your Ready picture, with the feet on the same ground line.</p>' +
    '<div class="pgrid">' + POSES.map(card).join('') + '</div>' +
    '<div class="row wrap" style="margin-top:10px"><button class="btn f grow" data-act="psheet">One Picture With All Poses</button><button class="btn f grow" data-act="panim">An Animated Picture (GIF)</button></div><div class="row wrap"><button class="btn f grow" data-act="phelp">How to Make Pose Pictures</button></div>' +
    '<p class="note">A pose picture that looks too big or small next to the others? Use − and + under it.</p></div>';
}

// ---------- live previews (called every frame from the Look tab loop) ----------
export function tick() {
  const S = X.S; const cvs = document.querySelectorAll('#main canvas.pvc'); if (!cvs.length) return;
  for (const cv of cvs) {
    const k = cv.dataset.pose, x = cv.getContext('2d'); x.imageSmoothingEnabled = false; x.clearRect(0, 0, cv.width, cv.height);
    const g = x.createLinearGradient(0, 0, 0, cv.height); g.addColorStop(0, '#1a2a52'); g.addColorStop(1, '#0b1330'); x.fillStyle = g; x.fillRect(0, 0, cv.width, cv.height);
    if (!S.art || !S.art.pv) { x.fillStyle = '#9fb2d8'; x.font = '16px FFBE'; x.textAlign = 'center'; x.fillText(k === 'ready' ? 'Add a picture' : 'Add Ready first', cv.width / 2, cv.height / 2 + 6); continue; }
    const pl = S.art.pv[k], info = POSES.find(p => p.key === k); if (!pl) continue;
    clock[k] = (clock[k] || 0) + 1; if (!pl.started) { pl.started = true; pl.play(info.demo, info.then); }
    else if (pl.anim === 'idle' && info.demo !== 'idle') { pl.rest = (pl.rest || 0) + 1; if (pl.rest > 10) { pl.rest = 0; pl.play(info.demo, info.then); } } // a finished move starts again after a short rest
    pl.step(); x.globalAlpha = hasPic(k) ? 1 : 0.55; pl.draw(x, 112, 118, 1.1); x.globalAlpha = 1;
  }
}
export function reset() { clock = {}; }

// ---------- sheet / animation overlay ----------
// One overlay for both: a pose sheet (every figure goes to its own slot, no repeats) and an animated picture (several frames may share a slot).
function sheetHtml() {
  const sh = P.sheet, esc = X.esc, multi = sh.multi;
  const cards = sh.figs.map((f, i) => { const a = sh.assign[i], lab = a ? POSES.find(p => p.key === a).label : 'Skip';
    return '<div class="fcard"><div class="fthumb"><img src="' + sh.thumbs[i] + '" alt="' + (multi ? 'Frame ' : 'Figure ') + (i + 1) + '"></div><div class="o" style="font-size:14px;text-align:center">' + (multi ? 'Frame ' : 'Figure ') + (i + 1) + '</div>' +
      '<div class="row center"><button class="btn small f" data-act="sprev" data-v="' + i + '" aria-label="Previous pose">◀</button><span class="o flab' + (a ? '' : ' dim') + '">' + lab + '</span><button class="btn small f" data-act="snext" data-v="' + i + '" aria-label="Next pose">▶</button></div></div>'; }).join('');
  const missing = POSES.filter(p => !sh.assign.includes(p.key)).map(p => p.label);
  const counts = multi ? POSES.map(p => [p.label, sh.assign.filter(a => a === p.key).length]).filter(x => x[1] > 1).map(x => x[0] + ' ' + x[1] + ' frames' + (x[1] > MAX_FRAMES ? ' (' + MAX_FRAMES + ' evenly spaced frames will be used)' : '')) : [];
  return '<div class="win" style="margin:0"><h3 class="o">' + (multi ? 'Pick Frames for Each Move' : 'Pick Each Pose') + '</h3>' +
    (multi ? '<p class="note">I found <b>' + sh.figs.length + '</b> frames' + (sh.total > sh.figs.length ? ' (thinned from ' + sh.total + ')' : '') + '. Tap ◀ ▶ under a frame to choose its move, or use every frame for one move below. Several frames on one move play as that move\'s animation (up to ' + MAX_FRAMES + ').</p>' +
      '<div class="sect o">Use every frame for</div><div class="row wrap">' + POSES.map(p => '<button class="chip f" data-act="sall" data-v="' + p.key + '">' + p.label + '</button>').join('') + '</div>'
     : '<p class="note">I found <b>' + sh.figs.length + '</b> figures in your picture. I guessed the order: Ready, Attack, Cast, Hurt, Knocked Out, Victory. Use ◀ ▶ under a figure to change its pose. Picking a pose another figure has swaps them.</p>') +
    '<div class="figgrid' + (sh.figs.length > 6 ? ' many' : '') + '">' + cards + '</div>' + (counts.length ? '<p class="note gold">' + esc(counts.join(' · ')) + '</p>' : '') +
    (missing.length ? '<p class="note">Not filled from this picture: ' + esc(missing.join(', ')) + '. Those keep what they have now.</p>' : '') +
    '<div class="row" style="margin-top:8px"><button class="btn f grow" data-act="sgo">Use These</button><button class="btn f" data-act="close">Cancel</button></div></div>';
}
function showSheet() { const el = document.querySelector('#ov .scroll'); if (el) { const st = el.scrollTop; el.innerHTML = sheetHtml(); el.scrollTop = st; const f = document.querySelector('#ov .f'); if (f) f.focus({ preventScroll: true }); } }
const thumbOf = fc => { const t = document.createElement('canvas'), k = Math.min(1, 120 / fc.width, 120 / fc.height); t.width = Math.max(1, Math.round(fc.width * k)); t.height = Math.max(1, Math.round(fc.height * k)); const x = t.getContext('2d'); x.imageSmoothingQuality = 'high'; x.drawImage(fc, 0, 0, t.width, t.height); return t.toDataURL(); };
async function openSheet() {
  const c = X.S.c; const [f] = await X.pickFile('image/*'); if (!f) return;
  X.toast('Looking for the figures…'); const url = await X.readAs(f, 'DataURL'), img = await loadImage(url);
  const figs = splitSheet(img, { enabled: c.art.cutout, tolerance: c.art.tolerance });
  if (figs.length < 2) { X.sound('no'); X.toast('I could only find ' + figs.length + ' figure. Make sure the poses have white space between them and a plain background.', 6500); return; }
  P.sheet = { figs, thumbs: figs.map(thumbOf), assign: figs.map((_, i) => POSE_KEYS[i] || null), multi: false };
  X.sound('open'); X.openOv(sheetHtml());
}
async function openAnim() {
  const c = X.S.c; const [f] = await X.pickFile('image/gif,image/webp,image/apng,image/png,.gif,.webp,.apng'); if (!f) return;
  X.toast('Opening the animation…');
  try {
    const buf = await f.arrayBuffer(), type = f.type || (/\.gif$/i.test(f.name) ? 'image/gif' : /\.webp$/i.test(f.name) ? 'image/webp' : 'image/png');
    const { frames, total } = await decodeAnimation(buf, type, 48), figs = frames.map(fc => cutout(fc, { enabled: c.art.cutout, tolerance: c.art.tolerance })).filter(fc => fc.width > 2 && fc.height > 2);
    if (figs.length < 2) throw new Error('I could not find a character in those frames.');
    P.sheet = { figs, thumbs: figs.map(thumbOf), assign: figs.map((_, i) => figs.length <= 6 ? POSE_KEYS[i] : 'ready'), multi: true, total };
    X.sound('open'); X.openOv(sheetHtml());
  } catch (e) { X.sound('no'); X.toast(X.esc(e.message || String(e)), 7000); }
}
function cycle(i, d) {
  const sh = P.sheet, opts = [...POSE_KEYS, null], cur = opts.indexOf(sh.assign[i]); const nx = opts[(cur + d + opts.length) % opts.length];
  if (nx && !sh.multi) { const j = sh.assign.findIndex((a, q) => a === nx && q !== i); if (j >= 0) sh.assign[j] = sh.assign[i]; }
  sh.assign[i] = nx; X.sound('pick'); showSheet();
}
async function applySheet() {
  const c = X.S.c, sh = P.sheet; if (!sh) return; c.poses = c.poses || {}; const note = [];
  for (const k of POSE_KEYS) {
    let idx = sh.assign.map((a, i) => a === k ? i : -1).filter(i => i >= 0); if (!idx.length) continue;
    if (idx.length > MAX_FRAMES) { idx = Array.from({ length: MAX_FRAMES }, (_, q) => idx[Math.round(q * (idx.length - 1) / (MAX_FRAMES - 1))]); note.push(POSES.find(p => p.key === k).label); }
    const urls = idx.map(i => padded(sh.figs[i], 10).toDataURL('image/png'));
    if (k === 'ready') { c.picture = urls[0]; delete c.sheet; if (urls.length > 1) c.poses.ready = urls; else delete c.poses.ready; }
    else if (k === 'ko') c.poses.ko = urls[urls.length - 1];   // knocked out holds one picture
    else c.poses[k] = urls.length > 1 ? urls : urls[0];
  }
  if (!c.picture) { X.sound('no'); X.toast('Pick one figure as Ready first. It sets the size for all the others.', 6000); return; }
  P.sheet = null; X.sound('done'); X.toast('Making your sprite…' + (note.length ? ' (Thinned to ' + MAX_FRAMES + ' frames: ' + note.join(', ') + ')' : ''), 5000); await X.rebuildArt(); X.closeOv();
}
function setAll(k) { const sh = P.sheet; if (!sh) return; sh.assign = sh.assign.map(() => k); X.sound('pick'); showSheet(); }

// ---------- help panel ----------
function helpHtml() {
  const h = P.help, esc = X.esc;
  return '<div class="win" style="margin:0"><h3 class="o">How to Make Your Pose Pictures</h3>' +
    '<p class="note">Any picture maker works (Gemini, an artist, your own drawing). Copy the prompt below, put your character in, and make one picture per pose, or one picture with all six.</p>' +
    '<div class="row wrap"><button class="chip f' + (h.mode === 'single' ? ' on' : '') + '" data-act="hmode" data-v="single">One picture per pose</button><button class="chip f' + (h.mode === 'sheet' ? ' on' : '') + '" data-act="hmode" data-v="sheet">One sheet, all poses</button></div>' +
    (h.mode === 'single' ? '<div class="sect o">Which pose?</div><div class="row wrap">' + POSES.map(p => '<button class="chip f' + (h.pose === p.key ? ' on' : '') + '" data-act="hpose" data-v="' + p.key + '">' + p.label + '</button>').join('') + '</div>' : '') +
    '<div class="sect o">Who is it?</div><input class="field f" id="pchar" maxlength="200" placeholder="[CHARACTER]: describe your character" value="' + esc(h.who) + '">' +
    '<textarea class="field f" id="pprompt" readonly rows="9" style="margin-top:8px;font-size:15px">' + esc(promptFor(h.mode, h.pose, h.who)) + '</textarea>' +
    '<button class="btn wide f" data-act="hcopy" style="margin-top:6px">Copy the Prompt</button>' +
    '<div class="sect o">Tips</div><div class="note">' + TIPS.map(t => '• ' + esc(t)).join('<br>') + '</div>' +
    (h.mode === 'sheet' ? '<p class="note">Have an animated GIF of your character instead? Press <b class="gold">An Animated Picture (GIF)</b>. It must have a plain background.</p><p class="note">After you get the sheet, press <b class="gold">One Picture With All Poses</b> and I will cut the figures apart for you. They need white space between them.</p>' : '<p class="note">Make the Ready picture first, then the others. Ask for the same character each time.</p>') +
    '<button class="btn wide f" data-act="close" style="margin-top:8px">Close</button></div>';
}
export function typed(id, v) { if (id === 'pchar') { P.help.who = v; const t = document.getElementById('pprompt'); if (t) t.value = promptFor(P.help.mode, P.help.pose, v); return true; } return false; }
function refreshHelp() { const el = document.querySelector('#ov .scroll'); if (!el) return; const had = document.activeElement && document.activeElement.id === 'pchar'; el.innerHTML = helpHtml(); const f = el.querySelector(had ? '#pchar' : '.f'); if (f) f.focus({ preventScroll: true }); }
async function copy() {
  const t = document.getElementById('pprompt'); if (!t) return; let ok = false;
  try { await navigator.clipboard.writeText(t.value); ok = true; } catch (e) { try { t.removeAttribute('readonly'); t.select(); ok = document.execCommand('copy'); t.setAttribute('readonly', ''); } catch (e2) {} }
  X.sound(ok ? 'ok' : 'no'); X.toast(ok ? 'Copied. Paste it into your picture maker.' : 'Press and hold the text to copy it.', 4000);
}

export const acts = {
  ppic: async t => { const k = t.dataset.v, c = X.S.c; if (!c.picture) { X.sound('no'); X.toast('Add the Ready picture first. It sets the size for the others.'); return; }
    const [f] = await X.pickFile('image/*'); if (!f) return; c.poses = c.poses || {}; c.poses[k] = await X.readAs(f, 'DataURL'); X.toast('Making your sprite…'); await X.rebuildArt(); X.sound('done'); X.render(); },
  pclear: async t => { const c = X.S.c, k = t.dataset.v; if (c.poses) delete c.poses[k]; if (c.art.poseAdj) delete c.art.poseAdj[k]; X.sound('no'); await X.rebuildArt(); X.render(); },
  pbig: t => adj(t.dataset.v, 5), psmall: t => adj(t.dataset.v, -5),
  psheet: () => { if (!X.S.c) return; return openSheet(); }, panim: () => { if (!X.S.c) return; return openAnim(); }, sall: t => setAll(t.dataset.v),
  sprev: t => cycle(+t.dataset.v, -1), snext: t => cycle(+t.dataset.v, 1), sgo: applySheet,
  phelp: () => { X.sound('open'); X.openOv(helpHtml()); },
  hmode: t => { P.help.mode = t.dataset.v; X.sound('pick'); refreshHelp(); },
  hpose: t => { P.help.pose = t.dataset.v; X.sound('pick'); refreshHelp(); },
  hcopy: copy,
};
async function adj(k, d) { const c = X.S.c; c.art.poseAdj = c.art.poseAdj || {}; c.art.poseAdj[k] = Math.max(60, Math.min(150, adjOf(k) + d)); X.sound('pick'); await X.rebuildArt(); X.render(); }
