#!/usr/bin/env python3
"""Vision Forge Boss maker (command line).

Turns a boss spec (pd-units/<boss>/boss.json) and an events spec (events.json) into a Vision Pack FRAGMENT
holding a new enemy, its quests and its event tiles, built only by copying real game rows and changing ids,
names and numbers.  Every template is named in the spec and in the fragment's provenance file.

  python3 tools/boss_maker.py pd-units/pete/boss.json [--out exports-boss]

What it writes (exports-boss/<stamp>/vision-pack/ and exports-boss/"<Boss> Boss Pack.zip"):
  tables/engine + tables/client  F_AREA_MST F_DUNGEON_MST F_MISSION_MST F_CHALLENGE_MST F_AI_MST
                                 F_MONSTER_SKILL_SET_MST F_MONSTER_DICTIONARY_MST          (client JSON lines)
  text/ + text/client            names for the area, dungeon, quests, challenges, enemy, skills, bestiary
  rules/vision_encounters.json   ready battle bundles, same format as rules/event_encounters.json
  rules/vision_event_archive.json  event list entries, same format as rules/event_archive.json
  rules/vision_event_art.json    event tile entries, same format as rules/event_art.json
  rules/vision_battle_index/     the server-side rows (phases, lottery, groups, monster, parts, skills) as JSON lines
  art/monster/ + art/cpk/vision_monster_art.cpk   the enemy sprite files (game monster format)
  native/en/sd/area/vision_event_<area>.png       640x240 event tiles
It is a FRAGMENT: the loader keeps one pack.zip, so this must be merged into the combined Vision Pack, not installed alone.
"""
import json, os, sys, copy, shutil, zipfile, datetime, hashlib
VF = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SRV = '/workspace/ffbe-fork/src/source/server'
TAB = os.path.join(VF, 'boss-work', 'tables')
sys.path.insert(0, SRV); sys.path.insert(0, os.path.join(VF, 'tools'))
import battle_content as bc
from cpk_write import build_cpk

TEXT_TOKENS = {  # client text token per text table (read from the installed client's Ver*_<token>.dat names)
    'F_TEXT_AREA_NAME': '4qiOcmtJ', 'F_TEXT_DUNGEON_NAME': 'AyVqkz2B', 'F_TEXT_MISSION': 'pa6vblsG',
    'F_TEXT_MONSTER_NAME': '0xkPiwVI', 'F_TEXT_MONSTER_SKILL_NAME': 'F1z92dkt', 'F_TEXT_CHALLENGE_NAME': '4bQbA2FH',
    'F_TEXT_MONSTER_DICTIONARY_NAME': 'F1VQsGpG', 'F_TEXT_MONSTER_DIC_EXPLAIN_SHORT': 'zf7USTwU', 'F_TEXT_MONSTER_DIC_EXPLAIN_LONG': 'xe6RH45K'}
CLIENT_TABLES = ['F_AREA_MST', 'F_DUNGEON_MST', 'F_MISSION_MST', 'F_CHALLENGE_MST', 'F_AI_MST', 'F_MONSTER_SKILL_SET_MST', 'F_MONSTER_DICTIONARY_MST']

def nd(name):
    with open(os.path.join(TAB, name + '.ndjson'), encoding='utf-8') as fh:
        return [json.loads(l) for l in fh if l.strip()]
def one(rows, key, val):
    m = [r for r in rows if str(r.get(key)) == str(val)]
    if len(m) != 1: raise SystemExit('expected one row %s=%s, found %d' % (key, val, len(m)))
    return copy.deepcopy(m[0])
def j(o): return json.dumps(o, ensure_ascii=False, separators=(',', ':'))

class MemSource(bc.Source):
    """The real battle index plus our rows (ours are listed first-wins-free: ids never overlap, checked by validate_boss.py)."""
    def __init__(self, extra):
        self.base = bc.IndexSource(); self.extra = extra
    def load(self, table):
        return self.base.load(table) + self.extra.get(table, [])

