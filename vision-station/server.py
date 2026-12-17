#!/usr/bin/env python3
"""Vision Creation Station helper (runs on this computer only, 127.0.0.1).
Serves the creator (web/), hands out real template rows from the game tables, and writes exported vision packs
to exports/<stamp>-<unit>/, finishes them (client rows, client text, CPK, Save Forge catalog, zip) and validates them.
Read-only on the fork.   python3 server.py [--port 8777]"""
import argparse, base64, json, os, re, sys, time, mimetypes
from http.server import ThreadingHTTPServer, SimpleHTTPRequestHandler
from pathlib import Path
ROOT = Path(__file__).resolve().parent
WEB = ROOT / 'web'; EXPORTS = ROOT / 'exports'; T = ROOT / 'data-cache/tables/static/mst_decoded'
sys.path.insert(0, str(ROOT / 'tools')); import validate_pack, pack_finish, asset_audit, ldod_maker
mimetypes.add_type('font/otf', '.otf'); mimetypes.add_type('audio/ogg', '.ogg'); mimetypes.add_type('text/javascript', '.js')

class Index:
    """Byte-offset index of an ndjson table by one key (multi=True keeps every row for that key)."""
    def __init__(self, path, key, multi=False):
        self.path, self.multi, self.off = path, multi, {}
        pat = re.compile(rb'"' + key.encode() + rb'": ?"([^"]*)"')
        with open(path, 'rb') as fh:
            pos = 0
            for line in fh:
                m = pat.search(line)
                if m:
                    k = m.group(1).decode()
                    if multi: self.off.setdefault(k, []).append(pos)
                    else: self.off.setdefault(k, pos)
                pos += len(line)
    def _read(self, pos):
        with open(self.path, 'rb') as fh: fh.seek(pos); return json.loads(fh.readline())
    def get(self, k):
        o = self.off.get(str(k))
        if o is None: return [] if self.multi else None
        return [self._read(p) for p in o] if self.multi else self._read(o)

print('loading game tables…', flush=True)
UNITS = Index(T / 'F_UNIT_MST.ndjson', '3HriTp6B')
FAMILY = Index(T / 'F_UNIT_MST.ndjson', 'woghJa61', multi=True)
LBS = Index(T / 'F_LIMITBURST_MST.ndjson', 'PR2HIc71')
LBLV = Index(T / 'F_LIMITBURST_LV_MST.ndjson', 'PR2HIc71', multi=True)
ABIL = Index(T / 'F_ABILITY_MST.ndjson', 'Ga5V42LZ')
ABIL_EX = Index(T / 'F_ABILITY_EXPLAIN_MST.ndjson', 'Ga5V42LZ', multi=True)
MAGIC = Index(T / 'F_MAGIC_MST.ndjson', 'QV1HE7Wq')
MAGIC_EX = Index(T / 'F_MAGIC_EXPLAIN_MST.ndjson', 'QV1HE7Wq', multi=True)
EXPLAIN = Index(T / 'F_UNIT_EXPLAIN_MST.ndjson', '3HriTp6B')
CLASSUP = Index(T / 'F_UNIT_CLASS_UP_MST.ndjson', '3HriTp6B', multi=True)
ITEMS = Index(T / 'F_ITEM_MST.ndjson', 'tL6G9egd')
ITEM_EX = Index(T / 'F_ITEM_EXPLAIN_MST.ndjson', 'tL6G9egd', multi=True)
EQUIP = Index(T / 'F_EQUIP_ITEM_MST.ndjson', 'J1YX9kmM'); MATERIA = Index(T / 'F_MATERIA_MST.ndjson', 'H5jBL0Vf')
_R40 = ROOT / 'data-cache/remote/season5-data-r40/static'   # explain rows/texts fetched read-only from the fork's season5-data-r40 pack
EQUIP_EX = Index(_R40 / 'mst_decoded/F_EQUIP_ITEM_EXPLAIN_MST.ndjson', 'J1YX9kmM', multi=True)
TRUST_TEXT = {}
for _p in [T.parent / 'text_decoded/F_TEXT_ITEM_EQUIP_NAME.ndjson', T.parent / 'text_decoded/F_TEXT_MATERIA_NAME.ndjson'] + [_R40 / 'text_decoded' / (_t + '.ndjson') for _t in ('F_TEXT_ITEM_EQUIP_SHORT', 'F_TEXT_ITEM_EQUIP_LONG', 'F_TEXT_MATERIA_EXPLAIN_SHORT', 'F_TEXT_MATERIA_EXPLAIN_LONG')]:
    with open(_p, encoding='utf-8') as _fh:
        for _l in _fh:
            if _l.strip(): _r = json.loads(_l); TRUST_TEXT[_r['key']] = _r['v'][0]
