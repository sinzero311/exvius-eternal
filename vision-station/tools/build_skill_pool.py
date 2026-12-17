#!/usr/bin/env python3
"""Builds web/data/skillpool.json for the Vision maker's role picker, skill pool, traits, presets and categories.
Everything comes from the fork's real game data (read-only copies in data-cache/):
  F_UNIT_MST                     27GkYdEu VecIdRole, GPUkhv72 SubCategoryIdList, woghJa61 series root, 9fW0TePj rarity, 5Mgpv8hJ NvType
  F_UNIT_SUB_CATEGORY_MST        78 categories (client Ver26_jqv20D3o.dat) + F_TEXT_UNIT_SUB_CATEGORY_NAME (English names)
  F_UNIT_ROLE_MST                client role list (Ver4_HgULPb69.dat; Japanese names only, no English text table exists)
  F_UNIT_SERIES_LV_ACQUIRE_MST   how real units unlock skills: 2EusAP6T rarity needed (0 = from the start), 7wV3QZ80 level
  F_ABILITY_MST / F_MAGIC_MST    KosY4a18 1 = passive, 2 = active; 2kq0BpnD effect (process) types; Jn6BbR2P element flags; a4hXTIm0 target
  F_PROCESS_TYPE_MST / F_PROCESS_PASSIVE_TYPE_MST  the game's own effect-type labels (Japanese); English labels below are translations
     of those labels, checked against the English short description of a one-effect skill of that type.
    python3 tools/build_skill_pool.py
"""
import json, collections, statistics, re
from pathlib import Path
ROOT = Path(__file__).resolve().parents[1]; DC = ROOT / 'data-cache'; M = DC / 'tables/static/mst_decoded'; RM = DC / 'remote'
nd = lambda p: [json.loads(l) for l in open(p, encoding='utf-8') if l.strip()]
cat = json.load(open(ROOT / 'web/data/catalog.json')); CA = dict(cat['abil']); CM = dict(cat['magic'])

# ---- effect groups.  op: (group, English label translated from the game's F_PROCESS_TYPE_MST label)
G_ACT = ['damage', 'breaks', 'mitigation', 'cover', 'heals', 'buffs', 'imbues', 'ailments', 'lb', 'unlocks', 'other']
GROUP_NAMES = {'damage': 'Damage', 'breaks': 'Breaks and imperils', 'mitigation': 'Mitigation and barriers', 'cover': 'Cover, draw attacks and dodge',
  'heals': 'Healing and cures', 'buffs': 'Buffs', 'imbues': 'Element imbues', 'ailments': 'Status ailments and dispels', 'lb': 'Limit Burst and gauges',
  'unlocks': 'Ability unlocks and multi-cast', 'other': 'Other effects',
  'stats': 'Stat boosts', 'killers': 'Killers', 'equip': 'Equipment boosts', 'resist': 'Resistances', 'tlb': 'Limit Burst', 'chain': 'Ability boosts, multi-cast and chains',
  'defense': 'Counters, evasion and survival', 'recovery': 'Recovery each turn', 'start': 'Start of battle and attack changes', 'espers': 'Espers', 'explore': 'Exploration and rewards', 'tother': 'Other traits'}
