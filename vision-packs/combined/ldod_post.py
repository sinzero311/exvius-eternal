#!/usr/bin/env python3
"""Post pass after ldod_fit (BetaBot review of be0af68a, Dec 16 2026, /workspace/betabot/pack-be0af68a-review.md). Vision Forge, sinzero311.
2. Pooh 771040030/031 "Sticky Honey Slow" becomes a copy of the real Slow 241845 (all enemies: lower physical accuracy).
3. Pooh 771040013 "Second Helping" gets a plain description; Popeye's old -45% ATK/DEF breaks 771000519/520 are removed.
4. Stale "Kingdom Key" / "Rhus" labels and the owner's first name / owner-art paths are replaced in the pack metadata.
Also regenerates saveforge/vision_catalog.json.   python3 combined/ldod_post.py <in.zip> <out.zip>"""
import json, sys, zipfile, copy, re, tempfile, shutil
from pathlib import Path
ROOT = Path(__file__).resolve().parents[1]; sys.path.insert(0, str(ROOT / 'tools'))
P = 'vision-pack/'
RA = {r['Ga5V42LZ']: r for r in (json.loads(l) for l in open(ROOT / 'data-cache/tables/static/mst_decoded/F_ABILITY_MST.ndjson') if l.strip())}

def main(src, dst):
    zi = zipfile.ZipFile(src)
    files = {i.filename: zi.read(i.filename) for i in zi.infolist()}
    get = lambda n: [json.loads(l) for l in files[P + n].decode('utf-8').splitlines() if l.strip()]
    dump = lambda rows: ''.join(json.dumps(r, ensure_ascii=False, separators=(',', ':')) + '\n' for r in rows).encode('utf-8')
    AB = get('tables/engine/F_ABILITY_MST.ndjson'); ABX = get('tables/engine/F_ABILITY_EXPLAIN_MST.ndjson'); ACQ = get('tables/engine/F_UNIT_SERIES_LV_ACQUIRE_MST.ndjson')
    TX = {t: get('text/%s.ndjson' % t) for t in ('F_TEXT_ABILITY_NAME', 'F_TEXT_ABILITY_EXPLAIN_SHORT')}
    NAME = {r['key']: r for r in TX['F_TEXT_ABILITY_NAME']}; SHORT = {r['key']: r for r in TX['F_TEXT_ABILITY_EXPLAIN_SHORT']}
    PA = {r['Ga5V42LZ']: r for r in AB}; PX = {r['Ga5V42LZ']: r for r in ABX}
    vu = json.loads(files[P + 'vision_units.json']); log = {}
    def setexpl(i, e):
        SHORT['MST_ABILITY_SHORTDESCRIPTION_' + i]['v'] = [e, e]
        if i in PX: PX[i]['T7aEx3Mj'] = e
    def setren(i, real):
        for u in vu['units']:
            for key in ('renamed', 'card_skills_renamed'):
                if isinstance(u.get(key), dict) and i in u[key]: u[key][i] = real

    # 2. Sticky Honey Slow -> real Slow 241845 (learned by Global series 810004507 and others)
    slow = RA['241845']; keep = {k: PA['771040030'][k] for k in ('Ga5V42LZ', 'G4L0YIB2')}
    new = copy.deepcopy(slow); new.update(keep); new = {'Ga5V42LZ': new['Ga5V42LZ'], **{k: v for k, v in new.items() if k != 'Ga5V42LZ'}}
    AB[AB.index(PA['771040030'])] = new; PA['771040030'] = new
    setexpl('771040030', 'Reduce accuracy of some physical attacks for all enemies'); setren('771040030', '241845')
    refs = [i for i, a in PA.items() if i != '771040031' and '771040031' in json.dumps(a)]
    learned = [r for r in ACQ if '771040031' in (r['1Zsh27mS'] or '').split(',')]
    assert not refs and not learned, (refs, learned)
    AB[:] = [r for r in AB if r['Ga5V42LZ'] != '771040031']; ABX[:] = [r for r in ABX if r['Ga5V42LZ'] != '771040031']
    for t, pre in (('F_TEXT_ABILITY_NAME', 'MST_ABILITY_NAME_'), ('F_TEXT_ABILITY_EXPLAIN_SHORT', 'MST_ABILITY_SHORTDESCRIPTION_')):
        TX[t][:] = [r for r in TX[t] if r['key'] != pre + '771040031']
    for u in vu['units']:
        for key in ('renamed', 'card_skills_renamed'):
            if isinstance(u.get(key), dict): u[key].pop('771040031', None)
    log['pooh_slow'] = '771040030 Sticky Honey Slow = copy of real Slow 241845; sub row 771040031 removed'

    # 3a. Second Helping = real Boost Skill 1800018366 (Light that Weaves Bonds Fina): altema.jp/ffbe/boostskill
    setexpl('771040013', 'Boost Skill, active for 3 turns from the start of battle:<br>At the start of each turn: restore own MP fully<br>At the end of each turn: deal damage equal to 10% of their max HP to all enemies')
    log['second_helping'] = SHORT['MST_ABILITY_SHORTDESCRIPTION_771040013']['v'][0]

    # 3b. Popeye old -45% ATK/DEF breaks
    gone = {'771000519', '771000520'}
    refs = [i for i, a in PA.items() if i not in gone and any(g in json.dumps(a) for g in gone)]
    assert not refs, refs
    n0 = len(ACQ)
    ACQ[:] = [r for r in ACQ if not (r['woghJa61'] == '777000517' and r['1Zsh27mS'] in gone)]
    assert len(ACQ) == n0 - 2, n0 - len(ACQ)
    assert not [r for r in ACQ if any(g in (r['1Zsh27mS'] or '').split(',') for g in gone)]
    AB[:] = [r for r in AB if r['Ga5V42LZ'] not in gone]; ABX[:] = [r for r in ABX if r['Ga5V42LZ'] not in gone]
    for t, pre in (('F_TEXT_ABILITY_NAME', 'MST_ABILITY_NAME_'), ('F_TEXT_ABILITY_EXPLAIN_SHORT', 'MST_ABILITY_SHORTDESCRIPTION_')):
        TX[t][:] = [r for r in TX[t] if not (r['key'].startswith(pre) and r['key'][len(pre):] in gone)]
    for u in vu['units']:
        for key in ('renamed', 'card_skills_renamed'):
            if isinstance(u.get(key), dict):
                for g in gone: u[key].pop(g, None)
    log['popeye_old_breaks'] = 'removed 771000519 Gangplank Wallop and 771000520 Pipe-Spark Rattle (-45% ATK/DEF)'

    for t, rows in (('F_ABILITY_MST', AB), ('F_ABILITY_EXPLAIN_MST', ABX), ('F_UNIT_SERIES_LV_ACQUIRE_MST', ACQ)):
        files[P + 'tables/engine/%s.ndjson' % t] = dump(rows); files[P + 'tables/client/%s.rows.json' % t] = dump(rows)
    TOK = json.load(open(ROOT / 'research/text_table_tokens.json'))
    for t, rows in TX.items():
        files[P + 'text/%s.ndjson' % t] = dump(rows)
        d = {}
        for r in rows: d[r['key']] = r
        files[P + 'text/client/%s__%s.txt' % (t, TOK[t])] = ''.join('^'.join([r['key']] + r['v']) + '\n' for r in d.values()).encode('utf-8')

    # 4. metadata labels
    s = json.dumps(vu, indent=1, ensure_ascii=False) + '\n'
    s = s.replace('"stmr_name": "Kingdom Key"', '"stmr_name": "Riverboat Cutlass"').replace('Blades of Revolution Rhus ', '')
    files[P + 'vision_units.json'] = s.encode('utf-8')
    for n in (P + 'provenance.json', P + 'rules/vision_event_art.json'):
        if n not in files: continue
        c = files[n].decode('utf-8')
        c = c.replace("bla" + "ke-art/", "sinzero311-art/").replace("Bla" + "ke's own picture", "sinzero311's own picture").replace("Bla" + "ke's own lion pictures", "sinzero311's own lion pictures")
        files[n] = c.encode('utf-8')

    import pack_finish
    tmp = Path(tempfile.mkdtemp(prefix='ldod_post_'))
    for n, b in files.items():
        if n.endswith('/'): continue
        p = tmp / n[len(P):]; p.parent.mkdir(parents=True, exist_ok=True); p.write_bytes(b)
    cat = P + 'saveforge/vision_catalog.json'
    if cat in files:
        files[cat] = (json.dumps(pack_finish.saveforge_entries(tmp), indent=1) + '\n').encode('utf-8')
    shutil.rmtree(tmp)

    bad = []
    for n, b in files.items():
        if re.search(r'(?i)bla' + 'ke', n): bad.append((n, 'name'))
        try: c = b.decode('utf-8')
        except Exception: continue
        for pat in ('Kingdom Key', 'Rhus', '771040031', '771000519', '771000520'):
            if pat in c: bad.append((n, pat))
        if re.search(r'(?i)bla' + 'ke', c): bad.append((n, 'owner-name'))
    if bad: print('LEFT', bad[:20]); sys.exit(2)
    with zipfile.ZipFile(dst, 'w') as zo:
        for i in zi.infolist():
            ni = zipfile.ZipInfo(i.filename, date_time=i.date_time); ni.compress_type = i.compress_type; ni.external_attr = i.external_attr; ni.create_system = i.create_system
            zo.writestr(ni, files[i.filename], compress_type=i.compress_type)
    print('post:', json.dumps(log, ensure_ascii=False))

if __name__ == '__main__':
    main(sys.argv[1], sys.argv[2])
