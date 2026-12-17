// "Awakened look" for the NVA (NV+) form of a Neo Vision creation.
// Research (research/nva_art/NVA_LOOK_RESEARCH.md): in the real game 61 of 64 NV -> NVA pairs ship the SAME battle sprite, icon and list
// picture for the NVA; what the client changes is the rarity badge (unit_raritystar_nvplus / unit_charastand_rarenvplus_*), and EX ranks add
// stars. So the awakened look here is an optional effect layer built only from the unit's own art: a coloured glow around the body in every
// frame (an extra part drawn under the body, above the shadow), a glowing ring on the ground, a recoloured glow on the icon and list picture,
// and a glow + gold frame on the NVA summon art. A separate NVA pose sheet can replace the body art of the NVA form.
export const AURA_COLORS = {
  gold: { label: 'Gold', rgb: [255, 206, 84] },
  crimson: { label: 'Crimson', rgb: [255, 78, 70] },
  azure: { label: 'Azure', rgb: [90, 170, 255] },
  violet: { label: 'Violet', rgb: [186, 110, 255] },
  emerald: { label: 'Emerald', rgb: [80, 230, 150] },
  white: { label: 'White', rgb: [240, 246, 255] },
};
export const awakenedOf = c => Object.assign({ on: false, color: 'gold', glow: true, ring: true, summon: true }, (c && c.awakened) || {});
const cv = (w, h) => { const c = document.createElement('canvas'); c.width = Math.max(1, Math.round(w)); c.height = Math.max(1, Math.round(h)); return c; };
const rgba = (rgb, a) => 'rgba(' + rgb[0] + ',' + rgb[1] + ',' + rgb[2] + ',' + a + ')';

function parseCgg(text) {
  return text.split(/\r?\n/).filter(l => l.trim()).map(l => {
    const v = l.trim().replace(/,$/, '').split(',').map(Number), n = v[1], parts = [];
    for (let i = 0; i < n; i++) parts.push(v.slice(2 + i * 11, 13 + i * 11));
    return parts;
  });
}
const writeCgg = frames => frames.map(ps => '0,' + ps.length + ',' + ps.map(p => p.join(',')).join(',') + ',').join('\n') + '\n';

// glow picture of one atlas part: the part's own pixels, ringed by a soft coloured halo (nothing new is drawn, only light around the art)
function glowOf(atlas, [tx, ty, w, h], rgb, pad) {
  const src = cv(w, h); src.getContext('2d').drawImage(atlas, tx, ty, w, h, 0, 0, w, h);
  const solid = cv(w, h), sx = solid.getContext('2d'); sx.drawImage(src, 0, 0); sx.globalCompositeOperation = 'source-in'; sx.fillStyle = rgba(rgb, 1); sx.fillRect(0, 0, w, h);
  const out = cv(w + pad * 2, h + pad * 2), x = out.getContext('2d');
  for (const [blur, n] of [[pad * 0.9, 3], [pad * 0.45, 3]]) { x.shadowColor = rgba(rgb, 0.95); x.shadowBlur = blur; for (let i = 0; i < n; i++) x.drawImage(solid, pad, pad); }
  x.shadowBlur = 0;
  // a crisp bright rim right at the outline, like pixel-art glows
  for (const [dx, dy] of [[-1, 0], [1, 0], [0, -1], [0, 1], [-2, 0], [2, 0], [0, -2], [0, 2]]) x.drawImage(solid, pad + dx, pad + dy);
  x.globalCompositeOperation = 'source-in'; x.fillStyle = rgba(rgb.map(v => Math.round(v + (255 - v) * 0.25)), 1); x.fillRect(0, 0, out.width, out.height);
  return out;
}
function ringTile(rgb, w = 104, h = 30) {
  const c = cv(w, h), x = c.getContext('2d');
  x.translate(w / 2, h / 2); x.scale(1, h / w);
  for (const [r, lw, a, col] of [[w * 0.44, 7, 0.35, rgb], [w * 0.44, 3.5, 0.8, rgb], [w * 0.44, 1.5, 1, rgb.map(v => Math.round(v + (255 - v) * 0.6))]]) {
    x.strokeStyle = rgba(col, a); x.lineWidth = lw; x.beginPath(); x.arc(0, 0, r, 0, Math.PI * 2); x.stroke(); }
  const g = x.createRadialGradient(0, 0, w * 0.1, 0, 0, w * 0.42); g.addColorStop(0, rgba(rgb, 0.28)); g.addColorStop(1, rgba(rgb, 0));
  x.fillStyle = g; x.beginPath(); x.arc(0, 0, w * 0.42, 0, Math.PI * 2); x.fill();
  return c;
}

