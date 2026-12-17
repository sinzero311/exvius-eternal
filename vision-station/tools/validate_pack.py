#!/usr/bin/env python3
"""Validate a Vision Creation Station pack against the fork's real game tables (read-only).
    python3 tools/validate_pack.py <pack folder>
Checks: reserved ID ranges and no collisions (client .dat + engine copy), exact real field sets, value shapes,
mandatory name rows (SW-78 crash rule), LB + LB level rows, unit explain rows, awakening rows, renamed skills,
learn rows point at real (or the pack's own renamed) skills, trust items exist, library Index / DispOrder unique,
client copies equal engine copies, client text lines, the art CPK, all 16 art files per unit with valid CGG/CGS,
banner JSON + banner art, the Save Forge catalog, and that nothing outside the allowed files is in the pack."""
import csv, io, json, math, re, sys, zipfile
from pathlib import Path
from PIL import Image
ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'tools'))
from cpk_read import Cpk
import asset_audit
T = ROOT / 'data-cache/tables/static'
CLIENT_DAT = ROOT / 'research/tables/content-r53/native/mst/Ver402_SsidX62G.dat'
ASSETS_APK = ROOT / 'research/tables/game-assets-r54.apk'
SF = Path('/workspace/ffbe-editor/exvius_editor/data')
TOKENS = json.load(open(ROOT / 'research/text_table_tokens.json'))
ANIMS = ['idle', 'atk', 'move', 'jump', 'standby', 'magic_standby', 'magic_atk', 'limit_atk', 'dying', 'dead', 'win_before', 'win']
ALLOWED = ('manifest.json', 'vision_units.json', 'tables/engine/', 'tables/client/', 'text/', 'art/unit/', 'art/vision/', 'art/cpk/',
           'rules/summon/full/', 'rules/assets/banner_art/', 'rules/nv_vision_cards.json', 'art/visioncard/', 'tables/client_enc/', 'native/en/sd/static_banner/gacha/main/', 'native/en/sd/static_banner/gacha/sub/', 'saveforge/', 'validation_report.json', 'asset_audit.json')
TABLES = {'F_UNIT_MST': '3HriTp6B', 'F_LIMITBURST_MST': 'PR2HIc71', 'F_LIMITBURST_LV_MST': 'PR2HIc71', 'F_UNIT_SERIES_LV_ACQUIRE_MST': 'woghJa61',
          'F_UNIT_EXPLAIN_MST': '3HriTp6B', 'F_UNIT_CLASS_UP_MST': '3HriTp6B', 'F_ABILITY_MST': 'Ga5V42LZ', 'F_ABILITY_EXPLAIN_MST': 'Ga5V42LZ',
          'F_MAGIC_MST': 'QV1HE7Wq', 'F_MAGIC_EXPLAIN_MST': 'QV1HE7Wq', 'F_ITEM_MST': 'tL6G9egd', 'F_ITEM_EXPLAIN_MST': 'tL6G9egd',
          'F_EQUIP_ITEM_MST': 'J1YX9kmM', 'F_EQUIP_ITEM_EXPLAIN_MST': 'J1YX9kmM', 'F_MATERIA_MST': 'H5jBL0Vf', 'F_UNIT_SUB_CATEGORY_MST': 'SVT5aU9n',
          'F_NV_EX_CLASS_UP_MST': 'JPW8Vs40', 'F_VISION_CARD_MST': '5giCMUd2', 'F_VISION_CARD_LV_ACQUIRE_MST': '5giCMUd2', 'F_VISION_CARD_EXPLAIN_MST': '5giCMUd2', 'F_VISION_CARD_ABILITY_ACT_COND_MST': '5giCMUd2',
          # Leader Skills and Overdrives (Dec 16 2026, Vision loader 17): real r53 tables, plain JSON rows
          'F_LEADER_SKILL_MST': 'Uv6Rj1b0', 'F_OVER_DRIVE_MST': 'woghJa61'}
# real copies of the NV / Vision Card tables (read only from the fork's packs, see server.py)
NVDIR = ROOT / 'data-cache/nv'
NVFILES = {'F_NV_EX_CLASS_UP_MST': 'Ver213_0vf1STU2.utf8', 'F_VISION_CARD_MST': 'Ver141_G9K8kLXz.dat', 'F_VISION_CARD_LV_ACQUIRE_MST': 'Ver136_9uqRjwS6.dat', 'F_VISION_CARD_EXPLAIN_MST': 'Ver135_y8G2PKDk.dat', 'F_VISION_CARD_ABILITY_ACT_COND_MST': 'Ver196_jTGeKc87.dat'}
PRISM = re.compile(r'^3000\d{5}$')
def norm_mats(m, own=()):
    return ','.join(':'.join([p[0], 'PRISM', p[2]]) if len(p) == 3 and (PRISM.match(p[1]) or p[1] in own) else ':'.join(p) for p in (x.split(':') for x in m.split(',')))
TEXTS = set(TOKENS)
_ref = {}
def nd(p):
    with open(p, encoding='utf-8') as fh:
        for l in fh:
            l = l.strip()
            if l: yield json.loads(l)
def ids_of(path, key):
    pat = re.compile(r'"' + key + r'": ?"([^"]*)"'); out = set()
    with open(path, encoding='utf-8') as fh:
        for l in fh:
            m = pat.search(l)
            if m: out.add(m.group(1))
    return out
def first_keys(path):
    with open(path, encoding='utf-8') as fh:
        for l in fh:
            if l.strip(): return set(json.loads(l))
def ref():
    if _ref: return _ref
    M = T / 'mst_decoded'
    eng = list(nd(M / 'F_UNIT_MST.ndjson'))
    R40 = ROOT / 'data-cache/remote/season5-data-r40/static/mst_decoded'   # read-only copy of the fork's season5-data-r40 pack
    _ref['keys'] = {t: first_keys(NVDIR / NVFILES[t] if t in NVFILES else M / (t + '.ndjson') if (M / (t + '.ndjson')).exists() else R40 / (t + '.ndjson')) for t in TABLES}
    _ref['nv'] = {t: list(nd(NVDIR / f)) for t, f in NVFILES.items()}
    _ref['nv_items'] = {str(r['tL6G9egd']): r for r in nd(M / 'F_ITEM_MST.ndjson') if str(r['tL6G9egd']).startswith('250')}
    _ref['equip'] = {str(r['J1YX9kmM']): r for r in nd(M / 'F_EQUIP_ITEM_MST.ndjson')}; _ref['materia'] = {str(r['H5jBL0Vf']): r for r in nd(M / 'F_MATERIA_MST.ndjson')}
    _ref['magic_rows'] = {str(r['QV1HE7Wq']): r for r in nd(M / 'F_MAGIC_MST.ndjson')}; _ref['abil_rows'] = {str(r['Ga5V42LZ']): r for r in nd(M / 'F_ABILITY_MST.ndjson')}
    RM = ROOT / 'data-cache/remote'
    _ref['subcats'] = {str(json.loads(l)['SVT5aU9n']) for l in open(RM / 'season5-data-r40/native/mst/Ver26_jqv20D3o.dat', encoding='utf-8') if l.strip()}
    _ref['roles'] = {str(json.loads(l)['eQn7H9wJ']) for l in open(RM / 'quest-raid-event-data-r36/native/mst/Ver4_HgULPb69.dat', encoding='utf-8') if l.strip()}
    _ref['pool'] = json.load(open(ROOT / 'web/data/skillpool.json', encoding='utf-8'))
    _ref['pool_sk'] = {x[0]: x for x in _ref['pool']['skills']}
    _ref['unit_ids'] = {str(r['3HriTp6B']) for r in eng}
    _ref['index'] = {str(r['QLfe23bu']) for r in eng}; _ref['disp'] = {str(r['Z0EN6jSh']) for r in eng}
    _ref['client_ids'] = {str(json.loads(l)['3HriTp6B']) for l in open(CLIENT_DAT, encoding='utf-8') if l.strip()}
    _ref['lb_ids'] = ids_of(M / 'F_LIMITBURST_MST.ndjson', 'PR2HIc71')
    _ref['ability_ids'] = ids_of(M / 'F_ABILITY_MST.ndjson', 'Ga5V42LZ'); _ref['magic_ids'] = ids_of(M / 'F_MAGIC_MST.ndjson', 'QV1HE7Wq')
    _ref['explain_ids'] = ids_of(M / 'F_UNIT_EXPLAIN_MST.ndjson', '3HriTp6B')
    _ref['classup_mats'] = {r['KCk8u0am'] for r in nd(M / 'F_UNIT_CLASS_UP_MST.ndjson')}
    _ref['classup_norm'] = {norm_mats(m) for m in _ref['classup_mats']}
    items = list(nd(M / 'F_ITEM_MST.ndjson'))
    _ref['item_ids'] = {str(r['tL6G9egd']) for r in items}; _ref['item_index'] = {str(r['QLfe23bu']) for r in items}; _ref['item_disp'] = {str(r['Z0EN6jSh']) for r in items}
    _ref['prisms'] = {str(r['tL6G9egd']): r for r in items if PRISM.match(str(r['tL6G9egd'])) and str(r.get('H27Vr9UD')) == '3'}
    learn_a, learn_m = set(), set()
    for r in nd(M / 'F_UNIT_SERIES_LV_ACQUIRE_MST.ndjson'):
        learn_a.update(x for x in str(r.get('1Zsh27mS') or '').split(',') if x); learn_m.update(x for x in str(r.get('i6kc1jN0') or '').split(',') if x)
    _ref['abil'] = learn_a | _ref['ability_ids']; _ref['magic'] = learn_m | _ref['magic_ids']
    cat = json.load(open(SF / 'catalog.json', encoding='utf-8'))
    _ref['equip_items'] = {e['id'] for e in cat['equipment']}; _ref['materia_cat'] = {m['id'] for m in cat['materia']}   # was _ref['materia'], which overwrote the real materia rows above (materia trust copies crashed)
    _ref['equip_types'] = {e['id'] for e in json.load(open(ROOT / 'web/data/catalog.json', encoding='utf-8'))['equip_types']}
    z = zipfile.ZipFile(ASSETS_APK); idx = json.loads(z.read('assets/rules/summon/index.json'))
    _ref['banner_ids'] = {str(b['id']) for b in idx['banners']}
    _ref['banner_art'] = {n.rsplit('/', 1)[1] for n in z.namelist() if n.startswith('assets/rules/assets/banner_art/')}
    return _ref

