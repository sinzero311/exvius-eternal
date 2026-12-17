#!/usr/bin/env python3
"""Checks a Boss maker fragment (exports-boss/<stamp>/vision-pack) against the real game data.

  python3 tools/validate_boss.py exports-boss/<stamp>/vision-pack
Exit 0 = every check passed.  Writes validation_report.json next to the pack.
"""
import json, os, re, sys, glob, shutil, subprocess, tempfile
VF = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SRV = '/workspace/ffbe-fork/src/source/server'; TAB = os.path.join(VF, 'boss-work/tables')
GA = os.path.join(VF, 'boss-work/ga/assets/rules')
sys.path.insert(0, SRV)
import battle_content as bc
fails, passes = [], []
def ok(cond, what):
    (passes if cond else fails).append(what); return cond
def nd(p):
    return [json.loads(l) for l in open(p, encoding='utf-8') if l.strip()]

pack = sys.argv[1]
P = lambda *a: os.path.join(pack, *a)
rows = {os.path.basename(f).split('.')[0]: nd(f) for f in glob.glob(P('tables/engine/*.ndjson'))}
bidx = {os.path.basename(f).split('.')[0]: nd(f) for f in glob.glob(P('rules/vision_battle_index/*.ndjson'))}
texts = {os.path.basename(f).split('.')[0]: {r['key']: r['v'][0] for r in nd(f)} for f in glob.glob(P('text/*.ndjson'))}
enc = json.load(open(P('rules/vision_encounters.json')))
arch = json.load(open(P('rules/vision_event_archive.json'))); art = json.load(open(P('rules/vision_event_art.json')))
KEY = {'F_AREA_MST': 'uv60hgDW', 'F_DUNGEON_MST': 'U9iHsau3', 'F_MISSION_MST': 'qo3PECw6', 'F_CHALLENGE_MST': 'V36ygRYs', 'F_AI_MST': '8a6gAwN9',
       'F_MONSTER_SKILL_SET_MST': 'A5x02C6a', 'F_MONSTER_DICTIONARY_MST': 'V9j8wJcC'}
OURS = re.compile(r'^773[56]\d{5}$')

# 1. id ranges: every key we create is 7735xxxxx (boss) or 7736xxxxx (event), below 2^31
for t, k in KEY.items():
    for r in rows.get(t, []):
        ok(bool(OURS.match(str(r[k]))) and int(r[k]) < 2**31, '%s %s in range' % (t, r[k]))
own = {'F_MISSION_PHASE_MST': 'qo3PECw6', 'F_BATTLE_LOTTERY_MST': 'c2gnh6Jd', 'F_BATTLE_GROUP_MST': '2fY1IomW', 'F_MONSTER_MST': 'xqartN26',
       'F_MONSTER_PARTS_MST': 'xqartN26', 'F_MONSTER_SKILL_MST': '6E5u1xrs', 'F_MONSTER_SKILL_SET_MST': 'A5x02C6a'}
for t, k in own.items():
    for r in bidx.get(t, []): ok(bool(OURS.match(str(r[k]))), 'server %s %s in range' % (t, r[k]))
# client rows: first key must be our id (the loader's ROW_ID rule)
for f in glob.glob(P('tables/client/*.rows.json')):
    for l in open(f, encoding='utf-8'):
        ok(re.match(r'^\{"[^"]+":"?(77\d{7})"?[,}]', l) is not None, 'loader ROW_ID matches %s %s' % (os.path.basename(f), l[:40]))
for f in glob.glob(P('text/client/*.txt')):
    for l in open(f, encoding='utf-8'):
        ok(re.search(r'_(77\d{7})(?:_|\^)', l) is not None and l.count('^') == 2, 'text key id %s' % l.split('^')[0])

# 2. collisions with the real game data
idx = bc.IndexSource()
for t, k in own.items():
    real = {str(r.get(k)) for r in idx.load(t)}
    for r in bidx.get(t, []): ok(str(r[k]) not in real, 'no clash %s %s' % (t, r[k]))