G_PAS = ['stats', 'killers', 'equip', 'resist', 'tlb', 'chain', 'defense', 'recovery', 'start', 'espers', 'explore', 'tother']
ACT = {'1': ('damage', 'Damage'), '15': ('damage', 'Damage (element)'), '21': ('damage', 'Partial unmitigated damage'), '40': ('damage', 'Damage (hybrid / element)'),
  '70': ('damage', 'Partial unmitigated magic damage'), '72': ('damage', 'Damage that powers up with consecutive use'), '103': ('damage', 'Damage'), '102': ('damage', 'Damage'),
  '42': ('damage', 'Random-target damage'), '126': ('damage', 'Damage that powers up with consecutive use'), '134': ('damage', 'Jump damage'), '43': ('damage', 'Random critical damage'),
  '9': ('damage', 'Damage based on current HP'), '41': ('damage', 'Fixed damage'), '25': ('damage', 'Drain HP'), '10': ('damage', 'Drain MP'), '124': ('damage', 'Evocation-based damage'),
  '1016': ('damage', 'Morale-based damage'), '99': ('damage', 'Combo ability'),
  '24': ('breaks', 'Stat break (ATK/DEF/MAG/SPR down)'), '163': ('breaks', 'Resistance down'),
  '101': ('mitigation', 'Damage reduction'), '18': ('mitigation', 'Physical damage reduction'), '19': ('mitigation', 'Magic damage reduction'), '153': ('mitigation', 'Damage reduction vs. races (physical)'),
  '154': ('mitigation', 'Damage reduction vs. races (magic)'), '127': ('mitigation', 'HP barrier'),
  '96': ('cover', 'Cover (guard allies)'), '61': ('cover', 'Draw attacks'), '54': ('cover', 'Dodge (evade attacks)'),
  '2': ('heals', 'Restore HP'), '16': ('heals', 'Restore fixed HP'), '8': ('heals', 'Restore HP each turn'), '4': ('heals', 'Revive from KO'), '27': ('heals', 'Auto-revive'), '5': ('heals', 'Cure status ailments'),
  '111': ('heals', 'Remove stat breaks'), '64': ('heals', 'Restore HP/MP by percent'), '65': ('heals', 'Restore HP and MP'), '17': ('heals', 'Restore fixed MP'), '30': ('heals', 'Restore MP each turn'),
  '3': ('buffs', 'Stat up'), '89': ('buffs', 'Stat break resistance'), '7': ('buffs', 'Status ailment resistance up'), '120': ('buffs', 'LB damage up'), '149': ('buffs', 'Element damage up'),
  '136': ('buffs', 'Ability damage boost'), '92': ('buffs', 'Killer (physical)'), '93': ('buffs', 'Killer (magic)'),
  '95': ('imbues', 'Add element to attacks'),
  '6': ('ailments', 'Inflict status ailment'), '88': ('ailments', 'Inflict status ailment (stop)'), '60': ('ailments', 'Inflict status ailment (charm)'), '59': ('ailments', 'Dispel'), '141': ('ailments', 'Dispel'),
  '139': ('ailments', 'Damage over time'),
  '125': ('lb', 'Fill LB gauge'), '63': ('lb', 'LB fill rate up'), '32': ('lb', 'Fill evocation gauge'),
  '100': ('unlocks', 'Unlock abilities'), '98': ('unlocks', 'Unlock abilities (e.g. double limit)'), '157': ('unlocks', 'Limited-use ability'), '130': ('unlocks', 'SP ability'), '29': ('unlocks', 'Random effect'),
  '132': ('unlocks', 'Auto ability'), '160': ('unlocks', 'Area effect'), '165': ('unlocks', 'Tag attack')}
PAS = {'1': ('stats', 'Stat up (%)'), '89': ('stats', 'Stat up (fixed amount)'), '6': ('stats', 'Stat up with certain equipment'), '19': ('stats', 'ATK up when unarmed'),
  '11': ('killers', 'Killer (physical / magic)'), '95': ('killers', 'Break killer'), '75': ('killers', 'Bonus with certain equipment'),
  '69': ('equip', 'Dual wield boost'), '13': ('equip', 'Single one-handed weapon boost'), '70': ('equip', 'Two-handed weapon boost'), '99': ('equip', 'Single weapon boost'),
  '14': ('equip', 'Dual wield'), '10003': ('equip', 'Equipment HP boost'),
  '2': ('resist', 'Status ailment resistance'), '3': ('resist', 'Element resistance'), '55': ('resist', 'Stat break resistance'), '76': ('resist', 'Element resistance with certain equipment'), '42': ('resist', 'Absorb element'),
  '68': ('tlb', 'LB damage up'), '31': ('tlb', 'LB fill rate up'), '33': ('tlb', 'Fill LB gauge each turn'), '72': ('tlb', 'LB effect change'), '80': ('tlb', 'LB effect change on critical'),
  '73': ('chain', 'Ability boost'), '102': ('chain', 'Use certain abilities twice'), '53': ('chain', 'Use certain abilities twice'), '52': ('chain', 'Use white magic twice'),
  '98': ('chain', 'Chain damage limit up'), '84': ('chain', 'Chain damage up'), '85': ('chain', 'Element chain damage up'), '81': ('chain', 'Chain damage limit up'), '106': ('chain', 'Chain damage limit up (break)'),
  '77': ('chain', 'Ability MP cost down'),
  '51': ('defense', 'Survive a fatal hit'), '22': ('defense', 'Physical evasion'), '54': ('defense', 'Magic evasion'), '49': ('defense', 'Counter physical attacks'), '50': ('defense', 'Counter magic attacks'),
  '12': ('defense', 'Counter physical attacks'), '41': ('defense', 'Counter magic attacks'), '20': ('defense', 'Counter rate up'), '24': ('defense', 'Draw attacks'), '25': ('defense', 'Camouflage (less likely targeted)'),
  '8': ('defense', 'Cover (physical)'), '35': ('defense', 'Auto spell'),
  '32': ('recovery', 'Restore MP each turn'), '66': ('recovery', 'Auto ability: restore HP'), '18': ('recovery', 'Auto cure'), '9': ('recovery', 'Item lore (healing items)'),
  '56': ('start', 'Auto ability at start of battle'), '103': ('start', 'Auto ability at start of battle'), '4': ('start', 'Auto ability at low HP'), '104': ('start', 'Auto ability'), '100': ('start', 'Normal attack changes'),
  '44': ('start', 'Normal attack hits more'),
  '63': ('espers', 'Esper stat reflection up'), '21': ('espers', 'Esper damage up (EVO MAG)'), '64': ('espers', 'Evocation damage up'), '61': ('espers', 'Summoner'), '97': ('espers', 'Area effect when evoking'),
  '47': ('explore', 'Item drop rate up'), '37': ('explore', 'Gil up'), '43': ('explore', 'Encounter rate down'), '29': ('explore', 'Heal while walking'), '46': ('explore', 'Gil when stealing'), '16': ('explore', 'Steal rate up')}