def rows_of(p): return list(nd(p)) if p.exists() else []
def csv_rows(text):
    out = []
    for row in csv.reader(io.StringIO(text)):
        while row and row[-1] == '': row.pop()
        if row: out.append(row)
    return out

def validate(pack):
    pack = Path(pack); R = ref(); checks, warns, errs = [], [], []
    def check(ok, text, err=None):
        checks.append({'ok': bool(ok), 'text': text})
        if not ok: errs.append(err or text)
    files = [p.relative_to(pack).as_posix() for p in pack.rglob('*') if p.is_file()]
    stray = [f for f in files if not f.startswith(ALLOWED)]
    bad_tables = [f for f in files if f.startswith('tables/') and Path(f).name.split('.')[0].split('__')[0] not in TABLES]
    bad_text = [f for f in files if f.startswith('text/') and Path(f).name.split('.')[0].split('__')[0] not in TEXTS]
    check(not stray and not bad_tables and not bad_text, 'Only unit files inside (no saves, story or progress data)', 'unexpected files: ' + ', '.join(stray + bad_tables + bad_text))
    man = json.loads((pack / 'manifest.json').read_text()) if (pack / 'manifest.json').exists() else {}
    check(man.get('schema', '').startswith('vision-pack/'), 'Pack label (manifest) is present')
    E = {t: rows_of(pack / 'tables/engine' / (t + '.ndjson')) for t in TABLES}
    units = E['F_UNIT_MST']; ids = [str(r.get('3HriTp6B')) for r in units]
    same = all(rows_of(pack / 'tables/client' / (t + '.rows.json')) == E[t] for t in TABLES if E[t])
    check(units and same, 'Every table has matching client and engine copies (%d tables)' % sum(1 for t in TABLES if E[t]))
    check(all(i.isdigit() and 777000000 <= int(i) <= 777999999 for i in ids), 'Unit IDs are in the reserved 777 range: ' + ', '.join(ids))
    clash = [i for i in ids if i in R['unit_ids'] or i in R['client_ids']]
    check(not clash and len(set(ids)) == len(ids), 'No ID clashes with the game\'s ' + str(len(R['unit_ids'])) + ' units', 'ID already used: ' + ', '.join(clash))
    shape = []
    lvc = {}
    for v in E['F_LIMITBURST_LV_MST']: lvc[str(v['PR2HIc71'])] = lvc.get(str(v['PR2HIc71']), 0) + 1
    for r in units:
        if set(r) != R['keys']['F_UNIT_MST']: shape.append('fields differ from the real table: %s' % sorted(set(r) ^ R['keys']['F_UNIT_MST'])[:6])
        if any(not isinstance(v, str) for v in r.values()): shape.append('every value must be text like the real rows')
        for k in ('em5hx4FX', 'L0MX7edB', 'o7Ynu1XP', '6tyb58Kc', 'Y9H6TWnv', 'sa8Ewx3H'):
            parts = str(r.get(k, '')).split(',')
            if len(parts) != 4 or not all(p.isdigit() for p in parts): shape.append(k + ' stat needs 4 whole numbers')
        for k, n in (('hn42BL3Q', 8), ('D9Nb7jgd', 8)):
            parts = str(r.get(k, '')).split(',')
            if len(parts) != n or not all(p.lstrip('-').isdigit() for p in parts): shape.append(k + ' needs %d numbers' % n)
        eq = [int(x) for x in str(r.get('yY7U9TsP', '')).split(',') if x]
        if not eq or set(eq) - R['equip_types']: shape.append('unknown equipment type in ' + str(eq))
        if str(r.get('9fW0TePj')) not in '1234567': shape.append('rarity must be 1-7')
        if str(r.get('PR2HIc71')) != str(r.get('3HriTp6B')): shape.append('LB link must equal the unit ID')
        # real NV units that awaken (NvType 1: 923 of 1085 rows in F_UNIT_MST) have ENwn42DV 40 over a 50-level LB; the NVA row uses all 50
        nv_cap = str(r.get('5Mgpv8hJ')) == '1' and str(r.get('ENwn42DV')) == '40' and lvc.get(str(r.get('PR2HIc71'))) == 50
        if str(r.get('ENwn42DV')) != str(lvc.get(str(r.get('PR2HIc71')), -1)) and not nv_cap: shape.append('MaxLimitBurstLv must equal the LB level rows')
        if str(r.get('woghJa61')) not in ids: shape.append('series root must be one of the pack units')
        for fld, nm in (('9mu4boy7', 'trust reward'), ('C74EmZ1I', 'super trust reward')):
            v = str(r.get(fld) or '')
            if v:
                kind, item = v.split(':')[:2]
                ownT = {str(x.get('J1YX9kmM')) for x in rows_of(pack / 'tables/engine/F_EQUIP_ITEM_MST.ndjson')} | {str(x.get('H5jBL0Vf')) for x in rows_of(pack / 'tables/engine/F_MATERIA_MST.ndjson')}
                if not ((kind == '21' and item in R['equip_items']) or (kind == '22' and (item in R['materia'] or item in R['materia_cat'])) or item in ownT): shape.append(nm + ' item not found in the game or the pack: ' + v)
        if (str(r.get('hr2noe4M')) == '1') != bool(r.get('C74EmZ1I')): shape.append('IsEnableSuperTrust must match the STMR')
    check(not shape, 'Unit rows match the real F_UNIT_MST layout (%d fields; names from libgame.so)' % len(R['keys']['F_UNIT_MST']), '; '.join(shape))
    idx = [str(r.get('QLfe23bu')) for r in units]; disp = [str(r.get('Z0EN6jSh')) for r in units]
    ok = all(x.isdigit() for x in idx + disp) and len(set(idx)) == len(idx) and len(set(disp)) == len(disp) and not (set(idx) & R['index']) and not (set(disp) & R['disp'])
    check(ok, 'Library index and list order are new and unique (Index %s)' % ', '.join(idx))
    warns.append('Library index (QLfe23bu, UnitMst::getIndex) starts at 9000, above the game\'s highest (8476). The Phase 3 device test confirms the library screen accepts it.')
    T_ = {t: {r['key']: r for r in rows_of(pack / 'text' / (t + '.ndjson'))} for t in TEXTS}
    miss = [i for i in ids if 'MST_UNIT_NAME_' + i not in T_['F_TEXT_UNITS_NAME']]
    check(not miss, 'Every unit has its name text (needed or the 11-summon screen crashes)', 'missing name rows: ' + ', '.join(miss))
    bad = []
    for t, rows in T_.items():
        if not rows: continue
        for r in rows.values():
            if not (isinstance(r.get('v'), list) and len(r['v']) == 2) or any(('^' in s or '\n' in s) for s in [r['key']] + r['v']): bad.append(r['key'])
        f = pack / 'text/client' / (t + '__' + TOKENS[t] + '.txt')
        want = ''.join('^'.join([r['key']] + r['v']) + '\n' for r in rows.values())
        if not f.exists() or f.read_text(encoding='utf-8') != want: bad.append(t + ' client copy')
    check(not bad, 'Text rows valid, with client copies in the game\'s KEY^text^text format (%d tables)' % sum(1 for v in T_.values() if v), 'bad text: ' + ', '.join(bad[:6]))
    lbs = E['F_LIMITBURST_MST']; lbids = [str(r.get('PR2HIc71')) for r in lbs]
    check(sorted(lbids) == sorted(ids) and all(set(r) == R['keys']['F_LIMITBURST_MST'] for r in lbs) and not (set(lbids) & R['lb_ids']), 'Limit Burst rows present, real layout, no clashes')
    check(all(lvc.get(i) for i in ids) and all(set(v) == R['keys']['F_LIMITBURST_LV_MST'] for v in E['F_LIMITBURST_LV_MST']), 'Limit Burst level rows present (%d)' % len(E['F_LIMITBURST_LV_MST']))
    check(all('MST_LIMITBURST_NAME_' + i in T_['F_TEXT_LIMIT_BURST_NAME'] for i in ids), 'Limit Burst names present')
    exr = E['F_UNIT_EXPLAIN_MST']
    check(sorted(str(r['3HriTp6B']) for r in exr) == sorted(ids) and all(set(r) == R['keys']['F_UNIT_EXPLAIN_MST'] for r in exr) and not ({str(r['3HriTp6B']) for r in exr} & R['explain_ids']),
          'Unit info rows (F_UNIT_EXPLAIN_MST) present, real layout')
    cu = E['F_UNIT_CLASS_UP_MST']; rar = {str(r['3HriTp6B']): int(r['9fW0TePj']) for r in units}; cub = []
    nvt = {str(x['3HriTp6B']): str(x.get('5Mgpv8hJ', '0')) for x in units}
    for r in cu:
        if set(r) != R['keys']['F_UNIT_CLASS_UP_MST']: cub.append('layout')
        a, b = str(r['3HriTp6B']), str(r['t74crqAL'])
        if a not in rar or b not in rar or not (rar[b] == rar[a] + 1 or (rar[a] == rar[b] == 7 and nvt.get(a) == '1' and nvt.get(b) == '2')): cub.append(a + '->' + b)
        own_items = {str(x['tL6G9egd']) for x in E['F_ITEM_MST']}
        if norm_mats(r['KCk8u0am'], own_items) not in R['classup_norm']: cub.append('materials not copied from a real awakening')
        for m in r['KCk8u0am'].split(','):
            q = m.split(':')
            if len(q) == 3 and q[1] not in R['item_ids'] and q[1] not in own_items: cub.append('unknown material item ' + q[1])
    roots = {str(r['woghJa61']) for r in units}
    check(not cub, 'Awakening steps valid (%d), copied from real awakenings' % len(cu), '; '.join(cub[:6]))
    if E['F_ITEM_MST']:
        pb = []; used = {q.split(':')[1] for r in cu for q in r['KCk8u0am'].split(',') if q.count(':') == 2}
        exids = {str(x['tL6G9egd']) for x in E['F_ITEM_EXPLAIN_MST']}
        for it in E['F_ITEM_MST']:
            i = str(it['tL6G9egd'])
            if i.endswith('04'): continue   # the NV shard (776 SSSS 04) is checked with the Neo Vision extras
            if not (i.isdigit() and 776000000 <= int(i) <= 776999999 and i.endswith('03')): pb.append(i + ' outside 776 SSSS 03')
            if i in R['item_ids']: pb.append(i + ' clashes with a game item')
            if set(it) != R['keys']['F_ITEM_MST']: pb.append(i + ' layout')
            same = [k for k in it if k not in ('tL6G9egd', 'G4L0YIB2', 'Z0EN6jSh', 'QLfe23bu')]
            if not any(all(str(p[k]) == str(it[k]) for k in same) for p in R['prisms'].values()): pb.append(i + ' is not shaped like a real prism')
            if str(it['QLfe23bu']) != str(it['Z0EN6jSh']) or str(it['QLfe23bu']) in R['item_index'] or str(it['Z0EN6jSh']) in R['item_disp']: pb.append(i + ' index/list order not new')
            if i not in used: pb.append(i + ' not used by an awakening step')
            if i not in exids: pb.append(i + ' missing its item explain row')
            for t, pre in (('F_TEXT_ITEM_NAME', 'MST_ITEM_NAME_'), ('F_TEXT_ITEM_EXPLAIN_SHORT', 'MST_ITEM_SHORTDESCRIPTION_'), ('F_TEXT_ITEM_EXPLAIN_LONG', 'MST_ITEM_LONGDESCRIPTION_')):
                if pre + i not in T_[t]: pb.append(i + ' missing ' + t)
        prisms_ = [str(x['tL6G9egd']) for x in E['F_ITEM_MST'] if str(x['tL6G9egd']).endswith('03')]
        if prisms_: check(not pb, 'Own awakening item valid (%s): 776 range, copy of a real prism, name and descriptions' % ', '.join(prisms_), '; '.join(pb[:6]))
        if prisms_: warns.append('Your prism uses item index %s (game items go up to 10562). It is not given out automatically: add it with Save Forge, then awaken. The Phase 3 device test confirms it shows in the item list.' % ', '.join(str(x['QLfe23bu']) for x in E['F_ITEM_MST']))
    sk = []; _ren = {}
    if (pack / 'vision_units.json').exists():
        for _u in json.loads((pack / 'vision_units.json').read_text()).get('units', []): _ren.update({str(k): str(v) for k, v in (_u.get('renamed') or {}).items()}); _ren.update({str(k): str(v) for k, v in (_u.get('card_skills_renamed') or {}).items()})
    for t, key, lo, real, ntab, dtab, npre, dpre in (('F_ABILITY_MST', 'Ga5V42LZ', 771, R['ability_ids'], 'F_TEXT_ABILITY_NAME', 'F_TEXT_ABILITY_EXPLAIN_SHORT', 'MST_ABILITY_NAME_', 'MST_ABILITY_SHORTDESCRIPTION_'),
                                                     ('F_MAGIC_MST', 'QV1HE7Wq', 772, R['magic_ids'], 'F_TEXT_MAGIC_NAME', 'F_TEXT_MAGIC_EXPLAIN_SHORT', 'MST_MAGIC_NAME_', 'MST_MAGIC_SHORTDESCRIPTION_')):
        for r in E[t]:
            i = str(r[key])
            if not (i.isdigit() and lo * 10**6 <= int(i) < (lo + 1) * 10**6): sk.append(i + ' outside the %d range' % lo)
            if i in real: sk.append(i + ' clashes with a game skill')
            _src = (R['abil_rows'] if t == 'F_ABILITY_MST' else R['magic_rows']).get(_ren.get(i, ''))
            if set(r) != R['keys'][t] and not (_src and set(r) == set(_src)): sk.append(i + ' layout')   # same layout as the table, or as its real source row (community imports use a 36/37-key layout the real tables also carry)
            if npre + i not in T_[ntab] or dpre + i not in T_[dtab]: sk.append(i + ' missing its name/description text')
            ex = [x for x in E[t.replace('_MST', '_EXPLAIN_MST')] if str(x[key]) == i]
            if not ex or not str(ex[0].get('T7aEx3Mj') or '').strip(): sk.append(i + ' missing its full description (explain row)')
            elif set(ex[0]) != R['keys'][t.replace('_MST', '_EXPLAIN_MST')]: sk.append(i + ' explain layout')
    nsk = len(E['F_ABILITY_MST']) + len(E['F_MAGIC_MST'])
    check(not sk, 'Renamed skills valid (%d), each a copy of a real skill with its own name, short and full description' % nsk, '; '.join(sk[:6]))
    own_a = {str(r['Ga5V42LZ']) for r in E['F_ABILITY_MST']}; own_m = {str(r['QV1HE7Wq']) for r in E['F_MAGIC_MST']}
    unknown = []
    for r in E['F_UNIT_SERIES_LV_ACQUIRE_MST']:
        if set(r) != R['keys']['F_UNIT_SERIES_LV_ACQUIRE_MST']: unknown.append('layout')
        for x in [a for a in str(r.get('1Zsh27mS') or '').split(',') if a]:
            if x not in R['abil'] and x not in own_a: unknown.append('ability ' + x)
        for x in [a for a in str(r.get('i6kc1jN0') or '').split(',') if a]:
            if x not in R['magic'] and x not in own_m: unknown.append('spell ' + x)
        if str(r.get('woghJa61')) not in roots: unknown.append('learn row for another unit')
    check(not unknown, '%d abilities/spells, all real game skills (or your renamed copies)' % len(E['F_UNIT_SERIES_LV_ACQUIRE_MST']), 'unknown: ' + ', '.join(unknown[:8]))
    # ---- the Vision maker's rules (book number, categories, unlocks, castable magic, rarity, traits, trust rewards)
    dsp = [str(r.get('Z0EN6jSh')) for r in units]
    check(all(d.isdigit() and len(d) <= 4 for d in dsp) and not (set(dsp) & R['disp']), 'Unit number ("No." on the unit page) is short like real units and unused: ' + ', '.join(dsp),
          'unit number too long or already used: ' + ', '.join(dsp))
    rows_text = {t: {r['key']: r for r in rows_of(pack / 'text' / (t + '.ndjson'))} for t in TEXTS}
    # categories: every id on a unit is a real game category (client F_UNIT_SUB_CATEGORY_MST, all rows) or the pack's own Player Created row
    own_cat = E['F_UNIT_SUB_CATEGORY_MST']; PC = R['pool'].get('player_category') or {}
    cat_bad = []
    for r in own_cat:
        i = str(r.get('SVT5aU9n'))
        if set(r) != R['keys']['F_UNIT_SUB_CATEGORY_MST']: cat_bad.append(i + ' layout')
        if not (i.isdigit() and 770000000 <= int(i) <= 779999999 and int(i) < 2**31 - 1): cat_bad.append(i + ' outside the 77x block / 32-bit range')
        if i in R['subcats']: cat_bad.append(i + ' clashes with a game category')
        if i != str(PC.get('id')) or r.get('G4L0YIB2') != PC.get('name') or str(r.get('Z0EN6jSh')) != i: cat_bad.append(i + ' is not the Vision makers Player Created row')
        if 'MST_UNIT_SUB_CATEGORY_NAME_' + i not in rows_text.get('F_TEXT_UNIT_SUB_CATEGORY_NAME', {}): cat_bad.append(i + ' missing its English name text')
    check(not cat_bad, 'Player Created category row valid (%s, in the 77x block, no clash with the game\'s %d categories, English name present)' % (PC.get('id'), len(R['subcats'])) if own_cat else 'Pack has no Player Created category row (made before that tag existed; it still loads)', '; '.join(cat_bad))
    ok_cats = R['subcats'] | {str(r.get('SVT5aU9n')) for r in own_cat}
    cb = []
    for r in units:
        cl = [a for a in str(r.get('GPUkhv72') or '').split(',') if a]
        for x in cl:
            if x not in ok_cats: cb.append('category %s not in the client table' % x)
        if own_cat and str(PC.get('id')) not in cl: cb.append('unit %s missing the Player Created category' % r.get('3HriTp6B'))
        for x in [a for a in str(r.get('27GkYdEu') or '').split(',') if a]:
            if x not in R['roles']: cb.append('role %s not in F_UNIT_ROLE_MST' % x)
    check(not cb, 'Categories and roles all exist in the game (F_UNIT_SUB_CATEGORY_MST %d ids%s, F_UNIT_ROLE_MST %d ids)' % (len(R['subcats']), ' + Player Created' if own_cat else '', len(R['roles'])), '; '.join(sorted(set(cb))[:6]))
    rows_by_root = {}
    for r in units: rows_by_root.setdefault(str(r['woghJa61']), []).append(r)
    PS = R['pool_sk']; RU = R['pool']['rules']; lim_all = RU['traits']['limits']
    own_m_rows = {str(r['QV1HE7Wq']): r for r in E['F_MAGIC_MST']}; own_a_rows = {str(r['Ga5V42LZ']): r for r in E['F_ABILITY_MST']}
    src_of = {}
    for u in (json.loads((pack / 'vision_units.json').read_text()).get('units', []) if (pack / 'vision_units.json').exists() else []):
        for k, v in (u.get('renamed') or {}).items(): src_of[str(k)] = str(v)
    def labels_of(l):
        x = str(l.get('i6kc1jN0') or l.get('1Zsh27mS') or ''); key = ('m' if l.get('i6kc1jN0') else 'a') + src_of.get(x, x)
        return ' '.join((PS.get(key) or [0, 0, 0, []])[3])
    def evoker(l):
        t = labels_of(l); return bool(re.search('Evocation|evocation|Summoner', t)) and not re.search('EVO MAG|Esper stat reflection', t)
    ub, mb, rb, tb, tw = [], [], [], [], []
    for root, rows in rows_by_root.items():
        rows.sort(key=lambda r: int(r['9fW0TePj'])); digs = sorted({int(r['9fW0TePj']) for r in rows})
        learn = [l for l in E['F_UNIT_SERIES_LV_ACQUIRE_MST'] if str(l['woghJa61']) == root]
        for l in learn:
            rq, lv = int(l['2EusAP6T'] or 0), int(l['7wV3QZ80'] or 1)
            at = [r for r in rows if not rq or int(r['9fW0TePj']) >= rq]
            if rq and rq not in digs: ub.append('unlock rarity %d is not in the chain %s' % (rq, digs)); continue
            if not at or lv > int(at[0]['aU3o2D4t']): ub.append('unlock level %d is above the max level at that rarity' % lv)
        for r in rows:
            rr = int(r['9fW0TePj']); ml = [int(x) for x in str(r['5VtY0SIU']).split(',')]
            st = [int(str(r[k]).split(',')[1]) for k in ('o7Ynu1XP', 'Y9H6TWnv')]; subs = set(str(r.get('GPUkhv72') or '').split(','))
            magic_user = st[1] >= st[0] or bool(subs & {'20000002', '20000005'}) or any(evoker(l) for l in learn)   # creator rule (see skillpool rules.traits.evo_rule)
            pct, flat, evo = [0] * 6, [0] * 6, 0
            for l in learn:
                rq = int(l['2EusAP6T'] or 0)
                if rq and rq > rr: continue
                m, a = str(l.get('i6kc1jN0') or ''), str(l.get('1Zsh27mS') or '')
                if m:
                    row = own_m_rows.get(m) or R['magic_rows'].get(m)
                    if row:
                        sc, need = int(row['6X0fxsdw']), int(row['52KBR9qV'])
                        if ml[sc - 1] < need: mb.append('%s %s needs %s magic level %d, unit has %d' % (r['3HriTp6B'], m, RU['magic']['schools'][sc - 1], need, ml[sc - 1]))
                key = ('m' + src_of.get(m, m)) if m else ('a' + src_of.get(a, a))
                ps = PS.get(key)
                if ps and ps[9] and ps[9] > rr and not (m or a) in own_a_rows: rb.append('%s has %s, which real units only learn from %d★' % (r['3HriTp6B'], key, ps[9]))
                if a and ps and ps[1] == 'trait':
                    if re.search('EVO MAG|Esper stat reflection', ' '.join(ps[3])) and not magic_user: tb.append('%s: esper boost (%s) on a unit that is not a magic or esper user' % (r['3HriTp6B'], key))
                    v = ps[10] or {}
                    pct = [x + y for x, y in zip(pct, v.get('pct', [0] * 6))]; flat = [x + y for x, y in zip(flat, v.get('flat', [0] * 6))]; evo += v.get('evo', 0)
            k = 'NV' if str(r.get('5Mgpv8hJ') or '0') != '0' else str(rr); L = lim_all.get(k, lim_all['7'])
            for nm, val in (('stat-up %', max(pct)), ('flat stat-up', max(flat)), ('EVO MAG', evo)):
                mk = {'stat-up %': 'pct', 'flat stat-up': 'flat', 'EVO MAG': 'evo'}[nm]
                if val > L[mk]['max']: tb.append('%s: %s total %d is above every real %s unit (max %d)' % (r['3HriTp6B'], nm, val, k, L[mk]['max']))
                elif val > L[mk]['p95'] and mk != 'evo': tw.append('%s: %s total %d is high for %s (95%% of real units have %d or less)' % (r['3HriTp6B'], nm, val, k, L[mk]['p95']))
    check(not ub, 'Skill unlocks use the game\'s rule (rarity needed in the chain, level within that rarity\'s max level)', '; '.join(sorted(set(ub))[:6]))
    check(not mb, 'Every spell can be cast: unit magic level >= spell level for its school (white/black/green/blue)', '; '.join(mb[:6]))
    check(not rb, 'Skills fit the unit\'s rarity (real units learn each one at this rarity or lower)', '; '.join(rb[:6]))
    check(not tb, 'Traits fit the build: esper boosts only on magic/esper users, totals within real units of the same rarity', '; '.join(tb[:6]))
    warns.extend(sorted(set(tw))[:6])
    _vu = (json.loads((pack / 'vision_units.json').read_text()).get('units', []) if (pack / 'vision_units.json').exists() else [])
    tp = []; ownE = {str(r['J1YX9kmM']): r for r in E['F_EQUIP_ITEM_MST']}; ownMa = {str(r['H5jBL0Vf']): r for r in E['F_MATERIA_MST']}
    exE = {str(r['J1YX9kmM']) for r in E['F_EQUIP_ITEM_EXPLAIN_MST']}; ntr = 0
    for r in units:
        for fld in ('9mu4boy7', 'C74EmZ1I'):
            v = str(r.get(fld) or '')
            if not v: continue
            ntr += 1; q = v.split(':'); kind, iid = q[0], q[1]
            if len(q) != 7 or kind not in ('21', '22'): tp.append(v + ' not shaped like a real trust reward'); continue
            row = (ownE if kind == '21' else ownMa).get(iid)
            if not row: tp.append('%s trust item %s not in the pack' % (r['3HriTp6B'], iid)); continue
            if not (iid.startswith('776') and len(iid) == 9 and iid[-2:] in ('01', '02')): tp.append(iid + ' outside 776 SSSS 01/02')
            if iid in (R['equip'] if kind == '21' else R['materia']): tp.append(iid + ' clashes with a game item')
            t = 'F_EQUIP_ITEM_MST' if kind == '21' else 'F_MATERIA_MST'
            if set(row) != R['keys'][t]: tp.append(iid + ' layout')
            src = R['equip'] if kind == '21' else R['materia']; same = [k for k in row if k not in (TABLES[t], 'G4L0YIB2', 'Z0EN6jSh', 'QLfe23bu')]
            # an equip restriction may be changed to name only this pack's own Vision units (both forms), e.g. Sgt. Slaughter's TM
            if re.fullmatch(r'(?:3@77\d{7}(?::77\d{7})*)?', str(row.get('t5Q4wZ7v', ''))): same = [k for k in same if k != 't5Q4wZ7v']
            # icon_from: the copy may show another REAL item's icon (Kingdom Key (KH) 302008400 on Mickey's STMR); stats/effects must still match the copied item
            icf = next((str(u.get(w + '_icon_from')) for u in _vu for w in ('tmr', 'stmr') if str(u.get(w + '_item')) == iid and u.get(w + '_icon_from')), None)
            if icf:
                ir = R['equip'].get(icf) or R['materia'].get(icf)
                if not ir or str(ir.get('0HUPxDf1')) != str(row.get('0HUPxDf1')): tp.append(iid + ' icon_from ' + icf + ' is not a real item with that icon')
                same = [k for k in same if k != '0HUPxDf1']
                if not any(all(str(x.get(k)) == str(row[k]) for k in same) for x in src.values()): tp.append(iid + ' is not a copy of a real item (stats, effects)')
            elif not any(all(str(x.get(k)) == str(row[k]) for k in same) for x in src.values() if str(x.get('0HUPxDf1')) == str(row.get('0HUPxDf1'))): tp.append(iid + ' is not a copy of a real item (stats, effects, icon)')
            pre, tabs = (('MST_EQUIP_ITEM_', ('F_TEXT_ITEM_EQUIP_NAME', 'F_TEXT_ITEM_EQUIP_SHORT', 'F_TEXT_ITEM_EQUIP_LONG')) if kind == '21' else ('MST_MATERIA_', ('F_TEXT_MATERIA_NAME', 'F_TEXT_MATERIA_EXPLAIN_SHORT', 'F_TEXT_MATERIA_EXPLAIN_LONG')))
            for tt, nm in zip(tabs, ('NAME', 'SHORTDESCRIPTION', 'LONGDESCRIPTION')):
                if pre + nm + '_' + iid not in T_.get(tt, {}): tp.append(iid + ' missing ' + tt)
            if kind == '21' and iid not in exE: tp.append(iid + ' missing its equipment explain row')
    tops = [r for r in units if int(r['9fW0TePj']) == 7]
    check(not tp and all(r.get('9mu4boy7') for r in units) and all(r.get('C74EmZ1I') for r in tops),
          'Trust rewards: every unit has its own TMR%s (776 range, copies of real items with their real icon, name and descriptions; %d links)' % (' and STMR at 7★' if tops else '', ntr),
          '; '.join(tp[:6]) or 'a unit is missing its TMR or (at 7★) its STMR')
    # ---------------------------------------------------------------- Neo Vision (NV / NVA) rules, each from the real tables
    nvu = [r for r in units if str(r.get('5Mgpv8hJ', '0')) != '0']
    if nvu:
        realU = list(nd(T / 'mst_decoded' / 'F_UNIT_MST.ndjson')); nb = []
        lvc_ = {}
        for x in E['F_LIMITBURST_LV_MST']: lvc_[str(x['PR2HIc71'])] = lvc_.get(str(x['PR2HIc71']), 0) + 1
        for r in nvu:
            i, t_ = str(r['3HriTp6B']), str(r['5Mgpv8hJ'])
            real = [u for u in realU if str(u['5Mgpv8hJ']) == t_ and str(u['I3SKJ4q0']) == '0']
            if r['9fW0TePj'] != '7': nb.append(i + ' NV rows have Rare 7 (1336 of 1336 real NV rows)')
            if i[-2:] != {'1': '17', '2': '27'}.get(t_): nb.append(i + ' id form digit does not match NvType (ID_RANGES: form 1 = NV, 2 = NVA)')
            if str(r['JPW8Vs40']) != i: nb.append(i + ' NvSeriesId JPW8Vs40 must be its own id (723 of 723 real non-shift rows)')
            if str(r['I3SKJ4q0']) != '0': nb.append(i + ' NvShiftOrder must be 0 (no Brave Shift form)')
            if r['aU3o2D4t'] not in {u['aU3o2D4t'] for u in real}: nb.append(i + ' max level %s not used by real NvType %s rows' % (r['aU3o2D4t'], t_))
            if r['19ykfMgL'] not in {u['19ykfMgL'] for u in real}: nb.append(i + ' materia slots %s not used by real NvType %s rows' % (r['19ykfMgL'], t_))
            if r['ENwn42DV'] not in {u['ENwn42DV'] for u in real} or int(r['ENwn42DV']) > lvc_.get(str(r['PR2HIc71']), 0): nb.append(i + ' LB max level not like real NvType %s rows, or above its LB level rows' % t_)
            if not r.get('C74EmZ1I'): nb.append(i + ' has no STMR (real NV rows carry one)')
        if any(str(r['5Mgpv8hJ']) == '2' for r in nvu):
            steps = [x for x in cu if nvt.get(str(x['3HriTp6B'])) == '1' and nvt.get(str(x['t74crqAL'])) == '2']
            if not steps: nb.append('NVA row has no NV -> NVA awakening step')
        check(not nb, 'Neo Vision rows follow the game (NvType 1 NV / 2 NVA, Rare 7, own NvSeriesId, real max level, materia slots and LB levels, STMR)', '; '.join(nb[:6]))
        # EX awakening steps
        xb = []; ex = E['F_NV_EX_CLASS_UP_MST']; realEx = R['nv']['F_NV_EX_CLASS_UP_MST']
        realPairs = {(x['7UR4J2SE'], x['3X2V5mxS'], x['f8vk4JrD']) for x in realEx}
        own_it = {str(x['tL6G9egd']): x for x in E['F_ITEM_MST']}; own_vc = {str(x['5giCMUd2']): x for x in E['F_VISION_CARD_MST']}; own_ma = {str(x['H5jBL0Vf']): x for x in E['F_MATERIA_MST']}
        realVc = {str(x['5giCMUd2']): x for x in R['nv']['F_VISION_CARD_MST']}
        important = {q[1].strip() for x in realEx for e in str(x.get('dX6cor8j') or '').split(',') for q in [e.split(':')] if len(q) > 2 and q[0].strip() == '23'}
        for r in nvu:
            mine = sorted([x for x in ex if str(x['JPW8Vs40']) == str(r['3HriTp6B'])], key=lambda x: int(x['f8vk4JrD']))
            if [x['f8vk4JrD'] for x in mine] != ['1', '2', '3']: xb.append('%s needs EX steps 1-3 (real NV series have 3; got %d)' % (r['3HriTp6B'], len(mine)))
        for x in ex:
            g = '%s EX%s' % (x['JPW8Vs40'], x['f8vk4JrD'])
            if set(x) != R['keys']['F_NV_EX_CLASS_UP_MST']: xb.append(g + ' layout')
            if str(x['JPW8Vs40']) not in ids: xb.append(g + ' is not for a unit in this pack')
            if (x['7UR4J2SE'], x['3X2V5mxS'], x['f8vk4JrD']) not in realPairs: xb.append(g + ' gil/stat bonus not copied from a real EX step')
            for m in x['KCk8u0am'].split(','):
                q = m.split(':')
                if len(q) != 3 or q[0] != '20' or not (q[1] in R['item_ids'] or q[1] in own_it): xb.append(g + ' cost item ' + m + ' unknown')
            for e in str(x.get('dX6cor8j') or '').split(','):
                if not e.strip(): continue
                q = [v.strip() for v in e.split(':')]
                # the fork server's unit_ex_class_up accepts 3, 4, 5 or 9 fields, field 4 = 100, 9-field entries only for kind 10 with 0:0:0
                if len(q) not in (3, 4, 5, 9) or (len(q) >= 4 and q[3] != '100'): xb.append(g + ' reward shape ' + e); continue
                if q[0] == '27' and not (q[1] in own_vc or q[1] in realVc): xb.append(g + ' Vision Card ' + q[1] + ' unknown')
                elif q[0] == '22' and not (q[1] in own_ma or q[1] in R['materia'] or q[1] in R['materia_cat']): xb.append(g + ' materia ' + q[1] + ' unknown')
                elif q[0] == '10':
                    if len(q) != 9 or q[5:8] != ['0', '0', '0'] or not q[1].startswith(('904', '906')): xb.append(g + ' trust reward shape ' + e); continue
                    n = int(q[8]); ch = 1 if n >= 1000000000 else 0; tgt = str(n - ch * 1000000000)
                    tu = next((u for u in units if str(u['3HriTp6B']) == tgt), None)
                    if not tu or not tu.get(('9mu4boy7', 'C74EmZ1I')[ch]): xb.append(g + ' trust reward target %s has no %s' % (tgt, ('TMR', 'STMR')[ch]))
                elif q[0] == '23' and q[1] not in important: xb.append(g + ' important item ' + q[1] + ' not one real EX steps give')
                elif q[0] not in ('27', '22', '10', '23', '20'): xb.append(g + ' reward kind ' + q[0] + ' not used here')
        check(not xb, 'EX awakening steps valid (%d rows; F_NV_EX_CLASS_UP_MST copied from a real NV unit: costs, gil, stat bonus, rewards the server accepts)' % len(ex), '; '.join(xb[:6]))
        # own shard, Vision Card, EX+3 materia
        ob = []; used_cost = {m.split(':')[1] for x in ex for m in x['KCk8u0am'].split(',')}
        used_rew = {(q[0].strip(), q[1].strip()) for x in ex for e in str(x.get('dX6cor8j') or '').split(',') for q in [e.split(':')] if len(q) > 1}
        for i, it in own_it.items():
            if not i.endswith('04'): continue
            if set(it) != R['keys']['F_ITEM_MST']: ob.append(i + ' layout')
            same = [k for k in it if k not in ('tL6G9egd', 'G4L0YIB2', 'Z0EN6jSh', 'QLfe23bu')]
            if not any(all(str(p_.get(k)) == str(it[k]) for k in same) for p_ in R['nv_items'].values()): ob.append(i + ' is not a copy of a real NV shard (250xxxxxx)')
            if i in R['item_ids'] or str(it['QLfe23bu']) in R['item_index']: ob.append(i + ' id/index clashes with a game item')
            if i not in used_cost: ob.append(i + ' not used by an EX step')
            for t, pre in (('F_TEXT_ITEM_NAME', 'MST_ITEM_NAME_'), ('F_TEXT_ITEM_EXPLAIN_SHORT', 'MST_ITEM_SHORTDESCRIPTION_')):
                if pre + i not in T_[t]: ob.append(i + ' missing ' + t)
        rvi = {str(x['QLfe23bu']) for x in R['nv']['F_VISION_CARD_MST']}
        for i, vc in own_vc.items():
            if not (i.startswith('776') and i.endswith('05') and len(i) == 9): ob.append(i + ' outside 776 SSSS 05')
            if i in realVc: ob.append(i + ' clashes with a game Vision Card')
            if set(vc) != R['keys']['F_VISION_CARD_MST']: ob.append(i + ' layout')
            same = [k for k in vc if k not in ('5giCMUd2', 'efb6J8AZ', 'G4L0YIB2', 'cnLF6Cz1', 'Z0EN6jSh', 'QLfe23bu')]
            if not any(all(str(p_.get(k)) == str(vc[k]) for k in same) for p_ in realVc.values()): ob.append(i + ' is not a copy of a real Vision Card (stats, rarity, growth)')
            if str(vc['QLfe23bu']) in rvi: ob.append(i + ' index clashes with a game card')
            if ('27', i) not in used_rew: ob.append(i + ' not given by an EX step')
            for t in ('F_VISION_CARD_LV_ACQUIRE_MST', 'F_VISION_CARD_EXPLAIN_MST'):
                if not any(str(x['5giCMUd2']) == i for x in E[t]): ob.append(i + ' missing ' + t + ' rows')
            for x in E['F_VISION_CARD_LV_ACQUIRE_MST']:
                own_ab = {str(r_['Ga5V42LZ']): r_ for r_ in E['F_ABILITY_MST']}
                if str(x['5giCMUd2']) == i and any(a and a not in R['ability_ids'] and a not in own_ab for a in str(x.get('1Zsh27mS') or '').split(',')): ob.append(i + ' card skill not a real ability or your copy of one')
            for t, pre in (('F_TEXT_VISION_CARD_NAME', 'MST_VISION_CARD_NAME_'), ('F_TEXT_VISION_CARD_EXPLAIN_SHORT', 'MST_VISION_CARD_EXPLAIN_SHORT_'), ('F_TEXT_VISION_CARD_EXPLAIN_LONG', 'MST_VISION_CARD_EXPLAIN_LONG_')):
                if pre + i not in T_.get(t, {}): ob.append(i + ' missing ' + t)
            art = str(vc['efb6J8AZ'])
            for n, size in (('vc_vignette_anime_%s.png', (192, 256)), ('vc_vignette_icon_s_%s.png', (192, 256)), ('vc_vignette_item_icon_%s.png', (112, 112))):
                f = pack / 'art/visioncard' / (n % art)
                try:
                    if Image.open(f).size != size: ob.append(f.name + ' size')
                except Exception: ob.append(f.name + ' missing or unreadable')
            for n in ('vc_cgg_%s.csv', 'vc_cgs_%s.csv'):
                if not (pack / 'art/visioncard' / (n % art)).exists(): ob.append((n % art) + ' missing')
        for i, m in own_ma.items():
            if not i.endswith('06'): continue
            if i in R['materia']: ob.append(i + ' clashes with a game materia')
            src = _ref['materia_rows'] if 'materia_rows' in _ref else {}
            if ('22', i) not in used_rew: ob.append(i + ' not given by an EX step (EX+3 reward)')
            for t, pre in (('F_TEXT_MATERIA_NAME', 'MST_MATERIA_NAME_'), ('F_TEXT_MATERIA_EXPLAIN_SHORT', 'MST_MATERIA_SHORTDESCRIPTION_')):
                if pre + i not in T_.get(t, {}): ob.append(i + ' missing ' + t)
        if (pack / 'art/visioncard').exists():
            try:
                c_ = Cpk((pack / 'art/cpk/vision_card_art.cpk').read_bytes()); got = {r_['FileName']: c_.extract(r_) for r_ in c_.files()}
                if got != {p_.name: p_.read_bytes() for p_ in (pack / 'art/visioncard').glob('*')}: ob.append('vision card CPK does not match the card files')
            except Exception as e_: ob.append('vision card CPK: %s' % e_)
        # encrypted client copies must decrypt back to the engine rows
        sys.path.insert(0, '/workspace/ffbe-fork/src/source/server'); from ffbe_crypto import cbc_decrypt, key16
        man_ = json.load(open(ROOT / 'research/mst_manifest_from_libgame.json'))
        for f in (pack / 'tables/client_enc').glob('*.lines'):
            t, tok = f.stem.split('__')
            try:
                rows = []
                for l in f.read_text(encoding='ascii').splitlines():
                    p_ = cbc_decrypt(key16(man_[tok]['key']), l); p_ = p_[:-p_[-1]] if 1 <= p_[-1] <= 16 else p_; rows.append(json.loads(p_))
                if rows != E[t]: ob.append(f.name + ' does not decrypt to the engine rows')
            except Exception as e_: ob.append(f.name + ' unreadable: %s' % e_)
        check(not ob, 'Own NV items valid: shard (776 SSSS 04, copy of a real NV shard), Vision Card (776 SSSS 05, copy of a real card with its skills, texts and 192x256 art), EX+3 materia (776 SSSS 06), encrypted client copies decrypt back', '; '.join(ob[:6]))
        # card act conditions (F_VISION_CARD_ABILITY_ACT_COND_MST a4hXTIm0) name the card skill they belong to: 329 of 333 real rows name one of
        # that card's own LV_ACQUIRE skills. Every id must be one of this card's own (renamed) skills, not the kit card's original ability.
        ab_ = []
        for i in own_vc:
            csk = set()
            for x in E['F_VISION_CARD_LV_ACQUIRE_MST']:
                if str(x['5giCMUd2']) == i:
                    for f_ in ('1Zsh27mS', 'i6kc1jN0'): csk |= {a.strip() for a in str(x.get(f_) or '').split(',') if a.strip() and a.strip() != '0'}
            for x in E['F_VISION_CARD_ABILITY_ACT_COND_MST']:
                if str(x['5giCMUd2']) != i: continue
                for a in [a.strip() for a in str(x.get('a4hXTIm0') or '').split(',') if a.strip() and a.strip() != '0']:
                    if a not in csk: ab_.append("%s act-cond ability %s is not one of the card's own skills (%s)" % (i, a, ', '.join(sorted(csk))))
        if own_vc: check(not ab_, "Vision Card act conditions point at the card's own (renamed) skills (%d card(s), %d act-cond row(s))" % (len(own_vc), sum(1 for x in E['F_VISION_CARD_ABILITY_ACT_COND_MST'] if str(x['5giCMUd2']) in own_vc)), '; '.join(ab_[:6]))
    art_bad = []
    for i in ids:
        need = ['unit_anime_%s.png' % i, 'unit_cgg_%s.csv' % i, 'unit_icon_%s.png' % i, 'unit_ills_%s.png' % i] + ['unit_%s_cgs_%s.csv' % (a, i) for a in ANIMS]
        miss = [n for n in need if not (pack / 'art/unit' / n).exists()]
        if miss: art_bad.append(i + ' missing ' + ', '.join(miss)); continue
        try:
            with Image.open(pack / 'art/unit' / ('unit_anime_%s.png' % i)) as im: W, H = im.size
            for n in ('unit_icon_%s.png' % i, 'unit_ills_%s.png' % i): Image.open(pack / 'art/unit' / n).verify()
        except Exception as e: art_bad.append(i + ' picture unreadable: %s' % e); continue
        groups = csv_rows((pack / 'art/unit' / ('unit_cgg_%s.csv' % i)).read_text(encoding='ascii'))
        for gi, row in enumerate(groups):
            n = int(row[1])
            if len(row) != 2 + 11 * n: art_bad.append('%s frame %d has %d fields, needs %d' % (i, gi, len(row), 2 + 11 * n)); break
            for k in range(n):
                p = [float(v) for v in row[2 + 11 * k: 13 + 11 * k]]
                x, y, w, h, page = p[6], p[7], p[8], p[9], int(p[10])
                if page != 0 or not all(math.isfinite(v) for v in p) or x < 0 or y < 0 or x + w > W or y + h > H: art_bad.append('%s frame %d part %d outside the sheet' % (i, gi, k)); break
        for a in ANIMS:
            tl = csv_rows((pack / 'art/unit' / ('unit_%s_cgs_%s.csv' % (a, i))).read_text(encoding='ascii'))
            if not tl or any(len(r) != 4 or not (0 <= int(r[0]) < len(groups)) or int(r[3]) < 1 for r in tl): art_bad.append('%s %s timeline invalid' % (i, a))
    check(not art_bad, 'Battle sprite files complete and valid (sheet, frame list, 12 animations, icon, picture)', '; '.join(art_bad[:6]))
    cpk_ok, cpk_msg = False, 'art CPK missing'
    cf = pack / 'art/cpk/vision_unit_art.cpk'
    if cf.exists():
        try:
            c = Cpk(cf.read_bytes()); got = {r['FileName']: c.extract(r) for r in c.files()}
            want = {p.name: p.read_bytes() for p in (pack / 'art/unit').glob('*')}
            cpk_ok = got == want and c.header.get('Sorted') == 0; cpk_msg = 'art CPK does not match the sprite files'
        except Exception as e: cpk_msg = 'art CPK unreadable: %s' % e
    check(cpk_ok, 'Sprite files packed in a game-style CPK (%d files, read back byte-for-byte)' % len(list((pack / 'art/unit').glob('*'))), cpk_msg)
    bfiles = list((pack / 'rules/summon/full').glob('*.json')); bok = bool(bfiles); bart = True
    for bf in bfiles:
        b = json.loads(bf.read_text()); bid = str(b.get('id'))
        rate = sum(p['rate'] for p in b.get('pool', []))
        bok &= bid.isdigit() and 7770001 <= int(bid) <= 7779999 and bid not in R['banner_ids'] and abs(rate - 1) < 1e-6 and all(p['unit_id'] in ids for p in b['pool'])
        for k, size in (('banner', (640, 160)), ('detail_banner', (640, 392))):
            f = pack / 'rules/assets/banner_art' / b['art'][k]
            try: bart &= f.exists() and Image.open(f).size == size and b['art'][k] not in R['banner_art']
            except Exception: bart = False
    check(bok, 'Summon banner file valid (ID 777xxxx, rates add up, only your units)')
    check(bart, 'Banner art present at the game\'s sizes (640x160 list, 640x392 detail)')
    # NVA forms are reached by awakening the NV (F_UNIT_CLASS_UP_MST); 0 of 1572 real banners pool one, 420 pool NV units
    nvtype = {str(u['3HriTp6B']): str(u.get('5Mgpv8hJ', '0')) for u in units}; nva_pool = []; pooled = set()
    for bf in bfiles:
        for p_ in json.loads(bf.read_text()).get('pool', []):
            pooled.add(str(p_['unit_id']))
            if nvtype.get(str(p_['unit_id'])) == '2': nva_pool.append(bf.stem + ':' + str(p_['unit_id']))
    check(not nva_pool, 'No NVA (NvType 2) in any summon pool (%d banner(s), %d pooled units)' % (len(bfiles), len(pooled)), 'NVA pooled: ' + ', '.join(nva_pool))
    roots_ = sorted({str(u['woghJa61']) for u in units}); unbannered = [r_ for r_ in roots_ if not any(str(u['woghJa61']) == r_ and str(u['3HriTp6B']) in pooled for u in units)]
    check(not unbannered, 'Every creation in the pack has its own summon banner (%d creation(s))' % len(roots_), 'no banner for: ' + ', '.join(unbannered))
    # level curves: (MaxLv, GrowthType) must have an F_UNIT_GROW_MST curve and the ExpPatternID must reach MaxLv in F_UNIT_EXP_PATTERN_MST
    CV = ROOT / 'data-cache/curves'; gp = set(); em = {}
    for l in open(CV / 'F_UNIT_GROW_MST.ndjson', encoding='utf-8'):
        if l.strip(): g_ = json.loads(l); gp.add((str(g_['aU3o2D4t']), str(g_['uk6Wh8mw'])))
    for l in open(CV / 'F_UNIT_EXP_PATTERN_MST.ndjson', encoding='utf-8'):
        if l.strip(): e_ = json.loads(l); em[str(e_['0W7g6YXS'])] = max(em.get(str(e_['0W7g6YXS']), 0), int(e_['7wV3QZ80']))
    badc = []
    for u in units:
        ml, gt, ep = str(u['aU3o2D4t']), str(u['uk6Wh8mw']), str(u['0W7g6YXS'])
        if (ml, gt) not in gp: badc.append('%s (MaxLv %s, GrowthType %s): no growth curve' % (u['3HriTp6B'], ml, gt))
        if em.get(ep, 0) < int(ml): badc.append('%s (MaxLv %s, ExpPattern %s): EXP pattern stops at Lv %d' % (u['3HriTp6B'], ml, ep, em.get(ep, 0)))
    check(not badc, 'Level curves exist for every unit: (MaxLv, GrowthType) in F_UNIT_GROW_MST, ExpPattern reaches MaxLv in F_UNIT_EXP_PATTERN_MST', '; '.join(badc))
    nvcf = pack / 'rules/nv_vision_cards.json'
    if nvcf.exists() or any(t_ in ('1', '2') for t_ in nvtype.values()):
        nb = []
        try: nvc = json.loads(nvcf.read_text())['units']
        except Exception: nvc = None; nb.append('rules/nv_vision_cards.json missing or unreadable')
        if nvc is not None:
            own_vc = {str(x['5giCMUd2']) for x in E['F_VISION_CARD_MST']}; real_vc = {str(x['5giCMUd2']) for x in R['nv']['F_VISION_CARD_MST']}
            for k, v in nvc.items():
                if nvtype.get(k) not in ('1', '2'): nb.append(k + ' is not an NV/NVA unit of this pack')
                if str(v.get('vision_card')) not in own_vc | real_vc: nb.append(k + ' card %s unknown' % v.get('vision_card'))
            for k, t_ in nvtype.items():
                if t_ == '1' and k not in nvc: nb.append(k + ' (NV) has no summon card entry')
        check(not nb, 'NV summon cards (rules/nv_vision_cards.json): every NV unit listed with a card the game knows', '; '.join(nb))
    vu = json.loads((pack / 'vision_units.json').read_text()) if (pack / 'vision_units.json').exists() else {}
    check(sorted(u['unit_id'] for u in vu.get('units', [])) == sorted(ids) and all(u.get('custom') for u in vu.get('units', [])), 'Units are marked as custom (for Era Lock / Randomizer)')
    sf = pack / 'saveforge/vision_catalog.json'
    sfj = json.loads(sf.read_text()) if sf.exists() else {}
    check(sorted(u['id'] for u in sfj.get('units', [])) == sorted(ids) and sorted(sfj.get('details', {})) == sorted(ids)
          and sorted(x['id'] for x in sfj.get('items', [])) == sorted(str(x['tL6G9egd']) for x in E['F_ITEM_MST'])
          and all((pack / 'saveforge' / rel).exists() for rel in sfj.get('icons', {}).get('units', {}).values()) and len(sfj.get('icons', {}).get('units', {})) == len(ids),
          'Save Forge catalog entries ready: units, icons%s (see saveforge-patch/)' % (', awakening item' if E['F_ITEM_MST'] else ''))
    for w in man.get('warnings', []): warns.append(w)
    try: au = asset_audit.audit(pack)
    except Exception as e: au = {'total': 0, 'shipped': 0, 'local': 0, 'registered': 0, 'missing': 1, 'missing_items': [{'group': '-', 'used_by': 'audit', 'file': '-', 'note': 'audit failed: %s' % e}], 'rows': []}
    check(au['missing'] == 0, 'Every file and reference the client looks up (pictures, sprites, game series, icons, items) is shipped or already local, and registered where the client finds it (%d checked, %d missing or invalid)' % (au['total'], au['missing']),
          'missing assets: ' + '; '.join('%s %s (%s)' % (m['group'], m['file'], m['used_by']) for m in au['missing_items']))
    (pack / 'asset_audit.json').write_text(json.dumps(au, indent=1))
    # standing rule (Dec 16, 2026): every Neo Vision form has a Leader Skill and an Overdrive, and no Brave Shift link without a Brave Shift form
    import ldod_maker
    lb_ = ldod_maker.check(pack); nvf_ = len(ldod_maker.nv_forms(rows_of(pack / 'tables/engine/F_UNIT_MST.ndjson')))
    check(not lb_, 'Neo Vision forms have a Leader Skill and an Overdrive, and no Brave Shift link (%d forms)' % nvf_, '; '.join(lb_[:6]))
    return {'ok': not errs, 'checks': checks, 'warnings': warns, 'errors': errs,
            'asset_audit': {k: au[k] for k in ('total', 'shipped', 'local', 'registered', 'missing', 'missing_items')}}

if __name__ == '__main__':
    rep = validate(sys.argv[1]); print(json.dumps(rep, indent=1)); sys.exit(0 if rep['ok'] else 1)
