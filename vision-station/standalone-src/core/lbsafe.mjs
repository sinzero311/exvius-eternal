// Vision Maker: preview-safe Limit Burst look. The summon banner preview plays a new unit's LB; LB effect groups that no real
// banner-previewed LB uses (or empty groups) can crash it (the Lion-O case, fixed by hand in combined/fix_lb_preview.py).
// Same idea, done for the user: when a new unit's LB uses such a group, its effect list is swapped for the one of a real Global LB whose
// groups are all proven (data/effect_rules.json safe_lbs), the closest match by layout and hits. Damage, hits and numbers stay the same.
// Effect frames after the unit's last LB hit are moved onto that hit, so nothing plays after the animation. sinzero311, personal use.
const groupsOf = s => String(s || '').split(/[@&]/).map(x => x.split(':')).filter(p => p.length >= 2 && /^\d+$/.test(p[1])).map(p => p[1]);
const hitsOf = s => String(s || '').split('@').flatMap(seg => seg.split('-')).map(x => x.split(':')[0]).filter(x => /^\d+$/.test(x)).map(Number);
const framesOf = s => String(s || '').split(/[@&]/).map(x => Number(x.split(':')[0])).filter(n => Number.isFinite(n));
export function lbSafe(frag, effects) {
  const notes = [], F = 'tables/engine/F_LIMITBURST_MST.ndjson', b = frag.get(F); if (!b) return notes;
  const P = new Set(effects.proven), G = new Set(effects.global), E = new Set(effects.empty), SAFE = effects.safe_lbs || [];
  const bad = g => g !== '99999999' && (!G.has(g) || !P.has(g) || E.has(g));
  const lines = new TextDecoder().decode(b).split('\n'); let changed = 0;
  for (let i = 0; i < lines.length; i++) {
    if (!lines[i].trim()) continue; const r = JSON.parse(lines[i]);
    if (!groupsOf(r['5A8SmwyC']).some(bad) || !SAFE.length) continue;
    const hits = hitsOf(r.a9DvZ70c), last = hits.length ? Math.max(...hits) : 0;
    const score = s => (s[2] === r.a4hXTIm0 ? 0 : 1e6) + (hitsOf(s[4]).length === hits.length ? 0 : 1e4) + Math.abs(Math.max(0, ...hitsOf(s[4])) - last) * 10 + Math.max(0, ...framesOf(s[3]));
    const pick = [...SAFE].sort((a, c) => score(a) - score(c) || (a[0] < c[0] ? -1 : 1))[0];
    const eff = pick[3].split('@').map(seg => seg.split('&').map(x => { const p = x.split(':'); if (/^\d+$/.test(p[0]) && Number(p[0]) > last) p[0] = String(last); return p.join(':'); }).join('&')).join('@');
    const old5 = JSON.stringify(r['5A8SmwyC']), olda = JSON.stringify(r.a4hXTIm0);
    let t = lines[i].replace('"5A8SmwyC":' + old5, () => '"5A8SmwyC":' + JSON.stringify(eff));
    if (pick[2] !== r.a4hXTIm0) t = t.replace('"a4hXTIm0":' + olda, () => '"a4hXTIm0":' + JSON.stringify(pick[2]));
    if (t === lines[i]) continue;
    lines[i] = t; changed++;
    notes.push('Limit Burst "' + r.G4L0YIB2 + '" (' + r.PR2HIc71 + ') now uses the effects of the real Limit Burst "' + pick[1] + '" (' + pick[0] + '), so the summon banner preview is safe. Its damage and hits are the same.');
  }
  if (changed) frag.set(F, new TextEncoder().encode(lines.join('\n')));
  return notes;
}