ROLE_SUBCAT = ['20000001', '20000002', '20000003', '20000004', '20000005', '20000006', '20000007']
TIERS = {'low': 'Low (up to 5★ units)', 'mid': 'Mid (6★ and 7★ units)', 'high': 'High (NV units)'}

subcat = {r['SVT5aU9n']: r for r in nd(RM / 'season5-data-r40/native/mst/Ver26_jqv20D3o.dat')}
subtxt = {r['key'].rsplit('_', 1)[1]: r['v'][0] for r in nd(RM / 'season5-data-r40/static/text_decoded/F_TEXT_UNIT_SUB_CATEGORY_NAME.ndjson')}
roles_mst = nd(RM / 'quest-raid-event-data-r36/native/mst/Ver4_HgULPb69.dat')
U = [u for u in nd(M / 'F_UNIT_MST.ndjson') if u.get('wSB84Usi') == '1' and u.get('2odVXyT8') == '0']
ACQ = nd(M / 'F_UNIT_SERIES_LV_ACQUIRE_MST.ndjson')
AB = {r['Ga5V42LZ']: r for r in nd(M / 'F_ABILITY_MST.ndjson')}; MG = {r['QV1HE7Wq']: r for r in nd(M / 'F_MAGIC_MST.ndjson')}

# ---- real unit lines: roles, tier
lines = collections.defaultdict(lambda: {'roles': set(), 'subs': set(), 'vec': set(), 'maxr': 0, 'nv': False})
for u in U:
    L = lines[u['woghJa61']]; s = [x for x in (u.get('GPUkhv72') or '').split(',') if x]
    L['subs'] |= set(s); L['roles'] |= {x for x in s if x in ROLE_SUBCAT}; L['vec'] |= {x for x in (u.get('27GkYdEu') or '').split(',') if x}
    L['maxr'] = max(L['maxr'], int(u.get('9fW0TePj') or 0)); L['nv'] |= (u.get('5Mgpv8hJ') or '0') != '0'
tier_of = lambda L: 'high' if L['nv'] else ('low' if L['maxr'] <= 5 else 'mid')
learn = collections.defaultdict(list)
for r in ACQ:
    sid = r['1Zsh27mS'] and ('a', r['1Zsh27mS']) or (r['i6kc1jN0'] and ('m', r['i6kc1jN0']))
    if sid and r['woghJa61'] in lines: learn[r['woghJa61']].append((sid, int(r['2EusAP6T'] or 0), int(r['7wV3QZ80'] or 1)))

# ---- skills
def kind_of(t, i):
    if t == 'm': return 'magic' if i in CM else None
    row = AB.get(i); 
    if i not in CA or not row: return None
    return 'trait' if row.get('KosY4a18') == '1' else 'special'
