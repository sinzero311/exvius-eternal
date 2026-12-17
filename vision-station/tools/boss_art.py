#!/usr/bin/env python3
"""Vision Forge Boss maker: turn one picture into a monster sprite in the game's own monster art format.

Format (measured from the game's monster CPKs, e.g. Mad Ogre 2050461 in Ver13_monster2b_common.cpk):
  monster_anime_<dict>.png      atlas, 8-bit palette, 400x400 = four 200x200 frames (0 idle, 1 idle bob, 2 idle, 3 attack flash)
  monster_cgg_<dict>.csv        one row per frame: anchor,partCount, then x,y,flip,blend,opacity,rotate,texX,texY,w,h,page
  monster_idle_cgs_<dict>.csv   idle timeline (frame,x,y,delay)
  monster_atk_cgs_<dict>.csv    attack timeline (frame 0 then the white flash frame 3)
  monster_icon_<dict>.png       136x136 bestiary / target icon with the game's gold frame
The timelines and frame placement are copied from the real Mad Ogre files (same 200x200 frame, anchor at 100,160).
usage: boss_art.py <spec.json>
"""
import json, sys, os
from collections import deque
from PIL import Image, ImageDraw, ImageFilter, ImageOps

def cutout(im, tol=34):
    im = im.convert('RGBA'); W, H = im.size; px = im.load()
    seen = bytearray(W * H); q = deque()
    def white(x, y):
        r, g, b, a = px[x, y]; return r > 255 - tol and g > 255 - tol and b > 255 - tol
    for x in range(W):
        for y in (0, H - 1):
            if white(x, y): q.append((x, y))
    for y in range(H):
        for x in (0, W - 1):
            if white(x, y): q.append((x, y))
    while q:
        x, y = q.popleft(); i = y * W + x
        if seen[i]: continue
        seen[i] = 1; px[x, y] = (255, 255, 255, 0)
        for nx, ny in ((x + 1, y), (x - 1, y), (x, y + 1), (x, y - 1)):
            if 0 <= nx < W and 0 <= ny < H and not seen[ny * W + nx] and white(nx, ny): q.append((nx, ny))
    # soften the 1px halo left by JPEG
    a = im.split()[3].filter(ImageFilter.MinFilter(3))
    im.putalpha(a)
    return im.crop(im.getbbox())

def to_frame(fig, fw=200, fh=200, ground=160, max_h=152, max_w=188, dy=0, squash=0):
    k = min(max_h / fig.height, max_w / fig.width)
    w, h = max(1, round(fig.width * k)), max(1, round(fig.height * k) - squash)
    f = fig.resize((w, h), Image.LANCZOS)
    frame = Image.new('RGBA', (fw, fh), (0, 0, 0, 0))
    sh = Image.new('RGBA', (fw, fh), (0, 0, 0, 0)); d = ImageDraw.Draw(sh)
    cx = fw // 2; d.ellipse((cx - w * 0.42, ground - 9, cx + w * 0.42, ground + 7), fill=(20, 20, 30, 120))
    sh = sh.filter(ImageFilter.GaussianBlur(3)); frame.alpha_composite(sh)
    frame.alpha_composite(f, (cx - w // 2, ground - h + 2 + dy))
    return frame

def flash(fr):
    g = ImageOps.grayscale(fr.convert('RGB')); g = g.point(lambda v: 255 - int((255 - v) * 0.38))
    out = Image.merge('RGBA', (g, g, g, fr.split()[3])); return out

def palette(img):
    a = img.split()[3]; rgb = Image.new('RGB', img.size, (0, 0, 0)); rgb.paste(img, mask=a)
    p = rgb.quantize(colors=255, method=Image.MEDIANCUT, dither=Image.NONE)
    pal = p.getpalette()[:255 * 3] + [0, 0, 0]
    data = [i if a.getpixel((x, y)) >= 96 else 255 for (i, (x, y)) in zip(p.getdata(), ((x, y) for y in range(img.height) for x in range(img.width)))]
    out = Image.new('P', img.size); out.putpalette(pal); out.putdata(data); out.info['transparency'] = 255
    return out

def icon(fig, frame_icon):
    base = Image.open(frame_icon).convert('RGBA'); W, H = base.size
    inner = Image.new('RGBA', (W, H), (0, 0, 0, 0)); d = ImageDraw.Draw(inner)
    for y in range(H): v = int(70 + 60 * y / H); d.line((0, y, W, y), fill=(v, v, v + 8, 255))
    head = fig.crop((0, 0, fig.width, int(fig.width * 0.95)))
    k = 150 / head.width; head = head.resize((round(head.width * k), round(head.height * k)), Image.LANCZOS)
    inner.alpha_composite(head, ((W - head.width) // 2 + 6, 4))
    m = 9; out = base.copy(); out.paste(inner.crop((m, m, W - m, H - m)), (m, m))
    return out

def main(spec_path):
    spec = json.load(open(spec_path)); root = os.path.dirname(os.path.abspath(spec_path))
    a = spec['art']; did = spec['ids']['dictionary']
    out = os.path.join(root, 'art'); os.makedirs(out, exist_ok=True)
    fig = cutout(Image.open(os.path.join(root, a['source'])))
    fig.save(os.path.join(root, 'src', 'pete_cutout.png'))
    f0 = to_frame(fig); f1 = to_frame(fig, dy=1, squash=2); f2 = to_frame(fig, dy=0, squash=1); f3 = flash(f0)
    atlas = Image.new('RGBA', (400, 400), (0, 0, 0, 0))
    for i, f in enumerate((f0, f1, f2, f3)): atlas.alpha_composite(f, ((i % 2) * 200, (i // 2) * 200))
    palette(atlas).save(os.path.join(out, 'monster_anime_%s.png' % did), optimize=True)
    tpl = a['timeline_template_dir']; t = a['timeline_template_id']
    for kind in ('cgg', 'idle_cgs', 'atk_cgs'):
        src = os.path.join(tpl, ('monster_%s_%s.csv' % (kind, t)))
        open(os.path.join(out, 'monster_%s_%s.csv' % (kind, did)), 'wb').write(open(src, 'rb').read())
    ic = icon(fig, os.path.join(tpl, 'monster_icon_%s.png' % t))
    palette(ic).save(os.path.join(out, 'monster_icon_%s.png' % did), optimize=True)
    print('art ok', did, fig.size)

if __name__ == '__main__': main(sys.argv[1])