def boss_rows(spec):
    idx = bc.IndexSource()
    parts = idx.load('F_MONSTER_PARTS_MST'); mons = idx.load('F_MONSTER_MST')
    skills = idx.load('F_MONSTER_SKILL_MST'); sets = nd('F_MONSTER_SKILL_SET_MST'); ai = nd('F_AI_MST')
    kt = spec['kit_template']['part']; ids = spec['ids']; name = spec['name']; did = ids['dictionary']
    tpl_part = one(parts, 'xqartN26', kt)
    ai_id = str(ids['parts_base']); set_id = str(ids['skills_base'])
    out = {'F_MONSTER_PARTS_MST': [], 'F_MONSTER_MST': [], 'F_MONSTER_SKILL_MST': [], 'F_AI_MST': [],
           'F_MONSTER_SKILL_SET_MST': [], 'texts': {}, 'tier_parts': {}, 'notes': []}
    # skills: copy the template kit in slot order, new ids and names
    tset = one(sets, 'A5x02C6a', kt); slots = [s for s in tset['7qxLC5hP'].split(',') if s]
    new_ids = []
    for s in spec['skills']:
        assert slots[s['slot'] - 1] == s['from'], ('skill slot mismatch', s)
        row = one(skills, '6E5u1xrs', s['from']); nid = str(ids['skills_base'] + s['slot'])
        row['6E5u1xrs'] = nid
        if 'G4L0YIB2' in row: row['G4L0YIB2'] = s['name']
        out['F_MONSTER_SKILL_MST'].append(row); new_ids.append(nid)
        out['texts'].setdefault('F_TEXT_MONSTER_SKILL_NAME', []).append(('MST_MONSTER_SKILL_NAME_' + nid, s['name']))
    pad = tset['7qxLC5hP'].count(',') + 1 - len(new_ids)
    srow = copy.deepcopy(tset); srow['A5x02C6a'] = set_id; srow['G4L0YIB2'] = name; srow['7qxLC5hP'] = ','.join(new_ids + [''] * pad)
    out['F_MONSTER_SKILL_SET_MST'].append(srow)
    # AI: the template's own rules, copied whole (rules point at skill SLOTS, so the copy fires our skills)
    arows = [copy.deepcopy(r) for r in ai if r['8a6gAwN9'] == kt]
    for r in arows: r['8a6gAwN9'] = ai_id; r['WhQL5ev9'] = name
    out['F_AI_MST'] = arows
    # tiers: numbers from the boss of each real tier-template quest
    for t, mid in zip(spec['tiers'], spec['tier_template']['missions']):
        b = bc.derive_mission(int(mid), idx)
        big = max(b['bV34YIJQ'], key=lambda p: int(p.get('fh31sk7B') or 0))
        pid = str(ids['parts_base'] + t['n'] * 10)
        row = copy.deepcopy(tpl_part)
        row['xqartN26'] = pid; row['G4L0YIB2'] = name; row['6Yc4RkdM'] = '1'
        for f in spec['tier_template']['copied_fields']:
            if f in big and f in row: row[f] = big[f]
        row['8a6gAwN9'] = ai_id; row['A5x02C6a'] = set_id
        if row.get('e56NZY42') not in (None, '', '0'): row['e56NZY42'] = '0'; out['notes'].append('break id cleared (no break rows shipped)')
        dsrc = one(parts, 'xqartN26', spec['drops_from']['part'])
        row[spec['drops_from']['field']] = dsrc[spec['drops_from']['field']]
        out['F_MONSTER_PARTS_MST'].append(row)
        out['F_MONSTER_MST'].append({'xqartN26': pid, 'G4L0YIB2': name, 'V9j8wJcC': did})
        out['texts'].setdefault('F_TEXT_MONSTER_NAME', []).append(('MST_MONSTER_NAME_' + pid, name))
        out['tier_parts'][t['n']] = {'part': pid, 'code': t['code'], 'from_part': big['xqartN26'], 'from_mission': mid,
                                     'hp': row['fh31sk7B'], 'level': row.get('7wV3QZ80'), 'actions': row.get('4Y2DGP7m')}
    # bestiary entry
    dic = nd('F_MONSTER_DICTIONARY_MST'); drow = one(dic, 'V9j8wJcC', spec['dictionary_template'])
    drow['V9j8wJcC'] = did; drow['G4L0YIB2'] = name
    nums = [int(r.get('Z0EN6jSh') or 0) for r in dic]; drow['Z0EN6jSh'] = str(max(nums) + 1)
    out['F_MONSTER_DICTIONARY_MST'] = [drow]
    out['texts']['F_TEXT_MONSTER_DICTIONARY_NAME'] = [('MST_MONSTERDICTIONARY_NAME_' + did, name)]
    out['texts']['F_TEXT_MONSTER_DIC_EXPLAIN_SHORT'] = [('MST_MONSTERDICTIONARY_SHORTDESCRIPTION_' + did, spec['texts']['dictionary_short'])]
    out['texts']['F_TEXT_MONSTER_DIC_EXPLAIN_LONG'] = [('MST_MONSTERDICTIONARY_LONGDESCRIPTION_' + did, spec['texts']['dictionary_long'])]
    return out