def classify(t, i, kind, depth=0):
    row = (MG if t == 'm' else AB)[i]
    ops0 = [o for o in str(row.get('2kq0BpnD', '')).split('@') if o]; par0 = str(row.get('Ha9G5sCS', '')).split('@')
    # SP / limited-use wrappers (types 130, 157) name the real ability they fire as their first parameter: classify by that one
    if kind != 'trait' and depth < 3 and ops0 and all(o in ('130', '157') for o in ops0):
        inner = re.split('[,:]', par0[0])[0] if par0 else ''
        if inner in AB and inner != i:
            g, labs, el = classify('a', inner, kind, depth + 1)
            return g + ['unlocks'] if 'unlocks' not in g else g, labs + ['Limited-use ability'], el
    return classify_ops(t, i, kind)
def classify_ops(t, i, kind):
    row = (MG if t == 'm' else AB)[i]; ops0 = [o for o in str(row.get('2kq0BpnD', '')).split('@') if o]
    tgt0 = str(row.get('a4hXTIm0', '')).split('@')
    # wrapper types (SP ability, limited use, use counters) say HOW OFTEN, not WHAT: rank the real effects first
    order = sorted(range(len(ops0)), key=lambda k: (kind != 'trait' and ops0[k] in ('130', '157', '1014', '1015'), k))
    ops = [ops0[k] for k in order]; tgt = [tgt0[k] if k < len(tgt0) else tgt0[0] for k in order]; table = PAS if kind == 'trait' else ACT; labels, groups = [], []
    for k, o in enumerate(ops):
        g, lab = table.get(o, ('tother' if kind == 'trait' else 'other', 'Other effect (type %s)' % o))
        if kind != 'trait' and o == '33': g, lab = (('breaks', 'Imperil (element resistance down)') if (tgt[k] if k < len(tgt) else tgt[0]) == '1' else ('buffs', 'Element resistance up'))
        if lab not in labels: labels.append(lab)
        if g not in groups: groups.append(g)
    el = [k for k, v in enumerate(str(row.get('Jn6BbR2P', '0')).split(',')) if v == '1']
    return groups or ['tother' if kind == 'trait' else 'other'], labels, el
skills = {}
for t, src in (('a', CA), ('m', CM)):
    for i, v in src.items():
        k = kind_of(t, i)
        if not k or not v[0]: continue
        g, labs, el = classify(t, i, k)
        skills[t + i] = {'k': k, 'g': g, 'e': labs, 'el': el, 'n': 0, 'r': collections.Counter(), 'lv': collections.defaultdict(list), 'rar': collections.defaultdict(list)}
role_lines = collections.Counter(); tier_lines = collections.Counter(); rt_lines = collections.Counter()
for root, L in lines.items():
    if not learn.get(root): continue
    tr = tier_of(L); tier_lines[tr] += 1
    for ro in L['roles']: role_lines[ro] += 1; rt_lines[(ro, tr)] += 1
    seen = set()
    for (t, i), rar, lv in learn[root]:
        key = t + i
        if key not in skills or key in seen: continue
        seen.add(key); s = skills[key]; s['n'] += 1; s['lv'][tr].append(lv); s['rar'][tr].append(rar)
        for ro in L['roles']: s['r'][ro] += 1; s['r'][(ro, tr)] += 1
total_lines = sum(tier_lines.values())
out_sk = []
for key, s in skills.items():
    base = (s['n'] + 0.5) / (total_lines + 1)
    fit = [round(((s['r'][ro] + 0.05) / (role_lines[ro] + 1)) / base, 2) for ro in ROLE_SUBCAT]   # lift: how much more often real units of the role learn it
    lv = {tr: int(statistics.median(v)) for tr, v in s['lv'].items()}; rar = {tr: int(statistics.median(v)) for tr, v in s['rar'].items()}
    out_sk.append([key, s['k'], s['g'], s['e'], s['el'], s['n'], fit, lv, rar])
# ---- role-fit per effect group (for "role first" ordering of groups)
gfit = {}
for ro in ROLE_SUBCAT:
    c_ro, c_all = collections.Counter(), collections.Counter()
    for key, s in skills.items():
        for g in s['g']: c_ro[g] += s['r'][ro]; c_all[g] += s['n']
    tr, ta = sum(c_ro.values()) or 1, sum(c_all.values()) or 1
    gfit[ro] = {g: round((c_ro[g] / tr) / ((c_all[g] / ta) or 1e-9), 2) for g in c_all if c_all[g]}
