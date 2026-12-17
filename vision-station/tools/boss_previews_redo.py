#!/usr/bin/env python3
"""Pete art-redo previews 158-169. Never overwrites an existing preview."""
import json, os, sys, glob, hashlib
from PIL import Image, ImageDraw, ImageFont
VF = '/workspace/vision-forge'; OUT = VF + '/previews'; N0 = 158
pack = sys.argv[1]; did = '773501400'
FONT = VF + '/boss-work/ga/assets/font/FOT-SkipStd-E.otf'
f = lambda s: ImageFont.truetype(FONT, s)
REF = VF + '/pd-units/pete/ref/commons/'
def save(im, k, what):
    assert 0 <= k <= 11
    p = os.path.join(OUT, 'vf-preview-%d.png' % (N0 + k))
    if os.path.exists(p): raise SystemExit('exists, not overwriting: ' + p)
    im.convert('RGB').save(p); print(p, what)
def checker(w, h, s=12):
    im = Image.new('RGBA', (w, h), (200, 200, 200, 255)); d = ImageDraw.Draw(im)
    for y in range(0, h, s):
        for x in range(0, w, s):
            if (x // s + y // s) % 2: d.rectangle((x, y, x + s - 1, y + s - 1), fill=(235, 235, 235, 255))
    return im
def fit(im, w, h):
    k = min(w / im.width, h / im.height); return im.resize((max(1, round(im.width * k)), max(1, round(im.height * k))), Image.LANCZOS)
BG = (30, 30, 34, 255)
atlas = Image.open(pack + '/art/monster/monster_anime_%s.png' % did).convert('RGBA')
icon = Image.open(pack + '/art/monster/monster_icon_%s.png' % did).convert('RGBA')
fr0 = atlas.crop((0, 0, 200, 200))
cut = Image.open(VF + '/pd-units/pete/pete_frame27_cutout.png').convert('RGBA')
old_atlas = Image.open(VF + '/pd-units/pete/bak-art-pre-redo/monster_anime_%s.png' % did).convert('RGBA')
old_icon = Image.open(VF + '/pd-units/pete/bak-art-pre-redo/monster_icon_%s.png' % did).convert('RGBA')
frame27 = Image.open(REF + 'Steamboat_Willie__1928__27.jpg').convert('RGB')

# 158 side-by-side: film frame | traced cutout | sprite | icon
im = Image.new('RGBA', (1500, 640), BG); d = ImageDraw.Draw(im)
d.text((20, 12), 'Pete art redo: real 1928 film frame vs new sprite and icon', font=f(26), fill='white')
a = fit(frame27, 560, 520); im.paste(a, (20, 70)); d.text((20, 600), 'Film frame: Commons "Steamboat Willie (1928) 27.jpg"', font=f(16), fill=(210, 210, 210))
b = fit(cut, 400, 520); bg = checker(*b.size); bg.alpha_composite(b); im.paste(bg, (600, 70)); d.text((600, 600), 'Traced cutout from that frame', font=f(16), fill=(210, 210, 210))
c = fr0.resize((400, 400), Image.NEAREST); bg = checker(400, 400); bg.alpha_composite(c); im.paste(bg, (1020, 70)); d.text((1020, 476), 'monster_anime_%s frame 0 (2x)' % did, font=f(16), fill=(210, 210, 210))
ic = icon.resize((100, 100), Image.NEAREST); bg = checker(100, 100); bg.alpha_composite(ic); im.paste(bg, (1020, 500)); d.text((1130, 540), 'icon %s' % did, font=f(16), fill=(210, 210, 210))
save(im, 0, 'side-by-side film frame / sprite / icon')

# 159 sprite sheet + icon
im = Image.new('RGBA', (1100, 660), BG); d = ImageDraw.Draw(im)
d.text((20, 14), 'Steamboat Pete - new enemy sprite (400x400 atlas, 200x200 frames, shown 1.25x)', font=f(22), fill='white')
for i, lab in enumerate(['frame 0 idle', 'frame 1 idle bob', 'frame 2 idle', 'frame 3 attack flash']):
    fr = atlas.crop(((i % 2) * 200, (i // 2) * 200, (i % 2) * 200 + 200, (i // 2) * 200 + 200)).resize((250, 250), Image.NEAREST)
    bg = checker(250, 250); bg.alpha_composite(fr); x = 20 + i * 270; im.paste(bg, (x, 60)); d.text((x, 316), lab, font=f(18), fill=(220, 220, 220))
ic = icon.resize((272, 272), Image.NEAREST); bg = checker(272, 272); bg.alpha_composite(ic); im.paste(bg, (20, 360))
d.text((310, 380), 'monster_icon_%s.png (136x136, shown 2x)' % did, font=f(18), fill=(220, 220, 220))
d.text((310, 420), 'Tall stovepipe hat, black ears, long muzzle, black shirt, light overalls', font=f(18), fill=(220, 220, 220))
d.text((310, 450), 'with straps and buttons, big belly, one shoe, peg leg. Traced from the film.', font=f(18), fill=(220, 220, 220))
d.text((310, 480), 'Frame layout and timelines copied from Mad Ogre (2050461), unchanged.', font=f(18), fill=(220, 220, 220))
save(im, 1, 'sprite sheet + icon')

# 160 battle mock-up
bgsrc = Image.open(VF + '/data-cache/battlebg/battle_bg_0001_01.png').convert('RGBA')
sky = bgsrc.crop((0, 276, 482, 480)).resize((960, 406), Image.LANCZOS)
clouds = bgsrc.crop((0, 492, 482, 540)).resize((960, 96), Image.LANCZOS)
rail = bgsrc.crop((0, 0, 962, 112)).resize((960, 112), Image.LANCZOS)
im = Image.new('RGBA', (960, 640), (20, 24, 40, 255)); im.alpha_composite(sky, (0, 0)); im.alpha_composite(clouds, (0, 330))
d = ImageDraw.Draw(im); d.rectangle((0, 420, 960, 640), fill=(74, 58, 44, 255))
for y in range(430, 640, 26): d.line((0, y, 960, y), fill=(58, 44, 32, 255), width=2)
im.alpha_composite(rail, (0, 380))
fr = fr0.resize((440, 440), Image.NEAREST); im.alpha_composite(fr, (60, 600 - 352))
d = ImageDraw.Draw(im); d.rectangle((0, 0, 960, 44), fill=(0, 0, 0, 170))
d.text((16, 10), 'MOCK-UP, not a game screenshot: real Airship Deck pieces + new Pete sprite', font=f(19), fill='white')
d.rectangle((540, 470, 950, 520), fill=(0, 0, 0, 170)); d.text((552, 482), 'Steamboat Pete  HP 1,500,000 (PRO)', font=f(19), fill='white')
save(im, 2, 'battle mock-up')

# 161 event tiles
tiles = sorted(glob.glob(pack + '/native/en/sd/area/*.png'))
im = Image.new('RGBA', (680, 60 + 270 * len(tiles)), BG); d = ImageDraw.Draw(im)
d.text((20, 16), 'New event tiles (640x240, files/en/sd/area)', font=f(22), fill='white')
for i, t in enumerate(tiles):
    im.paste(Image.open(t).convert('RGBA'), (20, 56 + i * 270)); d.text((20, 56 + i * 270 + 242), os.path.basename(t), font=f(16), fill=(200, 200, 200))
save(im, 3, 'event tiles')

# 162 old vs new
im = Image.new('RGBA', (1300, 560), BG); d = ImageDraw.Draw(im)
d.text((20, 14), 'Before (generated, not Pete) vs after (traced from the 1928 film)', font=f(24), fill='white')
for i, (at, ic_, lab) in enumerate([(old_atlas, old_icon, 'BEFORE'), (atlas, icon, 'AFTER')]):
    x = 20 + i * 640
    fr = at.crop((0, 0, 200, 200)).resize((380, 380), Image.NEAREST); bg = checker(380, 380); bg.alpha_composite(fr); im.paste(bg, (x, 90))
    ii = ic_.resize((200, 200), Image.NEAREST); bg = checker(200, 200); bg.alpha_composite(ii); im.paste(bg, (x + 400, 180))
    d.text((x, 56), lab, font=f(22), fill=(255, 210, 120))
save(im, 4, 'before vs after')

# 163 reference frames used
names = ['Steamboat_Willie__1928__27.jpg', 'Steamboat_Willie__1928__26.jpg', 'Steamboat_Willie__1928__28.jpg', 'Steamboat_Willie__1928__19.jpg',
         'Steamboat_Willie__1928__31.jpg', 'Pete_in_Steamboat_Willie__1928___cropped_.jpg']
im = Image.new('RGBA', (1320, 60 + 2 * 300), BG); d = ImageDraw.Draw(im)
d.text((20, 14), 'Reference frames from the 1928 film (Wikimedia Commons, public domain). Sprite traced from #27.', font=f(22), fill='white')
for i, n in enumerate(names):
    t = fit(Image.open(REF + n).convert('RGB'), 420, 260); x = 20 + (i % 3) * 435; y = 60 + (i // 3) * 300
    im.paste(t, (x, y)); d.text((x, y + 264), n.replace('Steamboat_Willie__1928__', '#').replace('.jpg', ''), font=f(15), fill=(210, 210, 210))
save(im, 5, 'reference frames')

# 164 face/overalls detail: frame crop vs sprite
cr = frame27.crop((775, 60, 1500, 915))
im = Image.new('RGBA', (1200, 640), BG); d = ImageDraw.Draw(im)
d.text((20, 12), 'Detail check: film frame #27 crop next to the new sprite (3x)', font=f(24), fill='white')
a = fit(cr, 520, 560); im.paste(a, (20, 60))
c = fr0.resize((600, 600), Image.NEAREST); bg = checker(600, 600); bg.alpha_composite(c); im.paste(bg, (570, 60))
save(im, 6, 'detail check')

# 165 icon large + film face
im = Image.new('RGBA', (1100, 600), BG); d = ImageDraw.Draw(im)
d.text((20, 12), 'Monster icon %s (136x136, shown 4x) next to the film frame' % did, font=f(24), fill='white')
a = fit(frame27, 500, 520); im.paste(a, (20, 60))
ic = icon.resize((544, 544), Image.NEAREST); bg = checker(544, 544); bg.alpha_composite(ic); im.paste(bg, (540, 56))
save(im, 7, 'icon')

# 166, 167 tiles alone at 1.5x
for k, t in zip((8, 9), tiles):
    ti = Image.open(t).convert('RGB'); ti = ti.resize((960, 360), Image.NEAREST)
    im = Image.new('RGBA', (1000, 430), BG); d = ImageDraw.Draw(im)
    d.text((20, 10), '%s (640x240, shown 1.5x)' % os.path.basename(t), font=f(20), fill='white'); im.paste(ti, (20, 50))
    save(im, k, 'tile')

# 168 tiers card (gameplay unchanged)
prov = json.load(open(pack + '/provenance.json'))
mis = {json.loads(l)['qo3PECw6']: json.loads(l) for l in open(pack + '/tables/engine/F_MISSION_MST.ndjson')}
ch = [json.loads(l) for l in open(pack + '/tables/engine/F_CHALLENGE_MST.ndjson')]
im = Image.new('RGBA', (1180, 700), (24, 26, 30, 255)); d = ImageDraw.Draw(im); y = 16
d.text((20, y), 'Steamboat Pete - boss tiers, skills and quests (gameplay data unchanged by the art redo)', font=f(26), fill='white'); y += 48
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
save(im, 10, 'tiers card')

# 169 checks
val = open('/tmp/val.log').read().strip().splitlines()[-1]
fx = [l.strip() for l in open('/tmp/fixture_boss.log') if 'RESULT' in l or 'phone checks' in l or 'byte-identical' in l]
zp = VF + '/exports-boss/Pete Boss Pack.zip'; sha = hashlib.sha256(open(zp, 'rb').read()).hexdigest()
im = Image.new('RGBA', (1300, 560), (24, 26, 30, 255)); d = ImageDraw.Draw(im); y = 16
d.text((20, y), 'Pete art redo - checks and export', font=f(28), fill='white'); y += 52
lines = ['validate_boss: ' + val] + fx + ['', 'New export: exports-boss/' + os.path.basename(os.path.dirname(pack)),
         'Pete Boss Pack.zip sha256:', sha, '', 'Changed vs previous export: atlas, icon, monster art CPK, both event tiles,',
         'manifest timestamp, provenance art source. All tables, text and rules byte-identical.']
for l in lines:
    d.text((20, y), l, font=f(19), fill='white'); y += 32
save(im, 11, 'checks')
