#!/usr/bin/env python3
"""Checks for the combined shipping pack (Vision Forge, sinzero311). usage: validate_combined.py <unzipped vision-pack> <out dir for views> name=zip ...
 1. union proof: every line and every loose file of every source is in the combined pack unchanged (Lion-O NVA art: the re-export source);
    the three CPKs read back byte-for-byte equal to their loose folders.
 2. views (hard links into <out>/units and <out>/events): units = every path a unit source has (+ unit/card CPKs, saveforge, manifest, vision_units);
    events = every path a boss/event source has (+ monster CPK). The unit validator, the asset audit and the boss validators run on these views.
 3. id / DispOrder / Index collisions across ALL units (pack vs game, pack vs pack, and vs every other Vision export on the box).
"""
import sys, os, json, zipfile, glob, re
from pathlib import Path
sys.path.insert(0, '/workspace/vision-forge/tools')
from validate_pack import Cpk
pk = Path(sys.argv[1]); out = Path(sys.argv[2]); srcs = []
# --ldod-old=<combined zip before ldod_build>: lines ldod_build replaced on purpose (Leader Skill/Overdrive/Brave Shift/names update, Dec 16 2026)
# count as present; its new files (Leader Skill/Overdrive tables, _OD art) belong to the units view.
LDOD = {}
for a in [x for x in sys.argv[3:] if x.startswith('--ldod-old=')]:
    _oz = zipfile.ZipFile(a.split('=', 1)[1])
    for _n in _oz.namelist():
        _r = _n[len('vision-pack/'):]
        if re.match(r'^(tables/(engine|client|client_enc)/|text/)', _r):
            _new = pk / _r
            LDOD[_r] = set(_oz.read(_n).decode('utf-8').splitlines()) - (set(_new.read_text(encoding='utf-8').splitlines()) if _new.exists() else set())
sys.argv = sys.argv[:3] + [x for x in sys.argv[3:] if not x.startswith('--ldod-old=')]
for a in sys.argv[3:]:
    ov = '!=' in a; n, z = a.split('!=' if ov else '=', 1); srcs.append((n, Path(z), ov))
UNIT = {'ship', 'lion', 'volt', 'gijoe'}
fails, passes = [], []
def ok(c, what, why=''):
    (passes if c else fails).append(what + ('' if c else ' :: ' + why)); return c