# ---- presets: the skills real units of each role + tier learn most often
presets = {}
for ro in ROLE_SUBCAT:
    for tr in TIERS:
        roots = [root for root, L in lines.items() if ro in L['roles'] and tier_of(L) == tr and learn.get(root)]
        if not roots: continue
        counts = {k: [] for k in ('magic', 'special', 'trait')}
        for root in roots:
            c = collections.Counter(skills[t + i]['k'] for (t, i), _, _ in learn[root] if t + i in skills)
            for k in counts: counts[k].append(c.get(k, 0))
        med = {k: int(statistics.median(v)) for k, v in counts.items()}
        ranked = []
        for key, s in skills.items():
            share = s['r'][(ro, tr)] / len(roots)
            if share > 0: ranked.append([key, round(share, 3)])
        ranked.sort(key=lambda x: -x[1])
        by_kind = {k: [x for x in ranked if skills[x[0]]['k'] == k][:160] for k in counts}
        presets[ro + ':' + tr] = {'units': len(roots), 'median_counts': med, 'ranked': by_kind}
# ---- role ids (VecIdRole) that go with each role category, by real co-occurrence
co = collections.defaultdict(collections.Counter)
for L in lines.values():
    for ro in L['roles']:
        for v in L['vec']: co[ro][v] += 1
role_vec = {ro: co[ro].most_common(1)[0][0] for ro in ROLE_SUBCAT}
ROLE_JA_EN = {'1': 'Physical attack', '2': 'Magic attack', '3': 'Physical defense', '4': 'Magic defense', '5': 'Recovery', '6': 'Support', '7': 'Obstruction (debuffs)', '8': 'All-round',
              '9': 'EXP', '10': 'Sale', '11': 'Fusion', '12': 'Potential', '13': 'Limit release', '14': 'Level cap break', '15': 'Level cap break release'}
use = collections.Counter(s for L in lines.values() for s in L['subs'])
def cat_group(i):
    return {'1': 'Element', '2': 'Role', '3': 'Series', '4': 'Group and event', '9': 'Clash of Wills'}.get(i[0], 'Other')
cats = [{'id': i, 'name': subtxt.get(i, '#' + i), 'group': cat_group(i), 'order': int(r.get('Z0EN6jSh') or i), 'units': use.get(i, 0)} for i, r in subcat.items()]
cats.sort(key=lambda c: (['Element', 'Role', 'Series', 'Group and event', 'Clash of Wills', 'Other'].index(c['group']), c['order']))
# The one category the Vision maker adds itself ("Player Created"), put on every created unit. NOT a game row: the pack carries its own
# F_UNIT_SUB_CATEGORY_MST row + F_TEXT_UNIT_SUB_CATEGORY_NAME line. Id 770800001 is inside the Vision 77x block (ID_RANGES.md), 9 digits so the
# loader's 77-row filter handles it, and above every real id (real ids are 10000001-90000010; the game reads SVT5aU9n as a 32-bit int).
PLAYER_CAT = {'id': '770800001', 'name': 'Player Created', 'group': 'Made in the Vision maker', 'order': 770800001, 'units': 0, 'custom': True}
assert PLAYER_CAT['id'] not in subcat and int(PLAYER_CAT['id']) < 2**31 - 1
no_name = [{'id': i, 'units': n} for i, n in sorted(use.items()) if i not in subcat]   # ids real units carry that the game's table has no row/name for (not offered: nothing to show)
maxlv = {k: int(v['max_level']) for k, v in dict(cat['presets'])['tiers'].items()}
out = {'built_from': 'exvius-offline v0.2.11 data r54 (data-cache copies): F_UNIT_MST, F_UNIT_SERIES_LV_ACQUIRE_MST, F_ABILITY_MST, F_MAGIC_MST, '
       'F_UNIT_SUB_CATEGORY_MST (client Ver26_jqv20D3o.dat) + F_TEXT_UNIT_SUB_CATEGORY_NAME, F_UNIT_ROLE_MST (client Ver4_HgULPb69.dat), F_PROCESS_TYPE_MST, F_PROCESS_PASSIVE_TYPE_MST',
       'label_note': 'Effect labels are English translations of the game\'s own F_PROCESS_TYPE_MST / F_PROCESS_PASSIVE_TYPE_MST labels.',
       'roles': [{'id': ro, 'name': subtxt[ro], 'units': role_lines[ro], 'vec_role': role_vec[ro], 'group_fit': gfit[ro]} for ro in ROLE_SUBCAT],
       'unit_roles': [{'id': r['eQn7H9wJ'], 'ja': r['G4L0YIB2'], 'en': ROLE_JA_EN.get(r['eQn7H9wJ'], ''), 'icon': r['fRoJpV53']} for r in roles_mst],
       'tiers': TIERS, 'tier_units': dict(tier_lines), 'groups': GROUP_NAMES, 'active_groups': G_ACT, 'trait_groups': G_PAS,
       'elements': ['Fire', 'Ice', 'Lightning', 'Water', 'Wind', 'Earth', 'Light', 'Dark'],
       'unit_cats': {u['3HriTp6B']: [u.get('GPUkhv72') or '', u.get('27GkYdEu') or '', u.get('5VtY0SIU') or '0,0,0,0'] for u in U if u.get('GPUkhv72') or u.get('27GkYdEu')},
       'skills': out_sk, 'presets': presets, 'categories': cats, 'player_category': PLAYER_CAT, 'categories_without_name': no_name, 'max_level': maxlv, 'lines': total_lines}

