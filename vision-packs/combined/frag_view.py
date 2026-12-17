#!/usr/bin/env python3
"""Per-fragment views of the combined pack for the boss validators: every line / file / json entry is taken FROM THE COMBINED PACK,
keeping only what belongs to that fragment (its own lines and keys). usage: frag_view.py <combined vision-pack> <fragment zip> <out dir>"""
import sys, json, zipfile, os, re
from pathlib import Path
pk, z, out = Path(sys.argv[1]), Path(sys.argv[2]), Path(sys.argv[3]) / 'vision-pack'
zf = zipfile.ZipFile(z); pre = [x for x in zf.namelist() if x.endswith('manifest.json') and x.count('/') <= 1][0][:-len('manifest.json')]
LINE = re.compile(r'^(tables/(engine|client|client_enc)/|text/|rules/vision_battle_index/)')
for x in zf.namelist():
    if x.endswith('/'): continue
    rel = x[len(pre):]; src = pk / rel; dst = out / rel; dst.parent.mkdir(parents=True, exist_ok=True)
    own = zf.read(x)
    if LINE.match(rel):
        mine = set(own.decode().splitlines())
        dst.write_text(''.join(l + '\n' for l in src.read_text().splitlines() if l in mine))
    elif rel in ('rules/vision_encounters.json', 'rules/vision_event_art.json', 'rules/vision_event_archive.json'):
        c = json.loads(src.read_text()); o = json.loads(own)
        for k, v in o.items():
            if isinstance(v, dict): c[k] = {i: c[k][i] for i in v}
            elif isinstance(v, list) and k == 'events': c[k] = [e for e in c[k] if e in v]
            else: c[k] = v
        dst.write_text(json.dumps(c, indent=1, ensure_ascii=False))
    elif rel in ('manifest.json', 'provenance.json', 'art/cpk/vision_monster_art.cpk'):
        dst.write_bytes(own)   # the fragment's own manifest / provenance / monster CPK (the combined CPK is checked separately)
    else:
        os.link(src, dst)
print('view', out)
