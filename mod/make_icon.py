#!/usr/bin/env python3
"""Makes the Exvius Ultimate launcher icon: FFBE's official red story crystal (crystal-300.png, the art Exvius Save Forge uses, (c) Square Enix)
over a dark rich background, with "EXVIUS / ULTIMATE" in Cinzel (free, SIL OFL; a Trajan-style serif like the Final Fantasy logo lettering).
The crystal art is NEVER scaled up (its largest size is 300 px tall); every size is a downscale. Background, glow and lettering are drawn fresh at each size.
usage: make_icon.py <res dir>  [--preview <screenshots dir>]"""
import sys, os, math
import numpy as np
from PIL import Image, ImageDraw, ImageFont, ImageFilter, ImageChops
HERE = os.path.dirname(os.path.abspath(__file__)); ICON = os.path.join(HERE, 'icon')
SRC = Image.open(os.path.join(ICON, 'crystal-300.png')).convert('RGBA'); SRC_H = SRC.size[1]
FONT = os.path.join(ICON, 'Cinzel.ttf')
W = 108.0                                   # adaptive icon canvas, dp
CRYSTAL_H = 44.0; OVERLAP = 1.5; TEXT_W = 62.0; CAP1 = 8.6; CAP2 = 6.4

def font(px, weight=800):
    f = ImageFont.truetype(FONT, max(4, int(round(px))))
    try: f.set_variation_by_axes([weight])
    except Exception: pass
    return f

def background(n, s):
    y, x = np.mgrid[0:n, 0:n].astype(np.float32) / s           # dp coordinates
    d = np.sqrt((x - 54) ** 2 + ((y - 46) * 1.15) ** 2)
    t = np.clip(d / 62.0, 0, 1)[..., None]
    c0 = np.array([74, 26, 70], np.float32); c1 = np.array([24, 28, 78], np.float32); c2 = np.array([6, 8, 24], np.float32)
    a = np.clip(t / 0.45, 0, 1); b = np.clip((t - 0.45) / 0.55, 0, 1)
    col = np.where(t < 0.45, c0 * (1 - a) + c1 * a, c1 * (1 - b) + c2 * b)
    shade = 1.0 - 0.38 * np.clip((y - 56) / 40.0, 0, 1)[..., None]   # darker low down, behind the lettering
    col = col * shade
    edge = np.clip(1 - np.minimum.reduce([x, y, W - x, W - y]) / 14.0, 0, 1)[..., None] * 0.35
    col = col * (1 - edge)
    return Image.fromarray(np.clip(col, 0, 255).astype(np.uint8), 'RGB').convert('RGBA')

def letters(text, f, width_px, track_extra=True):
    adv = [f.getlength(ch) for ch in text]; nat = sum(adv)
    gap = (width_px - nat) / (len(text) - 1) if len(text) > 1 else 0
    return adv, gap

def fit_row(text, cap_dp, width_dp, s):
    """Largest font whose cap height is <= cap_dp and whose natural width is <= width_dp (then letter-spaced to exactly width_dp)."""
    px = cap_dp * s / 0.7
    for _ in range(60):
        f = font(px); bb = f.getbbox('E'); capp = bb[3] - bb[1]
        adv, gap = letters(text, f, width_dp * s)
        if capp <= cap_dp * s * 1.02 and gap >= 0.04 * px: break
        px *= 0.97
    return f, adv, gap, capp

def text_layer(n, s, rows, scale, cy_dp):
    """rows: [(text, cap_dp, top_dp)] -> returns (fill mask, outline mask, row boxes)"""
    fill = Image.new('L', (n, n), 0); outl = Image.new('L', (n, n), 0)
    df, do = ImageDraw.Draw(fill), ImageDraw.Draw(outl)
    stroke = max(1, int(round(0.75 * scale * s)))
    boxes = []
    for text, cap, top in rows:
        f, adv, gap, capp = fit_row(text, cap * scale, TEXT_W * scale, s)
        x = (W / 2) * s - (TEXT_W * scale * s) / 2; base = (54 + (top - 54) * scale) * s + capp   # baseline (layout is scaled about the canvas centre)
        y0 = base
        for ch, a in zip(text, adv):
            df.text((x, y0), ch, font=f, fill=255, anchor='ls'); do.text((x, y0), ch, font=f, fill=255, anchor='ls', stroke_width=stroke)
            x += a + gap
        boxes.append((y0 - capp, y0))
    return fill, outl, boxes