real_mis = {str(r['qo3PECw6']) for r in idx.load('F_MISSION_MST')}
for t, k in KEY.items():
    real = {str(r.get(k)) for r in nd(os.path.join(TAB, t + '.ndjson'))}
    for r in rows.get(t, []): ok(str(r[k]) not in real, 'no clash client %s %s' % (t, r[k]))
for r in rows['F_MISSION_MST']: ok(r['qo3PECw6'] not in real_mis, 'no clash index F_MISSION_MST ' + r['qo3PECw6'])
for t, kv in texts.items():
    p = os.path.join(TAB, t + '.ndjson')
    if os.path.exists(p):
        real = {r['key'] for r in nd(p)}
        for key in kv: ok(key not in real, 'no clash text ' + key)
    else: ok(t == 'F_TEXT_CHALLENGE_NAME', 'text table known ' + t)
creal = {l.split('^')[0] for l in open(os.path.join(TAB, 'challenge_names_client.txt'), encoding='utf-8')}
for key in texts.get('F_TEXT_CHALLENGE_NAME', {}): ok(key not in creal, 'no clash ' + key)
pat = re.compile(r'(?<!\d)773[56]\d{5}(?!\d)')
for f in [os.path.join(SRV, n) for n in ('event_encounters.json', 'event_battles.json', 'event_archive.json', 'event_art.json', 'responses.json')] + \
         [os.path.join(GA, n) for n in ('event_encounters.json', 'event_battles.json', 'event_archive.json', 'event_art.json', 'responses.json')]:
    if os.path.exists(f):
        ok(pat.search(open(f, encoding='utf-8').read()) is None, 'no 7735/7736 id anywhere in ' + f.replace(VF, 'vf'))
for f in glob.glob(os.path.join(SRV, 'content/battle/*.tsv')):
    ok(pat.search(open(f, encoding='utf-8').read()) is None, 'no 7735/7736 id in index ' + os.path.basename(f))
others = [f for f in glob.glob(os.path.join(VF, 'exports', '**', '*.*'), recursive=True) if f.endswith(('.ndjson', '.json', '.txt'))]
ok(not any(pat.search(open(f, encoding='utf-8', errors='ignore').read()) for f in others), 'no 7735/7736 id in the unit exports (%d files)' % len(others))

# 3. references resolve
areas = {r['uv60hgDW'] for r in rows['F_AREA_MST']}; dungs = {r['U9iHsau3']: r for r in rows['F_DUNGEON_MST']}
mis = {r['qo3PECw6']: r for r in rows['F_MISSION_MST']}
for d in dungs.values(): ok(d['uv60hgDW'] in areas, 'dungeon %s -> area' % d['U9iHsau3'])
for m in mis.values(): ok(m['U9iHsau3'] in dungs and m['uv60hgDW'] == dungs[m['U9iHsau3']]['uv60hgDW'], 'mission %s -> dungeon/area' % m['qo3PECw6'])
for a in rows['F_AREA_MST']: ok(a['0HUPxDf1'] in mis, 'area first mission ' + a['0HUPxDf1'])
for c in rows['F_CHALLENGE_MST']:
    ok(c['qo3PECw6'] in mis, 'challenge %s -> mission' % c['V36ygRYs'])
    ok(all(re.match(r'^(20|50):\d+:\d+$', x) for x in c['dX6cor8j'].split(',')), 'challenge reward format ' + c['dX6cor8j'])
    ok('106308000' not in c['dX6cor8j'], 'no Behemoth King Raid Coin in ' + c['V36ygRYs'])
