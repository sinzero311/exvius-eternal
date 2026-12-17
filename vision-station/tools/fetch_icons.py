#!/usr/bin/env python3
"""Fetch unit list icons for the picker from the same public fan repositories Save Forge uses (its art_manifest.json).
Cached in web/art/units/<id>.png. Personal use only; nothing is redistributed."""
import json, os, shutil, sys, urllib.request, concurrent.futures as cf
from pathlib import Path
ROOT = Path(__file__).resolve().parents[1]
M = json.load(open('/workspace/ffbe-editor/exvius_editor/data/art_manifest.json'))
bases = [s['base'] for s in M['sources']]
cat = json.load(open(ROOT / 'web/data/catalog.json'))
out = ROOT / 'web/art/units'; out.mkdir(parents=True, exist_ok=True)
local = Path('/workspace/ffbe-editor/test-home/art-cache/units')
def get(uid):
    dst = out / f'{uid}.png'
    if dst.exists() and dst.stat().st_size > 100: return uid, 'have'
    if (local / f'{uid}.png').exists(): shutil.copy(local / f'{uid}.png', dst); return uid, 'local'
    cands = M['units'].get(uid) or []
    sid = (M.get('unit_standins') or {}).get(uid)
    for idx, c in enumerate(cands):
        if not c: continue
        try:
            with urllib.request.urlopen(bases[idx] + urllib.request.quote(c), timeout=20) as r:
                b = r.read()
            if b[:4] == b'\x89PNG': dst.write_bytes(b); return uid, 'net'
        except Exception: pass
    return uid, 'none' + (':standin ' + str(sid) if sid else '')
res = {}
with cf.ThreadPoolExecutor(16) as ex:
    for uid, how in ex.map(get, [u['id'] for u in cat['units']]): res[uid] = how
from collections import Counter
print(Counter(v.split(':')[0] for v in res.values()))
json.dump(res, open(ROOT / 'web/art/units_fetch_log.json', 'w'))
