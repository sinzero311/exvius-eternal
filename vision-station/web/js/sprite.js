// Vision Forge: one-picture-to-sprite pipeline + FFBE CGG/CGS renderer.
// Output follows the game's own unit art format (verified against Rain 100000102 from the game's unit CPK):
//   unit_anime_<id>.png  parts atlas (page 0)
//   unit_cgg_<id>.csv    one row per frame: anchor,partCount, then 11 fields per part:
//                        x,y,flip,blend,opacity,rotate,texX,texY,w,h,page   (rows end with a trailing comma)
//   unit_<anim>_cgs_<id>.csv  timeline rows: frameIndex,xOffset,yOffset,delay,
//   unit_icon_<id>.png (56x38 like the game's), unit_ills_<id>.png (full-body list picture)
export const ANIMS = ['idle', 'atk', 'move', 'jump', 'standby', 'magic_standby', 'magic_atk', 'limit_atk', 'dying', 'dead', 'win_before', 'win'];
export const ANIM_LABELS = { idle: 'Standing', atk: 'Attack', move: 'Step', jump: 'Jump', standby: 'Ready', magic_standby: 'Charging magic',
  magic_atk: 'Cast magic', limit_atk: 'Limit Burst', dying: 'Low HP', dead: 'Knocked out', win_before: 'Victory (start)', win: 'Victory' };

const canvas = (w, h) => { const c = document.createElement('canvas'); c.width = Math.max(1, Math.round(w)); c.height = Math.max(1, Math.round(h)); return c; };
export function loadImage(src) { return new Promise((ok, bad) => { const i = new Image(); i.onload = () => ok(i); i.onerror = bad; i.src = src; }); }

// ---------- 1. cut the picture out of its background ----------
export function cutout(img, { tolerance = 40, enabled = true, maxSide = 900, keepSize = false } = {}) {
  const k = Math.min(1, maxSide / Math.max(img.width, img.height));
  const c = canvas(img.width * k, img.height * k), x = c.getContext('2d', { willReadFrequently: true });
  x.imageSmoothingQuality = 'high'; x.drawImage(img, 0, 0, c.width, c.height);
  const W = c.width, H = c.height, d = x.getImageData(0, 0, W, H), p = d.data;
  let transparentBorder = 0, border = [];
  for (let i = 0; i < W; i++) border.push(i, i + (H - 1) * W);
  for (let j = 0; j < H; j++) border.push(j * W, j * W + W - 1);
  for (const b of border) if (p[b * 4 + 3] < 250) transparentBorder++;
  if (enabled && transparentBorder < border.length * 0.05) {
    // background colour = median of the border
    const ch = [0, 1, 2].map(o => border.map(b => p[b * 4 + o]).sort((a, b) => a - b)[border.length >> 1]);
    const dist = i => Math.abs(p[i * 4] - ch[0]) + Math.abs(p[i * 4 + 1] - ch[1]) + Math.abs(p[i * 4 + 2] - ch[2]);
    const seen = new Uint8Array(W * H), stack = [];
    for (const b of border) if (dist(b) <= tolerance * 3) { seen[b] = 1; stack.push(b); }
    while (stack.length) {
      const i = stack.pop(); p[i * 4 + 3] = 0;
      const xx = i % W, yy = (i / W) | 0;
      for (const n of [xx > 0 ? i - 1 : -1, xx < W - 1 ? i + 1 : -1, yy > 0 ? i - W : -1, yy < H - 1 ? i + W : -1])
        if (n >= 0 && !seen[n]) { seen[n] = 1; if (dist(n) <= tolerance * 3) stack.push(n); }
    }
    // soften the edge a little
    for (let i = 0; i < W * H; i++) if (p[i * 4 + 3] && !seen[i]) {
      const xx = i % W, yy = (i / W) | 0;
      const nearCut = (xx > 0 && !p[(i - 1) * 4 + 3]) || (xx < W - 1 && !p[(i + 1) * 4 + 3]) || (yy > 0 && !p[(i - W) * 4 + 3]) || (yy < H - 1 && !p[(i + W) * 4 + 3]);
      if (nearCut && dist(i) <= tolerance * 4.5) p[i * 4 + 3] = 140;
    }
    x.putImageData(d, 0, 0);
  }
  return keepSize ? c : trim(c);
}
export function trim(c) {
  const x = c.getContext('2d', { willReadFrequently: true }), d = x.getImageData(0, 0, c.width, c.height).data;
  let x0 = c.width, y0 = c.height, x1 = -1, y1 = -1;
  for (let y = 0; y < c.height; y++) for (let xx = 0; xx < c.width; xx++) if (d[(y * c.width + xx) * 4 + 3] > 16) {
    if (xx < x0) x0 = xx; if (xx > x1) x1 = xx; if (y < y0) y0 = y; if (y > y1) y1 = y; }
  if (x1 < 0) return c;
  const o = canvas(x1 - x0 + 1, y1 - y0 + 1); o.getContext('2d').drawImage(c, -x0, -y0); return o;
}

