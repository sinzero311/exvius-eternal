#!/usr/bin/env python3
"""Steamboat Pete Raid banner art (Vision Forge).
Event tile 640x240 in the style of tools/boss_maker.py tile(); coin summon banners 640x160 / 640x392
in the style of web/js/main.js makeBanners(). Figure: pd-units/pete/src/pete_cutout.png (1928 Pete, no peg leg, faces right)."""
import os
from PIL import Image, ImageDraw, ImageFont, ImageOps, ImageFilter

VF = '/workspace/vision-forge'
OUT = os.path.join(VF, 'raid', 'art')
FONT = os.path.join(VF, 'web', 'assets', 'font', 'FOT-SkipStd-E.otf')
PETE = os.path.join(VF, 'pd-units', 'pete', 'src', 'pete_cutout.png')
RIVER = os.path.join(VF, 'pd-units', 'pete', 'src', 'pete_event_bg_src_a.jpg')
BANNER_BG = os.path.join(VF, 'web', 'assets', 'battle', 'battle_bg_0516_01.jpg')

def font(px): return ImageFont.truetype(FONT, px)

def pete(height, face_left=True):
    fig = Image.open(PETE).convert('RGBA')
    fig = fig.crop(fig.getbbox())
    k = height / fig.height
    fig = fig.resize((round(fig.width * k), height), Image.LANCZOS)
    return ImageOps.mirror(fig) if face_left else fig

def tile(dst, title='STEAMBOAT PETE RAID', sub='Raid Boss: Steamboat Pete'):
    W, H = 640, 240
    bg = Image.open(RIVER).convert('RGB'); k = W / bg.width
    bg = bg.resize((W, round(bg.height * k)), Image.LANCZOS)
    top = max(0, (bg.height - H) // 2)
    im = ImageOps.grayscale(bg.crop((0, top, W, top + H))).convert('RGBA')
    fig = pete(300)
    im.alpha_composite(fig, (W - fig.width - 10, 4))
    shade = Image.new('RGBA', (W, H), (0, 0, 0, 0)); d = ImageDraw.Draw(shade)
    d.rectangle((0, 150, W, H), fill=(0, 0, 0, 150)); im.alpha_composite(shade.filter(ImageFilter.GaussianBlur(6)))
    d = ImageDraw.Draw(im)
    # keep text clear of the figure: left edge of Pete is about x=W-fig.width-10, but his boots reach further left
    limit = W - fig.width + 40
    size = 44
    while size > 20 and 22 + d.textlength(title, font=font(size)) > limit: size -= 2
    d.text((22, 160), title, font=font(size), fill=(255, 255, 255), stroke_width=3, stroke_fill=(0, 0, 0))
    ssize = 20
    while ssize > 14 and 24 + d.textlength(sub, font=font(ssize)) > limit: ssize -= 1
    d.text((24, 208), sub, font=font(ssize), fill=(225, 225, 225), stroke_width=2, stroke_fill=(0, 0, 0))
    im.convert('RGB').save(dst, optimize=True)

def banner(w, h, dst, story):
    bg = Image.open(BANNER_BG).convert('RGB')
    k = max(w / bg.width, h / bg.height)
    bg = bg.resize((round(bg.width * k), round(bg.height * k)), Image.LANCZOS)
    im = bg.crop(((bg.width - w) // 2, (bg.height - h) // 2, (bg.width - w) // 2 + w, (bg.height - h) // 2 + h)).convert('RGBA')
    g = Image.new('RGBA', (w, h)); gd = ImageDraw.Draw(g)
    for x in range(w):
        t = x / (w - 1)
        if t < .55: a = .92 + (.55 - .92) * (t / .55)
        else: a = .55 + (.05 - .55) * ((t - .55) / .45)
        gd.line((x, 0, x, h), fill=(6, 10, 40, round(a * 255)))
    im.alpha_composite(g)
    fig = pete(h - 10)
    dw = fig.width
    x0 = min(w - dw - 14, w * 0.62 + (w * 0.38 - dw) / 2)
    im.alpha_composite(fig, (round(x0), h - 4 - fig.height))
    d = ImageDraw.Draw(im)
    def txt(t, px, X, Y, fill):
        d.text((X, Y), t, font=font(px), fill=fill, stroke_width=max(4, px // 5) // 1, stroke_fill=(5, 10, 36), anchor='ls')
    big = h > 200
    txt('VISION CREATION STATION', 22 if big else 16, 20, 46 if big else 30, '#9fd8ff')
    tsize = 54 if big else 40
    while tsize > 24 and 20 + d.textlength('Steamboat Pete Raid', font=font(tsize)) > (w - 265 if big else w - 215): tsize -= 2
    txt('Steamboat Pete Raid', tsize, 20, 116 if big else 82, '#ffffff')
    txt('Pete Raid Coin Summon', 26 if big else 20, 20, 156 if big else 116, '#ffd76a')
    if big:
        f = font(19); words = story.split(); line = ''; y = 200
        for wd in words:
            if d.textlength((line + wd).strip(), font=f) > 330:
                d.text((22, y), line.strip(), font=f, fill='#e8eefc', anchor='ls'); line = ''; y += 26
                if y > 330: break
            line += wd + ' '
        if line and y <= 330: d.text((22, y), line.strip(), font=f, fill='#e8eefc', anchor='ls')
    d.rectangle((1, 1, w - 2, h - 2), outline=(160, 200, 255, 217), width=3)
    im.convert('RGB').save(dst, optimize=True)

if __name__ == '__main__':
    story = ('Spend Pete Raid Coins to open the raid boxes. Each box holds '
             'Vision shards, pots and Trust Moogles, and the featured prizes sit at the top of every box.')
    tile(os.path.join(OUT, 'vision_event_773604000.png'))
    banner(640, 160, os.path.join(OUT, 'vision_banner_7770011.png'), story)
    banner(640, 392, os.path.join(OUT, 'vision_banner_7770011_1.png'), story)
    print('ok')