def foreground(n, s, scale=1.0, mono=False):
    img = Image.new('RGBA', (n, n), (0, 0, 0, 0))
    # layout in dp, centred on the canvas
    cap_total = CAP1 + 3.0 + CAP2
    total = CRYSTAL_H - OVERLAP + cap_total
    top = 54 - total / 2 + 0.5
    ch = CRYSTAL_H * scale * s
    assert ch <= SRC_H + 0.5, 'would upscale the crystal (%.1f > %d)' % (ch, SRC_H)
    cw = max(1, int(round(ch * SRC.size[0] / SRC_H))); chh = int(round(ch))
    cr = SRC.resize((cw, chh), Image.LANCZOS)                     # downscale only
    cx = int(round(W / 2 * s - cw / 2)); cyp = int(round((54 + (top - 54) * scale) * s))
    # soft glow made from the crystal's own shape (red-orange), two radii
    al = Image.new('L', (n, n), 0); al.paste(cr.split()[3], (cx, cyp))
    for rad, strength, tint in ((4.5, 0.55, (255, 70, 60)), (11.0, 0.40, (255, 120, 70))):
        g = al.filter(ImageFilter.GaussianBlur(rad * scale * s)).point(lambda v, k=strength: int(min(255, v * k * 1.8)))
        img = Image.alpha_composite(img, Image.merge('RGBA', (Image.new('L', (n, n), tint[0]), Image.new('L', (n, n), tint[1]), Image.new('L', (n, n), tint[2]), g)))
    layer = Image.new('RGBA', (n, n), (0, 0, 0, 0)); layer.paste(cr, (cx, cyp)); img = Image.alpha_composite(img, layer)
    # lettering (EXVIUS under the crystal's tip, ULTIMATE below it)
    r1 = top + CRYSTAL_H - OVERLAP
    fill, outl, boxes = text_layer(n, s, [('EXVIUS', CAP1, r1), ('ULTIMATE', CAP2, r1 + CAP1 + 3.0)], scale, 0)
    if mono:   # u10 themed-icon layer: one flat silhouette (crystal + lettering), no glow or outline; Android tints it
        a = ImageChops.lighter(layer.split()[3], fill); m = Image.new('RGBA', (n, n), (255, 255, 255, 0)); m.putalpha(a); return m
    # shadow, outline, gradient fill
    sh = outl.filter(ImageFilter.GaussianBlur(0.9 * scale * s)); sh = ImageChops.offset(sh, 0, int(round(0.9 * scale * s))).point(lambda v: int(v * 0.85))
    img = Image.alpha_composite(img, Image.merge('RGBA', (Image.new('L', (n, n), 0), Image.new('L', (n, n), 0), Image.new('L', (n, n), 8), sh)))
    img = Image.alpha_composite(img, Image.merge('RGBA', (Image.new('L', (n, n), 8), Image.new('L', (n, n), 12), Image.new('L', (n, n), 34), outl)))
    y = np.arange(n, dtype=np.float32)[:, None]
    y0 = min(b[0] for b in boxes); y1 = max(b[1] for b in boxes)
    t = np.clip((y - y0) / max(1.0, (y1 - y0)), 0, 1)
    top_c = np.array([255, 255, 255], np.float32); bot_c = np.array([201, 214, 244], np.float32)
    grad = (top_c[None, None, :] * (1 - t[..., None]) + bot_c[None, None, :] * t[..., None]) * np.ones((1, n, 1), np.float32)
    gimg = Image.fromarray(grad.astype(np.uint8), 'RGB').convert('RGBA'); gimg.putalpha(fill)
    return Image.alpha_composite(img, gimg)

def full(s, scale=1.0):
    n = int(round(W * s)); return background(n, s), foreground(n, s, scale)

def mono(s, scale=0.84):
    return foreground(int(round(W * s)), s, scale, True)

def visible_window(img, s):
    n = img.size[0]; half = int(round(36 * s)); c = n // 2
    return img.crop((c - half, c - half, c + half, c + half))

