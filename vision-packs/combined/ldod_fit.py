#!/usr/bin/env python3
"""Fit pass after ldod_build (BetaBot review, Dec 16 2026, /workspace/betabot/ability-fit-review.md). Vision Forge, sinzero311.
Plain descriptions instead of "Works exactly like X", Leader Skills that boost the unit's own stats, de-duplicated names, breaker ailments
(Sleep/Stop/Blind), support Protect+Shell / Regen / Haste (Hastega = real LB fill + LB fill rate skill) / cleanse, Popeye and Scarlett breaks,
TM/STM fixes. Every new skill is a copy of a real r53 skill a Global unit learns.   python3 combined/ldod_fit.py <in.zip> <out.zip>"""
import json, sys, zipfile, re, copy, collections, time
from pathlib import Path
ROOT = Path(__file__).resolve().parents[1]; sys.path.insert(0, str(ROOT / 'combined'))
from ldod_build import RA, RN, RS, RLS, REAL_NAMES, refs, remap, closure, CODE, SERIES
TOK = json.load(open(ROOT / 'research/text_table_tokens.json'))
JP = re.compile('[\u3040-\u30ff\u4e00-\u9fff]')
good = lambda e: bool(e) and not JP.search(e) and 'refer to long' not in e.lower() and 'works exactly' not in e.lower()
EXTRA = {  # series: [(real id, real unit, name)]  all at EX 0 (NV and NV+)
 '777000317': [('229017', 'PNK-2', 'Lullaby Bop'), ('202610', 'Thief', 'Anchor Drop'),
               ('241840', 'Roca', 'Full Steam Whistle'), ('1820000286', "Chosen King's Guidance", 'Deckhand First Aid'),
               ('1800018629', 'Kukuri', 'Paddlewheel Shield'), ('912082', 'Myra', 'Galley Soup Break')],
 '777000417': [('1800018629', 'Kukuri', 'Cozy Blanket Fort'), ('241840', 'Roca', 'Hunny for Everyone')],
 '777000517': [('1800006099', 'Rain -Revenge of the Lost Nation-', 'Spinach Showdown'), ('1800021028', 'Lucio, Light of Brilliance', 'Knockout Wallop'),
               ('229017', 'PNK-2', 'Lights-Out Haymaker'), ('830000830', 'Albert', 'Pipe Smoke Screen')],
 '777000917': [('1800020035', 'A Shield to Protect Friends', 'Suppressive Fire'), ('830000830', 'Albert', 'Flare Bolt'),
               ('241845', 'Rising Star of Hope Roca', 'Pin-Down Bolt'), ('1800019683', 'Sword of Conviction Verita', 'Take Cover!'),
               ('912082', 'Myra', 'Field Medic Kit'), ('241840', 'Roca', 'Rally the Squad')],
 '777001017': [('1800019683', 'Sword of Conviction Verita', 'Dress Right, Dress!'), ('241840', 'Roca', 'Double Time March'),
               ('1820000286', "Chosen King's Guidance", 'Sound Off!'), ('912082', 'Myra', 'Hydration Break')],
 '777000817': [('1800007119', 'Blitz Ace Tidus', 'Lions, Form Up!')],
}
LSFIT = {  # series: (ATK, DEF, MAG, SPR, wording)
 '777000217': (1500, 200, 0, 200), '777000317': (1700, 200, 0, 200), '777000517': (1500, 200, 0, 200), '777000717': (1500, 200, 0, 200),
 '777000917': (1700, 200, 0, 200), '777000617': (1250, 750, 0, 750), '777000817': (1250, 750, 0, 750), '777000417': (0, 200, 2000, 200),
 '777001017': (1500, 750, 1500, 750)}
