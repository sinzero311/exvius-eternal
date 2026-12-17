import sys, zipfile, json
z = zipfile.ZipFile(sys.argv[1]); names = set(z.namelist())
D = 'assets/rules/assets/banner_art/'
idx = json.loads(z.read('assets/rules/summon/index.json'))
art_idx = set(json.loads(z.read(D + 'index.json')))
ok = True
def check(c, msg):
    global ok
    print(('OK   ' if c else 'FAIL ') + msg); ok = ok and c
vis = [b for b in idx['banners'] if str(b['id']).startswith('777')]
check(len(vis) >= 1, 'vision banner present (%d)' % len(vis))
real = [b for b in idx['banners'] if not str(b['id']).startswith('777')]
afs = {b['art'].get('anime_file') for b in real if 'art' in b}; ans = {b['art'].get('anime_name') for b in real if 'art' in b}; ibs = {b['art'].get('img_btn') for b in real if 'art' in b}
for b in vis:
    for k in ('banner', 'detail_banner'):
        n = b['art'][k]
        check(n in art_idx and (D + n) in names, 'banner %s %s "%s" is in the file list AND in the zip' % (b['id'], k, n))
        if (D + n) in names: check(z.read(D + n)[:4] == b'\x89PNG', '   "%s" is a real png' % n)
    check(b['art']['anime_file'] in afs and b['art']['anime_name'] in ans and b['art']['img_btn'] in ibs, 'banner %s animation/button names are ones real banners use' % b['id'])
    check(b['schedule']['disp_order'] >= 99999999 and 'tab' not in b, 'banner %s sorts first and sits on the first tab' % b['id'])
for g in idx['groups']:
    if g['id'] in ('standard', 'season4'):
        check(str(g['ids'][0]).startswith('777') and g['count'] == len(g['ids']), 'group %s starts with the vision banner (%d banners)' % (g['id'], g['count']))
check(all(n in names for n in [D + x for x in art_idx]), 'every name in the picture list exists in the zip (%d names)' % len(art_idx))
sys.exit(0 if ok else 1)