ai = {}
for r in rows['F_AI_MST']: ai.setdefault(r['8a6gAwN9'], []).append(r)
sets = {r['A5x02C6a']: [s for s in r['7qxLC5hP'].split(',') if s] for r in rows['F_MONSTER_SKILL_SET_MST']}
skills = {r['6E5u1xrs'] for r in bidx['F_MONSTER_SKILL_MST']}
dic = {r['V9j8wJcC'] for r in rows['F_MONSTER_DICTIONARY_MST']}
mon = {r['xqartN26']: r for r in bidx['F_MONSTER_MST']}
for p in bidx['F_MONSTER_PARTS_MST']:
    pid = p['xqartN26']
    ok(p['8a6gAwN9'] in ai, 'part %s AI rows exist' % pid)
    ok(p['A5x02C6a'] in sets and all(s in skills for s in sets[p['A5x02C6a']]), 'part %s skills exist' % pid)
    n = len(sets.get(p['A5x02C6a'], []))
    used = [int(x) for r in ai.get(p['8a6gAwN9'], []) for x in re.findall(r'skill:(\d+)', r['B2FW5Qjq'])]
    ok(used and max(used) <= n, 'part %s AI skill slots %s within %d skills' % (pid, sorted(set(used)), n))
    ok(p.get('e56NZY42') in ('0', '', None), 'part %s has no break id' % pid)
    ok(pid in mon and mon[pid]['V9j8wJcC'] in dic, 'part %s -> monster -> bestiary' % pid)
    ok('MST_MONSTER_NAME_' + pid in texts['F_TEXT_MONSTER_NAME'], 'part %s name text' % pid)
for s in skills: ok('MST_MONSTER_SKILL_NAME_' + s in texts['F_TEXT_MONSTER_SKILL_NAME'], 'skill %s name text' % s)
for d in dic:
    for f in ('monster_anime_%s.png', 'monster_cgg_%s.csv', 'monster_idle_cgs_%s.csv', 'monster_atk_cgs_%s.csv', 'monster_icon_%s.png'):
        ok(os.path.exists(P('art/monster', f % d)), 'art file ' + f % d)
    for t, pre in (('F_TEXT_MONSTER_DICTIONARY_NAME', 'MST_MONSTERDICTIONARY_NAME_'), ('F_TEXT_MONSTER_DIC_EXPLAIN_SHORT', 'MST_MONSTERDICTIONARY_SHORTDESCRIPTION_'), ('F_TEXT_MONSTER_DIC_EXPLAIN_LONG', 'MST_MONSTERDICTIONARY_LONGDESCRIPTION_')):
        ok(pre + d in texts[t], 'bestiary text ' + pre + d)
for a in areas: ok('MST_AREA_NAME_' + a in texts['F_TEXT_AREA_NAME'], 'area name ' + a)
for d in dungs: ok('MST_DUNGEONS_NAME_' + d in texts['F_TEXT_DUNGEON_NAME'], 'dungeon name ' + d)
for m in mis: ok('MST_MISSION_NAME_' + m in texts['F_TEXT_MISSION'], 'quest name ' + m)
for c in rows['F_CHALLENGE_MST']: ok('MST_CHALLENGE_NAME_' + c['V36ygRYs'] in texts['F_TEXT_CHALLENGE_NAME'], 'challenge name ' + c['V36ygRYs'])
for e in arch['events']:
    ok(e['area'] in areas and e['first_mission'] in mis and e['area'] in art['events'], 'event list entry ' + e['area'])
    ok(os.path.exists(P('native/en/sd/area', e['filename'])), 'event tile ' + e['filename'])
    from PIL import Image
    ok(Image.open(P('native/en/sd/area', e['filename'])).size == (640, 240), 'tile size 640x240 ' + e['filename'])

# 4. row shapes match the real tables
for t, k in KEY.items():
    real = nd(os.path.join(TAB, t + '.ndjson'))
    shapes = {tuple(r) for r in real}
    for r in rows.get(t, []): ok(tuple(r) in shapes, 'row shape %s %s same keys+order as a real row' % (t, r[k]))
real_shapes = {frozenset(e) for e in json.load(open(os.path.join(GA, 'event_archive.json')))['events']}
for e in arch['events']: ok(frozenset(e) in real_shapes, 'event list keys match a real entry')