// ---------- 2. battle-size body (pixel sprite look) ----------
export function makeBody(cut, { height = 96, maxWidth = 150, flip = false, outline = true } = {}) {
  let k = height / cut.height; if (cut.width * k > maxWidth) k = maxWidth / cut.width;
  const w = Math.max(8, Math.round(cut.width * k)), h = Math.max(8, Math.round(cut.height * k));
  // two-step downscale keeps detail
  const mid = canvas(w * 2, h * 2), mx = mid.getContext('2d'); mx.imageSmoothingQuality = 'high'; mx.drawImage(cut, 0, 0, mid.width, mid.height);
  const pad = outline ? 1 : 0, b = canvas(w + pad * 2, h + pad * 2), bx = b.getContext('2d', { willReadFrequently: true });
  bx.imageSmoothingQuality = 'high';
  if (flip) { bx.translate(b.width, 0); bx.scale(-1, 1); }
  bx.drawImage(mid, pad, pad, w, h); bx.setTransform(1, 0, 0, 1, 0, 0);
  const d = bx.getImageData(0, 0, b.width, b.height), p = d.data;
  for (let i = 3; i < p.length; i += 4) p[i] = p[i] > 110 ? 255 : 0; // hard edges like sprite art
  if (outline) {
    const a = new Uint8Array(b.width * b.height); for (let i = 0; i < a.length; i++) a[i] = p[i * 4 + 3];
    for (let y = 0; y < b.height; y++) for (let xx = 0; xx < b.width; xx++) {
      const i = y * b.width + xx; if (a[i]) continue;
      if ((xx && a[i - 1]) || (xx < b.width - 1 && a[i + 1]) || (y && a[i - b.width]) || (y < b.height - 1 && a[i + b.width])) {
        p[i * 4] = 16; p[i * 4 + 1] = 14; p[i * 4 + 2] = 28; p[i * 4 + 3] = 255; }
    }
  }
  bx.putImageData(d, 0, 0); return b;
}
function silhouette(body, rgb) {
  const c = canvas(body.width, body.height), x = c.getContext('2d'); x.drawImage(body, 0, 0);
  x.globalCompositeOperation = 'source-in'; x.fillStyle = rgb; x.fillRect(0, 0, c.width, c.height); return c;
}
function slashArc(size = 112) {
  const c = canvas(size, size), x = c.getContext('2d'); const g = x.createLinearGradient(0, 0, size, size);
  g.addColorStop(0, 'rgba(255,255,255,0)'); g.addColorStop(0.5, 'rgba(200,240,255,1)'); g.addColorStop(1, 'rgba(255,255,255,0)');
  x.strokeStyle = g; x.lineCap = 'round';
  for (const [r, w] of [[size * 0.42, 9], [size * 0.36, 4]]) { x.lineWidth = w; x.beginPath(); x.arc(size * 0.62, size * 0.5, r, Math.PI * 0.65, Math.PI * 1.4); x.stroke(); }
  return c;
}
function magicCircle(size = 96) {
  const c = canvas(size, size), x = c.getContext('2d'), m = size / 2;
  x.strokeStyle = 'rgba(150,220,255,0.95)'; x.lineWidth = 2;
  for (const r of [m - 2, m - 10]) { x.beginPath(); x.arc(m, m, r, 0, Math.PI * 2); x.stroke(); }
  x.beginPath(); for (let i = 0; i <= 6; i++) { const a = i * Math.PI * 2 / 6 * 2 - Math.PI / 2; x[i ? 'lineTo' : 'moveTo'](m + Math.cos(a) * (m - 10), m + Math.sin(a) * (m - 10)); } x.stroke();
  x.fillStyle = 'rgba(200,240,255,0.9)';
  for (let i = 0; i < 12; i++) { const a = i * Math.PI / 6; x.fillRect(m + Math.cos(a) * (m - 6) - 1.5, m + Math.sin(a) * (m - 6) - 1.5, 3, 3); }
  return c;
}
function sparkle(size = 24) {
  const c = canvas(size, size), x = c.getContext('2d'), m = size / 2;
  const g = x.createRadialGradient(m, m, 0, m, m, m); g.addColorStop(0, 'rgba(255,255,230,1)'); g.addColorStop(1, 'rgba(255,220,120,0)');
  x.fillStyle = g; x.beginPath(); x.moveTo(m, 0); x.lineTo(m + 3, m - 3); x.lineTo(size, m); x.lineTo(m + 3, m + 3); x.lineTo(m, size); x.lineTo(m - 3, m + 3); x.lineTo(0, m); x.lineTo(m - 3, m - 3); x.closePath(); x.fill();
  return c;
}

