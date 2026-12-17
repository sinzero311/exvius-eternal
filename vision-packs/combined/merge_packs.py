#!/usr/bin/env python3
"""Combined shipping pack (Vision Forge, sinzero311, personal use). Re:BORN's loader keeps ONE pack.zip, so every unit pack and every
boss/event fragment goes into one vision-pack folder:
  - line files (tables/engine/*.ndjson, tables/client/*.rows.json, tables/client_enc/*.lines, text/*.ndjson, text/client/*.txt,
    rules/vision_battle_index/*.ndjson): union of lines in source order, exact duplicates once; a row id / text key that appears with
    two different contents is an ERROR (nothing is silently replaced).
  - loose files (art/unit, art/visioncard, art/monster, art/vision, native/, rules/summon, rules/assets): union; same path with different
    bytes is an ERROR, except where an override source is named (the Lion-O re-export replaces Lion-O's own art).
  - CPKs rebuilt from the merged loose files exactly as pack_finish.py / boss_maker.py build them (build_cpk of the sorted folder).
  - JSON: vision_units units, nv_vision_cards units, vision_encounters missions + local_monster_names, vision_event_archive events,
    vision_event_art events, provenance (one entry per fragment), manifest (units, banners, bosses, events, files).
  - saveforge/vision_catalog.json + icons regenerated with pack_finish.saveforge_entries over the merged folder.
  - validation_report.json / asset_audit.json are written afterwards by tools/validate_pack.py.
usage: merge_packs.py <out dir> name=zip [name=zip ...]   (override sources are marked name!=zip)"""
import json, sys, zipfile, shutil, re, hashlib
from pathlib import Path
sys.path.insert(0, '/workspace/vision-forge/tools')
import pack_finish
from cpk_write import build_cpk

LINE = re.compile(r'^(tables/(engine|client|client_enc)/|text/|rules/vision_battle_index/)')
def is_line(rel): return bool(LINE.match(rel)) and rel.endswith(('.ndjson', '.rows.json', '.lines', '.txt'))
JSONS = {'manifest.json', 'vision_units.json', 'rules/nv_vision_cards.json', 'rules/vision_encounters.json', 'rules/vision_event_archive.json',
         'rules/vision_event_art.json', 'provenance.json', 'saveforge/vision_catalog.json', 'asset_audit.json', 'validation_report.json'}
DERIVED = lambda rel: rel.startswith('art/cpk/') or rel.startswith('saveforge/')

