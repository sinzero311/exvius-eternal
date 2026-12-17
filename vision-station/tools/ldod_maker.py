#!/usr/bin/env python3
"""Leader Skill + Overdrive for the Vision Creation Station (Vision Forge, personal use, sinzero311).

Standing rule: every Neo Vision unit (NV and NVA forms) needs a Leader Skill and an Overdrive, and no Brave Shift link.
  catalogs()        real r53 Global templates for the maker's pickers (unit picture id + plain English)
  apply(pack, ch)   writes the chosen LS/OD into an exported pack folder (before pack_finish): copies of the real rows/abilities
                    under the unit's own ids, the creator's names, Player Created category, rZhG3M4b 92 (Overdrive, no Brave Shift),
                    and the _OD art (the form's own sheet/frames under the names a real Overdrive unit uses)
  check(pack)       list of problems (empty = rules met); used by validate_pack
Sources: F_LEADER_SKILL_MST (content-003 Ver61_hJRV5oB0), F_OVER_DRIVE_MST (season5-data-r40 Ver4_4vVe2hpL), F_NV_SHIFT_MST row 92."""
import json, re, copy
from pathlib import Path
ROOT = Path(__file__).resolve().parents[1]
M = ROOT / 'data-cache/tables/static/mst_decoded'; T = ROOT / 'data-cache/tables/static/text_decoded'
ODP = ROOT / 'research/ldod/season5-data-r40/static/mst_decoded/F_OVER_DRIVE_MST.ndjson'
NVSP = ROOT / 'research/ldod/data-001/static/mst_decoded/F_NV_SHIFT_MST.ndjson'
PLAYER_CAT = '770800001'
REF_POS = {('130',0),('157',0),('103',0),('1014',0),('100',0),('100',1),('132',0),('132',5),('136',0),('10007',0),('73',0),('73',1),('73',2),
           ('56',0),('1026',0),('1026',1),('1026',2),('168',2),('168',4),('71',0),('49',2),('50',2),('66',0),('1023',10),('160',0)} | {('102',i) for i in range(1,12)}
JP = re.compile('[\u3040-\u30ff\u4e00-\u9fff]')
OVERRIDE = {'918680': 'Boost ATK, DEF, MAG and SPR by 200% for all allies for 2 turns',   # Wilhelm's OD buffs (real text names his category)
            '918681': 'Boost ATK, DEF, MAG and SPR by 300% for all allies for 2 turns'}
_D = {}
def nd(p): return [json.loads(l) for l in open(p, encoding='utf-8') if l.strip()]
def _load():
    if _D: return _D
    _D['RA'] = {r['Ga5V42LZ']: r for r in nd(M / 'F_ABILITY_MST.ndjson')}
    _D['RU'] = {r['3HriTp6B']: r for r in nd(M / 'F_UNIT_MST.ndjson')}
    _D['RLS'] = {r['Uv6Rj1b0']: r for r in nd(M / 'F_LEADER_SKILL_MST.ndjson')}
    _D['ROD'] = nd(ODP)
    _D['RN'] = {r['key'][len('MST_ABILITY_NAME_'):]: r['v'][0] for r in nd(T / 'F_TEXT_ABILITY_NAME.ndjson')}
    _D['RS'] = {r['key'][len('MST_ABILITY_SHORTDESCRIPTION_'):]: r['v'][0] for r in nd(T / 'F_TEXT_ABILITY_EXPLAIN_SHORT.ndjson')}
    _D['REAL'] = {v.strip().lower() for v in _D['RN'].values()}
    _D['NVS'] = {r['rZhG3M4b']: r for r in nd(NVSP)}
    return _D
def is_global(u):
    n = (u or {}).get('G4L0YIB2', '')
    return bool(n.strip()) and n.isascii() and not n.endswith(' JP')
def refs(row, RA):
    out = []
    for t, p in zip(row['2kq0BpnD'].split('@'), row['Ha9G5sCS'].split('@')):
        for pi, v in enumerate(p.split(',')):
            if (t, pi) in REF_POS: out += [x for x in re.split('[&:]', v) if x.isdigit() and x in RA]
    return out
def remap(row, m):
    effs = []
    for t, p in zip(row['2kq0BpnD'].split('@'), row['Ha9G5sCS'].split('@')):
        ps = p.split(',')
        for pi, v in enumerate(ps):
            if (t, pi) in REF_POS: ps[pi] = re.sub(r'\d+', lambda mm: m.get(mm.group(0), mm.group(0)), v)
        effs.append(','.join(ps))
    row['Ha9G5sCS'] = '@'.join(effs)