// ---------- 3. pose pictures ----------
// Optional extra pictures: Attack, Cast, Hurt, Knocked out, Victory (and a moving Ready). Each can be ONE picture or a short run of frames (from a GIF).
// Ready (the main picture) sets the scale and the feet line.
export const POSE_KEYS = ['ready', 'atk', 'cast', 'hurt', 'ko', 'win'];
export const MAX_FRAMES = 8; // frames per move
const FEET = 8; // drawn bottom edge of the body: median of 29 game units (research/sprite_drawn_size.json)
export const LIMITS = { atlas: 1024, frames: 120, partW: 150 }; // real units: atlas up to 1040x1280, 84-86 frames; our body parts stay <= 150 px wide like the device-tested pack
function feetCenter(c) { // x centre of the lowest fifth of the figure (where the feet are)
  const d = c.getContext('2d', { willReadFrequently: true }).getImageData(0, 0, c.width, c.height).data; let bottom = -1;
  for (let y = c.height - 1; y >= 0 && bottom < 0; y--) for (let x = 0; x < c.width; x++) if (d[(y * c.width + x) * 4 + 3] > 16) { bottom = y; break; }
  if (bottom < 0) return c.width / 2;
  const top = Math.max(0, bottom - Math.ceil(c.height * 0.2)); let sx = 0, n = 0;
  for (let y = top; y <= bottom; y++) for (let x = 0; x < c.width; x++) if (d[(y * c.width + x) * 4 + 3] > 16) { sx += x; n++; }
  return n ? sx / n : c.width / 2;
}
// "Core" size of a figure: its height (or, lying down, its length) not counting thin parts like a raised sword or a long cape tip.
// Rows (or columns) at least half as wide as the typical row count. Two pictures of one character match when their cores match.
function coreSize(c, vertical = true) {
  const d = c.getContext('2d', { willReadFrequently: true }).getImageData(0, 0, c.width, c.height).data, n = vertical ? c.height : c.width, cnt = new Array(n).fill(0);
  for (let y = 0; y < c.height; y++) for (let x = 0; x < c.width; x++) if (d[(y * c.width + x) * 4 + 3] > 16) cnt[vertical ? y : x]++;
  const nz = cnt.filter(v => v > 0).sort((a, b) => a - b); if (!nz.length) return n;
  const thr = nz[nz.length >> 1] * 0.5; let a = cnt.findIndex(v => v >= thr), b = cnt.length - 1; while (b > 0 && cnt[b] < thr) b--; return Math.max(1, b - a + 1);
}
const asList = v => !v ? [] : Array.isArray(v) ? v : [v];
// cuts: { ready?, atk, cast, hurt, ko, win }: each a cut-out canvas or a list of them (a run of frames).
// Every standing frame gets the SAME character height as Ready and the same feet spot; the knocked-out pose lies flat, so it is sized by its length
// and sits on the same ground line. Returns { poses: { key: { seq: [{canvas, ax}], rep } }, shrunk }.
export function makePoseBodies(ready, cuts, { flip = false, outline = true, adjust = {} } = {}) {
  const pad = outline ? 1 : 0, rcore = coreSize(ready, true), rfc = feetCenter(ready), out = {}, shrunk = {};
  for (const k of POSE_KEYS) {
    const list = asList(cuts[k]).slice(0, MAX_FRAMES); if (!list.length || (k === 'ready' && list.length < 2)) continue; const a = (adjust[k] || 100) / 100, seq = [];
    for (const cut of list) {
      let b;
      if (k === 'ko') { const sc = rcore * 1.05 * a / coreSize(cut, false), want = Math.max(8, Math.round(cut.height * sc)); b = makeBody(cut, { height: want, maxWidth: LIMITS.partW, flip, outline });
        if (b.height - pad * 2 < want * 0.95) shrunk[k] = true; seq.push({ canvas: b, ax: Math.round(b.width / 2) }); }
      else { const sc = rcore * a / coreSize(cut, true), want = Math.max(8, Math.round(cut.height * sc)); b = makeBody(cut, { height: want, maxWidth: LIMITS.partW, flip, outline });
        if (b.height - pad * 2 < want * 0.95) shrunk[k] = true; seq.push({ canvas: b, ax: Math.round(feetCenter(b) - rfc + Math.round(ready.width / 2)) }); }
    }
    out[k] = { seq, rep: k === 'ko' ? seq.length - 1 : (k === 'atk' || k === 'cast') ? (seq.length - 1) >> 1 : 0 };
  }
  return { poses: out, shrunk };
}

