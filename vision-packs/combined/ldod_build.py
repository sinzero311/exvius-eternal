#!/usr/bin/env python3
"""Leader Skills + Overdrives + Brave Shift strip + Sgt. Slaughter moves/podium + themed ability names, applied to the combined
Vision Pack (Vision Forge, personal use, sinzero311). Every new row is a copy of a real r53 Global row (ids, effects, animations).
    python3 combined/ldod_build.py <in.zip> <out.zip>
Writes combined/reports/ldod_changes.json (what changed, every source id)."""
import json, sys, zipfile, copy, re, collections, time
from pathlib import Path
ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'tools')); sys.path.insert(0, str(ROOT / 'combined'))
from cpk_write import build_cpk
from ldod_names import NAMES, EXPLAIN
M = ROOT / 'data-cache/tables/static/mst_decoded'; T = ROOT / 'data-cache/tables/static/text_decoded'
ODP = ROOT / 'research/ldod/season5-data-r40/static/mst_decoded/F_OVER_DRIVE_MST.ndjson'
nd = lambda p: [json.loads(l) for l in open(p, encoding='utf-8') if l.strip()]
RA = {r['Ga5V42LZ']: r for r in nd(M / 'F_ABILITY_MST.ndjson')}
RU = {r['3HriTp6B']: r for r in nd(M / 'F_UNIT_MST.ndjson')}
RLS = {r['Uv6Rj1b0']: r for r in nd(M / 'F_LEADER_SKILL_MST.ndjson')}
ROD = nd(ODP)
RN = {r['key'][len('MST_ABILITY_NAME_'):]: r['v'][0] for r in nd(T / 'F_TEXT_ABILITY_NAME.ndjson')}
RS = {r['key'][len('MST_ABILITY_SHORTDESCRIPTION_'):]: r['v'][0] for r in nd(T / 'F_TEXT_ABILITY_EXPLAIN_SHORT.ndjson')}
REAL_NAMES = {v.strip().lower() for v in RN.values()}
REF_POS = {('130',0),('157',0),('103',0),('1014',0),('100',0),('100',1),('132',0),('132',5),('136',0),('10007',0),('73',0),('73',1),('73',2),
           ('56',0),('1026',0),('1026',1),('1026',2),('168',2),('168',4),('71',0),('49',2),('50',2),('66',0),('1023',10),('160',0)} | {('102',i) for i in range(1,12)}
PLAYER_CAT = '770800001'
SERIES = ['777000217','777000317','777000417','777000517','777000817','777000617','777000717','777000917','777001017']
CODE = {s: s[5:7] for s in SERIES}  # 02..10

def refs(row):
    out = []
    for ei, (t, p) in enumerate(zip(row['2kq0BpnD'].split('@'), row['Ha9G5sCS'].split('@'))):
        for pi, v in enumerate(p.split(',')):
            if (t, pi) in REF_POS:
                for x in re.split('[&:]', v):
                    if x.isdigit() and x in RA: out.append(x)
    return out
def remap(row, m):
    effs = []
    for t, p in zip(row['2kq0BpnD'].split('@'), row['Ha9G5sCS'].split('@')):
        ps = p.split(',')
        for pi, v in enumerate(ps):
            if (t, pi) in REF_POS: ps[pi] = re.sub(r'\d+', lambda mm: m.get(mm.group(0), mm.group(0)), v)
        effs.append(','.join(ps))
    row['Ha9G5sCS'] = '@'.join(effs)
def closure(ids, extra=None):
    seen, todo = set(), list(ids)
    while todo:
        i = todo.pop()
        if i in seen: continue
        seen.add(i); r = (extra or {}).get(i) or RA.get(i)
        if r: todo += refs(r)
    return seen

