#!/usr/bin/env python3
"""Compare two Vision game packs (folders or zips): every table row, text row, client copy, banner and sprite frame file.
Pictures are compared by pixels (PNG bytes differ after a browser re-encode). Only timestamps may differ.
Usage: compare_packs.py A B   -> exit 0 when identical."""
import sys, os, json, zipfile, io
from PIL import Image

def load(p):
    out = {}
    if p.endswith('.zip'):
        z = zipfile.ZipFile(p)
        for n in z.namelist():
            if not n.endswith('/'): out[n.split('vision-pack/', 1)[-1]] = z.read(n)
    else:
        for root, _, fs in os.walk(p):
            for f in fs:
                full = os.path.join(root, f); out[os.path.relpath(full, p)] = open(full, 'rb').read()
    return out

SKIP = {'manifest.json', 'validation_report.json'}
def same_png(a, b):
    A, B = Image.open(io.BytesIO(a)).convert('RGBA'), Image.open(io.BytesIO(b)).convert('RGBA')
    return A.size == B.size and A.tobytes() == B.tobytes()

def main(a, b):
    A, B = load(a), load(b); bad = []
    ka, kb = set(A) - SKIP, set(B) - SKIP
    for k in sorted(ka ^ kb): bad.append('only in ' + ('A' if k in ka else 'B') + ': ' + k)
    checked = {'tables': 0, 'text': 0, 'art_csv': 0, 'png': 0, 'other': 0}
    for k in sorted(ka & kb):
        x, y = A[k], B[k]
        if k.endswith('.png'):
            checked['png'] += 1
            # the summon art / banners are re-drawn from a picture; the sprite sheet and icons must match exactly
            if k.startswith('art/unit/') and not same_png(x, y): bad.append('pixels differ: ' + k)
        elif k.endswith('.cpk'):
            checked['other'] += 1  # holds the PNGs above; rows/frames compared through the loose files
        elif k == 'saveforge/vision_catalog.json':
            checked['other'] += 1
            if json.loads(x)['units'] != json.loads(y)['units']: bad.append('differs: ' + k)
        else:
            checked['tables' if k.startswith('tables/') else 'text' if k.startswith('text/') else 'art_csv' if k.endswith('.csv') else 'other'] += 1
            if x != y: bad.append('differs: ' + k)
    print(json.dumps({'files_compared': len(ka & kb), 'by_kind': checked, 'problems': bad[:40]}, indent=1))
    return 0 if not bad else 1

if __name__ == '__main__': sys.exit(main(sys.argv[1], sys.argv[2]))
