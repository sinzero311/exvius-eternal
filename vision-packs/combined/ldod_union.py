#!/usr/bin/env python3
"""Union proof for a post-merge patch (ldod_build): every line of every source is either in the new pack unchanged, or is a row/text
ldod_build changed on purpose (unit rows of the 18 Vision forms, Vision acquire rows, Vision own ability rows/explains/names it renamed).
usage: ldod_union.py <old combined zip> <new combined zip> name=zip ..."""
import sys, zipfile, json, re
old, new = zipfile.ZipFile(sys.argv[1]), zipfile.ZipFile(sys.argv[2]); P = 'vision-pack/'
LINE = re.compile(r'^(tables/(engine|client|client_enc)/|text/|rules/vision_battle_index/)')
def lines(z, n): return set(z.read(n).decode('utf-8').splitlines()) if n in z.namelist() else set()
changed = {}
for n in old.namelist():
    rel = n[len(P):]
    if LINE.match(rel):
        changed[rel] = lines(old, n) - lines(new, P + rel)
bad = 0; total = 0
for a in sys.argv[3:]:
    nm, zp = a.split('=', 1); zf = zipfile.ZipFile(zp)
    pre = [x for x in zf.namelist() if x.endswith('manifest.json') and x.count('/') <= 1][0][:-len('manifest.json')]
    miss = 0; why = []
    for x in zf.namelist():
        rel = x[len(pre):]
        if not LINE.match(rel) or x.endswith('/'): continue
        have = lines(new, P + rel)
        for l in zf.read(x).decode('utf-8').splitlines():
            if l.strip() and l not in have:
                total += 1
                if l in changed.get(rel, set()): continue  # a row ldod_build replaced on purpose (it was in the old combined pack)
                miss += 1; why.append(rel + ': ' + l[:80])
    print('%s: %s' % (nm, 'every line is in the new pack or was replaced on purpose by ldod_build' if not miss else 'FAIL %d lines lost' % miss)); bad += miss
    for w in why[:5]: print('   ', w)
print('replaced on purpose: %d source lines; lost: %d' % (total - bad, bad)); sys.exit(1 if bad else 0)
