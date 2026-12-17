#!/usr/bin/env python3
"""Exvius Eternal launcher icons + start screen, from the owner's art folder. ONE command to swap the icon:

    python3 mod/make_icon_eternal.py <art folder>

<art folder> has the same files as /workspace/ffbe-fork/mod/icon-art/eternal-C (option C, the owner picked Dec 16):
    exvius-eternal-icon-1024.png
    exvius-eternal-icon-mdpi-48.png, -hdpi-72.png, -xhdpi-96.png, -xxhdpi-144.png, -xxxhdpi-192.png
    exvius-eternal-icon-playstore-512.png          (not used by the app)
    exvius-eternal-logo-2048x1024-transparent.png  (start screen logo)
    exvius-eternal-logo-2048x1024-dark.png         (not used by the app)
The icons are written into the app's resource folder (default: /workspace/ffbe-fork/work/dec/res, which mod/build_u11.sh packs),
and two preview pictures are written to <res>/../eternal-icon-previews/ unless --no-preview is given.
Options: --res <res dir>  --preview <dir>  --no-preview
After that, build with: bash mod/build_u11.sh u11
Writes (same resource names the manifest already uses, so nothing else changes):
  mipmap-<density>/ic_launcher_ultimate.png, _round.png      legacy icons (the per-density PNGs; round = circle crop)
  mipmap-<density>/ic_launcher_ultimate_bg/_fg/_round_fg/_mono.png  adaptive layers (108dp canvas, art inside the safe zone)
  mipmap-anydpi-v26 / -v33 adaptive xml (v33 adds the monochrome layer for themed icons)
  drawable-nodpi/eternal_logo.png + drawable/eternal_splash.xml  the start screen: dark background, EXVIUS ETERNAL logo near the top
"""
import os, sys
from PIL import Image, ImageDraw, ImageFilter
def arg(name, default=None):
    return sys.argv[sys.argv.index(name) + 1] if name in sys.argv else default
pos = [a for i, a in enumerate(sys.argv[1:], 1) if not a.startswith('--') and sys.argv[i - 1] not in ('--res', '--preview')]
if not pos or pos[0] in ('-h', '--help'):
    print(__doc__); sys.exit(0 if pos else 2)
ART = os.path.abspath(pos[0])
NEED = ['exvius-eternal-icon-1024.png', 'exvius-eternal-logo-2048x1024-transparent.png'] + \
       ['exvius-eternal-icon-%s-%d.png' % (d, n) for d, n in (('mdpi', 48), ('hdpi', 72), ('xhdpi', 96), ('xxhdpi', 144), ('xxxhdpi', 192))]
missing = [f for f in NEED if not os.path.isfile(os.path.join(ART, f))]
if missing:
    print('This folder is missing files the icon needs: ' + ', '.join(missing)); print('It must have the same files as /workspace/ffbe-fork/mod/icon-art/eternal-C (option C, the owner picked Dec 16).'); sys.exit(2)
res = arg('--res', '/workspace/ffbe-fork/work/dec/res')
if not os.path.isdir(res):
    print('resource folder not found: ' + res); sys.exit(2)
D = {'mdpi': 1, 'hdpi': 1.5, 'xhdpi': 2, 'xxhdpi': 3, 'xxxhdpi': 4}
LEG = {'mdpi': 48, 'hdpi': 72, 'xhdpi': 96, 'xxhdpi': 144, 'xxxhdpi': 192}
big = Image.open(os.path.join(ART, 'exvius-eternal-icon-1024.png')).convert('RGBA')
BG = (14, 14, 22)
ICONBG = (33, 25, 47)   # the icon's own background colour (median of edge samples), so the art's rounded edge vanishes into it
def circle(im):
    m = Image.new('L', (im.width * 4, im.height * 4), 0); ImageDraw.Draw(m).ellipse((0, 0, m.width - 1, m.height - 1), fill=255)
    m = m.resize(im.size, Image.LANCZOS); out = Image.new('RGBA', im.size, (0, 0, 0, 0)); out.paste(im, (0, 0), m); return out