# ==== build rules (fixes 3-5): magic affinity, rarity floors, trait values vs real units of the same rarity ====
def stats_of(u): return [int(str(u[k]).split(',')[1]) for k in ('em5hx4FX', 'L0MX7edB', 'o7Ynu1XP', '6tyb58Kc', 'Y9H6TWnv', 'sa8Ewx3H')]
rkey = lambda u: 'NV' if (u.get('5Mgpv8hJ') or '0') != '0' else str(u.get('9fW0TePj'))
def tvals(row):
    pct, flat, evo = [0] * 7, [0] * 6, 0
    for op, par in zip(str(row.get('2kq0BpnD', '')).split('@'), str(row.get('Ha9G5sCS', '')).split('@')):
        q = [int(x) if x.lstrip('-').isdigit() else 0 for x in par.split(',')]
        if op == '1': pct = [a + b for a, b in zip(pct, q + [0] * 7)]
        if op == '89': flat = [a + b for a, b in zip(flat, q + [0] * 6)]
        if op == '21': evo += q[0] if q else 0
    return pct[:6], flat, evo
byroot = collections.defaultdict(list)
for u in U: byroot[u['woghJa61']].append(u)
min_rar = {}; aff = collections.defaultdict(lambda: [[] for _ in range(4)]); totals = collections.defaultdict(lambda: collections.defaultdict(list))
mag_ok = [0, 0]; evo_units = []
for root, rows in byroot.items():
    L = learn.get(root, [])
    for u in rows:
        rr = int(u['9fW0TePj']); k = rkey(u); ml = [int(x) for x in u['5VtY0SIU'].split(',')]
        for i in range(4): aff[k][i].append(ml[i])
        pct, flat, evo, nt = [0] * 6, [0] * 6, 0, 0
        for (t, i), rq, lv in L:
            if rq and rq > rr: continue
            min_rar[t + i] = min(min_rar.get(t + i, 9), rr)
            if t == 'm' and i in MG:
                m = MG[i]; mag_ok[0] += 1; mag_ok[1] += ml[int(m['6X0fxsdw']) - 1] >= int(m['52KBR9qV'])
            if t == 'a' and i in AB and AB[i].get('KosY4a18') == '1':
                a, b, c = tvals(AB[i]); pct = [x + y for x, y in zip(pct, a)]; flat = [x + y for x, y in zip(flat, b)]; evo += c; nt += 1
        st = stats_of(u); vec = set((u.get('27GkYdEu') or '').split(','))
        totals[k]['pct'].append(max(pct)); totals[k]['flat'].append(max(flat)); totals[k]['evo'].append(evo); totals[k]['traits'].append(nt)
        if evo: evo_units.append((st[4] >= st[2]) or bool(set((u.get('GPUkhv72') or '').split(',')) & {'20000002', '20000005'}))