ITEM_TEXT = {}
for _t in ('F_TEXT_ITEM_NAME', 'F_TEXT_ITEM_EXPLAIN_SHORT', 'F_TEXT_ITEM_EXPLAIN_LONG'):
    with open(T.parent / 'text_decoded' / (_t + '.ndjson'), encoding='utf-8') as _fh:
        for _l in _fh:
            if _l.strip(): _r = json.loads(_l); ITEM_TEXT[_r['key']] = _r['v'][0]

# Neo Vision extras (fetched read-only from the fork's packs into data-cache/nv; tokens from libgame.so, research/mst_manifest_from_libgame.json):
#   F_NV_EX_CLASS_UP_MST 0vf1STU2 (content-003 prepared table), F_UNIT_SERIES_NV_PIECE_MST pm3gDMG0, F_VISION_CARD_MST G9K8kLXz,
#   F_VISION_CARD_LV_ACQUIRE_MST 9uqRjwS6, F_VISION_CARD_EXPLAIN_MST y8G2PKDk (content-r49), F_VISION_CARD_ABILITY_ACT_COND_MST jTGeKc87 (r36).
_NV = ROOT / 'data-cache/nv'
def _rows(f):
    with open(_NV / f, encoding='utf-8') as fh: return [json.loads(l) for l in fh if l.strip()]
