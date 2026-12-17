#!/usr/bin/env python3
"""Standing Vision rules check (Vision Forge, sinzero311): every Vision NV/NVA form has a Leader Skill and an Overdrive, no Brave Shift
link without a real Brave Shift form, and no Vision ability keeps a real (template) ability's name.
    python3 combined/ldod_check.py <pack.zip>      exit 1 on any FAIL"""
import json, sys, zipfile, re, io
from pathlib import Path
ROOT = Path(__file__).resolve().parents[1]; sys.path.insert(0, str(ROOT / 'combined'))
from ldod_build import RA, RN, REAL_NAMES, refs, REF_POS
NVS = {r['rZhG3M4b']: r for r in (json.loads(l) for l in open(ROOT / 'research/ldod/data-001/static/mst_decoded/F_NV_SHIFT_MST.ndjson') if l.strip())}
z = zipfile.ZipFile(sys.argv[1]); P = 'vision-pack/'
get = lambda n: [json.loads(l) for l in z.read(P + n).decode().splitlines() if l.strip()] if P + n in z.namelist() else []
UN = get('tables/engine/F_UNIT_MST.ndjson'); AB = {r['Ga5V42LZ']: r for r in get('tables/engine/F_ABILITY_MST.ndjson')}
LS = {r['Uv6Rj1b0']: r for r in get('tables/engine/F_LEADER_SKILL_MST.ndjson')}; OD = get('tables/engine/F_OVER_DRIVE_MST.ndjson')
ACQ = get('tables/engine/F_UNIT_SERIES_LV_ACQUIRE_MST.ndjson')
TN = {r['key'][len('MST_ABILITY_NAME_'):]: r['v'][0] for r in get('text/F_TEXT_ABILITY_NAME.ndjson')}
TS = {r['key'][len('MST_ABILITY_SHORTDESCRIPTION_'):]: r['v'][0] for r in get('text/F_TEXT_ABILITY_EXPLAIN_SHORT.ndjson')}
names = set(z.namelist())
sys.path.insert(0, str(ROOT / 'tools')); from cpk_read import Cpk
cpk = {r['FileName'] for r in Cpk(z.read(P + 'art/cpk/vision_unit_art.cpk')).files()}
fails, oks = [], 0
def chk(ok, msg):
    global oks
    if ok: oks += 1
    else: fails.append(msg)
units = [u for u in UN if u['3HriTp6B'].startswith('777') and u.get('5Mgpv8hJ') in ('1', '2')]
ids = {u['3HriTp6B'] for u in units}
for u in units:
    uid = u['3HriTp6B']; ser = u['woghJa61']
    l = LS.get(u.get('Uv6Rj1b0', '0'))
    chk(l is not None, uid + ': no Leader Skill (Uv6Rj1b0=%s)' % u.get('Uv6Rj1b0'))
    if l: chk(l['Ga5V42LZ'] in AB and TN.get(l['Ga5V42LZ']) and TS.get(l['Ga5V42LZ']), uid + ': Leader Skill ability/name/description missing')
    ex = '0' if u['5Mgpv8hJ'] == '1' else '1'
    o = [r for r in OD if r['woghJa61'] == ser and r['f8vk4JrD'] == ex]
    chk(len(o) >= 1, uid + ': no Overdrive for EX %s' % ex)
    for r in o:
        chk(r['Ga5V42LZ'] in AB and TN.get(r['Ga5V42LZ']) and TS.get(r['Ga5V42LZ']), uid + ': Overdrive ability/name/description missing')
        for f in r['q4f9IdMs'].split(','):
            chk(P + 'art/unit/' + f in names and f in cpk, uid + ': Overdrive art missing ' + f)
    # Brave Shift: button only for a real Brave Shift form; Vision units have none
    jp = u.get('JPW8Vs40', '0'); nv = NVS.get(u.get('rZhG3M4b', '0'))
    real_bs = jp not in ('0', uid) and jp in ids
    chk(real_bs or (jp in ('0', uid) and u.get('I3SKJ4q0', '0') == '0' and nv is not None and nv.get('4fbM3gWc') == '4'),
        uid + ': Brave Shift link without a Brave Shift form (JPW8Vs40=%s rZhG3M4b=%s)' % (jp, u.get('rZhG3M4b')))
# names: every ability a Vision unit can use (learned, LS, OD, and anything they reference)
learn = {x for r in ACQ if r['woghJa61'].startswith('777') for x in r['1Zsh27mS'].split(',') if x}
learn |= {l['Ga5V42LZ'] for l in LS.values()} | {r['Ga5V42LZ'] for r in OD}
seen, todo = set(), list(learn)
while todo:
    i = todo.pop()
    if i in seen: continue
    seen.add(i)
    r = AB.get(i)
    chk(r is not None, 'ability %s is used by a Vision unit but is a template (real) ability, not a renamed copy' % i)
    if r:
        for t, p in zip(r['2kq0BpnD'].split('@'), r['Ha9G5sCS'].split('@')):
            for pi, v in enumerate(p.split(',')):
                if (t, pi) in REF_POS:
                    for x in re.split('[&:]', v):
                        if x.startswith('77') and x not in AB: fails.append('ability %s refers to missing %s' % (i, x))
                        elif x in AB: todo.append(x)
        n = TN.get(i, '')
        chk(n and n.strip().lower() not in REAL_NAMES, 'ability %s keeps a template name: %r' % (i, n))
        chk(TS.get(i), 'ability %s has no description' % i)
print('ldod_check: %d OK, %d FAIL (units %d, abilities checked %d)' % (oks, len(fails), len(units), len(seen)))
for f in fails[:40]: print('FAIL', f)
sys.exit(1 if fails else 0)