// pack: { atlas (canvas or image), cgg, cgs } -> new pack with the awakened layers (atlas grows downward; every old part keeps its place)
export function awakenPack(pack, opt = {}) {
  const o = Object.assign({ color: 'gold', glow: true, ring: true }, opt), rgb = (AURA_COLORS[o.color] || AURA_COLORS.gold).rgb, pad = 7;
  const frames = parseCgg(pack.cgg), aw = pack.atlas.width, ah = pack.atlas.height;
  // shadow = the part drawn at the bottom of (almost) every frame: the last part
  const lastCount = new Map(); for (const ps of frames) if (ps.length) { const p = ps[ps.length - 1], k = p.slice(6, 10).join(','); lastCount.set(k, (lastCount.get(k) || 0) + 1); }
  const shadows = new Set([...lastCount].filter(([, n]) => n >= frames.length * 0.5).map(([k]) => k));
  // body parts are drawn fully opaque; see-through overlays (the dark Hurt / Knocked Out tint, opacity < 100) get no glow, or the solid glow tile would cover the body
  const isBody = p => p[3] === 0 && p[4] >= 100 && !shadows.has(p.slice(6, 10).join(','));
  const tiles = []; const glowSlot = new Map();
  if (o.glow) for (const ps of frames) for (const p of ps) if (isBody(p)) { const k = p.slice(6, 10).join(','); if (!glowSlot.has(k)) { glowSlot.set(k, tiles.length); tiles.push({ img: glowOf(pack.atlas, p.slice(6, 10), rgb, pad), key: k }); } }
  let ringIdx = -1; if (o.ring) { ringIdx = tiles.length; tiles.push({ img: ringTile(rgb) }); }
  // lay the new tiles in rows under the old atlas
  let x = 0, y = ah + 2, rowH = 0; const placed = [];
  for (const t of tiles) { if (x + t.img.width > Math.max(aw, 512)) { x = 0; y += rowH + 2; rowH = 0; } placed.push({ x, y, w: t.img.width, h: t.img.height }); x += t.img.width + 2; rowH = Math.max(rowH, t.img.height); }
  let nh = ah; while (nh < y + rowH) nh *= 2;
  const atlas = cv(aw, nh), ax = atlas.getContext('2d'); ax.drawImage(pack.atlas, 0, 0);
  tiles.forEach((t, i) => ax.drawImage(t.img, placed[i].x, placed[i].y));
  const out = frames.map(ps => {
    if (!ps.length) return ps;
    const res = [];
    ps.forEach((p, i) => {
      res.push(p);
      if (o.glow && isBody(p)) { const s = placed[glowSlot.get(p.slice(6, 10).join(','))];
        // glow right under its body part (later in the list = drawn below), same spot, rotation and flip
        res.push([p[0] - pad, p[1] - pad, p[2], 0, 85, p[5], s.x, s.y, s.w, s.h, p[10] || 0]); }
    });
    if (o.ring) { const s = placed[ringIdx], shadow = ps[ps.length - 1];
      const r = [Math.round(-8 - s.w / 2), -12 - Math.round(s.h / 2) + 2, 0, 1, 80, 0, s.x, s.y, s.w, s.h, 0];
      // above the shadow, below everything else
      const at = res.lastIndexOf(shadow); res.splice(at < 0 ? res.length : at, 0, r); }
    return res;
  });
  return { atlas, cgg: writeCgg(out), cgs: pack.cgs, size: [aw, nh] };
}

// icon / list picture: same picture with a coloured halo behind it (canvas keeps its size; the picture shrinks a little to make room)
export function awakenPicture(img, opt = {}) {
  const o = Object.assign({ color: 'gold', glow: true }, opt), rgb = (AURA_COLORS[o.color] || AURA_COLORS.gold).rgb;
  const w = img.width, h = img.height, out = cv(w, h), x = out.getContext('2d');
  if (!o.glow) { x.drawImage(img, 0, 0); return out; }
  const k = Math.min((w - 6) / w, (h - 6) / h), dw = Math.round(w * k), dh = Math.round(h * k), ox = Math.round((w - dw) / 2), oy = Math.round((h - dh) / 2);
  const small = cv(dw, dh); small.getContext('2d').drawImage(img, 0, 0, dw, dh);
  const g = glowOf(small, [0, 0, dw, dh], rgb, 4);
  x.drawImage(g, ox - 4, oy - 4); x.drawImage(small, ox, oy);
  return out;
}

// NVA summon art: halo behind the figure plus a double gold frame with corner marks
export function awakenSummon(img, opt = {}) {
  const o = Object.assign({ color: 'gold' }, opt), rgb = (AURA_COLORS[o.color] || AURA_COLORS.gold).rgb;
  const w = img.width, h = img.height, out = cv(w, h), x = out.getContext('2d');
  const k = 0.9, dw = Math.round(w * k), dh = Math.round(h * k), ox = Math.round((w - dw) / 2), oy = h - 24 - dh;
  const small = cv(dw, dh); small.getContext('2d').drawImage(img, 0, 0, dw, dh);
  const halo = cv(w, h), hx = halo.getContext('2d'); hx.drawImage(glowOf(small, [0, 0, dw, dh], rgb, 28), ox - 28, oy - 28); x.drawImage(halo, 0, 0);
  x.drawImage(small, ox, oy);
  x.strokeStyle = 'rgba(255,215,106,.95)'; x.lineWidth = 8; x.strokeRect(6, 6, w - 12, h - 12);
  x.strokeStyle = rgba(rgb, .9); x.lineWidth = 3; x.strokeRect(16, 16, w - 32, h - 32);
  x.fillStyle = 'rgba(255,236,170,1)'; const m = 26;
  for (const [cx, cy] of [[m, m], [w - m, m], [m, h - m], [w - m, h - m]]) { x.beginPath(); x.moveTo(cx, cy - 11); x.lineTo(cx + 11, cy); x.lineTo(cx, cy + 11); x.lineTo(cx - 11, cy); x.closePath(); x.fill(); }
  return out;
}