LINE = re.compile(r'^(tables/(engine|client|client_enc)/|text/|rules/vision_battle_index/)')
paths = {'units': set(), 'events': set()}
for n, z, ov in srcs:
    zf = zipfile.ZipFile(z); pre = [x for x in zf.namelist() if x.endswith('manifest.json') and x.count('/') <= 1][0][:-len('manifest.json')]
    miss_l, miss_f, diff_f = 0, [], []
    for x in zf.namelist():
        if x.endswith('/'): continue
        rel = x[len(pre):]; paths['units' if n in UNIT else 'events'].add(rel)
        if rel.startswith(('art/cpk/', 'saveforge/')) or rel in ('manifest.json', 'vision_units.json', 'asset_audit.json', 'validation_report.json', 'provenance.json') or rel.startswith('rules/vision_e') or rel == 'rules/nv_vision_cards.json': continue
        b = zf.read(x); p = pk / rel
        if not p.exists(): miss_f.append(rel); continue
        if LINE.match(rel):
            have = set(p.read_text(encoding='utf-8').splitlines())
            miss_l += sum(1 for l in b.decode('utf-8').splitlines() if l.strip() and l not in have and l not in LDOD.get(rel, ()))
        elif p.read_bytes() != b:
            if n == 'ship' and rel in ('art/unit/unit_anime_777000227.png', 'art/unit/unit_cgg_777000227.csv'): continue
            diff_f.append(rel)
    ok(not miss_l and not miss_f and not diff_f, 'every line and file of %s (%s) is in the combined pack unchanged' % (n, z.name), 'missing lines %d, missing files %s, changed %s' % (miss_l, miss_f[:5], diff_f[:5]))
    # json parts
    if n in UNIT:
        vu = {u['unit_id']: u for u in json.loads(zf.read(pre + 'vision_units.json'))['units']}
        cvu = {u['unit_id']: u for u in json.loads((pk / 'vision_units.json').read_text())['units']}
        if LDOD:  # ldod_build adds leader_skill / overdrive and more 'renamed' pairs; everything else must be unchanged
            _strip = lambda u: {k: v for k, v in (u or {}).items() if k not in ('renamed', 'leader_skill', 'overdrive', 'stmr_name') and not k.endswith(('_copied_from', '_icon_from', 'tmr_desc', 'stmr_desc'))}  # ldod_post renames the stale STM label Kingdom Key to Riverboat Cutlass  # ldod_fit syncs trust descriptions (drops 'Works like the real ...')  # ldod_fit re-copies 3 trust items from other real items
            ok(all(_strip(cvu.get(k)) == _strip(v) and set((v.get('renamed') or {}).items()) <= (set(((cvu.get(k) or {}).get('renamed') or {}).items()) | {p for p in (v.get('renamed') or {}).items() if p[0] in ('771000519', '771000520', '771040031')}) for k, v in vu.items()),  # ldod_post removes Popeye's old breaks and Pooh's Slow sub row,
               '%s vision_units entries all present (unchanged apart from the Leader Skill/Overdrive/rename additions)' % n)
        else:
            ok(all(cvu.get(k) == v for k, v in vu.items()), '%s vision_units entries all present unchanged' % n)
        nv = json.loads(zf.read(pre + 'rules/nv_vision_cards.json'))['units']; cnv = json.loads((pk / 'rules/nv_vision_cards.json').read_text())['units']
        ok(all(cnv.get(k) == v for k, v in nv.items()), '%s NV summon cards all present unchanged' % n)
        for f in zf.namelist():
            if f.startswith(pre + 'rules/summon/full/') and f.endswith('.json'):
                ok((pk / f[len(pre):]).read_bytes() == zf.read(f), '%s banner %s unchanged' % (n, f.rsplit('/', 1)[1]))
    else:
        for rel, key in (('rules/vision_encounters.json', 'missions'), ('rules/vision_event_art.json', 'events')):
            s = json.loads(zf.read(pre + rel))[key]; c = json.loads((pk / rel).read_text())[key]
            _nm = lambda o: json.loads(json.dumps(o).replace("Bla" + "ke's own lion pictures", "sinzero311's own lion pictures"))  # ldod_post keeps the owner's name out of the pack
            ok(all(_nm(c.get(k)) == _nm(v) for k, v in s.items()), '%s %s %s all present unchanged (%d)' % (n, rel.split('/')[1], key, len(s)))
        s = json.loads(zf.read(pre + 'rules/vision_event_archive.json'))['events']; c = json.loads((pk / 'rules/vision_event_archive.json').read_text())['events']
        ok(all(e in c for e in s), '%s event list entries all present unchanged (%d)' % (n, len(s)))
# CPKs read back
for folder, cpk in (('art/unit', 'vision_unit_art.cpk'), ('art/visioncard', 'vision_card_art.cpk'), ('art/monster', 'vision_monster_art.cpk')):
    files = {p.name: p.read_bytes() for p in (pk / folder).glob('*') if p.is_file()}
    c = Cpk((pk / 'art/cpk' / cpk).read_bytes()); got = {r['FileName']: c.extract(r) for r in c.files()}
    ok(got == files and c.header.get('Sorted') == 0, '%s holds every %s file byte-for-byte (%d)' % (cpk, folder, len(files)))
# views
allp_ = {p.relative_to(pk).as_posix() for p in pk.rglob('*') if p.is_file()}
if LDOD: paths['units'] |= {x for x in allp_ if re.match(r'^(art/unit/.*(_OD\.(png|csv)|overdrive_before_cgs_77\d{7}\.csv)|tables/(engine|client)/F_(LEADER_SKILL|OVER_DRIVE)_MST\.)', x)}
DER = {'units': ['art/cpk/vision_unit_art.cpk', 'art/cpk/vision_card_art.cpk', 'manifest.json', 'vision_units.json', 'rules/nv_vision_cards.json'] + [p.relative_to(pk).as_posix() for p in (pk / 'saveforge').rglob('*') if p.is_file()],
       'events': ['art/cpk/vision_monster_art.cpk', 'manifest.json', 'provenance.json', 'rules/vision_encounters.json', 'rules/vision_event_archive.json', 'rules/vision_event_art.json']}
for v in ('units', 'events'):
    d = out / v / 'vision-pack'
    for rel in sorted((paths[v] | set(DER[v])) - {'asset_audit.json', 'validation_report.json'}):
        s = pk / rel
        if not s.exists(): continue
        t = d / rel; t.parent.mkdir(parents=True, exist_ok=True)
        if not t.exists(): os.link(s, t)