TYPE_TXT = {  # used only where the real text is "Refer to long description" or Japanese: plain wording of each real effect type
 '89': 'Boost stats by a flat amount', '103': 'At the start of battle: activate a bonus effect', '149': 'Boost elemental damage', '95': 'Add an element to attacks',
 '141': 'Remove certain status effects', '1015': 'Boost LB fill rate', '1014': 'Limited uses per battle', '10007': 'Enable follow-up abilities',
 '6': 'Boost stats with certain equipment', '130': 'Activate a set of effects', '68': 'Boost LB damage', '98': 'Allow dual wield', '33': 'Change elemental resistance',
 '102': 'Use several abilities in one turn', '101': 'Reduce damage taken', '125': 'Fill LB gauge', '32': 'Restore MP each turn', '24': 'Reduce enemy stats',
 '99': 'Boost damage of certain abilities', '100': 'Enable certain abilities', '13': 'Boost damage of chained attacks', '22': 'Chance to dodge physical attacks',
 '2': 'Resist status ailments', '3': 'Boost ATK/DEF/MAG/SPR', '11': 'Boost damage against certain enemy types', '96': 'Cover allies', '18': 'Reduce physical damage taken',
 '19': 'Reduce magic damage taken', '66': 'Automatically activate an effect when hit', '160': 'Create a battle field effect', '49': 'Counter physical attacks with an ability',
 '50': 'Counter magic attacks with an ability', '55': 'Resist stat reductions', '84': 'Boost counter damage', '85': 'Boost counter chance', '51': 'Boost equipment stats'}
def describe(row):
    tg = row['a4hXTIm0'].split('@'); out = []
    for i, t in enumerate(row['2kq0BpnD'].split('@')):
        if t == '1':
            p = row['Ha9G5sCS'].split('@')[i].split(',')
            s = ('Deal physical damage' if (tg[i] if i < len(tg) else '3') == '1' else 'Boost stats')
        else: s = TYPE_TXT.get(t)
        if s and s not in out: out.append(s)
    return '<br>'.join(out) or 'Special battle effect'