def main(src, dst):
    zi = zipfile.ZipFile(src); P = 'vision-pack/'
    files = {i.filename: zi.read(i.filename) for i in zi.infolist()}
    get = lambda n: [json.loads(l) for l in files[P + n].decode('utf-8').splitlines() if l.strip()]
    AB = get('tables/engine/F_ABILITY_MST.ndjson'); ABX = get('tables/engine/F_ABILITY_EXPLAIN_MST.ndjson')
    UN = get('tables/engine/F_UNIT_MST.ndjson'); ACQ = get('tables/engine/F_UNIT_SERIES_LV_ACQUIRE_MST.ndjson')
    TN = get('text/F_TEXT_ABILITY_NAME.ndjson'); TS = get('text/F_TEXT_ABILITY_EXPLAIN_SHORT.ndjson')
    PA = {r['Ga5V42LZ']: r for r in AB}
    PN = {r['key'][len('MST_ABILITY_NAME_'):]: r for r in TN}; PS = {r['key'][len('MST_ABILITY_SHORTDESCRIPTION_'):]: r for r in TS}
    PX = {r['Ga5V42LZ']: r for r in ABX}
    log = collections.OrderedDict(); missing = []; newab = []
    used = set(PA) | set(RA)
    seq = collections.Counter()
    def newid(s, band):
        while True:
            seq[(s, band)] += 1; i = '771%s%d%03d' % (CODE[s], band, seq[(s, band)]); assert len(i) == 9
            if i not in used: used.add(i); return i
    def explain_for(rid, rname):
        e = RS.get(rid, '')
        if e and not re.search('[぀-ヿ一-鿿]', e) and e.strip().lower() != rname.strip().lower() and 'refer to long' not in e.lower(): return e
        if rname in EXPLAIN: return EXPLAIN[rname]
        missing.append(('explain', rid, rname)); return rname
    REN = collections.defaultdict(dict); CUR = {'s': None, 'src': None}
    def add_ability(row, name, expl):
        REN[CUR['s']][row['Ga5V42LZ']] = CUR['src']
        row['G4L0YIB2'] = name
        row = {'Ga5V42LZ': row['Ga5V42LZ'], **{k: v for k, v in row.items() if k != 'Ga5V42LZ'}}  # loader reads the id from the first field
        newab.append(row)
        TN.append({'key': 'MST_ABILITY_NAME_' + row['Ga5V42LZ'], 'v': [name, name]})
        TS.append({'key': 'MST_ABILITY_SHORTDESCRIPTION_' + row['Ga5V42LZ'], 'v': [expl, expl]})
        ABX.append({'Ga5V42LZ': row['Ga5V42LZ'], 'T7aEx3Mj': expl})
    def copy_tree(s, roots, band, namefn, explfn, catswap=None):
        """copy real abilities roots (+ everything they reference) under new ids; returns map real->new"""
        allids = closure(roots); m = {i: newid(s, band) for i in sorted(allids)}
        for rid in sorted(allids):
            row = copy.deepcopy(RA[rid]); row['Ga5V42LZ'] = m[rid]; remap(row, m); CUR['s'] = s; CUR['src'] = rid
            if catswap:
                row['Ha9G5sCS'] = re.sub(r'(?<!\d)(%s)(?!\d)' % '|'.join(catswap), PLAYER_CAT, row['Ha9G5sCS'])
            add_ability(row, namefn(rid), explfn(rid))
        return m

    # ---------- 1. themed names: copy every real learned/referenced ability per series ----------
    themed = {}
    for s in SERIES:
        names = NAMES[s]; srows = [r for r in ACQ if r['woghJa61'] == s]
        learned = {x for r in srows for x in r['1Zsh27mS'].split(',') if x}
        own = {i: PA[i] for i in PA if i.startswith('7710' + s[4:7])}
        real_roots = {i for i in learned if i in RA and i not in PA}
        for i in own: real_roots |= {x for x in refs(own[i]) if x not in PA}
        allreal = closure(real_roots)
        m = {}
        for rid in sorted(allreal): m[rid] = newid(s, 0)
        for rid in sorted(allreal):
            rn = RN.get(rid, RA[rid].get('G4L0YIB2', '')); nn = names.get(rn)
            if not nn: missing.append(('name', s, rid, rn)); nn = rn
            row = copy.deepcopy(RA[rid]); row['Ga5V42LZ'] = m[rid]; remap(row, m); CUR['s'] = s; CUR['src'] = rid
            add_ability(row, nn, explain_for(rid, rn))
            themed.setdefault(s, []).append({'from': rid, 'from_name': rn, 'id': m[rid], 'name': nn})
        for i, r in own.items():
            remap(r, m)
            nm = PN.get(i, {}).get('v', [''])[0]
            if nm.strip().lower() in REAL_NAMES:
                nn = names.get(nm)
                if not nn: missing.append(('ownname', s, i, nm)); continue
                PN[i]['v'] = [nn, nn]; r['G4L0YIB2'] = nn
                themed.setdefault(s, []).append({'from': i, 'from_name': nm, 'id': i, 'name': nn, 'renamed_in_place': True})
            x = PX.get(i)
            if x and x['T7aEx3Mj'].startswith('Works exactly like'):
                sh = PS.get(i, {}).get('v', [''])[0]
                if sh and 'refer to long' not in sh.lower(): x['T7aEx3Mj'] = sh
        for r in srows:
            if r['1Zsh27mS']: r['1Zsh27mS'] = ','.join(m.get(x, x) for x in r['1Zsh27mS'].split(','))
    log['themed_names'] = themed

    # ---------- 2. Sgt. Slaughter: wrestling moves (copies of real Global skills), NV at EX 0, NVA at EX 1 ----------
    SLAM = [  # (real id, real unit, name, ex)
        ('1800018762', '810002307 Dark Sorcerer Golbez', 'Elbow Drop', '0'),
        ('1800019289', '810003507 Determined Crimson Blade Rain', 'Clothesline', '0'),
        ('1800019178', '810003207 Noble Princess Garnet', 'Squad Cheer', '0'),
        ('1800019311', '810003507 Determined Crimson Blade Rain', 'Sarge\'s Body Slam', '1'),
        ('1800019796', '810004307 Destined Bloodline Lasswell', 'Cobra Clutch', '1'),
        ('1800020082', '810004607 A Shield to Protect Friends', 'Atomic Drop', '1'),
        ('1800019374', '810003607 Faithful Scarlet Bow Fina', 'Boot Camp Drill', '1')]
    s = '777001017'; slog = []
    for rid, who, nm, ex in SLAM:
        sub = {}
        def nf(x, rid=rid, nm=nm):
            if x == rid: return nm
            sub[x] = nm + (' Follow-Through' if len(sub) == 0 else ' Follow-Through %d' % (len(sub) + 1)); return sub[x]
        m = copy_tree(s, [rid], 1, nf, lambda x: explain_for(x, RN.get(x, '')))
        ACQ.append({'woghJa61': s, '2EusAP6T': '0', '7wV3QZ80': '1', 'i6kc1jN0': '', '1Zsh27mS': m[rid], 'eAM5B1qt': '', '5Mgpv8hJ': '0', 'f8vk4JrD': ex, '59kRbpKz': '0'})
        slog.append({'name': nm, 'id': m[rid], 'from': rid, 'from_name': RN.get(rid), 'from_unit': who, 'form': 'NV and NVA' if ex == '0' else 'NVA only (EX 1+)', 'explain': explain_for(rid, RN.get(rid, '')), 'sub_ids': {k: v for k, v in m.items() if k != rid}})
    log['slaughter_moves'] = slog

    # ---------- 3. Leader Skills (one per series, both forms, like real NV units) ----------
    LS = {  # series: (template unit, template LS ability, ATK/MAG %, DEF/SPR %, name)
        '777000217': ('810001007 SeeD Elite Squall', '1800004287', 1500, 200, 'Lord of the Thundercats\' Rally'),
        '777000317': ('810002907 Thief Seeking Home Zidane', '1800017008', 1700, 200, 'Captain of the Riverboat'),
        '777000417': ('810004707 Light that Weaves Bonds Fina', '1800017023', 2000, 200, 'Friends of the Quiet Wood'),
        '777000517': ('810001507 Papuwa', '1800015000', 1500, 200, 'Strength of the Seven Seas'),
        '777000817': ('401016607 Imperial Shield Wilhelm', '190000021', 1250, 200, 'Five Lions United'),
        '777000617': ('810001007 SeeD Elite Squall', '1800004287', 1500, 200, 'Squad Leader\'s Command'),
        '777000717': ('810001007 SeeD Elite Squall', '1800004287', 1500, 200, 'Silent Commando\'s Example'),
        '777000917': ('810004407 Hero of Paladia Raegen', '1800017021', 1700, 200, 'Field Agent\'s Coordination'),
        '777001017': ('810000707 Val', '1800003710', 1500, 200, 'Drill Sergeant\'s Orders')}  # raised from Celeste's 750 to the real 1500/200 LS (the owner/BetaBot Dec 16)
    LSROWS = []; lslog = []
    base1001 = RA['1800004287']
    for s, (who, tab, a, d, nm) in LS.items():
        lid = '77180%s01' % CODE[s]; aid = newid(s, 2)
        row = copy.deepcopy(RA[tab] if RA[tab]['2kq0BpnD'] == '1001' else base1001)
        for k, v in list(row.items()):  # keep only the first effect
            if isinstance(v, str) and '@' in v and k not in ('G4L0YIB2',): row[k] = v.split('@')[0]
        row['Ga5V42LZ'] = aid; row['2kq0BpnD'] = '1001'; row['Ha9G5sCS'] = '%d,%d,%d,%d,0,0' % (a, d, a, d)
        ex = 'Boost ATK and MAG by %d%% and DEF and SPR by %d%% for Player Created units' % (a, d)
        CUR['s'] = s; CUR['src'] = tab if RA[tab]['2kq0BpnD'] == '1001' else '1800004287'
        add_ability(row, nm, ex)
        LSROWS.append({'Uv6Rj1b0': lid, 'SVT5aU9n': PLAYER_CAT, 'Ga5V42LZ': aid})
        for u in UN:
            if u['3HriTp6B'] in (s, s[:-2] + '27'): u['Uv6Rj1b0'] = lid
        lslog.append({'series': s, 'ls_id': lid, 'ability': aid, 'name': nm, 'effect': ex, 'template': who + ' LS ' + RLS.get(RU[who.split()[0]]['Uv6Rj1b0'], {}).get('Uv6Rj1b0', '?') + ' (' + RN.get(tab, '') + ')', 'type': '1001 (as ' + tab + ')'})
    log['leader_skills'] = lslog

    # ---------- 4. Overdrives (F_OVER_DRIVE_MST: EX 0 -> NV form art, EX 1 -> NVA form art) ----------
    OD = {
        '777000217': ('810004907', 'Blades of Revolution Rhus', 'Thundera Rising'),
        '777000317': ('810003007', 'Innocent Black Mage Vivi', 'Steamboat Showtime'),
        '777000417': ('810004707', 'Light that Weaves Bonds Fina', 'Hundred Acre Hug'),
        '777000517': ('810002407', 'Moon-Guided Paladin Cecil', 'Spinach Power Hour'),
        '777000817': ('401016607', 'Imperial Shield Wilhelm', 'Lions Assemble'),
        '777000617': ('810004807', 'Origin of Awakening Taivas', 'Full Squad Advance'),
        '777000717': ('810003807', 'Azure Blade of Oath Lasswell', 'Way of the Silent Blade'),
        '777000917': ('810004407', 'Hero of Paladia Raegen', 'Scarlet Strike Team'),
        '777001017': ('810000107', 'Akstar -Ultimate Summon-', 'Main Event Pep Rally')}
    ODROWS = []; odlog = []
    for s, (tser, who, nm) in OD.items():
        for ex in ('0', '1'):
            tr = [r for r in ROD if r['woghJa61'] == tser and r['f8vk4JrD'] == ex and '160' not in RA[r['Ga5V42LZ']]['2kq0BpnD'].split('@')][0]
            rid = tr['Ga5V42LZ']
            def nf(x, rid=rid, nm=nm, ex=ex):
                return (nm + ('' if ex == '0' else '+')) if x == rid else (nm + (' Field' if ex == '0' else ' Field+'))
            def ef(x, tr=tr):
                e = explain_for(x, RN.get(x, ''))
                if x == '918680': e = 'Boost ATK, DEF, MAG and SPR by 200% for all allies for 2 turns'
                if x == '918681': e = 'Boost ATK, DEF, MAG and SPR by 300% for all allies for 2 turns'
                return re.sub(r"by (?!all )[A-Z][\w' -]*? allies", 'by Player Created allies', e)
            m = copy_tree(s, [rid], 3, nf, ef, catswap=[tr['SVT5aU9n']])
            uid = s if ex == '0' else s[:-2] + '27'
            ODROWS.append({'woghJa61': s, 'f8vk4JrD': ex, 'Ga5V42LZ': m[rid], 'SVT5aU9n': PLAYER_CAT, '7LIoPpG9': tr['7LIoPpG9'], '1ovyP04j': tr['1ovyP04j'],
                           'q4f9IdMs': 'unit_anime_%s_OD.png,unit_cgg_%s_OD.csv,unit_overdrive_cgs_%s_OD.csv' % (uid, uid, uid)})
            odlog.append({'series': s, 'form': uid, 'ex': ex, 'ability': m[rid], 'name': nf(rid), 'effect': ef(rid), 'template': '%s %s OD %s (%s)' % (tser, who, rid, RN.get(rid, '')), 'sub_ids': {k: v for k, v in m.items() if k != rid}})
    log['overdrives'] = odlog

    # ---------- 5. Brave Shift strip + podium ----------
    bs = []
    for u in UN:
        if u['3HriTp6B'] in [x for s in SERIES for x in (s, s[:-2] + '27')]:
            before = (u['rZhG3M4b'], u['JPW8Vs40'], u.get('I3SKJ4q0'))
            u['rZhG3M4b'] = '92'; u['JPW8Vs40'] = u['3HriTp6B']; u['I3SKJ4q0'] = '0'
            bs.append({'unit': u['3HriTp6B'], 'before': before, 'after': (u['rZhG3M4b'], u['JPW8Vs40'], u['I3SKJ4q0'])})
            if u['3HriTp6B'] in ('777001017', '777001027'):
                log.setdefault('podium', []).append({'unit': u['3HriTp6B'], 'b42ICFMc': [u['b42ICFMc'], '4:20:150']}); u['b42ICFMc'] = '4:20:150'
    log['brave_shift'] = bs

    # ---------- 6. OD art: the form's own sheet/frames under the _OD names a real OD unit uses ----------
    art = {}
    for s in SERIES:
        for uid in (s, s[:-2] + '27'):
            a = P + 'art/unit/'
            art[a + 'unit_anime_%s_OD.png' % uid] = files[a + 'unit_anime_%s.png' % uid]
            art[a + 'unit_cgg_%s_OD.csv' % uid] = files[a + 'unit_cgg_%s.csv' % uid]
            lim = a + 'unit_limit_atk_cgs_%s.csv' % uid
            art[a + 'unit_overdrive_cgs_%s_OD.csv' % uid] = files[lim] if lim in files else files[a + 'unit_atk_cgs_%s.csv' % uid]
            sb = a + 'unit_standby_cgs_%s.csv' % uid
            art[a + 'unit_overdrive_before_cgs_%s.csv' % uid] = files[sb] if sb in files else files[a + 'unit_idle_cgs_%s.csv' % uid]

    if missing:
        print('MISSING', len(missing)); [print(' ', x) for x in missing]; sys.exit(2)
    # name rule self-check
    clash = [(r['Ga5V42LZ'], r['G4L0YIB2']) for r in newab if r['G4L0YIB2'].strip().lower() in REAL_NAMES]
    if clash: print('NAME CLASH with real names:', clash); sys.exit(3)

    AB += newab
    out = dict(files)
    dump = lambda rows: ''.join(json.dumps(r, ensure_ascii=False, separators=(',', ':')) + '\n' for r in rows).encode('utf-8')
    def put_table(t, rows):
        out[P + 'tables/engine/%s.ndjson' % t] = dump(rows); out[P + 'tables/client/%s.rows.json' % t] = dump(rows)
    put_table('F_ABILITY_MST', AB); put_table('F_ABILITY_EXPLAIN_MST', ABX); put_table('F_UNIT_MST', UN); put_table('F_UNIT_SERIES_LV_ACQUIRE_MST', ACQ)
    put_table('F_LEADER_SKILL_MST', LSROWS); put_table('F_OVER_DRIVE_MST', ODROWS)
    out[P + 'text/F_TEXT_ABILITY_NAME.ndjson'] = dump(TN); out[P + 'text/F_TEXT_ABILITY_EXPLAIN_SHORT.ndjson'] = dump(TS)
    out.update(art)
    TOK = json.load(open(ROOT / 'research/text_table_tokens.json'))
    for t, rows in (('F_TEXT_ABILITY_NAME', TN), ('F_TEXT_ABILITY_EXPLAIN_SHORT', TS)):
        d = {}
        for r in rows: d[r['key']] = r
        out[P + 'text/client/%s__%s.txt' % (t, TOK[t])] = ''.join('^'.join([r['key']] + r['v']) + '\n' for r in d.values()).encode('utf-8')
    vu = json.loads(files[P + 'vision_units.json'])
    for u in vu['units']:
        s_ = u['unit_id']
        if s_ in SERIES:
            u['renamed'] = {**(u.get('renamed') or {}), **REN[s_]}
            u['leader_skill'] = next(x for x in lslog if x['series'] == s_)
        if s_ in SERIES or s_[:-2] + '17' in SERIES:
            u['overdrive'] = next(x for x in odlog if x['form'] == s_)
    out[P + 'vision_units.json'] = (json.dumps(vu, indent=1, ensure_ascii=False) + '\n').encode('utf-8')
    cpkart = {n.split('/')[-1]: b for n, b in out.items() if n.startswith(P + 'art/unit/')}
    out[P + 'art/cpk/vision_unit_art.cpk'] = build_cpk(cpkart)
    man = json.loads(files[P + 'manifest.json']); man['min_loader'] = 17
    man['made'] = time.strftime('%Y-%m-%dT%H:%M:%S.000Z', time.gmtime())
    man['needs_tables'] = ['F_LEADER_SKILL_MST', 'F_OVER_DRIVE_MST']
    out[P + 'manifest.json'] = (json.dumps(man, indent=1, ensure_ascii=False) + '\n').encode('utf-8')
    with zipfile.ZipFile(dst, 'w') as zo:
        names = [i.filename for i in zi.infolist()]
        for i in zi.infolist():
            ni = zipfile.ZipInfo(i.filename, date_time=i.date_time); ni.compress_type = i.compress_type; ni.external_attr = i.external_attr; ni.create_system = i.create_system
            zo.writestr(ni, out[i.filename], compress_type=i.compress_type)
        now = time.localtime()[:6]
        for n in sorted(set(out) - set(names)):
            ni = zipfile.ZipInfo(n, date_time=now); ni.compress_type = zipfile.ZIP_DEFLATED; ni.external_attr = 0o644 << 16
            zo.writestr(ni, out[n])
    changed = sorted(n for n in names if out[n] != files[n]); added = sorted(set(out) - set(names))
    log['zip'] = {'changed': changed, 'added': added}
    (ROOT / 'combined/reports/ldod_changes.json').write_text(json.dumps(log, indent=1, ensure_ascii=False))
    print('new abilities', len(newab), 'changed', len(changed), 'added', len(added))

if __name__ == '__main__':
    main(sys.argv[1], sys.argv[2])