def main():
    out = Path(sys.argv[1]); srcs = []
    for a in sys.argv[2:]:
        ov = '!=' in a; name, z = a.split('!=' if ov else '=', 1); srcs.append((name, Path(z), ov))
    if out.exists(): raise SystemExit('out exists: ' + str(out))
    pk = out / 'vision-pack'; pk.mkdir(parents=True)
    lines, files, owner, js, errs, notes = {}, {}, {}, {}, [], []
    for name, z, ov in srcs:
        zf = zipfile.ZipFile(z); pre = [n for n in zf.namelist() if n.endswith('manifest.json') and n.count('/') <= 1][0][:-len('manifest.json')]
        for n in zf.namelist():
            if n.endswith('/') or not n.startswith(pre): continue
            rel = n[len(pre):]; b = zf.read(n)
            if rel in JSONS: js.setdefault(rel, []).append((name, json.loads(b))); continue
            if DERIVED(rel): continue
            if is_line(rel):
                L = lines.setdefault(rel, {})
                for l in b.decode('utf-8').splitlines():
                    if l.strip() and l not in L: L[l] = name
                continue
            if rel in files and files[rel] != b:
                if ov: notes.append('%s replaces %s from %s' % (name, rel, owner[rel]))
                elif any(o for (nm, _, o) in srcs if nm == owner[rel]): continue   # an override source already set it
                else: errs.append('file conflict %s: %s vs %s' % (rel, owner[rel], name)); continue
            files[rel] = b; owner[rel] = name
    # conflicts inside line files: same row id / text key with different content
    for rel, L in lines.items():
        seen = {}
        for l, nm in L.items():
            if rel.endswith('.txt'): k = l.split('^', 1)[0]
            elif rel.endswith('.lines'): continue
            else:
                o = json.loads(l)
                if rel.startswith('text/'): k = o.get('key')
                else: k = None
            if k is None: continue
            if k in seen and seen[k][0] != l: errs.append('line conflict %s key %s: %s vs %s' % (rel, k, seen[k][1], nm))
            seen.setdefault(k, (l, nm))
    for rel, L in sorted(lines.items()):
        p = pk / rel; p.parent.mkdir(parents=True, exist_ok=True); p.write_text(''.join(l + '\n' for l in L), encoding='utf-8')
    for rel, b in sorted(files.items()):
        p = pk / rel; p.parent.mkdir(parents=True, exist_ok=True); p.write_bytes(b)
    # CPKs (same as pack_finish.finish / boss_maker: build_cpk over the sorted folder)
    for folder, cpk in (('art/visioncard', 'vision_card_art.cpk'), ('art/unit', 'vision_unit_art.cpk'), ('art/monster', 'vision_monster_art.cpk')):
        art = {p.name: p.read_bytes() for p in sorted((pk / folder).glob('*')) if p.is_file()}
        if art: d = pk / 'art/cpk' / cpk; d.parent.mkdir(parents=True, exist_ok=True); d.write_bytes(build_cpk(art))
    J = lambda rel: js.get(rel, [])
    # vision_units.json: units in source order; override source replaces units with the same id
    vu = None
    for nm, o in J('vision_units.json'):
        if vu is None: vu = {'schema': o['schema'], 'id_prefix': o['id_prefix'], 'units': []}
        if o['schema'] != vu['schema'] or o['id_prefix'] != vu['id_prefix']: errs.append('vision_units schema/prefix differ in ' + nm)
        for u in o['units']:
            i = next((k for k, x in enumerate(vu['units']) if x['unit_id'] == u['unit_id']), None)
            if i is None: vu['units'].append(u)
            elif vu['units'][i] != u: errs.append('vision_units conflict ' + u['unit_id'] + ' from ' + nm)
    (pk / 'vision_units.json').write_text(json.dumps(vu, indent=1, ensure_ascii=False))
    nvc = None
    for nm, o in J('rules/nv_vision_cards.json'):
        if nvc is None: nvc = {'_meta': o['_meta'], 'units': {}}
        for k, v in o['units'].items():
            if k in nvc['units'] and nvc['units'][k] != v: errs.append('nv_vision_cards conflict ' + k)
            nvc['units'][k] = v
    (pk / 'rules/nv_vision_cards.json').write_text(json.dumps(nvc, indent=1, ensure_ascii=False))
    def dmerge(rel, keys):
        res = None
        for nm, o in J(rel):
            if res is None: res = {k: v for k, v in o.items() if k not in keys}; res.update({k: ({} if isinstance(o[k], dict) else []) for k in keys if k in o})
            if o.get('version') != res.get('version'): errs.append(rel + ' version differs in ' + nm)
            for k in keys:
                if k not in o: continue
                if isinstance(o[k], dict):
                    for i, v in o[k].items():
                        if i in res[k] and res[k][i] != v: errs.append('%s %s conflict %s' % (rel, k, i))
                        res[k][i] = v
                else:
                    for v in o[k]:
                        if v not in res[k]: res[k].append(v)
            if 'provenance' in o and isinstance(o['provenance'], str) and o['provenance'] not in res['provenance']: res['provenance'] += ' | ' + o['provenance']
        if res is not None: (pk / rel).write_text(json.dumps(res, indent=1, ensure_ascii=False))
        return res
    dmerge('rules/vision_encounters.json', ['missions', 'local_monster_names'])
    arch = dmerge('rules/vision_event_archive.json', ['events'])
    dmerge('rules/vision_event_art.json', ['events'])
    prov = {nm: o for nm, o in J('provenance.json')}
    if prov: (pk / 'provenance.json').write_text(json.dumps({'combined_fragments': prov}, indent=1, ensure_ascii=False))
    # saveforge (regenerated over the merged folder, same code as every export)
    sfe = pack_finish.saveforge_entries(pk); d = pk / 'saveforge/vision_catalog.json'; d.parent.mkdir(parents=True, exist_ok=True); d.write_text(json.dumps(sfe, indent=1))
    for uid, rel in sfe['icons']['units'].items():
        src = pk / 'art/unit' / ('unit_icon_' + uid + '.png')
        if src.exists(): q = pk / 'saveforge' / rel; q.parent.mkdir(parents=True, exist_ok=True); q.write_bytes(src.read_bytes())
        else: errs.append('no unit icon for saveforge ' + uid)
    # manifest
    mans = J('manifest.json'); base = mans[0][1]
    units, banners, bai, bosses, events, needs, rules = [], [], [], [], [], [], []
    for nm, m in mans:
        for u in m.get('units', []): units.append(u) if u not in units else None
        for b in m.get('banners', []): banners.append(b) if b not in banners else None
        for b in m.get('banner_art_index', []): bai.append(b) if b not in bai else None
        for b in m.get('bosses', []): bosses.append(b)
        for e in m.get('events', []): events.append(e)
        for u in m.get('needs_units', []): needs.append(u)
        for r in m.get('apply_rules', []): rules.append(r) if r not in rules else None
    missing_needs = [u for u in needs if u not in units]
    if missing_needs: errs.append('fragment needs units not in the pack: ' + ','.join(missing_needs))
    import datetime
    # min_loader 14: boss/event/switch content needs loader u14 (Re:BORN's v14+ loader refuses a pack asking for a newer loader before any change; no field = installs)
    man = {'schema': base['schema'], 'kind': 'combined', 'min_loader': 14, 'made_by': 'sinzero311', 'made': datetime.datetime.now(datetime.UTC).strftime('%Y-%m-%dT%H:%M:%S.000Z'),
           'game_data': base['game_data'], 'units': units, 'banner': banners[0], 'banners': banners, 'banner_art_index': bai, 'bosses': bosses, 'events': events,
           'combined_from': {nm: {'file': str(z), 'sha256': hashlib.sha256(z.read_bytes()).hexdigest()} for nm, z, _ in srcs},
           'warnings': ['Boss/event content needs loader u14: VisionLoader-boss-events.patch (u13) then VisionLoader-trial-switches.patch (u14). An older loader skips those tables.'],
           'apply_rules': rules}
    man['files'] = sorted(p.relative_to(pk).as_posix() for p in pk.rglob('*') if p.is_file() and p.name not in ('manifest.json', 'validation_report.json', 'asset_audit.json'))
    (pk / 'manifest.json').write_text(json.dumps(man, indent=1, ensure_ascii=False))
    for n in notes: print('NOTE', n)
    for e in errs: print('ERROR', e)
    print('units', len(units), 'banners', banners, 'events', [e['area'] for e in events], 'files', len(man['files']), 'line files', len(lines), 'loose', len(files))
    sys.exit(1 if errs else 0)
main()