def closure(ids, RA):
    seen, todo = set(), list(ids)
    while todo:
        i = todo.pop()
        if i in seen: continue
        seen.add(i)
        if i in RA: todo += refs(RA[i], RA)
    return seen
def ls_words(p):
    a, d, m, s = (int(x or 0) for x in (p + [0, 0, 0, 0])[:4]); parts = []; byv = {}
    for k, v in (('ATK', a), ('DEF', d), ('MAG', m), ('SPR', s)):
        if v: byv.setdefault(v, []).append(k)
    for v, ks in sorted(byv.items(), key=lambda x: -x[0]):
        parts.append((' and '.join(ks) if len(ks) < 3 else ', '.join(ks[:-1]) + ' and ' + ks[-1]) + ' by %d%%' % v)
    return 'Boost ' + ', '.join(parts) + ' for Player Created units' if parts else ''
def od_text(rid, D):
    if rid in OVERRIDE: return OVERRIDE[rid]
    e = D['RS'].get(rid, '')
    if not e or JP.search(e) or 'refer to long' in e.lower() or e.strip().lower() == D['RN'].get(rid, '').strip().lower(): return None
    e = re.sub(r"(by|for) (?!all )[A-Z][\w' -]*? allies", r'\1 Player Created allies', e)
    e = re.sub(r'allies in the (?:specified|target|same) category', 'Player Created allies', e)
    return None if 'category' in e.lower() else e   # unclear category wording: not offered
def od_template(series, ex, D):
    rows = [r for r in D['ROD'] if r['woghJa61'] == series and r['f8vk4JrD'] == ex and r['Ga5V42LZ'] in D['RA']
            and '160' not in D['RA'][r['Ga5V42LZ']]['2kq0BpnD'].split('@')]
    return rows[0] if rows else None

def _icons():
    """unit ids the maker can show a picture for (web/data/icons.json + web/art/units/*.png)"""
    ids = set()
    try: ids |= {str(x) for x in json.load(open(ROOT / 'web/data/icons.json'))}
    except Exception: pass
    ids |= {p.stem for p in (ROOT / 'web/art/units').glob('*.png')}
    return ids
def _pic(cands, ic):
    """best real unit to picture: one with an icon, highest rarity first"""
    cands = sorted(cands, key=lambda x: (str(x['3HriTp6B']) in ic, int(x.get('9fW0TePj') or 0), x['3HriTp6B']), reverse=True)
    return cands[0] if cands else None
def catalogs():
    """Pickers: Leader Skills (real Global LS abilities of the plain stat-boost type 1001) and Overdrives (real Global OD series with an
    NV and an NV+ version and English text for every effect). 'pic' = the real unit whose picture the picker shows."""
    D = _load(); RA, RU = D['RA'], D['RU']; ic = _icons()
    by_ls = {}
    for u in RU.values():
        if is_global(u) and u.get('Uv6Rj1b0', '0') in D['RLS']: by_ls.setdefault(u['Uv6Rj1b0'], []).append(u)
    ls, seen = [], set()
    for lid, us in by_ls.items():
        a = RA.get(D['RLS'][lid]['Ga5V42LZ'])
        if not a or a['2kq0BpnD'] != '1001': continue
        p = a['Ha9G5sCS'].split(','); key = tuple(p[:4])
        if key in seen or not any(int(x or 0) for x in p[:4]): continue
        seen.add(key); u = _pic(us, ic)
        ls.append({'id': lid, 'ability': a['Ga5V42LZ'], 'real_name': D['RN'].get(a['Ga5V42LZ'], ''), 'stats': [int(x or 0) for x in p[:4]],
                   'plain': ls_words(p), 'pic': u['3HriTp6B'], 'has_pic': u['3HriTp6B'] in ic, 'unit': u['G4L0YIB2']})
    ls.sort(key=lambda x: (-sum(x['stats']), x['unit']))
    od = []
    for s in sorted({r['woghJa61'] for r in D['ROD']}):
        t0, t1 = od_template(s, '0', D), od_template(s, '1', D)
        if not (t0 and t1): continue
        fam = [x for x in RU.values() if x.get('woghJa61') == s and is_global(x)]
        if not fam: continue
        u = _pic(fam, ic)
        texts = [od_text(i, D) for t in (t0, t1) for i in sorted(closure([t['Ga5V42LZ']], RA))]
        if not all(texts): continue
        od.append({'series': s, 'pic': u['3HriTp6B'], 'has_pic': u['3HriTp6B'] in ic, 'unit': u['G4L0YIB2'], 'real_name': D['RN'].get(t0['Ga5V42LZ'], ''),
                   'plain': od_text(t0['Ga5V42LZ'], D).replace('<br>', ' '), 'plain_plus': od_text(t1['Ga5V42LZ'], D).replace('<br>', ' '), 'gauge': t0.get('7LIoPpG9'), 'turns': t0.get('1ovyP04j')})
    return {'leader_skills': ls, 'overdrives': od}

