import json, re, sys, concurrent.futures as cf
sys.path.insert(0, 'tools'); from remote_zip import open_zip
d = json.load(open('/workspace/ffbe-fork/src/data/latest.json'))
pat = re.compile(r'SsidX62G|F_UNIT_MST|registry\.json|native_content|unit\d+_common\.cpk|F_TEXT_UNITS_NAME|installed\.json|F_ABILITY_MST\.|F_LIMITBURST_MST\.|F_ICON_MST|Y9yix20c|cf29diuR|gacha_community\.json|/rules/')
def scan(p):
    try:
        z = open_zip(p['url']); hits = [(i.filename, i.file_size) for i in z.infolist() if pat.search(i.filename)]
        return p['id'], len(z.infolist()), hits
    except Exception as e: return p['id'], -1, [('ERR', str(e))]
res = {}
with cf.ThreadPoolExecutor(8) as ex:
    for pid, n, hits in ex.map(scan, d['packs']): res[pid] = {'members': n, 'hits': hits}
json.dump(res, open('research/pack_scan.json', 'w'), indent=1)
for p in d['packs']:
    v = res[p['id']]; print(p['id'], v['members'], [h for h in v['hits']][:12])