def event_rows(spec, ev, boss):
    idx = bc.IndexSource(); phases = idx.load('F_MISSION_PHASE_MST')
    groups = idx.load('F_BATTLE_GROUP_MST')
    E = 773600000 + ev['event_no'] * 1000
    area, dung = str(E), str(E + 100)
    areas, dungs, mis, ch = nd('F_AREA_MST'), nd('F_DUNGEON_MST'), nd('F_MISSION_MST'), nd('F_CHALLENGE_MST')
    cnames = {}
    for l in open(os.path.join(TAB, 'challenge_names_client.txt'), encoding='utf-8'):
        p = l.rstrip('\n').split('^')
        if len(p) >= 2: cnames[p[0]] = p[1]
    out = {k: [] for k in ('F_AREA_MST', 'F_DUNGEON_MST', 'F_MISSION_MST', 'F_CHALLENGE_MST', 'F_MISSION_PHASE_MST', 'F_BATTLE_LOTTERY_MST', 'F_BATTLE_GROUP_MST', 'F_MISSION_MST_IDX')}
    texts = {'F_TEXT_AREA_NAME': [('MST_AREA_NAME_' + area, ev['name'])], 'F_TEXT_DUNGEON_NAME': [('MST_DUNGEONS_NAME_' + dung, ev['name'])],
             'F_TEXT_MISSION': [], 'F_TEXT_CHALLENGE_NAME': []}
    first = str(E + 101)
    a = one(areas, 'uv60hgDW', ev['template']['area']); a['uv60hgDW'] = area; a['G4L0YIB2'] = ev['name']; a['0HUPxDf1'] = first; a['juA0Z4m7'] = '0'
    d = one(dungs, 'U9iHsau3', ev['template']['dungeon']); d['U9iHsau3'] = dung; d['uv60hgDW'] = area; d['G4L0YIB2'] = ev['name']; d['juA0Z4m7'] = '0'
    out['F_AREA_MST'].append(a); out['F_DUNGEON_MST'].append(d)
    slot_tpl = one(groups, '2fY1IomW', spec['boss_group_template'])
    for m in ev['missions']:
        mid = str(E + 100 + m['n'])
        row = one(mis, 'qo3PECw6', m['template_mission'])
        row.update({'qo3PECw6': mid, 'G4L0YIB2': m['name'], 'Z0EN6jSh': str(m['n']), 'uv60hgDW': area, 'U9iHsau3': dung,
                    'juA0Z4m7': '0', 'dIPkNn61': ''})
        if 'JPW8Vs40' in row: row['JPW8Vs40'] = ''
        tphases = sorted((p for p in phases if p['qo3PECw6'] == (m.get('phase_template') or m['template_mission'])), key=lambda p: int(p['6v7y3QcJ']))
        bossph = sorted((p for p in phases if p['qo3PECw6'] == m['template_mission']), key=lambda p: int(p['6v7y3QcJ']))[-1]
        for w, wave in enumerate(m['waves'], 1):
            if 'real_wave' in wave:
                ph = copy.deepcopy(tphases[wave['real_wave'] - 1])
            else:
                ph = copy.deepcopy(bossph)
                lot, grp = str(E + 400 + m['n'] * 10 + w), str(E + 300 + m['n'] * 10 + w)
                ph['6uIYE15X'] = lot
                ph['V2mCH5UR'] = ''  # Homecoming's boss wave carries a scene id here; Mad Ogre's own boss wave has it empty
                out['F_BATTLE_LOTTERY_MST'].append({'c2gnh6Jd': lot, 'ixDq7yJ8': '100', '2fY1IomW': grp})
                g = copy.deepcopy(slot_tpl); g['2fY1IomW'] = grp; g['xqartN26'] = boss['tier_parts'][wave['boss_tier']]['part']; g['Z0EN6jSh'] = '1'
                out['F_BATTLE_GROUP_MST'].append(g)
            ph['qo3PECw6'] = mid; ph['6v7y3QcJ'] = str(w)
            if ev.get('battle_bg'): ph['DYTx1Is3'] = ev['battle_bg']
            if '2fY1IomW' in ph: ph.pop('2fY1IomW')
            out['F_MISSION_PHASE_MST'].append(ph)
        if ev.get('battle_bg'): row['DYTx1Is3'] = ev['battle_bg']
        else: row['DYTx1Is3'] = out['F_MISSION_PHASE_MST'][-1]['DYTx1Is3']
        out['F_MISSION_MST'].append(row); out['F_MISSION_MST_IDX'].append({'qo3PECw6': mid, 'U9iHsau3': area})
        texts['F_TEXT_MISSION'].append(('MST_MISSION_NAME_' + mid, m['name']))
        for c, crow in enumerate(sorted((r for r in ch if r['qo3PECw6'] == (m.get('challenge_template') or m['template_mission'])), key=lambda r: r['V36ygRYs'])):
            old = crow['V36ygRYs']; cid = str(E + 200 + m['n'] * 10 + c)
            crow.update({'qo3PECw6': mid, 'V36ygRYs': cid, '6uvHX2JG': m['name']})
            for src, sw in spec_events['reward_swaps'].items():
                if crow['dX6cor8j'].startswith(src + ':'): crow['dX6cor8j'] = '%s:%d' % (sw['to'], sw['count'])
            en = cnames.get('MST_CHALLENGE_NAME_' + old)
            if not en: raise SystemExit('no English challenge name for ' + old)
            crow['G4L0YIB2'] = en
            out['F_CHALLENGE_MST'].append(crow); texts['F_TEXT_CHALLENGE_NAME'].append(('MST_CHALLENGE_NAME_' + cid, en))
    meta = {'area': area, 'dungeon': dung, 'missions': [r['qo3PECw6'] for r in out['F_MISSION_MST']], 'name': ev['name']}
    return out, texts, meta

