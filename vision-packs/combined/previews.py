# Combined pack previews (drawn from the combined pack's own files). Writes combined/prev/ (scratch); copied to previews/ without overwriting.
import json, glob, os, sys
from PIL import Image, ImageDraw, ImageFont
P = sys.argv[1]; OUT = '/workspace/vision-forge/combined/prev/'; os.makedirs(OUT, exist_ok=True)
def font(sz, b=False): return ImageFont.truetype('/usr/share/fonts/truetype/dejavu/DejaVuSans%s.ttf' % ('-Bold' if b else ''), sz)
BG = '#0b1330'; GOLD = '#ffd36b'; PALE = '#ffe9a8'; SUB = '#9fb2d8'
man = json.load(open(P + 'manifest.json'))
def fit(d, x, y, t, f, w, fill):
    while d.textlength(t, font=f) > w and f.size > 10: f = font(f.size - 1, 'Bold' in f.path)
    d.text((x, y), t, font=f, fill=fill)
# 1. summon list: every banner list picture, as the summon screen lists them
bs = [json.load(open(f)) for f in sorted(glob.glob(P + 'rules/summon/full/*.json'), key=lambda f: int(os.path.basename(f)[:-5]))]
order = man['banners']; bs.sort(key=lambda b: order.index(str(b['id'])))
S = 0.75; BW, BH = int(640 * S), int(160 * S); CW = BW + 30; RH = BH + 46; cols = 2; rows = (len(bs) + 1) // 2
W = 30 + cols * CW; H = 110 + rows * RH + 20
im = Image.new('RGB', (W, H), BG); d = ImageDraw.Draw(im)
fit(d, 20, 16, 'Combined Vision Pack: summon list (%d banners, list pictures at 75%%)' % len(bs), font(22, True), W - 40, GOLD)
d.text((20, 52), 'Order as in the pack manifest; the loader puts them at the top of the game\'s summon list. Pictures are the pack\'s own files.', font=font(15), fill=SUB)
for i, b in enumerate(bs):
    c, r = i % cols, i // cols; x, y = 20 + c * CW, 96 + r * RH
    pool = ', '.join(p['unit_id'] for p in b['pool'])
    fit(d, x, y, '%s  %s' % (b['id'], b.get('name', '')), font(16, True), BW, PALE)
    fit(d, x, y + 21, 'pool: ' + pool, font(13), BW, SUB)
    pic = Image.open(P + 'rules/assets/banner_art/' + b['art']['banner']).convert('RGB').resize((BW, BH), Image.LANCZOS)
    im.paste(pic, (x, y + 40))
im.save(OUT + 'summon_list.png'); print('summon_list', im.size, [b['id'] for b in bs])
# 2. event list: every event tile (640x240) with its name, area id and quests
ev = man['events']; arch = json.load(open(P + 'rules/vision_event_archive.json'))['events']; eart = json.load(open(P + 'rules/vision_event_art.json'))['events']
S = 0.75; TW, TH = int(640 * S), int(240 * S); CW = TW + 30; RH = TH + 64; cols = 2; rows = (len(ev) + 1) // 2
W = 30 + cols * CW; H = 110 + rows * RH + 20
im = Image.new('RGB', (W, H), BG); d = ImageDraw.Draw(im)
d.text((20, 16), 'Combined Vision Pack: event list (%d events, tiles 640x240 shown at 75%%)' % len(ev), font=font(22, True), fill=GOLD)
d.text((20, 52), 'Area ids for the phone\'s event list; our events go first, the real list follows unchanged. Tiles are the pack\'s own files.', font=font(15), fill=SUB)
for i, e in enumerate(ev):
    c, r = i % cols, i // cols; x, y = 20 + c * CW, 96 + r * RH
    fit(d, x, y, e['name'], font(17, True), TW, PALE)
    fit(d, x, y + 23, 'area %s  dungeon %s  quests %s-%s (%d)' % (e['area'], e['dungeon'], e['missions'][0], e['missions'][-1][-3:], len(e['missions'])), font(13), TW, SUB)
    pic = Image.open(P + 'native/en/sd/area/' + eart[e['area']]['filename']).convert('RGB').resize((TW, TH), Image.LANCZOS)
    im.paste(pic, (x, y + 46))
im.save(OUT + 'event_list.png'); print('event_list', im.size)
# 3. contents card
vu = json.load(open(P + 'vision_units.json'))['units']
U = {r['3HriTp6B']: r for r in (json.loads(l) for l in open(P + 'tables/engine/F_UNIT_MST.ndjson') if l.strip())}
banner_of = {p['unit_id']: str(b['id']) for b in bs for p in b['pool']}
rowsU = []
for u in vu:
    if u['unit_id'].endswith('27'): continue
    nva = u['unit_id'][:-2] + '27'
    rowsU.append((u['name'], u['unit_id'] + ' / ' + nva, U[u['unit_id']]['Z0EN6jSh'] + ' / ' + U[nva]['Z0EN6jSh'], banner_of.get(u['unit_id'], '-'), u.get('role_name', '')))
RHh = 30; W = 1300; H = 150 + (len(rowsU) + 1) * RHh + 70 + (len(ev) + 1) * RHh + 40
im = Image.new('RGB', (W, H), BG); d = ImageDraw.Draw(im)
d.text((20, 16), 'Combined Vision Pack: what is inside', font=font(24, True), fill=GOLD)
d.text((20, 54), '%d units (%d creations, NV + NVA each), %d summon banners, %d bosses, %d events / %d quests. Loader needed: u14.' % (len(vu), len(rowsU), len(bs), len(man['bosses']), len(ev), sum(len(e['missions']) for e in ev)), font=font(16), fill='#ffffff')
d.text((20, 82), 'Lion-O is the re-export with the NVA Hurt-pose fix; everything else is byte-for-byte from its source pack.', font=font(15), fill=SUB)
y = 118; cx = (20, 230, 520, 760, 900)
d.rectangle((12, y, W - 12, y + RHh), fill='#1c2c5a')
for x, t in zip(cx, ('Unit', 'NV / NVA id', 'DispOrder NV / NVA', 'Banner', 'Main role')): d.text((x, y + 6), t, font=font(15, True), fill=PALE)
y += RHh
for i, rr in enumerate(rowsU):
    d.rectangle((12, y, W - 12, y + RHh), fill='#16224d' if i % 2 == 0 else '#101a40')
    for x, t in zip(cx, rr): d.text((x, y + 6), str(t), font=font(15), fill='#ffffff')
    y += RHh
y += 30
d.rectangle((12, y, W - 12, y + RHh), fill='#1c2c5a')
for x, t in zip((20, 380, 540, 700), ('Event', 'Area id', 'Dungeon', 'Quests')): d.text((x, y + 6), t, font=font(15, True), fill=PALE)
y += RHh
for i, e in enumerate(ev):
    d.rectangle((12, y, W - 12, y + RHh), fill='#16224d' if i % 2 == 0 else '#101a40')
    for x, t in zip((20, 380, 540, 700), (e['name'], e['area'], e['dungeon'], ', '.join(e['missions']))): fit(d, x, y + 6, str(t), font(15), W - x - 20 if x == 700 else 340, '#ffffff')
    y += RHh
im.save(OUT + 'contents.png'); print('contents', im.size)