// ---------- 4. atlas + frames + timelines ----------
function shadowTile(ew) { // soft black ellipse, like the one the game puts under every unit (64x24 tile, ~36x12 visible, peak alpha ~64%)
  const w = Math.round(ew + 28) & ~1, c = canvas(w, 24), x = c.getContext('2d');
  x.translate(w / 2, 12); x.scale(ew / 2, 7); const g = x.createRadialGradient(0, 0, 0, 0, 0, 1);
  g.addColorStop(0, 'rgba(0,0,0,.64)'); g.addColorStop(0.6, 'rgba(0,0,0,.4)'); g.addColorStop(1, 'rgba(0,0,0,0)');
  x.fillStyle = g; x.beginPath(); x.arc(0, 0, 1, 0, Math.PI * 2); x.fill(); return c;
}
// hitFrames: the template's attack frames (F_UNIT_MST a9DvZ70c) so damage lines up; lbFrames from the LB row.
// poses: optional output of makePoseBodies. An empty pose falls back to the Ready picture's moves; a run of frames plays across the move's own timing.
// Part order inside a frame: the game draws the FIRST part on top and the LAST part underneath (real units: glow first, weapon, body, shadow last),
// so frames are written top-first. Parts are authored here bottom-first and flipped when written.
export function buildArtPack(body, { hitFrames = [15, 36], lbFrames = [3, 42], poses = {} } = {}) {
  const P = {}; for (const k of POSE_KEYS) if (poses && poses[k] && poses[k].seq && poses[k].seq.length) P[k] = poses[k];
  const W = body.width, H = body.height, gap = 2, off = {}, rep = k => P[k].rep || 0;
  const items = [['body', body], ['white', silhouette(body, '#ffffff')]]; const rbx = -8 - Math.round(W / 2), rby = FEET - H;
  off.body = off.white = off.dark = [rbx, rby];
  if (!P.hurt || !P.ko) items.push(['dark', silhouette(body, '#1a1030')]);
  for (const k of Object.keys(P)) P[k].seq.forEach((b, i) => { const key = 'p_' + k + '_' + i; off[key] = [-8 - b.ax, FEET - b.canvas.height]; items.push([key, b.canvas]);
    if ((k === 'atk' && i === rep(k)) || k === 'cast') { off['w_' + k + '_' + i] = off[key]; items.push(['w_' + k + '_' + i, silhouette(b.canvas, '#ffffff')]); }
    if (k === 'hurt' && P[k].seq.length === 1) { off.d_hurt = off[key]; items.push(['d_hurt', silhouette(b.canvas, '#1a1030')]); } });
  items.push(['arc', slashArc()], ['circle', magicCircle()], ['star', sparkle()]);
  const clamp = (v, a, b) => Math.max(a, Math.min(b, v));
  items.push(['shadow', shadowTile(clamp(Math.round(W * 1.1), 40, 96))]);
  const koLen = P.ko ? P.ko.seq[rep('ko')].canvas.width : H; items.push(['shadowL', shadowTile(clamp(Math.round(Math.max(koLen, W) * 1.1), 40, 110))]);
  const slots = {}; let x = 0, y = 0, rowH = 0; const maxW = items.length > 16 ? 1024 : 512;
  for (const [k, im] of items) { if (x + im.width > maxW) { x = 0; y += rowH + gap; rowH = 0; } slots[k] = { x, y, w: im.width, h: im.height, im }; x += im.width + gap; rowH = Math.max(rowH, im.height); }
  let aw = 64; while (aw < Math.min(maxW, Math.max(...Object.values(slots).map(s => s.x + s.w)))) aw *= 2;
  let ah = 64; while (ah < y + rowH) ah *= 2;
  if (aw > LIMITS.atlas || ah > LIMITS.atlas) throw new Error('The sprite sheet came out too big (' + aw + 'x' + ah + '). Use fewer frames or a smaller size.');
  const atlas = canvas(aw, ah), ax = atlas.getContext('2d'); for (const s of Object.values(slots)) ax.drawImage(s.im, s.x, s.y);
  const part = (k, dx = 0, dy = 0, { op = 100, rot = 0, blend = 0, flip = 0, long = false } = {}) => {
    const s = slots[k], o = off[k] || [0, 0];
    return { k, long, vdx: dx, isBody: !!off[k], row: [Math.round(o[0] + dx), Math.round(o[1] + dy), flip, blend, Math.round(op), Math.round(rot), s.x, s.y, s.w, s.h, 0] };
  };
  const frames = [], key = new Map();
  const F = (...parts) => { // shadow first (bottom), under the first body part's sideways offset; written top-first
    const b = parts.find(p => p.isBody), long = parts.some(p => p.long), sk = long ? 'shadowL' : 'shadow', s = slots[sk];
    const sh = { row: [Math.round(-8 - s.w / 2 + (b ? b.vdx : 0)), -12, 0, 0, 100, 0, s.x, s.y, s.w, s.h, 0] };
    const all = [sh, ...parts].reverse(); const row = '0,' + all.length + ',' + all.map(p => p.row.join(',')).join(',') + ',';
    if (!key.has(row)) { key.set(row, frames.length); frames.push(row); } return key.get(row); };
  const tl = {}; const T = (anim, rows) => { tl[anim] = rows.map(([f, dx = 0, dy = 0, d = 3]) => [f, dx, dy, Math.max(1, Math.round(d))]); };
  const has = k => !!(P[k] && k !== 'ready'), nOf = k => has(k) ? P[k].seq.length : 1;
  const fr = (k, i) => P[k].seq[Math.min(i == null ? rep(k) : i, P[k].seq.length - 1)];
  const bk = (k, i) => has(k) ? 'p_' + k + '_' + Math.min(i == null ? rep(k) : i, P[k].seq.length - 1) : 'body';
  const bw = (k, i) => has(k) ? fr(k, i).canvas.width : W, bh = (k, i) => has(k) ? fr(k, i).canvas.height : H;
  const left = (k, dx, i) => (has(k) ? -8 - fr(k, i).ax : -8 - W / 2) + dx; // left edge of the body used for a move
  const at = (k, t0, span) => nOf(k) > 1 ? Math.min(nOf(k) - 1, Math.floor(t0 / span * nOf(k))) : 0; // which frame of a run plays at progress t0/span
  const stand = F(part('body')), bob1 = F(part('body', 0, -1)), bob2 = F(part('body', 0, -2));
  if (P.ready) T('idle', P.ready.seq.map((b, i) => [F(part('p_ready_' + i)), 0, 0, 6]));
  else T('idle', [[stand, 0, 0, 12], [bob1, 0, 0, 12], [bob2, 0, 0, 12], [bob1, 0, 0, 12]]);
  const lean = F(part('body', -2, 1, { rot: -6 })), leanUp = F(part('body', -2, 0, { rot: -6 }));
  T('standby', [[lean, 0, 0, 10], [leanUp, 0, 0, 10]]);
  T('move', [[lean, 0, 0, 4], [lean, -4, -1, 4], [lean, -8, 0, 4], [lean, -12, -1, 4]]);
  const air = n => F(part('body', 0, -n)); // jumps and hops move the body only; the shadow stays on the ground
  T('jump', [[lean, 0, 0, 4], [air(10), 0, 0, 4], [air(20), 0, 0, 6], [air(10), 0, 0, 4], [lean, 0, 0, 4]]);
  // attack: wind-up (Ready), lunge with a slash on every hit frame (Attack frames), recover
  const ldx = has('atk') ? -8 : -18, lrot = has('atk') ? -3 : -10;
  const windup = F(part('body', has('atk') ? 3 : 4, 0, { rot: has('atk') ? 5 : 8 }));
  const lungeF = i => F(part(bk('atk', i), ldx, 0, { rot: lrot }));
  const arcA = (i, op) => part('arc', left('atk', ldx, i) - 70, -bh('atk', i) / 2 - 10 - 44, { blend: 1, op });
  const slashF = i => F(part(bk('atk', i), ldx, 0, { rot: lrot }), arcA(i, 100)), slash2F = i => F(part(bk('atk', i), ldx, 0, { rot: lrot }), arcA(i, 45));
  const hits = [...hitFrames].filter(n => n > 0).sort((a, b) => a - b); if (!hits.length) hits.push(15);
  const ra = []; let t = 0; const pa = (kind, d) => { ra.push({ kind, d, t0: t }); t += d; };
  pa('windup', Math.max(2, hits[0] - 6)); pa('lunge', 3);
  for (let i = 0; i < hits.length; i++) { if (hits[i] > t) pa('lunge', hits[i] - t); pa('slash', 3); pa('slash2', 3); }
  pa('lunge', 8); pa('stand', 12);
  const lastL = ra[ra.length - 2], s0 = ra[1].t0, span = lastL.t0 + lastL.d - s0;
  T('atk', ra.map(r => [r.kind === 'windup' ? windup : r.kind === 'stand' ? stand : ({ lunge: lungeF, slash: slashF, slash2: slash2F })[r.kind](at('atk', r.t0 - s0, span)), 0, 0, r.d]));
  // magic: the Cast frames play across the casting part
  const crot = has('cast') ? 1 : 4, CW = i => has('cast') ? 'w_cast_' + Math.min(i == null ? rep('cast') : i, nOf('cast') - 1) : 'white';
  const glow = (n, i) => F(part(bk('cast', i), 0, 0, { rot: crot }), part(CW(i), 0, 0, { rot: crot, blend: 1, op: n }));
  const circleAt = n => part('circle', -8 - 48, FEET - 48 - 4, { blend: 1, op: n });
  T('magic_standby', [[glow(10), 0, 0, 8], [glow(30), 0, 0, 8], [glow(10), 0, 0, 8]]);
  const cast1 = i => F(part(bk('cast', i), 0, 0, { rot: crot }), circleAt(50)), cast2 = i => F(part(bk('cast', i), 0, 0, { rot: crot }), part(CW(i), 0, 0, { rot: crot, blend: 1, op: 60 }), circleAt(100));
  const cs = [[glow, 20, 8], [cast1, 0, 8], [cast2, 0, 10], [cast1, 0, 8]]; let ct = 0; const mrows = [];
  for (const [fn, n, d] of cs) { const i = nOf('cast') > 1 ? at('cast', ct, 34) : undefined; mrows.push([fn === glow ? glow(n, i) : fn(i), 0, 0, d]); ct += d; }
  T('magic_atk', [...mrows, [stand, 0, 0, 12]]);
  // limit burst: flash, dash, double slash (Attack picture), sparkles; long enough to cover the LB's own hit frames
  const lbEnd = Math.max(...lbFrames, 40) + 24, ldx2 = has('atk') ? -14 : -26, lrot2 = has('atk') ? -5 : -12, A = bk('atk'), AW = has('atk') ? 'w_atk_' + rep('atk') : 'white', Ah = bh('atk');
  const flash = F(part('body'), part('white', 0, 0, { blend: 1, op: 100 }), part('star', -8 - 12 - W / 2, -H, { blend: 1 }), part('star', -8 + W / 2 - 12, -H / 2, { blend: 1 }));
  const lbSlashA = F(part(A, ldx2, 0, { rot: lrot2 }), part('arc', left('atk', ldx2) - 70, -Ah / 2 - 54, { blend: 1 }), part(AW, ldx2, 0, { rot: lrot2, blend: 1, op: 40 }));
  const lbSlashB = F(part(A, ldx2, 0, { rot: lrot2 }), part('arc', left('atk', ldx2) - 70, -Ah / 2 - 44, { blend: 1, flip: 1 }), part('star', left('atk', ldx2) - 36, -Ah / 2, { blend: 1 }));
  const lbLunge = F(part(A, ldx2, 0, { rot: lrot2 }));
  const lb = []; t = 0; const push = (rows, f, d) => { rows.push([f, 0, 0, d]); t += d; };
  push(lb, flash, 6); push(lb, stand, 4); push(lb, flash, 6); push(lb, windup, 6);
  const lbh = [...lbFrames].sort((a, b) => a - b);
  for (let i = 0; i < lbh.length; i++) { if (lbh[i] > t) push(lb, lbLunge, lbh[i] - t); push(lb, i % 2 ? lbSlashB : lbSlashA, 4); push(lb, i % 2 ? lbSlashA : lbSlashB, 4); }
  if (lbEnd > t) push(lb, lbLunge, Math.min(20, lbEnd - t)); push(lb, stand, 10); T('limit_atk', lb);
  // low HP (Hurt), knocked out (resting on the feet line), victory (Victory)
  if (has('hurt') && nOf('hurt') > 1) T('dying', P.hurt.seq.map((b, i) => [F(part('p_hurt_' + i)), 0, 0, 8]));
  else { const hurt = has('hurt') ? F(part('p_hurt_0', 0, 0), part('d_hurt', 0, 0, { op: 25 })) : F(part('body', 2, 2, { rot: 10 }), part('dark', 2, 2, { rot: 10, op: 25 }));
    T('dying', [[hurt, 0, 0, 20], [hurt, 0, 1, 20]]); }
  // a body turned by 90 degrees about its middle: lowest edge sits on the feet line (the old pose dropped about 15 px below it)
  const dy90 = Math.round(H / 2 - W / 2);
  const down = has('ko') ? F(part(bk('ko'), 6, 0)) : F(part('body', 10, dy90, { rot: 90, long: true }), part('dark', 10, dy90, { rot: 90, op: 40, long: true }));
  T('dead', [[down, 0, 0, 50]]);
  const wrot = has('win') ? 2 : 4;
  const wbody = i => bk('win', i), wl = i => left('win', 0, i), wh = i => bh('win', i), ww = i => bw('win', i);
  const cheerA = (n, i) => F(part(wbody(i), 0, -n, { rot: -wrot }), part('star', wl(i) - 8, -wh(i) + 6 - n, { blend: 1 })), cheerB = (n, i) => F(part(wbody(i), 0, -n, { rot: wrot }), part('star', wl(i) + ww(i) + 2, -wh(i) + 2 - n, { blend: 1 }));
  const hop = n => has('win') ? F(part(wbody(0), 0, -n)) : air(n);
  T('win_before', [[stand, 0, 0, 6], [air(6), 0, 0, 4], [hop(10), 0, 0, 4], [hop(6), 0, 0, 4], [has('win') ? hop(0) : stand, 0, 0, 6]]);
  if (has('win') && nOf('win') > 1) T('win', P.win.seq.map((b, i) => [i % 2 ? cheerB(0, i) : cheerA(0, i), 0, 0, 8]));
  else T('win', [[cheerA(0, 0), 0, 0, 10], [cheerB(4, 0), 0, 0, 10], [cheerA(0, 0), 0, 0, 10], [cheerB(2, 0), 0, 0, 10]]);
  if (frames.length > LIMITS.frames) throw new Error('Too many animation frames (' + frames.length + '). Use fewer frames per move.');
  const cgs = {}; for (const a of ANIMS) cgs[a] = tl[a].map(r => r.join(',') + ',').join('\n') + '\n';
  return { atlas, cgg: frames.join('\n') + '\n', cgs, frames: frames.length, size: [aw, ah], body: { w: W, h: H }, posesUsed: Object.keys(P), extraFrames: Object.values(P).reduce((s, p) => s + p.seq.length, 0) };
}