def nv_forms(units):
    return [u for u in units if str(u['3HriTp6B']).startswith('777') and str(u.get('5Mgpv8hJ')) in ('1', '2')]

def apply(pack, choices):
    """choices: {series_root: {'ls': {'from': real LS id, 'name': str}, 'od': {'from': real OD series, 'name': str}}}. Returns a log list.
    Raises ValueError with a friendly message when a Neo Vision unit is missing either."""
    pack = Path(pack); D = _load(); RA = D['RA']; E = pack / 'tables/engine'
    rd = lambda t: nd(E / (t + '.ndjson')) if (E / (t + '.ndjson')).exists() else []
    UN = rd('F_UNIT_MST'); forms = nv_forms(UN)
    if not forms: return []
    AB = rd('F_ABILITY_MST'); ABX = rd('F_ABILITY_EXPLAIN_MST'); LSR = rd('F_LEADER_SKILL_MST'); ODR = rd('F_OVER_DRIVE_MST')
    tp = pack / 'text'; tn = tp / 'F_TEXT_ABILITY_NAME.ndjson'; ts = tp / 'F_TEXT_ABILITY_EXPLAIN_SHORT.ndjson'
    TN = nd(tn) if tn.exists() else []; TS = nd(ts) if ts.exists() else []
    used = {r['Ga5V42LZ'] for r in AB} | set(RA); log = []
    names_used = {r['v'][0].strip().lower() for r in TN}
    REN = {}
    def add(row, name, expl, src=None, ser=None):
        REN.setdefault(ser, {})[row['Ga5V42LZ']] = src
        row = {'Ga5V42LZ': row['Ga5V42LZ'], **{k: v for k, v in row.items() if k != 'Ga5V42LZ'}}; row['G4L0YIB2'] = name
        AB.append(row); TN.append({'key': 'MST_ABILITY_NAME_' + row['Ga5V42LZ'], 'v': [name, name]})
        TS.append({'key': 'MST_ABILITY_SHORTDESCRIPTION_' + row['Ga5V42LZ'], 'v': [expl, expl]}); ABX.append({'Ga5V42LZ': row['Ga5V42LZ'], 'T7aEx3Mj': expl})
    for ser in sorted({u['woghJa61'] for u in forms}):
        fs = [u for u in forms if u['woghJa61'] == ser]; no = int(str(ser)[4:7]); ch = (choices or {}).get(ser) or {}
        label = next((u.get('G4L0YIB2') for u in fs if u.get('G4L0YIB2')), ser)
        ls, od = ch.get('ls') or {}, ch.get('od') or {}
        if not ls.get('from'): raise ValueError('%s is a Neo Vision unit, so it needs a Leader Skill. Open the Skills tab and pick one.' % label)
        if not od.get('from'): raise ValueError('%s is a Neo Vision unit, so it needs an Overdrive. Open the Skills tab and pick one.' % label)
        for k, w in ((ls, 'Leader Skill'), (od, 'Overdrive')):
            nm = (k.get('name') or '').strip()
            if not nm: raise ValueError('Give %s\'s %s a name.' % (label, w))
            if nm.lower() in D['REAL']: raise ValueError('"%s" is the name of a real game skill. Give %s\'s %s your own name.' % (nm, label, w))
        seq = {2: 0, 3: 0}
        def newid(band):
            while True:
                seq[band] += 1; i = '771%02d%d%03d' % (no % 100, band, seq[band])
                if i not in used: used.add(i); return i
        # Leader Skill: copy of the real stat-boost LS ability (type 1001), Player Created category, one LS for both forms (like real NV units)
        rl = D['RLS'].get(str(ls['from'])); ra = RA.get(rl['Ga5V42LZ']) if rl else None
        if not ra or ra['2kq0BpnD'] != '1001': raise ValueError('That Leader Skill template is not one the maker can copy. Pick another.')
        lid = '77180%02d01' % (no % 100); aid = newid(2); row = copy.deepcopy(ra); row['Ga5V42LZ'] = aid
        txt = ls_words(ra['Ha9G5sCS'].split(','))
        add(row, ls['name'].strip(), (ls.get('desc') or '').strip() or txt, ra['Ga5V42LZ'], ser)
        LSR = [r for r in LSR if r['Uv6Rj1b0'] != lid] + [{'Uv6Rj1b0': lid, 'SVT5aU9n': PLAYER_CAT, 'Ga5V42LZ': aid}]
        log.append({'series': ser, 'leader_skill': lid, 'ability': aid, 'name': ls['name'].strip(), 'effect': txt, 'copied_from': '%s (%s)' % (ls['from'], D['RN'].get(ra['Ga5V42LZ'], ''))})
        # Overdrive: EX 0 (NV form art) and EX 1 (NVA form art), copies of the real OD ability tree
        ODR = [r for r in ODR if r['woghJa61'] != ser]
        for ex in ('0', '1'):
            tr = od_template(str(od['from']), ex, D)
            if not tr: raise ValueError('That Overdrive template has no NV and NV+ version. Pick another.')
            ids = sorted(closure([tr['Ga5V42LZ']], RA)); m = {i: newid(3) for i in ids}
            for i in ids:
                row = copy.deepcopy(RA[i]); row['Ga5V42LZ'] = m[i]; remap(row, m)
                row['Ha9G5sCS'] = re.sub(r'(?<!\d)%s(?!\d)' % re.escape(tr['SVT5aU9n']), PLAYER_CAT, row['Ha9G5sCS'])
                nm = od['name'].strip() + ('' if ex == '0' else '+')
                add(row, nm if i == tr['Ga5V42LZ'] else nm + ' Field', od_text(i, D) or od['name'].strip(), i, ser)
            form = next((u for u in fs if str(u['5Mgpv8hJ']) == ('1' if ex == '0' else '2')), None)
            uid = form['3HriTp6B'] if form else fs[0]['3HriTp6B']
            ODR.append({'woghJa61': ser, 'f8vk4JrD': ex, 'Ga5V42LZ': m[tr['Ga5V42LZ']], 'SVT5aU9n': PLAYER_CAT, '7LIoPpG9': tr['7LIoPpG9'], '1ovyP04j': tr['1ovyP04j'],
                        'q4f9IdMs': 'unit_anime_%s_OD.png,unit_cgg_%s_OD.csv,unit_overdrive_cgs_%s_OD.csv' % (uid, uid, uid)})
            log.append({'series': ser, 'overdrive_ex': ex, 'ability': m[tr['Ga5V42LZ']], 'name': od['name'].strip() + ('' if ex == '0' else '+'), 'copied_from': '%s %s' % (od['from'], tr['Ga5V42LZ'])})
        # units: LS link, Overdrive shift type (92: no Brave Shift button), no Brave Shift partner; _OD art from the form's own files
        A = pack / 'art/unit'
        for u in fs:
            uid = u['3HriTp6B']; u['Uv6Rj1b0'] = lid; u['rZhG3M4b'] = '92'; u['JPW8Vs40'] = uid; u['I3SKJ4q0'] = '0'
            src = lambda n: A / (n % uid)
            pairs = [('unit_anime_%s_OD.png', 'unit_anime_%s.png'), ('unit_cgg_%s_OD.csv', 'unit_cgg_%s.csv'),
                     ('unit_overdrive_cgs_%s_OD.csv', 'unit_limit_atk_cgs_%s.csv' if src('unit_limit_atk_cgs_%s.csv').exists() else 'unit_atk_cgs_%s.csv'),
                     ('unit_overdrive_before_cgs_%s.csv', 'unit_standby_cgs_%s.csv' if src('unit_standby_cgs_%s.csv').exists() else 'unit_idle_cgs_%s.csv')]
            for dst, s_ in pairs:
                if not src(s_).exists(): raise ValueError('%s has no battle sprite yet (%s). Add a picture on the Look tab first.' % (label, s_ % uid))
                (A / (dst % uid)).write_bytes(src(s_).read_bytes())
    clash = [r['v'][0] for r in TN if r['key'].startswith('MST_ABILITY_NAME_771') and r['v'][0].strip().lower() in D['REAL'] and r['key'][17:] in {x['ability'] for x in log}]
    if clash: raise ValueError('These names belong to real game skills: %s' % ', '.join(clash))
    dump = lambda rows: ''.join(json.dumps(r, ensure_ascii=False, separators=(',', ':')) + '\n' for r in rows)
    for t, rows in (('F_UNIT_MST', UN), ('F_ABILITY_MST', AB), ('F_ABILITY_EXPLAIN_MST', ABX), ('F_LEADER_SKILL_MST', LSR), ('F_OVER_DRIVE_MST', ODR)):
        (E / (t + '.ndjson')).write_text(dump(rows), encoding='utf-8')
    tp.mkdir(exist_ok=True); tn.write_text(dump(TN), encoding='utf-8'); ts.write_text(dump(TS), encoding='utf-8')
    mf = pack / 'manifest.json'
    if mf.exists():
        man = json.loads(mf.read_text()); man['min_loader'] = max(17, int(man.get('min_loader') or 0))
        man['needs_tables'] = sorted(set(man.get('needs_tables') or []) | {'F_LEADER_SKILL_MST', 'F_OVER_DRIVE_MST'})
        man['files'] = sorted(set(man.get('files') or []) | {str(p.relative_to(pack)) for p in pack.rglob('*') if p.is_file() and p.name != 'manifest.json'})
        mf.write_text(json.dumps(man, indent=1, ensure_ascii=False))
    vp = pack / 'vision_units.json'
    if vp.exists():
        vu = json.loads(vp.read_text())
        for u in vu.get('units', []):
            ser = next((x['woghJa61'] for x in forms if x['3HriTp6B'] == str(u.get('unit_id'))), None)
            if ser:
                u['renamed'] = {**(u.get('renamed') or {}), **REN.get(ser, {})}
                u['leader_skill'] = next(x for x in log if x['series'] == ser and 'leader_skill' in x)
                u['overdrive'] = [x for x in log if x['series'] == ser and 'overdrive_ex' in x]
        vp.write_text(json.dumps(vu, indent=1, ensure_ascii=False))
    return log

