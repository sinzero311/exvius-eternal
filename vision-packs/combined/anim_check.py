#!/usr/bin/env python3
"""anim_check.py: Vision unit animation / preview data check (Vision Forge, sinzero311, personal use).
For every Vision unit in a pack folder or zip it checks, against the REAL game data (Global r53):
  sprite   every unit_cgg row's part count and rects fit unit_anime (size read from the PNG); every frame index in every unit_*_cgs file
           exists in unit_cgg; every cgs duration > 0.
  attack   F_UNIT_MST DamageFrame (a9DvZ70c) hits inside the atk anim length; EffectFrame (5A8SmwyC) frames inside it; effect groups.
  LB       the unit's LB row exists (LimitBurstID PR2HIc71 = unit id); its hits and effect frames fit unit_limit_atk; effect groups;
           NO group is empty (no effects and no sounds); every group is used by at least one real LB of a real banner's preview unit
           (the banner preview plays the LB, BUW0I4JL "1,5").
  skills   every skill the unit learns (pack F_UNIT_SERIES_LV_ACQUIRE_MST, by series root): pack ability/magic rows AND base-game
           learned skills (real F_ABILITY_MST / F_MAGIC_MST); plus every pack F_ABILITY_MST / F_MAGIC_MST row and every vision-card
           skill (pack F_VISION_CARD_LV_ACQUIRE_MST).
  effects  every effect group of an attack, LB or skill must: exist in F_EFFECT_GROUP_MST; name only effects that exist in
           F_EFFECT_MST; be one of the groups that Global units use (Global = real unit whose master name is plain ASCII and does not
           end in " JP"; their attacks, LBs and learned skills: 6,325 groups, same rule as BetaBot's prov_scan). 99999999 = "none".
  skills   a skill effect group that no Global unit uses is a WARN, not a FAIL: BetaBot rated the three such groups
           in this pack (2000111 Popeye, 60240600 Snake Eyes, 3000100 Scarlett) low risk, battle only; missing groups/effects still FAIL.
  sounds   every sound id in those groups (F_EFFECT_GROUP_MST.1fVZ3rKd, "frame:sound:..") must be a sound Global units' groups use.
Real data: data-cache/tables/static/mst_decoded (r53) and the fork's src/source/server/summon/full/*.json (read only).
usage: anim_check.py <pack dir or zip> [--json out.json]   exit 1 on any FAIL"""
import json, re, sys, glob, struct, zipfile
from pathlib import Path
ROOT = Path('/workspace/vision-forge'); M = ROOT / 'data-cache/tables/static/mst_decoded'
SUMMON = Path('/workspace/ffbe-fork/src/source/server/summon/full')
NONE = '99999999'
def nd_text(t): return [json.loads(l) for l in (t or '').splitlines() if l.strip()]
def nd(p): return nd_text(Path(p).read_text(encoding='utf-8'))
def groups_of(s):
    out = []
    for seg in re.split('[@&]', s or ''):
        p = seg.split(':')
        if len(p) >= 2 and p[1].isdigit(): out.append((int(p[0]) if p[0].lstrip('-').isdigit() else 0, p[1]))
    return out
def hits_of(s):
    return [int(x.split(':')[0]) for seg in (s or '').split('@') for x in seg.split('-') if x and x.split(':')[0].isdigit()]
def sounds_of(g, G):
    return [s.split(':')[1] for s in (G[g].get('1fVZ3rKd') or '').split(',') if len(s.split(':')) > 1]
def is_global(u):
    n = u.get('G4L0YIB2', '')
    return bool(n.strip()) and n.isascii() and not n.endswith(' JP')
class Pack:
    def __init__(self, src):
        src = Path(src)
        if src.suffix == '.zip':
            z = zipfile.ZipFile(src); pre = [n for n in z.namelist() if n.endswith('manifest.json') and n.count('/') <= 1][0][:-len('manifest.json')]
            self.f = {n[len(pre):]: z.read(n) for n in z.namelist() if n.startswith(pre) and not n.endswith('/')}
        else:
            if (src / 'vision-pack').is_dir(): src = src / 'vision-pack'
            self.f = {p.relative_to(src).as_posix(): p.read_bytes() for p in src.rglob('*') if p.is_file()}
    def text(self, rel): return self.f[rel].decode('utf-8') if rel in self.f else None