def squircle_mask(size, power=5.0):
    y, x = np.mgrid[0:size, 0:size].astype(np.float32); u = (x + 0.5) / size * 2 - 1; v = (y + 0.5) / size * 2 - 1
    # soft 1px edge
    k = (np.abs(u) ** power + np.abs(v) ** power) ** (1 / power)
    return Image.fromarray(np.clip((1 - k) * size / 2 + 0.5, 0, 1).__mul__(255).astype(np.uint8), 'L')

def circle_mask(size):
    m = Image.new('L', (size * 4, size * 4), 0); ImageDraw.Draw(m).ellipse((0, 0, size * 4 - 1, size * 4 - 1), fill=255); return m.resize((size, size), Image.LANCZOS)

def rounded_mask(size, r=0.2):
    m = Image.new('L', (size * 4, size * 4), 0); ImageDraw.Draw(m).rounded_rectangle((0, 0, size * 4 - 1, size * 4 - 1), radius=int(size * 4 * r), fill=255); return m.resize((size, size), Image.LANCZOS)

def legacy(size, kind):
    s = size / 72.0; bg, fg = full(s, 1.0 if kind == 'square' else 0.84)
    ic = visible_window(Image.alpha_composite(bg, fg), s).resize((size, size), Image.LANCZOS) if abs(visible_window(bg, s).size[0] - size) > 1 else visible_window(Image.alpha_composite(bg, fg), s)
    ic = ic.convert('RGBA'); ic.putalpha(rounded_mask(size, 0.2) if kind == 'square' else circle_mask(size)); return ic

DENS = {'mdpi': 1, 'hdpi': 1.5, 'xhdpi': 2, 'xxhdpi': 3, 'xxxhdpi': 4}
def write_res(res):
    for d, k in DENS.items():
        out = os.path.join(res, 'mipmap-' + d); os.makedirs(out, exist_ok=True)
        bg, fg = full(k, 0.84); bg.convert('RGB').save(os.path.join(out, 'ic_launcher_ultimate_bg.png'), optimize=True); fg.save(os.path.join(out, 'ic_launcher_ultimate_fg.png'), optimize=True)
        fg.save(os.path.join(out, 'ic_launcher_ultimate_round_fg.png'), optimize=True)
        mono(k).save(os.path.join(out, 'ic_launcher_ultimate_mono.png'), optimize=True)
        sz = int(round(48 * k)); legacy(sz, 'square').save(os.path.join(out, 'ic_launcher_ultimate.png'), optimize=True); legacy(sz, 'round').save(os.path.join(out, 'ic_launcher_ultimate_round.png'), optimize=True)
    a = os.path.join(res, 'mipmap-anydpi-v26'); os.makedirs(a, exist_ok=True)
    xml = '<?xml version="1.0" encoding="utf-8"?>\n<adaptive-icon xmlns:android="http://schemas.android.com/apk/res/android">\n    <background android:drawable="@mipmap/ic_launcher_ultimate_bg"/>\n    <foreground android:drawable="@mipmap/%s"/>\n</adaptive-icon>\n'
    open(os.path.join(a, 'ic_launcher_ultimate.xml'), 'w').write(xml % 'ic_launcher_ultimate_fg')
    open(os.path.join(a, 'ic_launcher_ultimate_round.xml'), 'w').write(xml % 'ic_launcher_ultimate_round_fg')
    # Android 13+ themed icons: same icon plus a monochrome layer (older Android never reads this folder)
    a33 = os.path.join(res, 'mipmap-anydpi-v33'); os.makedirs(a33, exist_ok=True)
    xml33 = xml.replace('</adaptive-icon>', '    <monochrome android:drawable="@mipmap/ic_launcher_ultimate_mono"/>\n</adaptive-icon>')
    open(os.path.join(a33, 'ic_launcher_ultimate.xml'), 'w').write(xml33 % 'ic_launcher_ultimate_fg')
    open(os.path.join(a33, 'ic_launcher_ultimate_round.xml'), 'w').write(xml33 % 'ic_launcher_ultimate_round_fg')