def main(src, dst):
    zi = zipfile.ZipFile(src); P = 'vision-pack/'
    files = {i.filename: zi.read(i.filename) for i in zi.infolist()}
    get = lambda n: [json.loads(l) for l in files[P + n].decode('utf-8').splitlines() if l.strip()]
    AB = get('tables/engine/F_ABILITY_MST.ndjson'); ABX = get('tables/engine/F_ABILITY_EXPLAIN_MST.ndjson'); ACQ = get('tables/engine/F_UNIT_SERIES_LV_ACQUIRE_MST.ndjson')
    MX = get('tables/engine/F_MAGIC_EXPLAIN_MST.ndjson'); EQ = get('tables/engine/F_EQUIP_ITEM_MST.ndjson'); EQX = get('tables/engine/F_EQUIP_ITEM_EXPLAIN_MST.ndjson')
    MAT = get('tables/engine/F_MATERIA_MST.ndjson'); UN = get('tables/engine/F_UNIT_MST.ndjson')
    TX = {t: get('text/%s.ndjson' % t) for t in ('F_TEXT_ABILITY_NAME', 'F_TEXT_ABILITY_EXPLAIN_SHORT', 'F_TEXT_MAGIC_EXPLAIN_SHORT', 'F_TEXT_ITEM_EQUIP_NAME',
                                                 'F_TEXT_ITEM_EQUIP_SHORT', 'F_TEXT_ITEM_EQUIP_LONG', 'F_TEXT_MATERIA_EXPLAIN_SHORT', 'F_TEXT_MATERIA_EXPLAIN_LONG')}
    tx = lambda t: {r['key']: r for r in TX[t]}
    vu = json.loads(files[P + 'vision_units.json'])
    src = {}
    for u in vu['units']: src.update(u.get('renamed') or {}); src.update(u.get('card_skills_renamed') or {})
    PA = {r['Ga5V42LZ']: r for r in AB}; PX = {r['Ga5V42LZ']: r for r in ABX}
    NAME = tx('F_TEXT_ABILITY_NAME'); SHORT = tx('F_TEXT_ABILITY_EXPLAIN_SHORT')
    byname = collections.defaultdict(list)
    for i, n in RN.items(): byname[n].append(i)
    log = collections.OrderedDict(); used = set(PA) | set(RA); seq = collections.Counter(); REN = collections.defaultdict(dict)
    rar = {u['3HriTp6B']: int(u['9fW0TePj']) for u in UN}
    def setname(i, n): NAME['MST_ABILITY_NAME_' + i]['v'] = [n, n]; PA[i]['G4L0YIB2'] = n
    def setexpl(i, e):
        k = 'MST_ABILITY_SHORTDESCRIPTION_' + i
        if k in SHORT: SHORT[k]['v'] = [e, e]
        else: SHORT[k] = {'key': k, 'v': [e, e]}; TX['F_TEXT_ABILITY_EXPLAIN_SHORT'].append(SHORT[k])
        if i in PX: PX[i]['T7aEx3Mj'] = e
        else: PX[i] = {'Ga5V42LZ': i, 'T7aEx3Mj': e}; ABX.append(PX[i])
    # 1. plain descriptions
    fixed = []
    for k, r in list(SHORT.items()):
        if 'Works exactly like' not in r['v'][0]: continue
        i = k[len('MST_ABILITY_SHORTDESCRIPTION_'):]
        m = re.search(r'Works exactly like (.+?)(?:<br>|$)', r['v'][0]); nm = m.group(1).strip() if m else ''
        cands = ([src[i]] if i in src else []) + byname.get(nm, [])
        e = next((RS[c] for c in cands if good(RS.get(c, ''))), None) or describe(PA[i])
        setexpl(i, e); fixed.append((i, e[:60]))
    for r in MX:
        if r['T7aEx3Mj'].startswith('Works exactly like'):
            nm = r['T7aEx3Mj'][len('Works exactly like '):]
            k = 'MST_MAGIC_SHORTDESCRIPTION_' + r['QV1HE7Wq']; ms = tx('F_TEXT_MAGIC_EXPLAIN_SHORT')
            from ldod_build import M as _M
            real = {x['key']: x['v'][0] for x in (json.loads(l) for l in open(ROOT / 'data-cache/tables/static/text_decoded/F_TEXT_MAGIC_EXPLAIN_SHORT.ndjson') if l.strip())}
            rn = {x['key']: x['v'][0] for x in (json.loads(l) for l in open(ROOT / 'data-cache/tables/static/text_decoded/F_TEXT_MAGIC_NAME.ndjson') if l.strip())}
            e = next((real.get('MST_MAGIC_SHORTDESCRIPTION_' + kk[len('MST_MAGIC_NAME_'):]) for kk, v in rn.items() if v == nm and good(real.get('MST_MAGIC_SHORTDESCRIPTION_' + kk[len('MST_MAGIC_NAME_'):], ''))), None)
            if e:
                r['T7aEx3Mj'] = e
                if k in ms: ms[k]['v'] = [e, e]
                fixed.append((r['QV1HE7Wq'], e[:60]))
    log['descriptions_fixed'] = len(fixed)
    # 2. Pooh killer names, Lion-O Eye of Thundera (ATK/DEF +500 instead of ATK/MAG +500)
    for k, r in NAME.items():
        if r['v'][0].startswith('Honey Guard vs '):
            n = r['v'][0].replace('Honey Guard vs ', 'Honey-Powered vs '); setname(k[len('MST_ABILITY_NAME_'):], n)
    eye = next(i for i, r in PA.items() if NAME.get('MST_ABILITY_NAME_' + i, {}).get('v', [''])[0] == 'Eye of Thundera')
    keep = {k: PA[eye][k] for k in ('Ga5V42LZ', 'G4L0YIB2')}
    new = copy.deepcopy(RA['1800000425']); new.update(keep); new = {'Ga5V42LZ': new['Ga5V42LZ'], **{k: v for k, v in new.items() if k != 'Ga5V42LZ'}}
    AB[AB.index(PA[eye])] = new; PA[eye] = new; setexpl(eye, RS['1800000425']); REN['777000217'][eye] = '1800000425'
    log['lion_eye'] = {'id': eye, 'now_copy_of': '1800000425 ATK/DEF +500 (flat)'}
    # 3. duplicate names inside a unit: same effect -> drop the later one; different effect -> " II"
    dups = []
    for s in SERIES:
        rows = [r for r in ACQ if r['woghJa61'] == s and r['1Zsh27mS']]
        seen = {}
        for r in rows:
            keepids = []
            for i in r['1Zsh27mS'].split(','):
                n = NAME.get('MST_ABILITY_NAME_' + i, {}).get('v', [''])[0]; a = PA.get(i)
                if a and n in seen:
                    b = PA[seen[n]]
                    if a['2kq0BpnD'] == b['2kq0BpnD']: dups.append((s, i, n, 'dropped (same as %s)' % seen[n])); continue
                    setname(i, n + ' II'); dups.append((s, i, n, 'renamed ' + n + ' II'))
                elif a: seen[n] = i
                keepids.append(i)
            r['1Zsh27mS'] = ','.join(keepids)
        ACQ[:] = [r for r in ACQ if not (r['woghJa61'] == s and r['1Zsh27mS'] == '' and not r['i6kc1jN0'])]
    log['duplicates'] = dups
    # 4. new skills
    newlog = []
    for s, lst in EXTRA.items():
        for rid, who, nm in lst:
            allids = closure([rid]); m = {}
            for x in sorted(allids):
                while True:
                    seq[s] += 1; nid = '771%s4%03d' % (CODE[s], seq[s])
                    if nid not in used: used.add(nid); m[x] = nid; break
            for k, x in enumerate(sorted(allids)):
                row = copy.deepcopy(RA[x]); row['Ga5V42LZ'] = m[x]; remap(row, m)
                row = {'Ga5V42LZ': m[x], **{kk: v for kk, v in row.items() if kk != 'Ga5V42LZ'}}
                n = nm if x == rid else nm + (' Follow-Through' if k == 0 else ' Follow-Through %d' % (k + 1))
                row['G4L0YIB2'] = n; AB.append(row); PA[m[x]] = row
                NAME['MST_ABILITY_NAME_' + m[x]] = {'key': 'MST_ABILITY_NAME_' + m[x], 'v': [n, n]}; TX['F_TEXT_ABILITY_NAME'].append(NAME['MST_ABILITY_NAME_' + m[x]])
                e = RS.get(x) if good(RS.get(x, '')) else describe(RA[x]); setexpl(m[x], e); REN[s][m[x]] = x
            assert int(RA[rid]['52KBR9qV']) <= 10, (rid, 'above what real NV units learn')  # real NV kits (rarity 7, NvType 1/2) learn skill tiers 1-10
            ACQ.append({'woghJa61': s, '2EusAP6T': '0', '7wV3QZ80': '1', 'i6kc1jN0': '', '1Zsh27mS': m[rid], 'eAM5B1qt': '', '5Mgpv8hJ': '0', 'f8vk4JrD': '0', '59kRbpKz': '0'})
            newlog.append({'series': s, 'id': m[rid], 'name': nm, 'from': rid, 'from_name': RN.get(rid), 'from_unit': who, 'effect': RS.get(rid)})
    log['new_skills'] = newlog
    # 5. Leader Skills keep the real Global pattern (the owner, Dec 16: ATK and MAG boosted by the same amount, DEF and SPR by the same amount).
    #    ldod_build copies real type-1001 LS abilities, so the numbers are checked here against the real LS rows instead of being changed.
    lsfix = []
    real_ls = {RA[l['Ga5V42LZ']]['Ha9G5sCS'] for l in RLS.values() if l['Ga5V42LZ'] in RA and RA[l['Ga5V42LZ']]['2kq0BpnD'] == '1001'}
    for u in vu['units']:
        ls = u.get('leader_skill')
        if not ls: continue
        i = ls['ability']; row = PA[i]; p = row['Ha9G5sCS'].split(',')
        assert row['2kq0BpnD'] == '1001' and p[0] == p[2] and p[1] == p[3], (u['unit_id'], 'LS is not the real ATK=MAG / DEF=SPR pattern', row['Ha9G5sCS'])
        assert row['Ha9G5sCS'] in real_ls, (u['unit_id'], 'LS numbers are not a real Global LS', row['Ha9G5sCS'])
        e = 'Boost ATK and MAG by %s%% and DEF and SPR by %s%% for Player Created units' % (p[0], p[1])
        setexpl(i, e); ls['effect'] = e; lsfix.append((u['unit_id'], ls['name'], e))
    log['leader_skills'] = lsfix
    # 6. TM / STM
    EQI = {r['J1YX9kmM']: r for r in EQ}; EQXI = {r['J1YX9kmM']: r for r in EQX}
    NM = tx('F_TEXT_ITEM_EQUIP_NAME'); SH = tx('F_TEXT_ITEM_EQUIP_SHORT'); LG = tx('F_TEXT_ITEM_EQUIP_LONG')
    def item_text(i, name=None, text=None):
        if name: NM['MST_EQUIP_ITEM_NAME_' + i]['v'] = [name, name]; EQI[i]['G4L0YIB2'] = name
        if text:
            SH['MST_EQUIP_ITEM_SHORTDESCRIPTION_' + i]['v'] = [text, text]; LG['MST_EQUIP_ITEM_LONGDESCRIPTION_' + i]['v'] = [text, text]; EQXI[i]['T7aEx3Mj'] = text
            if 'VC9F3eJn' in EQXI[i]: EQXI[i]['VC9F3eJn'] = text   # second description field kept the template's "Works like the real ..." note
    item_text('776000201', text='The Sword of Omens in its short blade form. Its glow sharpens the young lord\'s strikes.')
    item_text('776000202', text='The Sword of Omens at full length, a one-handed blade that serves the Thundercats\' lord well.')
    RQ = {r['J1YX9kmM']: r for r in (json.loads(l) for l in open(ROOT / 'data-cache/tables/static/mst_decoded/F_EQUIP_ITEM_MST.ndjson') if l.strip())}
    def recopy(iid, real, table, idx, key):
        cur = idx[iid]; row = copy.deepcopy(real)
        for f in (key, 'G4L0YIB2', 'Z0EN6jSh', 'QLfe23bu'):
            if f in cur: row[f] = cur[f]
        row = {key: row[key], **{k: v for k, v in row.items() if k != key}}
        table[table.index(cur)] = row; idx[iid] = row; return row
    def vu_item(iid, real):
        for u in vu['units']:
            for w in ('tmr', 'stmr'):
                if str(u.get(w + '_item')) == iid:
                    u[w + '_copied_from'] = real; u.pop(w + '_icon_from', None)
    recopy('776000302', RQ['302016200'], EQ, EQI, 'J1YX9kmM'); vu_item('776000302', '302016200')
    item_text('776000302', name='Riverboat Cutlass', text='A deckhand\'s cutlass from the old riverboat, swung with a springy cartoon step. Boost ATK by 750.')
    item_text('776000501', text='A feather from the Whiffle Hen. Popeye swears it brings good luck in a brawl.')
    recopy('776000901', RQ['312007500'], EQ, EQI, 'J1YX9kmM'); vu_item('776000901', '312007500')
    item_text('776000901', text='A compact crossbow carried by a counter-intelligence agent. Boost ATK by 50% and LB damage by 50%.')
    EQI['776001001']['t5Q4wZ7v'] = '3@777001017:777001027'
    for i, r in EQXI.items():
        if 'Works like the real' in r['T7aEx3Mj']:
            t = re.sub(r'\s*Works like the real [^.]*\.', '', r['T7aEx3Mj']).strip(); item_text(i, text=t)
    MT = {r['H5jBL0Vf']: r for r in MAT}; MS = tx('F_TEXT_MATERIA_EXPLAIN_SHORT'); ML = tx('F_TEXT_MATERIA_EXPLAIN_LONG')
    RMA = {r['H5jBL0Vf']: r for r in (json.loads(l) for l in open(ROOT / 'data-cache/tables/static/mst_decoded/F_MATERIA_MST.ndjson') if l.strip())}
    recopy('776000401', RMA['504212360'], MAT, MT, 'H5jBL0Vf'); vu_item('776000401', '504212360')
    for kk in ('MST_MATERIA_SHORTDESCRIPTION_776000401', 'MST_MATERIA_LONGDESCRIPTION_776000401'):
        (MS if 'SHORT' in kk else ML)[kk]['v'] = [RS['212360'], RS['212360']]
    for d_ in (MS, ML):
        for kk, r in d_.items():
            if 'Works like the real' in r['v'][0]:
                t = re.sub(r'\s*Works like the real [^.]*\.', '', r['v'][0]).strip(); r['v'] = [t, t]
    log['items'] = ['776000201/202 text', '776000302 Riverboat Cutlass = copy of real sword 302016200 Resuscitation (ATK 185, ATK +750), Kingdom Key icon dropped', '776000501 text',
                    '776000901 = copy of real bow 312007500 Elven Bow (FFXIV) (ATK 204, ATK +50%, LB dmg +50%)', '776001001 restriction -> 777001017/027', '776000401 = copy of real materia 504212360 (HP +20%, MAG +40%)', 'removed "Works like the real" notes']
    _tx = {}
    for i in EQXI: _tx[i] = EQXI[i]['T7aEx3Mj']
    for u in vu['units']:
        for w in ('tmr', 'stmr'):
            it = str(u.get(w + '_item') or '')
            if it in _tx and u.get(w + '_desc') is not None: u[w + '_desc'] = _tx[it]
            elif it in MS or ('MST_MATERIA_SHORTDESCRIPTION_' + it) in MS:
                if u.get(w + '_desc') is not None: u[w + '_desc'] = MS['MST_MATERIA_SHORTDESCRIPTION_' + it]['v'][0]
    # checks
    learned = {x for r in ACQ if r['woghJa61'].startswith('777') for x in r['1Zsh27mS'].split(',') if x}
    left = [k for k, r in SHORT.items() if 'Works exactly like' in r['v'][0] and k[len('MST_ABILITY_SHORTDESCRIPTION_'):] in learned]
    clash = [(i, NAME['MST_ABILITY_NAME_' + i]['v'][0]) for i in learned if i in PA and NAME['MST_ABILITY_NAME_' + i]['v'][0].strip().lower() in REAL_NAMES]
    if left or clash: print('LEFT', left[:10], 'CLASH', clash); sys.exit(2)
    # write
    for u in vu['units']:
        if u['unit_id'] in REN: u['renamed'] = {**(u.get('renamed') or {}), **REN[u['unit_id']]}
    out = dict(files); dump = lambda rows: ''.join(json.dumps(r, ensure_ascii=False, separators=(',', ':')) + '\n' for r in rows).encode('utf-8')
    for t, rows in (('F_ABILITY_MST', AB), ('F_ABILITY_EXPLAIN_MST', ABX), ('F_UNIT_SERIES_LV_ACQUIRE_MST', ACQ), ('F_MAGIC_EXPLAIN_MST', MX),
                    ('F_EQUIP_ITEM_MST', EQ), ('F_EQUIP_ITEM_EXPLAIN_MST', EQX), ('F_MATERIA_MST', MAT)):
        out[P + 'tables/engine/%s.ndjson' % t] = dump(rows); out[P + 'tables/client/%s.rows.json' % t] = dump(rows)
    for t, rows in TX.items():
        out[P + 'text/%s.ndjson' % t] = dump(rows)
        d = {}
        for r in rows: d[r['key']] = r
        out[P + 'text/client/%s__%s.txt' % (t, TOK[t])] = ''.join('^'.join([r['key']] + r['v']) + '\n' for r in d.values()).encode('utf-8')
    out[P + 'vision_units.json'] = (json.dumps(vu, indent=1, ensure_ascii=False) + '\n').encode('utf-8')
    with zipfile.ZipFile(dst, 'w') as zo:
        for i in zi.infolist():
            ni = zipfile.ZipInfo(i.filename, date_time=i.date_time); ni.compress_type = i.compress_type; ni.external_attr = i.external_attr; ni.create_system = i.create_system
            zo.writestr(ni, out[i.filename], compress_type=i.compress_type)
    rep = ROOT / 'combined/reports/ldod_changes.json'; full = json.loads(rep.read_text()); full['fit'] = log; rep.write_text(json.dumps(full, indent=1, ensure_ascii=False))
    print('fit: descriptions %d, new skills %d, duplicates %d, LS %d' % (len(fixed), len(newlog), len(dups), len(lsfix)))

if __name__ == '__main__':
    main(sys.argv[1], sys.argv[2])