// ---------- 4b. an animated picture (GIF, APNG, WebP) -> separate frames ----------
// Needs the browser's ImageDecoder (Chrome, Edge, Android Chrome). Frames come back whole-picture size, in order, at most maxFrames
// (more are thinned out evenly).
export async function decodeAnimation(buf, type, maxFrames = 48) {
  if (typeof ImageDecoder === 'undefined') throw new Error('This browser cannot open animated pictures. Try Chrome, or make a pose sheet instead.');
  const dec = new ImageDecoder({ data: buf, type }); await dec.tracks.ready; const n = dec.tracks.selectedTrack.frameCount;
  if (n < 2) throw new Error('That picture has only one frame. Use Add Picture instead.');
  const pick = n <= maxFrames ? [...Array(n).keys()] : Array.from({ length: maxFrames }, (_, i) => Math.round(i * (n - 1) / (maxFrames - 1))), out = [];
  for (const i of pick) { const { image } = await dec.decode({ frameIndex: i, completeFramesOnly: true }); const c = canvas(image.displayWidth, image.displayHeight); c.getContext('2d').drawImage(image, 0, 0); out.push(c); image.close(); }
  return { frames: out, total: n };
}

// ---------- 5. one picture holding several poses ----------
// Cuts the sheet's plain background away (JPEG near-white noise included), then finds each separate figure: touching pixels with only a hairline gap closed,
// so neighbours whose swords nearly touch stay apart. Small loose bits (a floating spark, a detached blade tip) join the nearest figure.
// Returns figures in reading order (rows top to bottom, left to right), each a trimmed transparent canvas.
// Two poses whose effects nearly touch (a flame trail reaching the next figure) can join into one wide figure. When a figure in a row of at least
// three is much wider than the typical one, cut it at the emptiest pixel columns near the expected split points (generic, any sheet).
function splitWide(figs, px, W, map, lab, gw, B) {
  if (figs.length < 3) return figs;
  const ws = figs.map(f => f.x1 - f.x0 + 1).sort((a, b) => a - b), med = ws[ws.length >> 1], hs = figs.map(f => f.y1 - f.y0 + 1).sort((a, b) => a - b), medH = hs[hs.length >> 1], out = [];
  const owns = (f, x, y) => { const i = (y * W + x) * 4; return px[i + 3] > 16 && map[lab[((y / B) | 0) * gw + ((x / B) | 0)]] === f.id; };
  for (const f of figs) {
    const w = f.x1 - f.x0 + 1, k = Math.round(w / med);
    if (w < med * 1.6 || k < 2 || f.y1 - f.y0 + 1 < medH * 0.8) { out.push(f); continue; }   // a knocked-out figure lying flat is wide but short: leave it whole
    const col = new Array(w).fill(0); for (let y = f.y0; y <= f.y1; y++) for (let x = f.x0; x <= f.x1; x++) if (owns(f, x, y)) col[x - f.x0]++;
    const cuts = []; for (let j = 1; j < k; j++) { const want = Math.round(w * j / k), r = Math.round(w / k * 0.35); let best = want, bv = 1e9;
      for (let x = Math.max(1, want - r); x < Math.min(w - 1, want + r); x++) { const v = col[x - 1] + col[x] * 2 + col[x + 1]; if (v < bv) { bv = v; best = x; } } cuts.push(best); }
    const peak = Math.max(...col); if (cuts.some(x => col[x] > peak * 0.2)) { out.push(f); continue; }   // no clear gap: one figure after all
    const edges = [0, ...cuts, w];
    for (let j = 0; j < edges.length - 1; j++) { const a = f.x0 + edges[j], b = f.x0 + edges[j + 1] - 1; let x0 = W, x1 = -1, y0 = 1e9, y1 = -1, n = 0;
      for (let y = f.y0; y <= f.y1; y++) for (let x = a; x <= b; x++) if (owns(f, x, y)) { if (x < x0) x0 = x; if (x > x1) x1 = x; if (y < y0) y0 = y; if (y > y1) y1 = y; n++; }
      if (n) out.push({ id: f.id, x0, x1, y0, y1, n }); }
  }
  return out;
}
export function splitSheet(img, { tolerance = 40, enabled = true, maxSide = 1600 } = {}) {
  const cut = cutout(img, { tolerance, enabled, maxSide, keepSize: true }), W = cut.width, H = cut.height, px = cut.getContext('2d', { willReadFrequently: true }).getImageData(0, 0, W, H).data;
  const B = 4, gw = Math.ceil(W / B), gh = Math.ceil(H / B); const g = new Uint8Array(gw * gh);
  for (let y = 0; y < H; y++) for (let x = 0; x < W; x++) if (px[(y * W + x) * 4 + 3] > 16) g[((y / B) | 0) * gw + ((x / B) | 0)] = 1;
  const R = 1; // closes gaps of about 8 px at most
  const dil = (src, horiz) => { const o = new Uint8Array(src.length); for (let y = 0; y < gh; y++) for (let x = 0; x < gw; x++) if (src[y * gw + x])
    for (let d = -R; d <= R; d++) { const xx = horiz ? x + d : x, yy = horiz ? y : y + d; if (xx >= 0 && xx < gw && yy >= 0 && yy < gh) o[yy * gw + xx] = 1; } return o; };
  const dm = dil(dil(g, true), false), lab = new Int32Array(gw * gh); let n = 0;
  for (let s = 0; s < dm.length; s++) if (dm[s] && !lab[s]) { n++; const st = [s]; lab[s] = n;
    while (st.length) { const i = st.pop(); const x = i % gw, y = (i / gw) | 0;
      for (const j of [x > 0 ? i - 1 : -1, x < gw - 1 ? i + 1 : -1, y > 0 ? i - gw : -1, y < gh - 1 ? i + gw : -1]) if (j >= 0 && dm[j] && !lab[j]) { lab[j] = n; st.push(j); } } }
  const boxesFor = map => { const bx = []; for (let i = 0; i <= n; i++) bx[i] = { x0: W, y0: H, x1: -1, y1: -1, n: 0 };
    for (let y = 0; y < H; y++) for (let x = 0; x < W; x++) if (px[(y * W + x) * 4 + 3] > 16) { const l = map[lab[((y / B) | 0) * gw + ((x / B) | 0)]]; if (!l) continue; const q = bx[l];
      if (x < q.x0) q.x0 = x; if (x > q.x1) q.x1 = x; if (y < q.y0) q.y0 = y; if (y > q.y1) q.y1 = y; q.n++; } return bx; };
  const ident = new Int32Array(n + 1); for (let i = 0; i <= n; i++) ident[i] = i;
  const b0 = boxesFor(ident), big = Math.max(1, ...b0.slice(1).map(q => q.n)), keep = []; for (let i = 1; i <= n; i++) if (b0[i].n >= big * 0.06) keep.push(i);
  const map = new Int32Array(n + 1), near = Math.max(W, H) * 0.06;
  for (let i = 1; i <= n; i++) { if (keep.includes(i)) { map[i] = i; continue; } if (b0[i].n < 3) continue; let best = 0, bd = 1e9; const q = b0[i];
    for (const k of keep) { const p = b0[k], dx = Math.max(0, p.x0 - q.x1, q.x0 - p.x1), dy = Math.max(0, p.y0 - q.y1, q.y0 - p.y1), d = Math.hypot(dx, dy); if (d < bd) { bd = d; best = k; } }
    if (best && bd <= near && b0[i].n >= big * 0.002) map[i] = best; }
  const bx = boxesFor(map); let figs = keep.map(id => ({ id, ...bx[id] })).filter(f => f.x1 >= 0);
  // reading order: rows by vertical middle, then left to right
  figs.sort((a, b) => (a.y0 + a.y1) - (b.y0 + b.y1)); const rows = []; const medH = figs.length ? figs.map(f => f.y1 - f.y0).sort((a, b) => a - b)[figs.length >> 1] : 1;
  for (const f of figs) { const cy = (f.y0 + f.y1) / 2, r = rows.find(r => Math.abs(r.cy - cy) < medH * 0.6); if (r) { r.f.push(f); r.cy = r.f.reduce((s, q) => s + (q.y0 + q.y1) / 2, 0) / r.f.length; } else rows.push({ cy, f: [f] }); }
  rows.sort((a, b) => a.cy - b.cy); figs = rows.flatMap(r => r.f.sort((a, b) => a.x0 - b.x0));
  figs = splitWide(figs, px, W, map, lab, gw, B);
  return figs.slice(0, 12).map(f => { const w = f.x1 - f.x0 + 1, h = f.y1 - f.y0 + 1, c = canvas(w, h), cx = c.getContext('2d'), d = cx.createImageData(w, h);
    for (let y = 0; y < h; y++) for (let x = 0; x < w; x++) { const sx = f.x0 + x, sy = f.y0 + y, si = (sy * W + sx) * 4; if (px[si + 3] > 16 && map[lab[((sy / B) | 0) * gw + ((sx / B) | 0)]] === f.id) { const di = (y * w + x) * 4; d.data[di] = px[si]; d.data[di + 1] = px[si + 1]; d.data[di + 2] = px[si + 2]; d.data[di + 3] = px[si + 3]; } }
    cx.putImageData(d, 0, 0); return c; });
}
export function padded(c, p = 8) { const o = canvas(c.width + p * 2, c.height + p * 2); o.getContext('2d').drawImage(c, p, p); return o; } // transparent border so the picture is not "cut out" again

