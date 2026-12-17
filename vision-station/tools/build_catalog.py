#!/usr/bin/env python3
"""Build the Vision Creation Station's data (web/data/catalog.json) from the fork's real game tables.
Sources (all read-only): Elvlin data r54 packs (data-cache/tables, see SOURCES.json), Save Forge data
(catalog.json tags + unit_details.json learn lists/ability names), research/rarity_stat_presets.json.
Orders for elements/ailments come from Elvlin's own code (source/exvius/colosseum_reconstruction.py:13-14).
Equipment type numbers are named by majority vote: F_EQUIP_ITEM_MST type field vs Save Forge's item types."""
import json, collections
from pathlib import Path
ROOT = Path(__file__).resolve().parents[1]
T = ROOT / 'data-cache/tables/static'
SF = Path('/workspace/ffbe-editor/exvius_editor/data')
OUT = ROOT / 'web/data'; OUT.mkdir(parents=True, exist_ok=True)
def nd(p):
    for l in open(p, encoding='utf-8'):
        l = l.strip()
        if l: yield json.loads(l)
def texts(name, prefix):
    out = {}
    for r in nd(T / 'text_decoded' / (name + '.ndjson')):
        k = r['key']
        if k.startswith(prefix): out[k[len(prefix):]] = ((r.get('v') or [''])[0] or '').replace('<br>', ' ').strip()
    return out
def i(v):
    try: return int(str(v).split('.')[0])
    except Exception: return 0
STAT = ('em5hx4FX', 'L0MX7edB', 'o7Ynu1XP', '6tyb58Kc', 'Y9H6TWnv', 'sa8Ewx3H')
ELEMENTS = ['fire', 'ice', 'lightning', 'water', 'wind', 'earth', 'light', 'dark']
AILMENTS = ['poison', 'blind', 'sleep', 'silence', 'paralyze', 'confuse', 'disease', 'petrify']
EQUIP_ICON = {'dagger': 'ssword', 'sword': 'msword', 'great sword': 'lsword', 'katana': 'jsword', 'staff': 'wand', 'rod': 'rod',
              'bow': 'bow', 'axe': 'axe', 'hammer': 'hammer', 'spear': 'spear', 'harp': 'instrument', 'instrument': 'instrument',
              'whip': 'whip', 'throwing': 'throw', 'throwing weapon': 'throw', 'gun': 'gun', 'mace': 'mace', 'fist': 'knucle',
              'light shield': 'lshield', 'heavy shield': 'hshield', 'hat': 'cap', 'helm': 'helmet', 'clothes': 'clothes',
              'light armor': 'larmor', 'heavy armor': 'harmor', 'robe': 'robe', 'accessory': 'accessory'}

sfcat = json.load(open(SF / 'catalog.json', encoding='utf-8'))
det = json.load(open(SF / 'unit_details.json', encoding='utf-8'))
tag = {u['id']: u for u in sfcat['units']}
names = texts('F_TEXT_UNITS_NAME', 'MST_UNIT_NAME_')
lbn = texts('F_TEXT_LIMIT_BURST_NAME', 'MST_LIMITBURST_NAME_')
lbd = texts('F_TEXT_LIMIT_BURST_DES', 'MST_LIMITBURST_DESCRIPTION_')
summ = texts('F_TEXT_UNIT_SUMMON', 'MST_UNIT_EXPLAIN_SUMMON_')

# equipment type names by vote
vote = collections.defaultdict(collections.Counter)
sfeq = {e['id']: e for e in sfcat['equipment']}
for r in nd(T / 'mst_decoded/F_EQUIP_ITEM_MST.ndjson'):
    e = sfeq.get(str(r['J1YX9kmM']))
    if e and e.get('t') and e['t'] != 'other': vote[str(r['8DZGF4Nn'])][e['t']] += 1
