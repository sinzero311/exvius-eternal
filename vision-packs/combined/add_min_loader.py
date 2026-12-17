#!/usr/bin/env python3
"""Re-export the combined pack with "min_loader": 14 added to vision-pack/manifest.json. Every other entry is copied with its
original bytes, timestamp, compression type and order; only the manifest entry is rewritten. usage: add_min_loader.py <in.zip> <out.zip>"""
import sys, zipfile, json
src, dst = sys.argv[1:3]
zi = zipfile.ZipFile(src)
with zipfile.ZipFile(dst, 'w', zipfile.ZIP_DEFLATED) as zo:
    for i in zi.infolist():
        b = zi.read(i.filename)
        if i.filename == 'vision-pack/manifest.json':
            txt = b.decode('utf-8'); m = json.loads(txt)
            assert 'min_loader' not in m
            key = ' "kind": "combined",\n'; assert txt.count(key) == 1
            new = txt.replace(key, key + ' "min_loader": 14,\n')
            m2 = json.loads(new); assert m2.pop('min_loader') == 14 and m2 == m
            b = new.encode('utf-8')
        ni = zipfile.ZipInfo(i.filename, date_time=i.date_time); ni.compress_type = i.compress_type; ni.external_attr = i.external_attr; ni.create_system = i.create_system
        zo.writestr(ni, b, compress_type=i.compress_type)
print('wrote', dst)