def check(pack):
    """Problems with the Leader Skill / Overdrive / Brave Shift rules in a pack folder (vision-pack layout). Empty list = OK."""
    pack = Path(pack); D = _load(); E = pack / 'tables/engine'
    rd = lambda t: nd(E / (t + '.ndjson')) if (E / (t + '.ndjson')).exists() else []
    UN = rd('F_UNIT_MST'); forms = nv_forms(UN); bad = []
    if not forms: return bad
    AB = {r['Ga5V42LZ']: r for r in rd('F_ABILITY_MST')}; LS = {r['Uv6Rj1b0']: r for r in rd('F_LEADER_SKILL_MST')}; OD = rd('F_OVER_DRIVE_MST')
    txt = lambda f, pre: {r['key'][len(pre):]: r['v'][0] for r in (nd(pack / 'text' / f) if (pack / 'text' / f).exists() else [])}
    TN = txt('F_TEXT_ABILITY_NAME.ndjson', 'MST_ABILITY_NAME_'); TS = txt('F_TEXT_ABILITY_EXPLAIN_SHORT.ndjson', 'MST_ABILITY_SHORTDESCRIPTION_')
    ids = {u['3HriTp6B'] for u in UN}
    for u in forms:
        uid = u['3HriTp6B']; nm = u.get('G4L0YIB2') or uid
        l = LS.get(str(u.get('Uv6Rj1b0', '0')))
        if not l: bad.append('%s (%s) has no Leader Skill' % (nm, uid))
        elif not (l['Ga5V42LZ'] in AB and TN.get(l['Ga5V42LZ']) and TS.get(l['Ga5V42LZ'])): bad.append('%s Leader Skill has no ability, name or description' % uid)
        elif TN[l['Ga5V42LZ']].strip().lower() in D['REAL']: bad.append('%s Leader Skill keeps a real skill name' % uid)
        ex = '0' if str(u['5Mgpv8hJ']) == '1' else '1'
        o = [r for r in OD if r['woghJa61'] == u['woghJa61'] and r['f8vk4JrD'] == ex]
        if not o: bad.append('%s (%s) has no Overdrive for its form (EX %s)' % (nm, uid, ex))
        for r in o:
            a = r['Ga5V42LZ']
            if not (a in AB and TN.get(a) and TS.get(a)): bad.append('%s Overdrive has no ability, name or description' % uid)
            elif TN[a].strip().lower() in D['REAL']: bad.append('%s Overdrive keeps a real skill name' % uid)
            for f in r['q4f9IdMs'].split(','):
                if not (pack / 'art/unit' / f).exists(): bad.append('%s Overdrive art missing: %s' % (uid, f))
        jp = str(u.get('JPW8Vs40', '0')); nv = D['NVS'].get(str(u.get('rZhG3M4b', '0')))
        if not ((jp not in ('0', uid) and jp in ids) or (jp in ('0', uid) and str(u.get('I3SKJ4q0', '0')) == '0' and nv is not None and str(nv.get('4fbM3gWc')) == '4')):
            bad.append('%s has a Brave Shift link but no Brave Shift form (JPW8Vs40=%s, rZhG3M4b=%s)' % (uid, jp, u.get('rZhG3M4b')))
    return bad