def tile(ev, bossfig, bg_path, font, dst):
    from PIL import Image, ImageDraw, ImageFont, ImageOps, ImageFilter
    bg = Image.open(bg_path).convert('RGB'); W, H = 640, 240
    k = W / bg.width; bg = bg.resize((W, round(bg.height * k)), Image.LANCZOS)
    top = (bg.height - H) // 2 + (0 if ev['event_no'] == 1 else -20); top = max(0, min(top, bg.height - H))
    im = ImageOps.grayscale(bg.crop((0, top, W, top + H))).convert('RGBA')
    fig = Image.open(bossfig).convert('RGBA'); fk = 300 / fig.height; fig = fig.resize((round(fig.width * fk), 300), Image.LANCZOS)
    side = ev.get('tile_side') or ('right' if ev['event_no'] == 1 else 'left')  # tile fig (src/pete_tile_fig.png) faces right
    if side == 'right': fig = ImageOps.mirror(fig)  # on the right, face left into the tile
    x = W - fig.width - 10 if side == 'right' else 10
    im.alpha_composite(fig, (x, 4))
    shade = Image.new('RGBA', (W, H), (0, 0, 0, 0)); d = ImageDraw.Draw(shade)
    d.rectangle((0, 150, W, H), fill=(0, 0, 0, 150)); im.alpha_composite(shade.filter(ImageFilter.GaussianBlur(6)))
    d = ImageDraw.Draw(im); size = 44
    while size > 20 and ImageDraw.Draw(im).textlength(ev['tile_title'], font=ImageFont.truetype(font, size)) > W - 44 - 6: size -= 2
    f1 = ImageFont.truetype(font, size); f2 = ImageFont.truetype(font, 20)
    tx = 22 if side == 'right' else W - 22 - d.textlength(ev['tile_title'], font=f1)
    d.text((tx, 160), ev['tile_title'], font=f1, fill=(255, 255, 255), stroke_width=3, stroke_fill=(0, 0, 0))
    sx = 24 if side == 'right' else W - 24 - d.textlength(ev['tile_sub'], font=f2)
    d.text((sx, 208), ev['tile_sub'], font=f2, fill=(225, 225, 225), stroke_width=2, stroke_fill=(0, 0, 0))
    im.convert('RGB').save(dst, optimize=True)

