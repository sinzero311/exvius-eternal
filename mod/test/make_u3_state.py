#!/usr/bin/env python3
"""Turns a loader-patched fixture into what a phone looks like after u3/u4 ran: the pictures are in the zip but NOT in banner_art/index.json,
and receipt.json says game-assets.apk is already done.  usage: make_u3_state.py <files dir> [oldformat|newformat]
 oldformat: stamps have no loader version (what u3/u4 wrote).  newformat: stamps carry the current loader version."""
import sys, os, json, zipfile, shutil
files = sys.argv[1]; fmt = sys.argv[2] if len(sys.argv) > 2 else 'oldformat'
apk = os.path.join(files, 'exvius/data/static/client/game-assets.apk'); tmp = apk + '.t'
zi = zipfile.ZipFile(apk); zo = zipfile.ZipFile(tmp, 'w', zipfile.ZIP_DEFLATED)
D = 'assets/rules/assets/banner_art/'
for info in zi.infolist():
    data = zi.read(info.filename)
    if info.filename == D + 'index.json':
        data = json.dumps([n for n in json.loads(data) if not n.startswith('vision_banner_')]).encode()
    zo.writestr(info, data)
zo.close(); zi.close(); shutil.move(tmp, apk)
ms = 1700000000123 // 1000; os.utime(apk, (ms, ms))      # whole-second mtime so the Java stamp is exact
rp = os.path.join(files, 'exvius/vision/receipt.json'); r = json.load(open(rp))
rel = 'exvius/data/static/client/game-assets.apk'
st = r.setdefault('stamps', {}); old = st.get(rel, '')
pack = old.split('|')[0] if old else ''
packstamp = pack
if fmt == 'newformat': packstamp = pack + '|L5' if '|L' not in pack else pack
else: packstamp = pack.split('|L')[0]
st[rel] = packstamp + '|' + str(os.path.getsize(apk)) + ':' + str(int(os.path.getmtime(apk) * 1000))
# the game files other steps stamped carry the old format too
if fmt == 'oldformat':
    for k, v in list(st.items()):
        if k != rel and '|L' in v: st[k] = v.replace('|L5', '', 1)
json.dump(r, open(rp, 'w'), indent=1)
print('u3-state made (' + fmt + '); picture list now has no vision pictures; stamp:', st[rel])