def main():
    a = sys.argv[1:]; jout = a[a.index('--json') + 1] if '--json' in a else None
    P = Pack(a[0])
    G = {r['qIy86WvJ']: r for r in nd(M / 'F_EFFECT_GROUP_MST.ndjson')}
    E = {r['h5t4yBm2'] for r in nd(M / 'F_EFFECT_MST.ndjson')}
    RU = {r['3HriTp6B']: r for r in nd(M / 'F_UNIT_MST.ndjson')}
    RLB = {r['PR2HIc71']: r for r in nd(M / 'F_LIMITBURST_MST.ndjson')}
    RAB = {r['Ga5V42LZ']: r for r in nd(M / 'F_ABILITY_MST.ndjson')}
    rmg = nd(M / 'F_MAGIC_MST.ndjson'); MK = list(rmg[0].keys())[0]; RMG = {r[MK]: r for r in rmg}
    RACQ = nd(M / 'F_UNIT_SERIES_LV_ACQUIRE_MST.ndjson')
    # groups / sounds used by Global units
    gser = {}
    for r in RACQ:
        u = RU.get(r['woghJa61'])
        if u and is_global(u):
            for s in r['1Zsh27mS'].split(','):
                if s: gser.setdefault(s, True)
    GLOBAL = set()
    for u in RU.values():
        if is_global(u):
            GLOBAL |= {g for _, g in groups_of(u.get('5A8SmwyC'))}
            if u.get('PR2HIc71') in RLB: GLOBAL |= {g for _, g in groups_of(RLB[u['PR2HIc71']].get('5A8SmwyC'))}
    for s in gser:
        r = RAB.get(s) or RMG.get(s)
        if r: GLOBAL |= {g for _, g in groups_of(r.get('5A8SmwyC'))}
    GLOBAL.discard(NONE)
    GSOUND = {s for g in GLOBAL if g in G for s in sounds_of(g, G)}
    # previewed real LBs
    prev_units = set()
    for f in glob.glob(str(SUMMON / '*.json')):
        b = json.load(open(f)); prev_units |= {str(x) for x in (b.get('preview_units') or [])[:1]}
    proven = set()
    for u in prev_units:
        lb = RLB.get(RU.get(u, {}).get('PR2HIc71'))
        if lb: proven |= {g for _, g in groups_of(lb.get('5A8SmwyC'))}
    res = []; fails = 0
    def add(unit, area, ok, what, warn=False):
        nonlocal fails
        st = 'OK' if ok else ('WARN' if warn else 'FAIL'); fails += (st == 'FAIL'); res.append({'unit': unit, 'area': area, 'status': st, 'check': what})
    def group_check(owner, area, label, s):
        gs = sorted({g for _, g in groups_of(s) if g != NONE})
        miss = [g for g in gs if g not in G]
        meff = [(g, e) for g in gs if g in G for e in [x.split(':')[1] for x in (G[g].get('5A8SmwyC') or '').split(',') if len(x.split(':')) > 1] if e != NONE and e not in E]
        notg = [g for g in gs if g in G and g not in GLOBAL]
        snd = sorted({x for g in gs if g in G for x in sounds_of(g, G)})
        bads = [x for x in snd if x not in GSOUND]
        add(owner, area, not miss and not meff, '%s: %d effect groups exist and their effects exist%s' % (label, len(gs), (' -> missing groups %s, missing effects %s' % (miss, meff)) if (miss or meff) else ''))
        add(owner, area, not notg, '%s: every effect group is one Global units use%s' % (label, (' -> not used by any Global unit: %s' % [(g, G[g]['h9UFW3qt']) for g in notg]) if notg else ''))
        add(owner, area, not bads, '%s: every sound id (%d) is one Global units use%s' % (label, len(snd), (' -> sounds not used by Global units: %s' % bads) if bads else ''))
    U = nd_text(P.text('tables/engine/F_UNIT_MST.ndjson')); LB = {r['PR2HIc71']: r for r in nd_text(P.text('tables/engine/F_LIMITBURST_MST.ndjson'))}
    PAB = {r['Ga5V42LZ']: r for r in nd_text(P.text('tables/engine/F_ABILITY_MST.ndjson'))}
    pmg = nd_text(P.text('tables/engine/F_MAGIC_MST.ndjson')); PMG = {r[MK]: r for r in pmg} if pmg else {}
    ACQ = {}
    for r in nd_text(P.text('tables/engine/F_UNIT_SERIES_LV_ACQUIRE_MST.ndjson')):
        ACQ.setdefault(r['woghJa61'], set()).update(s for s in r['1Zsh27mS'].split(',') if s)
    def skill_row(sid):
        for d, nm in ((PAB, 'pack ability'), (PMG, 'pack magic'), (RAB, 'base ability'), (RMG, 'base magic')):
            if sid in d: return d[sid], nm
        return None, None
    for u in U:
        uid = u['3HriTp6B']; nm = '%s %s' % (uid, u.get('G4L0YIB2', ''))
        png = P.f.get('art/unit/unit_anime_%s.png' % uid); cgg = P.text('art/unit/unit_cgg_%s.csv' % uid)
        if png is None or cgg is None: add(nm, 'sprite', False, 'unit_anime / unit_cgg present'); continue
        W, H = struct.unpack('>II', png[16:24]); rows = [l.strip().rstrip(',').split(',') for l in cgg.splitlines() if l.strip()]
        bad = []
        for i, r in enumerate(rows):
            v = [int(x) for x in r]; n = v[1]
            if len(v) != 2 + 11 * n: bad.append('row %d has %d values for %d parts' % (i, len(v), n)); continue
            for k in range(n):
                sx, sy, w, h = v[2 + 11 * k + 6: 2 + 11 * k + 10]
                if sx < 0 or sy < 0 or w <= 0 or h <= 0 or sx + w > W or sy + h > H: bad.append('row %d part %d rect %d,%d %dx%d outside %dx%d' % (i, k, sx, sy, w, h, W, H))
        add(nm, 'sprite', not bad, 'unit_cgg: %d frames, every part rect inside the %dx%d sheet%s' % (len(rows), W, H, (' -> ' + '; '.join(bad[:3])) if bad else ''))
        lens = {}
        for rel in sorted(k for k in P.f if re.fullmatch(r'art/unit/unit_\w+_cgs_%s\.csv' % uid, k)):
            kind = rel.split('/')[-1][5:-len('_cgs_%s.csv' % uid)]
            cs = [[int(x) for x in l.strip().rstrip(',').split(',')] for l in P.text(rel).splitlines() if l.strip()]
            oor = [c[0] for c in cs if c[0] < 0 or c[0] >= len(rows)]; zero = [c for c in cs if c[3] <= 0]
            lens[kind] = sum(c[3] for c in cs)
            add(nm, 'sprite', not oor and not zero and cs, '%s cgs: %d steps, %d ticks, frames inside cgg%s' % (kind, len(cs), lens[kind], (' -> bad frames %s' % oor[:5]) if oor else (' -> zero durations' if zero else '')))
        atk = lens.get('atk', 0); hits = hits_of(u.get('a9DvZ70c')); eg = groups_of(u.get('5A8SmwyC'))
        add(nm, 'attack', bool(hits) and max(hits) <= atk, 'normal attack hits %s inside the %d-tick atk anim' % (hits, atk))
        add(nm, 'attack', all(f <= atk for f, _ in eg), 'attack effect frames %s inside the atk anim' % [f for f, _ in eg])
        group_check(nm, 'attack', 'attack', u.get('5A8SmwyC'))
        lbid = u.get('PR2HIc71'); lb = LB.get(lbid)
        add(nm, 'LB', lb is not None and lbid == uid, 'LB row %s exists and LB id = unit id' % lbid)
        if lb is not None:
            la = lens.get('limit_atk', 0); lh = hits_of(lb.get('a9DvZ70c')); lg = groups_of(lb.get('5A8SmwyC'))
            add(nm, 'LB', bool(lh) and max(lh) <= la, 'LB hits (last %s) inside the %d-tick limit_atk anim' % (max(lh) if lh else None, la))
            late = [f for f, _ in lg if f > la]
            add(nm, 'LB', not late, 'LB effect frames (last %s) inside the limit_atk anim%s' % (max(f for f, _ in lg) if lg else None, (' -> late %s' % late) if late else ''), warn=True)
            group_check(nm, 'LB', 'LB', lb.get('5A8SmwyC'))
            empty = [g for _, g in lg if g != NONE and g in G and not G[g].get('5A8SmwyC') and not G[g].get('1fVZ3rKd')]
            add(nm, 'LB', not empty, 'no empty LB effect group%s' % ((' -> empty %s' % empty) if empty else ''))
            unpr = sorted({g for _, g in lg if g != NONE and g not in proven})
            add(nm, 'LB', not unpr, 'every LB effect group is used by a real banner-previewed LB%s' % ((' -> never previewed: %s' % unpr) if unpr else ''))
        learned = sorted(ACQ.get(u.get('woghJa61'), set()))
        kinds = {'pack ability': 0, 'pack magic': 0, 'base ability': 0, 'base magic': 0}
        missing = []; bad_sk = []
        for sid in learned:
            r, k = skill_row(sid)
            if r is None: missing.append(sid); continue
            kinds[k] += 1
            gs = {g for _, g in groups_of(r.get('5A8SmwyC')) if g != NONE}
            probs = [g for g in gs if g not in G or g not in GLOBAL]
            probs += ['effect ' + e for g in gs if g in G for e in [x.split(':')[1] for x in (G[g].get('5A8SmwyC') or '').split(',') if len(x.split(':')) > 1] if e != NONE and e not in E]
            probs += ['sound ' + x for g in gs if g in G for x in sounds_of(g, G) if x not in GSOUND]
            if probs: bad_sk.append('%s %s: %s' % (k, sid, sorted(set(probs))))
        add(nm, 'skills', learned and not missing, 'learned skills: %d (%s)%s' % (len(learned), ', '.join('%d %s' % (v, k) for k, v in kinds.items()), (' -> not found: %s' % missing) if missing else ('' if learned else ' -> none listed')))
        add(nm, 'skills', not bad_sk, 'learned skills (pack + base game): every effect group exists, is used by Global units, sounds too%s' % ((' -> ' + '; '.join(bad_sk[:6])) if bad_sk else ''), warn=True)
    # every pack skill row + vision-card skills
    vacq = sorted({s for r in nd_text(P.text('tables/engine/F_VISION_CARD_LV_ACQUIRE_MST.ndjson')) for s in r['1Zsh27mS'].split(',') if s})
    allsk = [('ability', k) for k in PAB] + [('magic', k) for k in PMG] + [('vision card skill', s) for s in vacq]
    bad = []; miss = []
    for kind, sid in allsk:
        r, k = skill_row(sid)
        if r is None: miss.append(sid); continue
        gs = {g for _, g in groups_of(r.get('5A8SmwyC')) if g != NONE}
        probs = [g for g in gs if g not in G or g not in GLOBAL]
        probs += ['effect ' + e for g in gs if g in G for e in [x.split(':')[1] for x in (G[g].get('5A8SmwyC') or '').split(',') if len(x.split(':')) > 1] if e != NONE and e not in E]
        probs += ['sound ' + x for g in gs if g in G for x in sounds_of(g, G) if x not in GSOUND]
        if probs: bad.append('%s %s: %s' % (kind, sid, sorted(set(probs))))
    add('skills', 'skills', not bad and not miss, 'all pack skill rows + vision-card skills: %d checked, every effect group exists and is used by Global units, sounds too%s' % (len(allsk), (' -> ' + '; '.join((bad + ['missing ' + m for m in miss])[:8])) if (bad or miss) else ''), warn=True)
    n_ok = sum(r['status'] == 'OK' for r in res); n_w = sum(r['status'] == 'WARN' for r in res)
    for r in res:
        if r['status'] != 'OK': print('%-4s %-28s %-7s %s' % (r['status'], r['unit'][:28], r['area'], r['check']))
    print('anim_check: %d checks, %d OK, %d WARN, %d FAIL (units %d; Global-used groups %d, Global-used sounds %d, previewed real LBs %d)' % (len(res), n_ok, n_w, fails, len(U), len(GLOBAL), len(GSOUND), len(prev_units)))
    if jout: Path(jout).write_text(json.dumps(res, indent=1, ensure_ascii=False))
    sys.exit(1 if fails else 0)
if __name__ == '__main__': main()