def adaptive(k):
    n = int(round(108 * k))
    # background: the icon's own dark gradient, blown up and blurred so the edge of the art disappears into it
    bg = big.convert('RGB').resize((n, n), Image.LANCZOS)
    core = big.crop((160, 160, 864, 864)).convert('RGB').resize((n, n), Image.LANCZOS).filter(ImageFilter.GaussianBlur(n / 6))
    bg = Image.new('RGB', (n, n), ICONBG)
    s = int(round(n * 0.54)); fg = Image.new('RGBA', (n, n), (0, 0, 0, 0)); a = big.resize((s, s), Image.LANCZOS); fg.paste(a, ((n - s) // 2, (n - s) // 2), a)
    # monochrome: the bright lettering and crystal as a silhouette
    g = a.convert('L').point(lambda v: 255 if v > 110 else (0 if v < 70 else (v - 70) * 255 // 40))
    al = Image.composite(g, Image.new('L', a.size, 0), a.split()[3])
    mono = Image.new('RGBA', (n, n), (0, 0, 0, 0)); w = Image.new('RGBA', a.size, (255, 255, 255, 255)); mono.paste(w, ((n - s) // 2, (n - s) // 2), al)
    return bg, fg, mono
for d, k in D.items():
    out = os.path.join(res, 'mipmap-' + d); os.makedirs(out, exist_ok=True)
    leg = Image.open(os.path.join(ART, 'exvius-eternal-icon-%s-%d.png' % (d, LEG[d]))).convert('RGBA')
    leg.save(os.path.join(out, 'ic_launcher_ultimate.png'), optimize=True)
    rb = Image.new('RGBA', leg.size, ICONBG + (255,)); sm = big.resize((int(leg.width * 0.74),) * 2, Image.LANCZOS); rb.paste(sm, ((leg.width - sm.width) // 2,) * 2, sm)
    circle(rb).save(os.path.join(out, 'ic_launcher_ultimate_round.png'), optimize=True)
    bg, fg, mono = adaptive(k)
    bg.save(os.path.join(out, 'ic_launcher_ultimate_bg.png'), optimize=True); fg.save(os.path.join(out, 'ic_launcher_ultimate_fg.png'), optimize=True)
    fg.save(os.path.join(out, 'ic_launcher_ultimate_round_fg.png'), optimize=True); mono.save(os.path.join(out, 'ic_launcher_ultimate_mono.png'), optimize=True)
xml = '<?xml version="1.0" encoding="utf-8"?>\n<adaptive-icon xmlns:android="http://schemas.android.com/apk/res/android">\n    <background android:drawable="@mipmap/ic_launcher_ultimate_bg"/>\n    <foreground android:drawable="@mipmap/%s"/>\n</adaptive-icon>\n'
for v, x in (('v26', xml), ('v33', xml.replace('</adaptive-icon>', '    <monochrome android:drawable="@mipmap/ic_launcher_ultimate_mono"/>\n</adaptive-icon>'))):
    a = os.path.join(res, 'mipmap-anydpi-' + v); os.makedirs(a, exist_ok=True)
    open(os.path.join(a, 'ic_launcher_ultimate.xml'), 'w').write(x % 'ic_launcher_ultimate_fg')
    open(os.path.join(a, 'ic_launcher_ultimate_round.xml'), 'w').write(x % 'ic_launcher_ultimate_round_fg')
# splash / start screen
nd = os.path.join(res, 'drawable-nodpi'); os.makedirs(nd, exist_ok=True)
logo = Image.open(os.path.join(ART, 'exvius-eternal-logo-2048x1024-transparent.png')).convert('RGBA').resize((960, 480), Image.LANCZOS)
logo.save(os.path.join(nd, 'eternal_logo.png'), optimize=True)
dr = os.path.join(res, 'drawable'); os.makedirs(dr, exist_ok=True)
open(os.path.join(dr, 'eternal_splash.xml'), 'w').write('<?xml version="1.0" encoding="utf-8"?>\n<layer-list xmlns:android="http://schemas.android.com/apk/res/android">\n    <item><color android:color="#FF0E0E16"/></item>\n    <item android:top="48dp"><bitmap android:src="@drawable/eternal_logo" android:gravity="top|center_horizontal"/></item>\n</layer-list>\n')
print('eternal icons + splash written to', res)
if '--no-preview' not in sys.argv:
    pv = arg('--preview', os.path.join(os.path.dirname(os.path.abspath(res)), 'eternal-icon-previews')); os.makedirs(pv, exist_ok=True)
    # launcher preview: legacy, round, adaptive in circle / squircle masks and themed (monochrome), on a dark home screen
    W = Image.new('RGB', (1200, 420), (30, 34, 44)); dr2 = ImageDraw.Draw(W); x = 30
    leg = Image.open(os.path.join(res, 'mipmap-xxxhdpi', 'ic_launcher_ultimate.png')); W.paste(leg, (x, 60), leg); dr2.text((x, 270), 'legacy', fill='white'); x += 230
    rd = Image.open(os.path.join(res, 'mipmap-xxxhdpi', 'ic_launcher_ultimate_round.png')); W.paste(rd, (x, 60), rd); dr2.text((x, 270), 'round', fill='white'); x += 230
    bg = Image.open(os.path.join(res, 'mipmap-xxxhdpi', 'ic_launcher_ultimate_bg.png')).convert('RGBA'); fg = Image.open(os.path.join(res, 'mipmap-xxxhdpi', 'ic_launcher_ultimate_fg.png'))
    comp = bg.copy(); comp.alpha_composite(fg); n = comp.width; cut = comp.crop((n // 6, n // 6, n - n // 6, n - n // 6)).resize((192, 192), Image.LANCZOS)
    W.paste(circle(cut), (x, 60), circle(cut)); dr2.text((x, 270), 'adaptive (circle)', fill='white'); x += 230
    m = Image.new('L', (192, 192), 0); ImageDraw.Draw(m).rounded_rectangle((0, 0, 191, 191), 48, fill=255); W.paste(cut, (x, 60), m); dr2.text((x, 270), 'adaptive (squircle)', fill='white'); x += 230
    mo = Image.open(os.path.join(res, 'mipmap-xxxhdpi', 'ic_launcher_ultimate_mono.png')).convert('RGBA'); th = Image.new('RGBA', mo.size, (40, 60, 70, 255)); tint = Image.new('RGBA', mo.size, (190, 230, 240, 255)); th.paste(tint, (0, 0), mo.split()[3])
    th = th.crop((n // 6, n // 6, n - n // 6, n - n // 6)).resize((192, 192), Image.LANCZOS); W.paste(circle(th), (x, 60), circle(th)); dr2.text((x, 270), 'themed (Android 13+)', fill='white')
    dr2.text((30, 330), 'Exvius Eternal', fill='white'); W.save(os.path.join(pv, 'Exvius Eternal icon preview.png'))
    # start screen preview at 1080x2340 (Galaxy S24 Ultra class, xxxhdpi -> 48dp = 192px... uses 3.5x: 168px)
    S = Image.new('RGB', (1080, 2340), BG); S.paste(logo, ((1080 - 960) // 2, 168), logo)
    d3 = ImageDraw.Draw(S); d3.text((420, 1150), '(game starts loading here)', fill=(120, 120, 140)); S.save(os.path.join(pv, 'Exvius Eternal start screen preview.png'))
    print('previews in', pv)