NV_EX = {}
for _r in _rows('Ver213_0vf1STU2.utf8'): NV_EX.setdefault(_r['JPW8Vs40'], []).append(_r)
NV_PIECE = {_r['woghJa61']: _r for _r in _rows('Ver5_pm3gDMG0.utf8')}
VC = {_r['5giCMUd2']: _r for _r in _rows('Ver141_G9K8kLXz.dat')}
VC_LV, VC_ACT = {}, {}
for _r in _rows('Ver136_9uqRjwS6.dat'): VC_LV.setdefault(_r['5giCMUd2'], []).append(_r)
for _r in _rows('Ver196_jTGeKc87.dat'): VC_ACT.setdefault(_r['5giCMUd2'], []).append(_r)
VC_EX = {_r['5giCMUd2']: _r for _r in _rows('Ver135_y8G2PKDk.dat')}
VC_EXP_CARD = '900020101'   # the shared EXP card every EX step also gives (kind 27); not unit-linked
def nv_kit(uid):
    """Everything a Neo Vision copy needs from a real NV unit: its NVA step (F_UNIT_CLASS_UP_MST NvType 1 -> 2), the NVA row and LB,
    EX steps (F_NV_EX_CLASS_UP_MST by NvSeriesId JPW8Vs40), its shard item (EX cost), its own Vision Card(s) and EX+3 materia."""
    u = UNITS.get(uid)
    if not u or str(u.get('5Mgpv8hJ')) != '1': return None
    nva_step = next((r for r in CLASSUP.get(uid) if str((UNITS.get(r['t74crqAL']) or {}).get('5Mgpv8hJ')) == '2'), None)
    nva = UNITS.get(nva_step['t74crqAL']) if nva_step else None
    ex = sorted(NV_EX.get(str(u['JPW8Vs40']), []), key=lambda r: int(r['f8vk4JrD']))
    ex_nva = sorted(NV_EX.get(str(nva['JPW8Vs40']), []), key=lambda r: int(r['f8vk4JrD'])) if nva else []
    rew = [e.strip().split(':') for r in ex for e in str(r.get('dX6cor8j') or '').split(',') if e.strip()]
    cards = list(dict.fromkeys(p[1].strip() for p in rew if p[0].strip() == '27' and p[1].strip() != VC_EXP_CARD))
    mats = list(dict.fromkeys(p[1].strip() for p in rew if p[0].strip() == '22'))
    shard = sorted({m.split(':')[1] for r in ex for m in r['KCk8u0am'].split(',') if m.startswith('20:250')})
    piece = NV_PIECE.get(str(u['woghJa61']))
    item = lambda i: {'id': i, 'row': ITEMS.get(i), 'explain': ITEM_EX.get(i), 'text': {k: ITEM_TEXT.get('MST_ITEM_' + k + '_' + i, '') for k in ('NAME', 'SHORTDESCRIPTION', 'LONGDESCRIPTION')}}
    mat = lambda i: {'id': i, 'row': MATERIA.get(i), 'text': {k: TRUST_TEXT.get('MST_MATERIA_' + k + '_' + i, '') for k in ('NAME', 'SHORTDESCRIPTION', 'LONGDESCRIPTION')}}
    return {'unit': u, 'nva_step': nva_step, 'nva': nva, 'nva_lb': LBS.get(nva['PR2HIc71']) if nva else None, 'nva_lblv': LBLV.get(nva['PR2HIc71']) if nva else [],
            'ex': ex, 'ex_nva': ex_nva, 'piece': piece, 'shard': [item(i) for i in shard if ITEMS.get(i)],
            'cards': [{'id': c, 'row': VC.get(c), 'lv': VC_LV.get(c, []), 'act': VC_ACT.get(c, []), 'explain': VC_EX.get(c)} for c in cards if VC.get(c)],
            'ex3_materia': [mat(i) for i in mats if MATERIA.get(i)]}
print('ready:', len(UNITS.off), 'units,', len(LBS.off), 'limit bursts,', len(ABIL.off), 'abilities', flush=True)

def english(rows, field):
    """Explain tables carry several language rows per id; keep the one that is plain ASCII-ish English if any."""
    for r in rows:
        v = r.get(field, '')
        if v and sum(ord(ch) < 128 for ch in v) > 0.9 * len(v): return r
    return rows[0] if rows else None

