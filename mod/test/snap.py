#!/usr/bin/env python3
"""snap.py <phone files dir> [<base dir>] : prints "relpath sha256" for every file except exvius/vision/*. With a base dir made by hardlinks (cp -al), a file that still has the
base's inode is printed with the base's recorded sha (from <base>/.shacache) without reading it, so a 330 MB phone snapshots in about a second."""
import os, sys, hashlib, json
root = sys.argv[1]; base = sys.argv[2] if len(sys.argv) > 2 else None
cache = {}
if base:
    cp = os.path.join(base, '.shacache.json')
    cache = json.load(open(cp)) if os.path.exists(cp) else {}
out = []; newcache = {}
for d, ds, fs in os.walk(root):
    for f in fs:
        p = os.path.join(d, f); rel = os.path.relpath(p, root)
        if rel.startswith('exvius/vision') or rel == '.shacache.json': continue
        st = os.stat(p); key = '%d:%d' % (st.st_ino, st.st_size)
        if key in cache: h = cache[key]
        else:
            h = hashlib.sha256(open(p, 'rb').read()).hexdigest()
        newcache[key] = h; out.append('%s %s' % (rel, h))
out.sort(); print('\n'.join(out))
if base is None or len(sys.argv) > 3:
    json.dump(newcache, open(os.path.join(root, '.shacache.json'), 'w'))
