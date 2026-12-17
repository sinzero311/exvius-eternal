#!/usr/bin/env python3
"""Renders raid preview sheets. Picks the next free vf-preview number >= 400 and never overwrites."""
import json, os, re, glob
from PIL import Image, ImageDraw, ImageFont
R = '/workspace/vision-forge/raid'
PV = '/workspace/vision-forge/previews'
FONT = '/workspace/vision-forge/web/assets/font/FOT-SkipStd-E.otf'
d = json.load(open(os.path.join(R, 'pete_raid.json')))

def next_num():
    nums = [int(m.group(1)) for f in os.listdir(PV) for m in [re.match(r'vf-preview-([0-9]+)', f)] if m]
    return max(max(nums) + 1, 400)

def save(im):
    n = next_num()
    p = os.path.join(PV, 'vf-preview-%03d.png' % n)
    assert not os.path.exists(p)
    im.save(p)
    print(p)
    return p

F = lambda s: ImageFont.truetype(FONT, s)
BG, FG, GOLD, BLUE, LINE = (14, 20, 48), (235, 240, 255), (255, 215, 106), (159, 216, 255), (70, 90, 150)
fm = lambda n: f"{n:,}"

def table(dr, x, y, cols, rows, widths, size=20, rh=30):
    f = F(size); fb = F(size)
    cx = x
    for c, wdt in zip(cols, widths):
        dr.text((cx + 6, y), c, font=fb, fill=GOLD); cx += wdt
    y += rh
    dr.line((x, y - 4, x + sum(widths), y - 4), fill=LINE, width=2)
    for r in rows:
        cx = x
        for v, wdt in zip(r, widths):
            dr.text((cx + 6, y), str(v), font=f, fill=FG); cx += wdt
        y += rh
    return y

def header(dr, title, sub):
    dr.text((30, 22), title, font=F(40), fill=FG)
    dr.text((30, 74), sub, font=F(22), fill=BLUE)

out = []
# 1: art sheet
W, H = 1280, 900
im = Image.new('RGB', (W, H), BG); dr = ImageDraw.Draw(im)
header(dr, 'Steamboat Pete Raid: banner art', '1928 Steamboat Pete (no peg leg), Vision banner and Pete event tile styles')
tile = Image.open(os.path.join(R, 'art/vision_event_773604000.png'))
lst = Image.open(os.path.join(R, 'art/vision_banner_7770011.png'))
det = Image.open(os.path.join(R, 'art/vision_banner_7770011_1.png'))
im.paste(tile, (30, 120)); dr.text((30, 366), 'Event tile 640x240  (vision_event_773604000.png)', font=F(20), fill=GOLD)
im.paste(lst, (30, 410)); dr.text((30, 576), 'Coin summon list banner 640x160  (vision_banner_7770011.png)', font=F(20), fill=GOLD)
im.paste(det, (700, 120)); dr.text((700, 518), 'Coin summon detail banner 640x392', font=F(20), fill=GOLD)
dr.text((700, 546), '(vision_banner_7770011_1.png)', font=F(20), fill=GOLD)
ref = Image.open('/workspace/vision-forge/raid/src-copy/pack/vision-pack/native/en/sd/area/vision_event_773601000.png')
im.paste(ref, (30, 620)); dr.text((700, 620), 'For comparison: existing Pete tile', font=F(20), fill=BLUE)
dr.text((700, 650), 'Steamboat Showdown (773601000)', font=F(20), fill=BLUE)
out.append(save(im))

# 2: difficulties, points, ids, milestones
W, H = 1700, 1180
im = Image.new('RGB', (W, H), BG); dr = ImageDraw.Draw(im)
header(dr, 'Steamboat Pete Raid: difficulties, points, milestones', 'Modeled on March on Ifrit (722) and Destroy the Machine Lifeform (2022) (9913)')
rows = [[x['label'], x['mission_id'], x['recommended_level'], '1 orb', fm(x['boss_hp']), fm(x['base_points_full_damage']), x['base_coins_full_damage_level1']] for x in d['difficulties']]
y = table(dr, 30, 120, ['Level', 'Mission', 'Rec. level', 'Cost', 'Pete HP', 'Base points', 'Base coins'], rows, [90, 140, 120, 90, 140, 140, 130])
y += 14
dr.text((30, y), 'Points = base x damage/HP, plus (raid level - 1) x 8%.  Coins = points / 10.', font=F(19), fill=FG)
y += 28
dr.text((30, y), 'Bonus unit proposal: Steamboat Mickey +50% (needs loader support).', font=F(19), fill=FG)
y += 46
ids = [['Event area / dungeon', '773604000 / 773604100'], ['Missions', '773604101 - 773604104'], ['Pete Raid Coin', '776900001'], ['Coin summon banner', '7770011'], ['Exchange shop', '773604500 (proposed)'], ['Boss parts (reused)', '773501010 - 773501040']]
table(dr, 1000, 120, ['Proposed id', ''], ids, [260, 330])
ms = d['milestones']['steps']
cols = 3; per = (len(ms) + cols - 1) // cols
dr.text((30, y), 'Milestone rewards (59 steps, thresholds of event 9913)', font=F(26), fill=BLUE)
y += 40
for c in range(cols):
    part = ms[c * per:(c + 1) * per]
    table(dr, 30 + c * 555, y, ['Points', 'Reward'], [[fm(s['points']), f"{s['reward']['name']} x{fm(s['reward']['count'])}"] for s in part], [130, 420], size=17, rh=25)
out.append(save(im))

# 3: boxes + shop
W, H = 1900, 1640
im = Image.new('RGB', (W, H), BG); dr = ImageDraw.Draw(im)
header(dr, 'Steamboat Pete Raid: coin summon boxes and exchange shop', '400 Pete Raid Coins per draw, 5 boxes (300/300/500/500/500), 840,000 coins to empty all boxes')
y0 = 150
for i, b in enumerate(d['coin_summon']['boxes']):
    x = 30 + (i % 3) * 470
    y = y0 + (i // 3) * 620
    dr.text((x, y), f"Box {b['box']}: {b['prizes']} prizes", font=F(24), fill=BLUE)
    rows = [[f"{e['reward']['name']} x{fm(e['reward']['count'])}", e['copies'], '*' if e['featured'] else ''] for e in b['contents']]
    table(dr, x, y + 34, ['Prize', 'Copies', 'Feat.'], rows, [320, 80, 50], size=15, rh=21)
dr.text((30, 104), '* = featured prize (all featured prizes must be drawn before moving to the next box). After box 5: unlimited standard pool.', font=F(18), fill=FG)
x = 1450
dr.text((x, y0), 'Pete Raid Exchange', font=F(24), fill=BLUE)
rows = [[f"{s['item']['name']} x{fm(s['item']['count'])}", fm(s['price_coins']), s['buy_limit']] for s in d['exchange_shop']['items']]
table(dr, x, y0 + 34, ['Item', 'Price', 'Limit'], rows, [320, 80, 55], size=15, rh=21)
out.append(save(im))