export function makeIcon(body) { // 56x38 like the game's unit_icon: head and shoulders
  const c = canvas(56, 38), x = c.getContext('2d'); x.imageSmoothingEnabled = false;
  const cropH = Math.min(body.height, Math.round(body.width * 38 / 56 * 1.0) || body.height);
  const k = Math.min(56 / body.width, 38 / cropH) * 1.15;
  x.drawImage(body, 0, 0, body.width, cropH, (56 - body.width * k) / 2, 1, body.width * k, cropH * k); return c;
}
export function makeIlls(body) { // full body, fits the game's list-picture size range (<=120x134)
  const k = Math.min(1, 120 / body.width, 134 / body.height); const c = canvas(body.width * k, body.height * k), x = c.getContext('2d');
  x.imageSmoothingEnabled = false; x.drawImage(body, 0, 0, c.width, c.height); return c;
}
export function makeSummonArt(cut) { // big card art for the creator, banner stub and later the summon screen
  const c = canvas(512, 512), x = c.getContext('2d'); const k = Math.min(480 / cut.width, 480 / cut.height);
  x.imageSmoothingQuality = 'high'; x.drawImage(cut, (512 - cut.width * k) / 2, 512 - 16 - cut.height * k, cut.width * k, cut.height * k); return c;
}

