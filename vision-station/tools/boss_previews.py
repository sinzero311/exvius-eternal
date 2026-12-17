#!/usr/bin/env python3
"""Preview pictures for a Boss maker fragment. Never overwrites: refuses a preview number that already exists.
usage: boss_previews.py <vision-pack dir> <first preview number>"""
import json, os, sys, glob
from PIL import Image, ImageDraw, ImageFont
VF = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
pack, n0 = sys.argv[1], int(sys.argv[2]); OUT = os.path.join(VF, 'previews')
FONT = os.path.join(VF, 'boss-work/ga/assets/font/FOT-SkipStd-E.otf')
f = lambda s: ImageFont.truetype(FONT, s)
man = json.load(open(os.path.join(pack, 'manifest.json'))); boss = man['bosses'][0]; did = boss['dictionary']
art = os.path.join(pack, 'art/monster')
def save(im, k, what):
    p = os.path.join(OUT, 'vf-preview-%d.png' % (n0 + k))
    if os.path.exists(p): raise SystemExit('exists, not overwriting: ' + p)
    im.convert('RGB').save(p); print(p, what)
def checker(w, h, s=16):
    im = Image.new('RGBA', (w, h), (200, 200, 200, 255)); d = ImageDraw.Draw(im)
    for y in range(0, h, s):
        for x in range(0, w, s):
            if (x // s + y // s) % 2: d.rectangle((x, y, x + s - 1, y + s - 1), fill=(235, 235, 235, 255))
    return im
# 1: sprite sheet + icon
atlas = Image.open(os.path.join(art, 'monster_anime_%s.png' % did)).convert('RGBA')
icon = Image.open(os.path.join(art, 'monster_icon_%s.png' % did)).convert('RGBA')
im = Image.new('RGBA', (1180, 560), (30, 30, 34, 255)); d = ImageDraw.Draw(im)
d.text((20, 14), boss['name'] + ' - enemy sprite (game monster format, 400x400 atlas, shown 1.2x)', font=f(22), fill='white')
labels = ['frame 0 idle', 'frame 1 idle', 'frame 2 idle', 'frame 3 attack flash']
for i in range(4):
    fr = atlas.crop(((i % 2) * 200, (i // 2) * 200, (i % 2) * 200 + 200, (i // 2) * 200 + 200)).resize((240, 240), Image.NEAREST)
    bg = checker(240, 240); bg.alpha_composite(fr); x = 20 + i * 260; im.paste(bg, (x, 60))
    d.text((x, 308), labels[i], font=f(18), fill=(220, 220, 220))
ic = icon.resize((272, 272), Image.NEAREST); bgi = checker(272, 272); bgi.alpha_composite(ic); im.paste(bgi, (20, 270 + 70))
d.text((310, 360), 'monster_icon_%s.png (136x136, shown 2x)' % did, font=f(18), fill=(220, 220, 220))
d.text((310, 400), 'Files: monster_anime / cgg / idle_cgs / atk_cgs / icon _%s' % did, font=f(18), fill=(220, 220, 220))
d.text((310, 430), 'Frame layout and timelines copied from Mad Ogre (2050461).', font=f(18), fill=(220, 220, 220))
d.text((310, 460), '1928 Steamboat Willie look: black and white, peg leg, captain cap.', font=f(18), fill=(220, 220, 220))
save(im, 0, 'sprite sheet + icon')
# 2: battle mock-up
bgsrc = Image.open(os.path.join(VF, 'data-cache/battlebg/battle_bg_0001_01.png')).convert('RGBA')
sky = bgsrc.crop((0, 276, 482, 480)).resize((960, 406), Image.LANCZOS)
clouds = bgsrc.crop((0, 492, 482, 540)).resize((960, 96), Image.LANCZOS)
rail = bgsrc.crop((0, 0, 962, 112)).resize((960, 112), Image.LANCZOS)
im = Image.new('RGBA', (960, 640), (20, 24, 40, 255)); im.alpha_composite(sky, (0, 0)); im.alpha_composite(clouds, (0, 330))
d = ImageDraw.Draw(im); d.rectangle((0, 420, 960, 640), fill=(74, 58, 44, 255))
for y in range(430, 640, 26): d.line((0, y, 960, y), fill=(58, 44, 32, 255), width=2)
im.alpha_composite(rail, (0, 380))
fr = atlas.crop((0, 0, 200, 200)).resize((440, 440), Image.NEAREST); im.alpha_composite(fr, (60, 600 - 352))
d = ImageDraw.Draw(im); d.rectangle((0, 0, 960, 44), fill=(0, 0, 0, 170))
d.text((16, 10), 'MOCK-UP, not a game screenshot: real Airship Deck (bg 100021) pieces + Pete', font=f(19), fill='white')
d.rectangle((540, 470, 950, 520), fill=(0, 0, 0, 170)); d.text((552, 482), 'Steamboat Pete  HP 1,500,000 (PRO)', font=f(19), fill='white')
save(im, 1, 'battle mock-up')
# 3: event tiles
tiles = sorted(glob.glob(os.path.join(pack, 'native/en/sd/area/*.png')))
im = Image.new('RGBA', (680, 60 + 270 * len(tiles)), (30, 30, 34, 255)); d = ImageDraw.Draw(im)
d.text((20, 16), 'Event tiles (640x240, files/en/sd/area)', font=f(22), fill='white')
for i, t in enumerate(tiles):
    im.paste(Image.open(t).convert('RGBA'), (20, 56 + i * 270)); d.text((20, 56 + i * 270 + 242), os.path.basename(t), font=f(16), fill=(200, 200, 200))
save(im, 2, 'event tiles')
# 4: tiers, skills, quests, rewards card
prov = json.load(open(os.path.join(pack, 'provenance.json')))
mis = {json.loads(l)['qo3PECw6']: json.loads(l) for l in open(os.path.join(pack, 'tables/engine/F_MISSION_MST.ndjson'))}
ch = [json.loads(l) for l in open(os.path.join(pack, 'tables/engine/F_CHALLENGE_MST.ndjson'))]
im = Image.new('RGBA', (1180, 700), (24, 26, 30, 255)); d = ImageDraw.Draw(im); y = 16
d.text((20, y), 'Steamboat Pete - boss tiers, skills and quests', font=f(28), fill='white'); y += 48
d.text((20, y), 'Tier   Part id      HP          Lv   Actions   Numbers copied from', font=f(19), fill=(255, 210, 120)); y += 30
for k, t in sorted(prov['tiers'].items()):
    d.text((20, y), '%-5s  %s  %-11s %-4s %-8s  Behemoth King %s (quest %s)' % (t['code'], t['part'], '{:,}'.format(int(t['hp'])), t['level'], t['actions'], t['from_part'], t['from_mission']), font=f(19), fill='white'); y += 28
y += 12; d.text((20, y), 'Skills (slot order kept so the copied Mad Ogre AI fires them):', font=f(19), fill=(255, 210, 120)); y += 30
for s in prov['boss']['skills']:
    d.text((20, y), '%d. %-18s  (copy of Mad Ogre "%s", skill %s)' % (s['slot'], s['name'], s['was'], s['from']), font=f(19), fill='white'); y += 28
y += 12; d.text((20, y), 'Quests:', font=f(19), fill=(255, 210, 120)); y += 30
for mid, m in mis.items():
    rw = [c['dX6cor8j'] for c in ch if c['qo3PECw6'] == mid]
    d.text((20, y), '%s  %-26s rewards: %s' % (mid, m['G4L0YIB2'], ', '.join(('Elixir x' + r.split(':')[2]) if r.startswith('20:101002100') else ('%s lapis' % r.split(':')[2]) for r in rw)), font=f(18), fill='white'); y += 28
y += 12; d.text((20, y), 'Drops: megacrysts, copied from the real Ogre 205041010. Riverboat Rumble wave 1 = real Iron Bat group 505007031.', font=f(16), fill=(200, 200, 200))
save(im, 3, 'tiers card')