LDOD_CAT = None
class H(SimpleHTTPRequestHandler):
    def __init__(self, *a, **k): super().__init__(*a, directory=str(WEB), **k)
    def log_message(self, *a): pass
    def end_headers(self):
        self.send_header('Cache-Control', 'no-store'); super().end_headers()
    def j(self, obj, code=200):
        b = json.dumps(obj).encode(); self.send_response(code); self.send_header('Content-Type', 'application/json'); self.send_header('Content-Length', str(len(b))); self.end_headers(); self.wfile.write(b)
    def do_GET(self):
        p = self.path.split('?')[0]
        if p == '/api/ping': return self.j({'ok': True, 'tool': 'Vision Creation Station', 'by': 'sinzero311'})
        if p == '/api/ldod/catalog':  # Leader Skill + Overdrive pickers (real r53 Global templates, picture + plain English)
            global LDOD_CAT
            if LDOD_CAT is None: LDOD_CAT = ldod_maker.catalogs()
            return self.j(LDOD_CAT)
        m = re.fullmatch(r'/art/item/(equip|materia)/(\d+)\.png', p)
        if m:  # item icon for the trust reward picker: Save Forge's cache, else the public fan art repos Save Forge lists (cached in web/art/items)
            kind, i = m.groups(); dst = WEB / 'art/items' / (kind + '_' + i + '.png')
            if not dst.exists():
                loc = Path('/workspace/ffbe-editor/test-home/art-cache') / ('equipment' if kind == 'equip' else 'materia') / (i + '.png')
                data = loc.read_bytes() if loc.exists() else None
                if data is None:
                    try:
                        import urllib.request
                        man = json.load(open('/workspace/ffbe-editor/exvius_editor/data/art_manifest.json'))
                        for base, rel in zip([s_['base'] for s_ in man['sources']], man['equipment' if kind == 'equip' else 'materia'].get(i) or []):
                            if not rel: continue
                            try: data = urllib.request.urlopen(base + rel, timeout=8).read(); break
                            except Exception: continue
                    except Exception: data = None
                if not data: self.send_response(404); self.end_headers(); return
                dst.parent.mkdir(parents=True, exist_ok=True); dst.write_bytes(data)
            b = dst.read_bytes(); self.send_response(200); self.send_header('Content-Type', 'image/png'); self.send_header('Content-Length', str(len(b))); self.end_headers(); self.wfile.write(b); return
        m = re.fullmatch(r'/api/trust/(equip|materia)/(\d+)', p)
        if m:  # a real trust reward to copy as the unit's own 776 item
            kind, i = m.groups(); row = (EQUIP if kind == 'equip' else MATERIA).get(i)
            if not row: return self.j({'error': 'unknown ' + kind}, 404)
            pre = 'MST_EQUIP_ITEM_' if kind == 'equip' else 'MST_MATERIA_'
            return self.j({'kind': kind, 'row': row, 'explain': [english(EQUIP_EX.get(i), 'T7aEx3Mj')] if kind == 'equip' and EQUIP_EX.get(i) else [],
                           'text': {k: TRUST_TEXT.get(pre + k + '_' + i, '') for k in ('NAME', 'SHORTDESCRIPTION', 'LONGDESCRIPTION')}})
        m = re.fullmatch(r'/api/nvkit/(\d+)', p)
        if m:
            k = nv_kit(m.group(1)); return self.j(k) if k else self.j({'error': 'not a Neo Vision unit'}, 404)
        m = re.fullmatch(r'/api/(unit|lb|ability|magic|explain|classup|item)/(\d+)', p)
        if m:
            kind, i = m.groups()
            if kind == 'unit':
                row = UNITS.get(i); return self.j({'unit': row}) if row else self.j({'error': 'unknown unit'}, 404)
            if kind == 'lb':
                row = LBS.get(i); return self.j({'lb': row, 'lblv': LBLV.get(i)}) if row else self.j({'error': 'unknown limit burst'}, 404)
            if kind == 'ability':
                row = ABIL.get(i); return self.j({'row': row, 'explain': english(ABIL_EX.get(i), 'T7aEx3Mj')}) if row else self.j({'error': 'unknown ability'}, 404)
            if kind == 'magic':
                row = MAGIC.get(i); return self.j({'row': row, 'explain': english(MAGIC_EX.get(i), 'T7aEx3Mj')}) if row else self.j({'error': 'unknown spell'}, 404)
            if kind == 'item':  # awakening items (prisms) are copied from the kit unit's own real item
                row = ITEMS.get(i)
                if not row: return self.j({'error': 'unknown item'}, 404)
                return self.j({'row': row, 'explain': ITEM_EX.get(i), 'text': {k: ITEM_TEXT.get('MST_ITEM_' + k + '_' + i, '') for k in ('NAME', 'SHORTDESCRIPTION', 'LONGDESCRIPTION')}})
            if kind == 'explain':
                return self.j({'row': EXPLAIN.get(i)})
            if kind == 'classup':  # every awakening step inside the unit's family (same series root)
                u = UNITS.get(i)
                fam = [r['3HriTp6B'] for r in FAMILY.get(u['woghJa61'])] if u else [i]
                rows = [r for f in fam for r in CLASSUP.get(f)]
                rar = {r['3HriTp6B']: r['9fW0TePj'] for r in FAMILY.get(u['woghJa61'])} if u else {}
                for r in rows: r['_from_rarity'] = rar.get(r['3HriTp6B']); r['_to_rarity'] = (UNITS.get(r['t74crqAL']) or {}).get('9fW0TePj')
                # NV and NVA rows both have Rare 7: NvType (5Mgpv8hJ) 1 = NV, 2 = NV+/NVA (Lv130), so the step key says which
                key = lambda x: {'1': 'NV', '2': 'NV+'}.get(str((UNITS.get(x) or {}).get('5Mgpv8hJ')), (UNITS.get(x) or {}).get('9fW0TePj'))
                for r in rows: r['_from_key'] = key(r['3HriTp6B']); r['_to_key'] = key(r['t74crqAL'])
                return self.j({'rows': rows})
        m = re.fullmatch(r'/api/audit/([0-9A-Za-z_-]+)', p)
        if m:
            d = EXPORTS / m.group(1)
            if not (d / 'manifest.json').exists(): return self.j({'error': 'no such pack'}, 404)
            try: return self.j(asset_audit.audit(d))
            except Exception as e: return self.j({'error': 'audit failed: %s' % e}, 500)
        m = re.fullmatch(r'/api/zip/([0-9A-Za-z_-]+)', p)
        if m:
            z = EXPORTS / (m.group(1) + '.zip')
            if not z.exists(): return self.j({'error': 'no such pack'}, 404)
            b = z.read_bytes(); self.send_response(200); self.send_header('Content-Type', 'application/zip')
            idx = EXPORTS / 'readable_names.json'
            rn = (json.loads(idx.read_text()).get(m.group(1)) if idx.exists() else None) or 'Vision Pack.zip'
            from urllib.parse import quote
            self.send_header('Content-Disposition', 'attachment; filename="%s"; filename*=UTF-8\'\'%s' % (rn.encode('ascii', 'replace').decode().replace('"', ''), quote(rn)))
            self.send_header('Content-Length', str(len(b))); self.end_headers(); self.wfile.write(b); return
        return super().do_GET()
    def do_POST(self):
        if self.client_address[0] not in ('127.0.0.1', '::1'): return self.j({'error': 'local only'}, 403)
        if self.path != '/api/export': return self.j({'error': 'no such action'}, 404)
        n = int(self.headers.get('Content-Length') or 0)
        if n > 80_000_000: return self.j({'error': 'too big'}, 413)
        body = json.loads(self.rfile.read(n))
        unit = re.sub(r'\D', '', str(body.get('unit', '')))[:9] or 'unit'
        name = time.strftime('%Y%m%d-%H%M%S') + '-' + unit
        out = EXPORTS / name; out.mkdir(parents=True, exist_ok=False)
        for rel, b64 in body['files'].items():
            rel = rel.replace('\\', '/')
            if rel.startswith('/') or '..' in rel.split('/'): return self.j({'error': 'bad path ' + rel}, 400)
            dst = out / rel; dst.parent.mkdir(parents=True, exist_ok=True); dst.write_bytes(base64.b64decode(b64))
        try: ldod_log = ldod_maker.apply(out, body.get('ldod') or {})   # every Neo Vision unit needs a Leader Skill and an Overdrive
        except ValueError as e:
            import shutil; shutil.rmtree(out, ignore_errors=True); return self.j({'error': str(e), 'friendly': True}, 400)
        try: pack_finish.finish(out)
        except Exception as e: return self.j({'error': 'could not finish the pack: %s' % e}, 400)
        report = validate_pack.validate(out)
        (out / 'validation_report.json').write_text(json.dumps(report, indent=1))
        pack_finish.zip_pack(out)
        readable = pack_finish.readable_copy(out)   # exports/<Unit Name> Pack.zip: the only name the owner sees
        return self.j({'folder': str(out), 'name': name, 'readable': readable.name, 'readable_path': str(readable), 'report': report})

if __name__ == '__main__':
    ap = argparse.ArgumentParser(); ap.add_argument('--port', type=int, default=8777); a = ap.parse_args()
    print('Vision Creation Station: http://127.0.0.1:%d/' % a.port, flush=True)
    ThreadingHTTPServer(('127.0.0.1', a.port), H).serve_forever()