def previews(outdir):
    os.makedirs(outdir, exist_ok=True)
    # master: the icon at the largest size where the crystal art is still 1:1 (never upscaled), centred on a dark 1024 canvas
    s = SRC_H / CRYSTAL_H                                           # px per dp where the crystal is exactly its source size
    bg, fg = full(s, 1.0); ic = visible_window(Image.alpha_composite(bg, fg), s); sz = ic.size[0]
    ic.putalpha(squircle_mask(sz))
    canvas = Image.new('RGBA', (1024, 1024), (7, 9, 22, 255)); yy, xx = np.mgrid[0:1024, 0:1024].astype(np.float32)
    v = np.clip(1 - np.sqrt((xx - 512) ** 2 + (yy - 512) ** 2) / 760, 0, 1)[..., None]
    canvas = Image.fromarray((np.array([7, 9, 22], np.float32) + v * np.array([20, 20, 44], np.float32)).astype(np.uint8), 'RGB').convert('RGBA')
    canvas.alpha_composite(ic, ((1024 - sz) // 2, (1024 - sz) // 2)); canvas.convert('RGB').save(os.path.join(outdir, 'u10-icon-master.png'), optimize=True)
    # home-screen preview: the xxxhdpi launcher icon (as the phone draws it: squircle) plus round and old-style, with labels
    S = 192; sk = S / 72.0
    bgd, fgd = full(4, 0.84); ad = visible_window(Image.alpha_composite(bgd, fgd), 4)    # 288 px window
    ad = ad.resize((S, S), Image.LANCZOS); ad.putalpha(squircle_mask(S))
    rd = visible_window(Image.alpha_composite(*(lambda a, b: (a, b))(*full(4, 0.84))), 4).resize((S, S), Image.LANCZOS); rd.putalpha(circle_mask(S))
    lg = legacy(S, 'square')
    pv = Image.new('RGBA', (960, 460), (0, 0, 0, 255)); yy, xx = np.mgrid[0:460, 0:960].astype(np.float32)
    wall = np.stack([20 + 30 * (yy / 460), 34 + 40 * (yy / 460) + 10 * (xx / 960), 74 + 70 * (1 - yy / 460)], -1)
    pv = Image.fromarray(np.clip(wall, 0, 255).astype(np.uint8), 'RGB').convert('RGBA')
    d = ImageDraw.Draw(pv); lab = ImageFont.truetype('/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf', 26)
    for i, (im, name) in enumerate(((ad, 'Exvius Ultimate'), (rd, 'round icon'), (lg, 'older phones'))):
        x = 80 + i * 300; sh = Image.new('RGBA', pv.size, (0, 0, 0, 0)); m = Image.new('L', pv.size, 0); m.paste(im.split()[3], (x, 90))
        pv = Image.alpha_composite(pv, Image.merge('RGBA', (Image.new('L', pv.size, 0), Image.new('L', pv.size, 0), Image.new('L', pv.size, 0), m.filter(ImageFilter.GaussianBlur(8)).point(lambda a: int(a * 0.5)))))
        pv.alpha_composite(im, (x, 80)); d = ImageDraw.Draw(pv)
        tw = d.textlength(name, font=lab); d.text((x + S / 2 - tw / 2 + 1, 290 + 1), name, font=lab, fill=(0, 0, 0, 160)); d.text((x + S / 2 - tw / 2, 290), name, font=lab, fill=(255, 255, 255, 255))
    # themed-icon (monochrome) preview: the layer tinted light-blue on a dark circle, as Android 13+ would draw it
    mo = mono(4); bgc = Image.new('RGBA', mo.size, (40, 52, 90, 255)); tint = Image.new('RGBA', mo.size, (200, 220, 255, 255)); tint.putalpha(mo.split()[3])
    th = visible_window(Image.alpha_composite(bgc, tint), 4).resize((S, S), Image.LANCZOS); th.putalpha(circle_mask(S))
    mp = Image.new('RGB', (S + 40, S + 40), (20, 30, 60)); mp.paste(th.convert('RGB'), (20, 20), th.split()[3]); mp.save(os.path.join(outdir, 'u10-icon-themed-preview.png'), optimize=True)
    pv.convert('RGB').save(os.path.join(outdir, 'u10-icon-preview.png'), optimize=True)

if __name__ == '__main__':
    res = sys.argv[1]; write_res(res)
    if '--preview' in sys.argv: previews(sys.argv[sys.argv.index('--preview') + 1])
    print('icon written to', res)