# Save Forge's per-unit kits (catalog.learn, from unit_details.json) also list skills real units get outside F_UNIT_SERIES_LV_ACQUIRE_MST
cat_rar = collections.defaultdict(set)
for cu in cat['units']: cat_rar[cu['line']].add(7 if not str(cu['r']).isdigit() else int(cu['r']))
for line, ents in cat['learn'].items():
    rs = sorted(cat_rar.get(line, []))
    for e in ents:
        ok = [x for x in rs if not e[3] or x >= e[3]]
        if ok: min_rar[e[0] + str(e[1])] = min(min_rar.get(e[0] + str(e[1]), 9), ok[0])
qq = lambda v, p: sorted(v)[int(p * (len(v) - 1))]
limits = {k: {m: {'p50': qq(v, .5), 'p95': qq(v, .95), 'max': max(v), 'max_if_any': max([x for x in v if x] or [0])} for m, v in d.items()} for k, d in totals.items()}
aff_caps = {k: {'max': [max(v) for v in a], 'p95': [qq(v, .95) for v in a]} for k, a in aff.items()}
for row in out_sk:
    key = row[0]; row.append(min_rar.get(key, 0))                                   # [9] lowest real unit rarity that has it (0 = no real unit learns it)
    if key[0] == 'm' and key[1:] in MG: m = MG[key[1:]]; row.append([int(m['6X0fxsdw']), int(m['52KBR9qV'])])   # [10] [school 1-4, spell level]
    elif row[1] == 'trait':
        a, b, c = tvals(AB[key[1:]]); row.append({'pct': a, 'flat': b, 'evo': c} if (any(a) or any(b) or c) else None)
    else: row.append(None)
TMR = collections.defaultdict(list)
for u in U:
    for fld, ch in (('9mu4boy7', 't'), ('C74EmZ1I', 's')):
        v = u.get(fld) or ''
        if v:
            kind, iid = v.split(':')[:2]
            for ro in [x for x in (u.get('GPUkhv72') or '').split(',') if x in ROLE_SUBCAT] or ['any']: TMR[ch + ':' + ro].append(kind + ':' + iid)
out['rules'] = {
  'magic': {'source': 'F_MAGIC_MST 6X0fxsdw = school (MagicMst::getMagicType: 1 white, 2 black, 3 green, 4 blue), 52KBR9qV = spell level (Fire 1, Fira 3, Firaga 6, Flare 7, Ultima 8); '
            'F_UNIT_MST 5VtY0SIU = MagicLevel per school in that order (UnitMst::getMagicLevel). Real units: unit level >= spell level on %d of %d learned spells.' % (mag_ok[1], mag_ok[0]),
            'aff_caps': aff_caps, 'schools': ['White', 'Black', 'Green', 'Blue']},
  'rarity': {'source': 'Lowest real unit rarity that learns each skill (F_UNIT_SERIES_LV_ACQUIRE_MST joined with F_UNIT_MST rarity).'},
  'traits': {'source': 'Per real unit at each rarity: sum of its passive stat-up %% (process 1), flat stat-up (89) and esper damage up / EVO MAG (21).', 'limits': limits,
             'evo_rule': 'Creator rule (asked for by sinzero311, stricter than the game): EVO MAG / esper stat boosts only on a magic or esper user: MAG >= ATK, a Mage or Healer category, or an evocation skill. In the game data %d of %d real units with EVO MAG (series-level unlocks) meet the stat/category part.' % (sum(evo_units), len(evo_units))},
}
out['tmrs'] = {k: sorted(set(v)) for k, v in TMR.items()}
(ROOT / 'web/data/skillpool.json').write_text(json.dumps(out, separators=(',', ':'), ensure_ascii=False))
kc = collections.Counter(s[1] for s in out_sk)
print('skills', len(out_sk), dict(kc), 'lines', total_lines, dict(tier_lines))
print('roles', [(r['name'], r['units'], r['vec_role']) for r in out['roles']])
print('categories', len(cats), 'presets', len(presets))
for k in ('special', 'magic', 'trait'):
    print(k, collections.Counter(g for s in out_sk if s[1] == k for g in s[2][:1]).most_common())
print('rules', out['rules']['magic']['source'][-80:], out['rules']['traits']['evo_rule'][-40:]); print('limits7', limits.get('7')); print('aff', aff_caps.get('5'), aff_caps.get('7'))
print('size', (ROOT / 'web/data/skillpool.json').stat().st_size)