ACC = '60'
equip_types = []
for t, c in sorted(vote.items(), key=lambda x: int(x[0])):
    nm, n = c.most_common(1)[0]
    import re; key = re.sub('([A-Z])', r' \1', nm).lower()
    equip_types.append({'id': int(t), 'key': nm, 'name': key.title(), 'votes': n, 'agree': round(n / sum(c.values()), 3), 'icon': EQUIP_ICON.get(key, '')})

units = []; lbs = {}
for r in nd(T / 'mst_decoded/F_UNIT_MST.ndjson'):
    if str(r.get('wSB84Usi')) != '1' or str(r.get('2odVXyT8')) != '0': continue
    uid = str(r['3HriTp6B']); t = tag.get(uid, {})
    st = [(str(r.get(k) or '0,0,0,0').split(',') + ['0'] * 4)[:4] for k in STAT]
    lb = str(r.get('PR2HIc71') or '')
    units.append({'id': uid, 'n': names.get(uid) or r.get('G4L0YIB2') or uid, 'r': i(r['9fW0TePj']), 'f': t.get('f', ''), 'src': t.get('src', ''),
                  'line': str(r.get('woghJa61') or uid), 'game': i(r.get('taQ69cIx')), 'ml': i(r.get('aU3o2D4t')), 'ms': i(r.get('19ykfMgL')),
                  'eq': [i(x) for x in str(r.get('yY7U9TsP') or '').split(',') if x],
                  'res': [i(x) for x in (str(r.get('hn42BL3Q') or '').split(',') + ['0'] * 8)[:8]],
                  'ail': [i(x) for x in (str(r.get('D9Nb7jgd') or '').split(',') + ['0'] * 8)[:8]],
                  'b': [i(s[0]) for s in st], 'm': [i(s[1]) for s in st], 'p': [i(s[2]) for s in st], 'lb': lb,
                  'tmr': str(r.get('9mu4boy7') or ''), 'stmr': str(r.get('C74EmZ1I') or ''), 'sum': summ.get(uid, '')})
    if lb and lb != '0': lbs[lb] = [lbn.get(lb, ''), lbd.get(lb, '')]

learn = det['learn']
need_a, need_m = set(), set()
for rows in learn.values():
    for typ, x, *_ in rows: (need_a if typ == 'a' else need_m).add(x)
abil = {k: v[:2] + [v[3] if len(v) > 3 else 0] for k, v in det['abil'].items() if k in need_a}
magic = {k: v[:2] for k, v in det['magic'].items() if k in need_m}
presets = json.load(open(ROOT / 'research/rarity_stat_presets.json'))
eqtype_by_name = {e['key']: e['id'] for e in equip_types}
equipment = [[e['id'], e['n'], eqtype_by_name.get(e.get('t'), 0), e.get('r', 0)] for e in sfcat['equipment'] if e.get('n')]
materia = [[m['id'], m['n']] for m in sfcat['materia'] if m.get('n')]
eqids = {e[0] for e in equipment}; maids = {m[0] for m in materia}
kinds = collections.Counter()
for u in units:
    for f in (u['tmr'], u['stmr']):
        if f:
            k, x = f.split(':')[:2]; kinds[(k, 'equip' if x in eqids else 'materia' if x in maids else '?')] += 1
print('TMR kind check', kinds)
cat = {'built_from': 'Elvlin exvius-offline data r54 (content-r49/r53/r54 packs) + Save Forge data; read-only',
       'elements': ELEMENTS, 'ailments': AILMENTS, 'equip_types': equip_types, 'units': units, 'lbs': lbs,
       'learn': learn, 'abil': abil, 'equipment': equipment, 'materia': materia, 'magic': magic, 'presets': presets}
json.dump(cat, open(OUT / 'catalog.json', 'w', encoding='utf-8'), ensure_ascii=False, separators=(',', ':'))
print('units', len(units), 'lbs', len(lbs), 'learn lines', len(learn), 'abil', len(abil), 'magic', len(magic))
for e in equip_types: print(e)
same = sum(1 for u in units if u['lb'] == u['id']); print('lb==unit id', same, '/', len(units))