# 5. the real server: merged files in a temp copy, then assemble() and event_facts()
tmp = tempfile.mkdtemp(prefix='boss-srv-')
try:
    srv = os.path.join(tmp, 'server')
    subprocess.run(['cp', '-as', SRV, srv], check=True)
    big = open(os.path.join(GA, 'event_encounters.json'), encoding='utf-8').read()
    # the same text-level insert the loader patch does (no full parse on the phone)
    ins = ''.join(json.dumps(mid) + ':' + json.dumps(v, ensure_ascii=False, separators=(',', ':')) + ',' for mid, v in enc['missions'].items())
    m = re.search(r'"missions"\s*:\s*\{', big); merged = big[:m.end()] + ins + big[m.end():]
    os.remove(os.path.join(srv, 'event_encounters.json')); open(os.path.join(srv, 'event_encounters.json'), 'w', encoding='utf-8').write(merged)
    d = json.loads(merged); ok(len(d['missions']) == len(json.loads(big)['missions']) + len(enc['missions']), 'text insert keeps every real mission and adds ours')
    a2 = json.loads(open(os.path.join(GA, 'event_archive.json'), encoding='utf-8').read()); a2['events'] += arch['events']
    os.remove(os.path.join(srv, 'event_archive.json')); json.dump(a2, open(os.path.join(srv, 'event_archive.json'), 'w'))
    dfile = os.path.join(tmp, 'dungeons.json'); json.dump({'d': nd(os.path.join(TAB, 'F_DUNGEON_MST.ndjson')) + rows['F_DUNGEON_MST'],
                                                          'm': nd(os.path.join(TAB, 'F_MISSION_MST.ndjson')) + rows['F_MISSION_MST'],
                                                          'want': {k: v['bundle'] for k, v in enc['missions'].items()},
                                                          'areas': [e['area'] for e in arch['events']]}, open(dfile, 'w'))
    code = r'''
import json, sys
sys.path.insert(0, sys.argv[1]); import battle_content as bc, event_archive, exvius_events
d = json.load(open(sys.argv[2])); out = {}
for mid, want in d['want'].items():
    got = bc.assemble(mid, mode='on')
    got = got.get('jnw49dUq', got) if isinstance(got, dict) else got
    parts = sorted(p['xqartN26'] for p in (got or {}).get('bV34YIJQ', []))
    out[mid] = {'parts': parts, 'want': sorted(p['xqartN26'] for p in want['bV34YIJQ']), 'same': got == want or all(got.get(k) == want[k] for k in want if k != '1IfDqR4n')}
facts, missing = exvius_events.event_facts(d['areas'], d['d'], d['m'])
out['facts'] = facts; out['missing'] = missing
out['archive_has'] = [a for a in d['areas'] if a in event_archive.area_ids()]
print(json.dumps(out))
'''
    r = subprocess.run([sys.executable, '-c', code, srv, dfile], capture_output=True, text=True, cwd=tmp, timeout=600)
    if r.returncode != 0: ok(False, 'server test ran: ' + r.stderr[-800:])
    else:
        res = json.loads(r.stdout.strip().splitlines()[-1])
        for mid in enc['missions']:
            x = res[mid]; ok(x['parts'] == x['want'] and x['same'], 'server assemble(%s) serves our bundle %s' % (mid, x['parts']))
        ok(not res['missing'] and len(res['facts']) == len(arch['events']), 'event_facts resolves our areas: %s' % res['facts'])
        ok(sorted(res['archive_has']) == sorted(e['area'] for e in arch['events']), 'event_archive.area_ids includes our areas')
finally:
    shutil.rmtree(tmp, ignore_errors=True)

rep = {'pack': pack, 'passed': len(passes), 'failed': fails}
json.dump(rep, open(os.path.join(os.path.dirname(pack), 'validation_report.json'), 'w'), indent=1)
print('passed %d, failed %d' % (len(passes), len(fails)))
for f in fails[:40]: print('FAIL', f)
sys.exit(1 if fails else 0)