def main():
    global spec_events
    spec_path = sys.argv[1]; outroot = os.path.join(VF, 'exports-boss')
    if '--out' in sys.argv: outroot = sys.argv[sys.argv.index('--out') + 1]
    root = os.path.dirname(os.path.abspath(spec_path)); spec = json.load(open(spec_path))
    spec_events = json.load(open(os.path.join(root, 'events.json')))
    spec['boss_group_template'] = spec.get('boss_group_template', '855070504')
    spec_events['boss_group_template'] = spec['boss_group_template']; spec_events['reward_swaps'] = spec_events['reward_swaps']
    boss = boss_rows(spec)
    rows = {k: list(boss.get(k, [])) for k in ('F_MONSTER_PARTS_MST', 'F_MONSTER_MST', 'F_MONSTER_SKILL_MST', 'F_AI_MST', 'F_MONSTER_SKILL_SET_MST', 'F_MONSTER_DICTIONARY_MST')}
    texts = {k: list(v) for k, v in boss['texts'].items()}
    evmeta = []
    for ev in spec_events['events']:
        eo, et, meta = event_rows(dict(spec_events), ev, boss)
        for k, v in eo.items(): rows.setdefault(k, []).extend(v)
        for k, v in et.items(): texts.setdefault(k, []).extend(v)
        evmeta.append((ev, meta))
    # battle bundles through the server's own derivation code
    src = MemSource({'F_MISSION_PHASE_MST': rows['F_MISSION_PHASE_MST'], 'F_BATTLE_LOTTERY_MST': rows['F_BATTLE_LOTTERY_MST'],
                     'F_BATTLE_GROUP_MST': rows['F_BATTLE_GROUP_MST'], 'F_MONSTER_MST': rows['F_MONSTER_MST'],
                     'F_MONSTER_PARTS_MST': rows['F_MONSTER_PARTS_MST'], 'F_MONSTER_SKILL_SET_MST': rows['F_MONSTER_SKILL_SET_MST'],
                     'F_MONSTER_SKILL_MST': rows['F_MONSTER_SKILL_MST'], 'F_MISSION_MST': rows['F_MISSION_MST_IDX']})
    enc = {'version': 1, 'provenance': 'Vision Forge Boss maker (sinzero311). Rows copied from real game rows with new ids; see provenance.json.', 'missions': {}, 'local_monster_names': {}}
    for mrow in rows['F_MISSION_MST']:
        mid = mrow['qo3PECw6']; b = bc.derive_mission(int(mid), src)
        b['1IfDqR4n'] = [mrow]
        tiers = [t for t in boss['tier_parts'].values() if t['part'] in {p['xqartN26'] for p in b['bV34YIJQ']}]
        enc['missions'][mid] = {'bundle': b, 'source_page': None, 'identity_source': 'Vision Forge Boss maker',
                                'provenance': 'Vision boss quest. Kit and AI copied from %s; numbers from %s.' % (spec['kit_template']['name'], spec['tier_template']['name']),
                                'enemies': [{'enemy': spec['name'], 'dictionary': spec['ids']['dictionary'], 'own_original_ai': str(spec['ids']['parts_base']),
                                             'published_stats': {'level': int(t['level']), 'hp': int(t['hp'])}} for t in tiers]}
    for t in boss['tier_parts'].values(): enc['local_monster_names'][t['part']] = spec['name']
    stamp = datetime.datetime.now().strftime('%Y-%m-%d_%H%M%S')
    pack = os.path.join(outroot, stamp, 'vision-pack')
    def w(rel, data, mode='w'):
        p = os.path.join(pack, rel); os.makedirs(os.path.dirname(p), exist_ok=True)
        if isinstance(data, bytes): open(p, 'wb').write(data)
        else: open(p, 'w', encoding='utf-8').write(data)
    for t in CLIENT_TABLES:
        body = ''.join(j(r) + '\n' for r in rows[t])
        w('tables/engine/%s.ndjson' % t, body); w('tables/client/%s.rows.json' % t, body)
    for t, kv in texts.items():
        w('text/%s.ndjson' % t, ''.join(j({'key': k, 'v': [v, v]}) + '\n' for k, v in kv))
        w('text/client/%s__%s.txt' % (t, TEXT_TOKENS[t]), ''.join('%s^%s^%s\n' % (k, v, v) for k, v in kv))
    for t in ('F_MISSION_PHASE_MST', 'F_BATTLE_LOTTERY_MST', 'F_BATTLE_GROUP_MST', 'F_MONSTER_MST', 'F_MONSTER_PARTS_MST', 'F_MONSTER_SKILL_MST', 'F_MONSTER_SKILL_SET_MST'):
        w('rules/vision_battle_index/%s.ndjson' % t, ''.join(j(r) + '\n' for r in rows[t]))
    w('rules/vision_encounters.json', json.dumps(enc, ensure_ascii=False, indent=1))
    arch = {'version': 1, 'events': []}; art = {'version': 1, 'events': {}}
    font = os.path.join(VF, 'boss-work/ga/assets/font/FOT-SkipStd-E.otf')
    for ev, m in evmeta:
        fn = 'vision_event_%s.png' % m['area']
        arch['events'].append({'area': m['area'], 'name': m['name'], 'group': 'permanent', 'release': datetime.date.today().isoformat(), 'kind': 'vision boss',
                               'collaboration': None, 'dungeons': [m['dungeon']], 'missions': m['missions'], 'first_dungeon': m['dungeon'],
                               'first_mission': m['missions'][0], 'banner_title': m['name'], 'filename': fn, 'source_page': None,
                               'date_source': None, 'vortex_tab': 0, 'vortex_category': 'event'})
        art['events'][m['area']] = {'name': m['name'], 'filename': fn, 'source_page': None, 'runtime_file': 'data/overlay/en/sd/area/' + fn,
                                    'size': [640, 240], 'conversion': 'Vision Forge original tile (1928-style black and white).'}
        p = os.path.join(pack, 'native/en/sd/area', fn); os.makedirs(os.path.dirname(p), exist_ok=True)
        tile(ev, os.path.join(root, 'src/pete_tile_fig.png'), os.path.join(root, 'src/pete_event_bg_src_a.jpg'), font, p)
    w('rules/vision_event_archive.json', json.dumps(arch, ensure_ascii=False, indent=1))
    w('rules/vision_event_art.json', json.dumps(art, ensure_ascii=False, indent=1))
    artfiles = {}
    for f in sorted(os.listdir(os.path.join(root, 'art'))):
        b = open(os.path.join(root, 'art', f), 'rb').read(); w('art/monster/' + f, b); artfiles[f] = b
    w('art/cpk/vision_monster_art.cpk', build_cpk(artfiles))
    prov = {'boss': spec, 'events': spec_events, 'tiers': boss['tier_parts'], 'notes': boss['notes'],
            'sources': {'battle index': SRV + '/content/battle/*.tsv', 'client tables': 'boss-work/tables/SOURCES.json'}}
    w('provenance.json', json.dumps(prov, ensure_ascii=False, indent=1))
    files = []
    for dp, _, fs in os.walk(pack):
        for f in fs: files.append(os.path.relpath(os.path.join(dp, f), pack))
    man = {'schema': 'vision-pack/2', 'kind': 'boss-fragment', 'made_by': 'sinzero311', 'made': datetime.datetime.now(datetime.UTC).strftime('%Y-%m-%dT%H:%M:%SZ'),
           'game_data': 'exvius-offline v0.2.11 data r54', 'units': [], 'banners': [],
           'bosses': [{'name': spec['name'], 'dictionary': spec['ids']['dictionary'], 'tiers': boss['tier_parts']}],
           'events': [m for _, m in evmeta],
           'warnings': ['FRAGMENT: merge into the combined Vision Pack. Do not install alone: the loader keeps one pack.zip, so this would replace the unit pack.',
                        'Needs loader patch VisionLoader-boss-events.patch (client tables, rules merge, monster art) before it does anything.'],
           'apply_rules': ['append rows only; skip any id already present', 'never edit existing rows', 'never touch save progress or story fields',
                           'rules/vision_encounters.json missions merge into rules:event_encounters.json missions; vision_event_archive events append to event_archive.json; vision_event_art events merge into event_art.json',
                           'art/cpk/vision_monster_art.cpk members merge into the newest sd/monster/*monster1b_common.cpk',
                           'native/X installs to files/X (event tiles)'],
           'files': sorted(files + ['manifest.json'])}
    w('manifest.json', json.dumps(man, ensure_ascii=False, indent=1))
    zp = os.path.join(outroot, '%s Boss Pack.zip' % spec['name'].split()[-1])
    if os.path.exists(zp): os.rename(zp, zp[:-4] + ' (old %s).zip' % stamp)
    with zipfile.ZipFile(zp, 'w', zipfile.ZIP_DEFLATED) as z:
        for f in sorted(files + ['manifest.json']): z.write(os.path.join(pack, f), 'vision-pack/' + f)
    print(json.dumps({'pack': pack, 'zip': zp, 'tiers': boss['tier_parts'], 'events': [m for _, m in evmeta], 'rows': {k: len(v) for k, v in rows.items()},
                      'notes': boss['notes']}, indent=1))

if __name__ == '__main__': main()