// ---------- renderer for any unit in the game's format ----------
export function parseCgg(text) {
  return text.split(/\r?\n/).filter(l => l.trim()).map(l => {
    const v = l.split(',').filter((s, i, a) => !(s === '' && i === a.length - 1)).map(Number); const n = v[1], parts = [];
    for (let i = 0; i < n; i++) { const o = 2 + i * 11; parts.push({ x: v[o], y: v[o + 1], flip: v[o + 2], blend: v[o + 3], op: v[o + 4], rot: v[o + 5], tx: v[o + 6], ty: v[o + 7], w: v[o + 8], h: v[o + 9], page: v[o + 10] }); }
    return parts;
  });
}
export function parseCgs(text) {
  return text.split(/\r?\n/).filter(l => l.trim()).map(l => { const v = l.split(',').map(Number); return { f: v[0], x: v[1], y: v[2], d: Math.max(1, v[3] || 1) }; });
}
export function drawFrame(ctx, atlas, parts, ox, oy, s = 2) {
  for (let i = parts.length - 1; i >= 0; i--) { const p = parts[i]; // the game draws the first part on top and the last (the shadow) underneath
    ctx.save(); ctx.globalAlpha = Math.max(0, Math.min(1, p.op / 100)); ctx.globalCompositeOperation = p.blend === 1 ? 'lighter' : 'source-over';
    ctx.translate(ox + (p.x + p.w / 2) * s, oy + (p.y + p.h / 2) * s); if (p.rot) ctx.rotate(p.rot * Math.PI / 180);
    ctx.scale(p.flip & 1 ? -1 : 1, p.flip & 2 ? -1 : 1);
    ctx.drawImage(atlas, p.tx, p.ty, p.w, p.h, -p.w / 2 * s, -p.h / 2 * s, p.w * s, p.h * s); ctx.restore();
  }
}
export class SpritePlayer {
  constructor(atlas, cggText, cgsMap) { this.atlas = atlas; this.frames = parseCgg(cggText); this.tl = {}; for (const k in cgsMap) this.tl[k] = parseCgs(cgsMap[k]); this.play('idle'); }
  play(anim, then = 'idle') { this.anim = this.tl[anim] ? anim : 'idle'; this.then = then; this.i = 0; this.t = 0; }
  step() { const tl = this.tl[this.anim]; if (!tl || !tl.length) return; if (++this.t >= tl[this.i].d) { this.t = 0; this.i++; if (this.i >= tl.length) { if (['idle', 'standby', 'magic_standby', 'dying', 'win', 'dead'].includes(this.anim)) this.i = this.anim === 'dead' ? tl.length - 1 : 0; else this.play(this.anim === 'win_before' ? 'win' : this.then); } } }
  draw(ctx, x, y, s = 2) { const tl = this.tl[this.anim]; if (!tl) return; const r = tl[Math.min(this.i, tl.length - 1)]; const parts = this.frames[r.f]; if (parts) drawFrame(ctx, this.atlas, parts, x + r.x * s, y + r.y * s, s); }
}