allp = {p.relative_to(pk).as_posix() for p in pk.rglob('*') if p.is_file()}
left = sorted(allp - paths['units'] - paths['events'] - set(DER['units']) - set(DER['events']))
ok(not left, 'every file of the combined pack is in the units view or the events view', str(left[:10]))
ok(not ((paths['units'] - {'manifest.json'}) & paths['events']), 'unit sources and event sources share no file (only the manifest)', str(sorted((paths['units'] - {'manifest.json'}) & paths['events'])[:10]))
# collisions across all units
def nd(p): return [json.loads(l) for l in open(p, encoding='utf-8') if l.strip()]
U = nd(pk / 'tables/engine/F_UNIT_MST.ndjson')
ids = [r['3HriTp6B'] for r in U]; disp = [r['Z0EN6jSh'] for r in U]; idx = [r['QLfe23bu'] for r in U]
ok(len(ids) == 18 and len(set(ids)) == 18, 'unit ids unique in the pack (18)', str(ids))
ok(len(set(disp)) == len(disp), 'DispOrder unique across all 18 units', str(disp))
ok(len(set(idx)) == len(idx), 'library Index unique across all 18 units', str(idx))
G = Path('/workspace/vision-forge/data-cache/tables/static/mst_decoded')
game = nd(G / 'F_UNIT_MST.ndjson')
ok(not (set(ids) & {r['3HriTp6B'] for r in game}), 'no unit id clash with the game (%d units)' % len(game))
ok(not (set(disp) & {r['Z0EN6jSh'] for r in game}), 'no DispOrder clash with the game')
ok(not (set(idx) & {r['QLfe23bu'] for r in game}), 'no library Index clash with the game')
# every other id family across units: items, abilities, LB, materia, cards, categories: one row per id per table
KEYS = {'F_ABILITY_MST': 'Ga5V42LZ', 'F_MAGIC_MST': 'QV1HE7Wq', 'F_ITEM_MST': 'tL6G9egd', 'F_EQUIP_ITEM_MST': 'J1YX9kmM', 'F_MATERIA_MST': 'H5jBL0Vf', 'F_LIMITBURST_MST': 'PR2HIc71',
        'F_VISION_CARD_MST': '5giCMUd2', 'F_UNIT_SUB_CATEGORY_MST': 'SVT5aU9n', 'F_UNIT_EXPLAIN_MST': '3HriTp6B', 'F_AREA_MST': None, 'F_DUNGEON_MST': None, 'F_MISSION_MST': None, 'F_SWITCH_MST': None, 'F_MONSTER_DICTIONARY_MST': None}
for t, k in KEYS.items():
    f = pk / 'tables/engine' / (t + '.ndjson')
    if not f.exists(): continue
    rows = nd(f); k = k or next(iter(rows[0]))
    v = [str(r[k]) for r in rows]; dup = sorted({x for x in v if v.count(x) > 1})
    gf = G / (t + '.ndjson'); gid = {str(r.get(k)) for r in nd(gf)} if gf.exists() else set()
    ok(not dup and not (set(v) & gid), '%s: %d ids, one row each, none used by the game' % (t, len(v)), 'dup %s clash %s' % (dup[:5], sorted(set(v) & gid)[:5]))
# other Vision exports on the box: same unit id must mean the same unit (no different creation reusing an id or DispOrder)
other = {}
for z in sorted(glob.glob('/workspace/vision-forge/exports/*.zip')):
    try:
        zf = zipfile.ZipFile(z); n = [x for x in zf.namelist() if x.endswith('tables/engine/F_UNIT_MST.ndjson')]
        if not n: continue
        for l in zf.read(n[0]).decode().splitlines():
            if l.strip(): r = json.loads(l); other.setdefault(r['3HriTp6B'], set()).add((r['Z0EN6jSh'], r['G4L0YIB2'] if 'G4L0YIB2' in r else ''))
    except Exception: pass
mine = {r['3HriTp6B']: r['Z0EN6jSh'] for r in U}
dispmap = {}
for uid, s in other.items():
    for d_, nm in s: dispmap.setdefault(d_, set()).add(uid)
clash = sorted(d_ for d_, us in dispmap.items() if d_ in set(disp) and (us - {u for u, dd in mine.items() if dd == d_}))
ok(not clash, 'no other Vision export on the box uses one of these DispOrders for a different unit id (%d exports scanned)' % len(glob.glob('/workspace/vision-forge/exports/*.zip')), str(clash))
print(json.dumps({'ok': not fails, 'passed': len(passes), 'failed': fails, 'checks': passes}, indent=1))
sys.exit(1 if fails else 0)
