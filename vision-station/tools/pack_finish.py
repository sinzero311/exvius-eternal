#!/usr/bin/env python3
"""Finish a vision pack folder written by the creator (Vision Creation Station, personal use, sinzero311):
  1. tables/client/<TABLE>.rows.json for every engine table (the client .dat files in this build are plain JSON rows
     with exactly the engine's field set: verified for all 10 tables in data-cache/tables/client/CLIENT_SOURCES.json).
  2. text/client/<TABLE>__<token>.txt in the client's localized_texts line format  KEY^text^text  (seen in
     native/localized_texts/en/Ver229_sZE3Lhgj.dat; table->token pairs read from libgame.so strings).
  3. art/cpk/vision_unit_art.cpk: every art/unit file in a game-style CPK (tools/cpk_write.py).
  4. saveforge/vision_catalog.json: the units in Save Forge's own catalog/details format (see saveforge-patch/).
  5. a zip of the whole pack next to the folder.
    python3 tools/pack_finish.py <pack folder>"""
import shutil, json, re, sys, zipfile
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent))
from cpk_write import build_cpk
ROOT = Path(__file__).resolve().parents[1]
TOKENS = json.load(open(ROOT / 'research/text_table_tokens.json'))
MANIFEST = {k: v for k, v in json.load(open(ROOT / 'research/mst_manifest_from_libgame.json')).items()}
ENC_TABLES = {'F_NV_EX_CLASS_UP_MST': '0vf1STU2', 'F_VISION_CARD_MST': 'G9K8kLXz', 'F_VISION_CARD_LV_ACQUIRE_MST': '9uqRjwS6',
              'F_VISION_CARD_EXPLAIN_MST': 'y8G2PKDk', 'F_VISION_CARD_ABILITY_ACT_COND_MST': 'jTGeKc87'}
def enc_line(key, line):
    # the fork's own cipher module (read only): ffbe_crypto.cbc_encrypt(key16(EncodeKey), row, double_pad=True) == the game's row lines
    sys.path.insert(0, '/workspace/ffbe-fork/src/source/server'); from ffbe_crypto import cbc_encrypt, key16
    row = json.dumps(json.loads(line), ensure_ascii=False, separators=(',', ':')).encode('utf-8')
    return cbc_encrypt(key16(key), row, double_pad=True)

def nd(p):
    return [json.loads(l) for l in p.read_text(encoding='utf-8').splitlines() if l.strip()] if p.exists() else []

def client_line(row):
    v = row['v'] if isinstance(row.get('v'), list) else [row.get('v', ''), row.get('v', '')]
    for s in [row['key']] + v:
        if '^' in s or '\n' in s: raise ValueError('text may not contain ^ or line breaks (use <br>): ' + row['key'])
    return '^'.join([row['key']] + [str(x) for x in v])

def saveforge_entries(pack):
    """Save Forge catalog + unit_details entries, built the same way as ffbe-editor tools/build_catalog.py and build_details.py
    (k = Tribe a9qg8vnP, ser = NvSeriesId JPW8Vs40, lb = min(LB level rows, MaxLimitBurstLv), learn tuples [t, id, lv, rarity gate, f8vk4JrD])."""
    units = nd(pack / 'tables/engine/F_UNIT_MST.ndjson')
    vu = {str(u['unit_id']): u for u in json.loads((pack / 'vision_units.json').read_text()).get('units', [])}
    lv = {}
    for r in nd(pack / 'tables/engine/F_LIMITBURST_LV_MST.ndjson'): lv[r['PR2HIc71']] = lv.get(r['PR2HIc71'], 0) + 1
    T = {}
    for f in (pack / 'text').glob('*.ndjson'):
        for r in nd(f): T[r['key']] = r['v'][0] if isinstance(r['v'], list) else r['v']
    cat, det = [], {}
    st = ['em5hx4FX', 'L0MX7edB', 'o7Ynu1XP', '6tyb58Kc', 'Y9H6TWnv', 'sa8Ewx3H']
    I = lambda x, d=0: int(x) if str(x).lstrip('-').isdigit() else d
    lbs = {}
    for r in units:
        uid = r['3HriTp6B']; v = vu.get(uid, {}); s = [[I(x) for x in (r[k].split(',') + ['0'] * 4)[:4]] for k in st]
        rk = str(v.get('rarity', r['9fW0TePj']))
        form = 'nv' if rk.startswith('NV') else ('7' if r['9fW0TePj'] == '7' else 'base')
        lbid = r['PR2HIc71']; ser = str(r.get('JPW8Vs40') or '0')
        cat.append({'id': uid, 'n': r['G4L0YIB2'], 'r': I(r['9fW0TePj']), 'f': form, 'line': r['woghJa61'], 'k': I(r.get('a9qg8vnP')),
                    'ml': I(r['aU3o2D4t'], 1), 'xp': r['0W7g6YXS'], 'lb': max(1, min(lv.get(lbid, 1), I(r['ENwn42DV'], 1))) if lbid in lv else 0,
                    'ms': I(r['19ykfMgL']), 'pc': [x[2] for x in s], 'tmr': r['9mu4boy7'] or '', 'stmr': r['C74EmZ1I'] or '', 'nvx': 0,
                    'ser': ser if ser != '0' else '', 'src': 'vision', 'sp': 0, 'custom': True})
        det[uid] = {'b': [x[0] for x in s], 'm': [x[1] for x in s], 'lb': lbid, 's': r['woghJa61']}
        if lbid in lv: lbs[lbid] = [T.get('MST_LIMITBURST_NAME_' + lbid, ''), T.get('MST_LIMITBURST_DESCRIPTION_' + lbid, '')]
    learn = {}
    for r in nd(pack / 'tables/engine/F_UNIT_SERIES_LV_ACQUIRE_MST.ndjson'):
        lv_, rar, ex = I(r.get('7wV3QZ80')), I(r.get('2EusAP6T')), I(r.get('f8vk4JrD'))
        for t, col in (('a', '1Zsh27mS'), ('m', 'i6kc1jN0')):
            for x in filter(None, str(r.get(col) or '').split(',')): learn.setdefault(str(r['woghJa61']), []).append([t, x, lv_, rar, ex])
    abil = {str(r['Ga5V42LZ']): [T.get('MST_ABILITY_NAME_' + str(r['Ga5V42LZ']), ''), T.get('MST_ABILITY_SHORTDESCRIPTION_' + str(r['Ga5V42LZ']), ''),
                                 I(r.get('8cY9hejo')), 1 if str(r.get('KosY4a18')) == '1' else 0] for r in nd(pack / 'tables/engine/F_ABILITY_MST.ndjson')}
    magic = {str(r['QV1HE7Wq']): [T.get('MST_MAGIC_NAME_' + str(r['QV1HE7Wq']), ''), T.get('MST_MAGIC_SHORTDESCRIPTION_' + str(r['QV1HE7Wq']), ''),
                                  I(r.get('8cY9hejo'))] for r in nd(pack / 'tables/engine/F_MAGIC_MST.ndjson')}
    # awakening items: same fields as build_catalog.py items (c from H27Vr9UD: 3 = awakening); icon = the real prism it copies
    CAT = {1: 'consumable', 2: 'material', 3: 'awakening', 4: 'magicite'}
    items, standins = [], {}
    vu_all = json.loads((pack / 'vision_units.json').read_text()).get('units', [])
    for r in nd(pack / 'tables/engine/F_ITEM_MST.ndjson'):
        iid = str(r['tL6G9egd'])
        items.append({'id': iid, 'n': T.get('MST_ITEM_NAME_' + iid, r.get('G4L0YIB2', '')), 'r': I(r.get('52KBR9qV')), 'c': CAT.get(I(r.get('H27Vr9UD')), 'other'),
                      'cap': I(r.get('9J6uRe8f'), 999), 'src': 'vision', 'custom': True})
        src = next((u.get('prism_copied_from') for u in vu_all if u.get('prism_item') == iid and u.get('prism_copied_from')), None)
        if src: standins[iid] = str(src)
    # own materia (EX+3 reward, materia TMR/STMR) and own Vision Cards: Save Forge's own catalog shapes (materia {id,n,r,cap,src}, vision_cards {id,n,r,ml,src});
    # their icons are the real ones they copy (same item_standins mechanism as the prism)
    materia, cards = [], []
    for r in nd(pack / 'tables/engine/F_MATERIA_MST.ndjson'):
        mid = str(r['H5jBL0Vf'])
        materia.append({'id': mid, 'n': T.get('MST_MATERIA_NAME_' + mid, r.get('G4L0YIB2', '')), 'r': I(r.get('52KBR9qV')), 'cap': 999, 'src': 'vision', 'custom': True})
        src = next((u.get(k + '_copied_from') for u in vu_all for k in ('ex3_materia', 'tmr', 'stmr') if u.get(k if k == 'ex3_materia' else k + '_item') == mid and u.get(k + '_copied_from')), None)
        if src: standins[mid] = str(src)
    vcp = pack / 'tables/engine/F_VISION_CARD_MST.ndjson'
    for r in (nd(vcp) if vcp.exists() else []):
        cid = str(r['5giCMUd2'])
        cards.append({'id': cid, 'n': T.get('MST_VISION_CARD_NAME_' + cid, r.get('G4L0YIB2', '')), 'r': I(r.get('9fW0TePj')), 'ml': I(r.get('aU3o2D4t'), 10), 'src': 'vision', 'custom': True})
        src = next((u.get('vision_card_copied_from') for u in vu_all if u.get('vision_card') == cid and u.get('vision_card_copied_from')), None)
        if src: standins[cid] = str(src)
    return {'schema': 'saveforge-vision-catalog/3', 'made_by': 'sinzero311', 'units': cat, 'details': det, 'items': items, 'materia': materia, 'vision_cards': cards, 'item_standins': standins,
            'icons': {'units': {u['id']: 'icons/units/' + u['id'] + '.png' for u in cat}},
            'unit_details': {'units': det, 'learn': learn, 'abil': abil, 'magic': magic, 'lbs': lbs}}

def finish(pack):
    pack = Path(pack); made = []
    for f in sorted((pack / 'tables/engine').glob('*.ndjson')):
        dst = pack / 'tables/client' / (f.name.split('.')[0] + '.rows.json')
        dst.parent.mkdir(parents=True, exist_ok=True); dst.write_text(f.read_text(encoding='utf-8'), encoding='utf-8'); made.append(dst)
    for f in sorted((pack / 'text').glob('*.ndjson')):
        t = f.name.split('.')[0]; tok = TOKENS.get(t)
        if not tok: raise ValueError('no client token known for ' + t)
        dst = pack / 'text/client' / (t + '__' + tok + '.txt'); dst.parent.mkdir(parents=True, exist_ok=True)
        dst.write_text(''.join(client_line(r) + '\n' for r in nd(f)), encoding='utf-8'); made.append(dst)
    # Encrypted client copies for the Neo Vision tables: on the phone these .dat files can be the game's AES-128-CBC form (one base64 line per row,
    # key = the table's EncodeKey from libgame.so, IV dZMjkk8gFDzKHlsx; e.g. content-002 Ver213_0vf1STU2.dat) or plain JSON rows (content-r49 Ver141_G9K8kLXz.dat).
    # The loader (VisionLoader-nv-extras.patch) picks the copy that matches the installed file.
    for t, tok in ENC_TABLES.items():
        f = pack / 'tables/engine' / (t + '.ndjson')
        if not f.exists(): continue
        dst = pack / 'tables/client_enc' / (t + '__' + tok + '.lines'); dst.parent.mkdir(parents=True, exist_ok=True)
        dst.write_text(''.join(enc_line(MANIFEST[tok]['key'], l) + '\n' for l in f.read_text(encoding='utf-8').splitlines() if l.strip()), encoding='ascii'); made.append(dst)
    card = {p.name: p.read_bytes() for p in sorted((pack / 'art/visioncard').glob('*')) if p.is_file()}
    if card:
        dst = pack / 'art/cpk/vision_card_art.cpk'; dst.parent.mkdir(parents=True, exist_ok=True); dst.write_bytes(build_cpk(card)); made.append(dst)
    art = {p.name: p.read_bytes() for p in sorted((pack / 'art/unit').glob('*')) if p.is_file()}
    if art:
        dst = pack / 'art/cpk/vision_unit_art.cpk'; dst.parent.mkdir(parents=True, exist_ok=True); dst.write_bytes(build_cpk(art)); made.append(dst)
    if (pack / 'vision_units.json').exists():
        dst = pack / 'saveforge/vision_catalog.json'; dst.parent.mkdir(parents=True, exist_ok=True)
        sfe = saveforge_entries(pack); dst.write_text(json.dumps(sfe, indent=1)); made.append(dst)
        for uid, rel in sfe['icons']['units'].items():  # Save Forge unit icons = the pack's own unit_icon files
            src = pack / 'art/unit' / ('unit_icon_' + uid + '.png')
            if src.exists():
                d = pack / 'saveforge' / rel; d.parent.mkdir(parents=True, exist_ok=True); d.write_bytes(src.read_bytes()); made.append(d)
    return made

def zip_pack(pack):
    pack = Path(pack); z = pack.with_suffix('.zip')
    with zipfile.ZipFile(z, 'w', zipfile.ZIP_DEFLATED) as zf:
        for p in sorted(pack.rglob('*')):
            if p.is_file(): zf.write(p, 'vision-pack/' + p.relative_to(pack).as_posix())
    return z

def readable_name(pack):
    """Plain file name from the pack's unit name (else its banner name): 'Lion-O Pack.zip'."""
    pack = Path(pack); name = ''
    vu = pack / 'vision_units.json'
    if vu.exists():
        us = json.loads(vu.read_text()).get('units', [])
        if len({u.get('creation_no') for u in us}) > 1: name = 'Vision'   # several creations in one pack: 'Vision Pack.zip'
        elif us: name = max(us, key=lambda u: int(u.get('digit') or 0)).get('name', '')
    if not name:
        for bf in sorted((pack / 'rules/summon/full').glob('*.json')): name = json.loads(bf.read_text()).get('name', ''); break
    name = re.sub(r"[^\w '&(),.!-]+", '', name or '', flags=re.UNICODE)
    name = re.sub(r'\s+', ' ', name).strip(' .')[:60] or 'Vision'
    return name + ' Pack.zip'

def readable_copy(pack):
    """Copies <timestamp>.zip to exports/<Unit Name> Pack.zip. Re-exporting the same units replaces it;
    a different pack with the same name gets ' 2', ' 3', ...  Returns the copy's path."""
    pack = Path(pack); src = pack.with_suffix('.zip'); out = pack.parent
    units = json.loads((pack / 'manifest.json').read_text()).get('units', [])
    base = readable_name(pack)[:-len(' Pack.zip')]
    for k in range(1, 100):
        dst = out / ('%s Pack%s.zip' % (base, '' if k == 1 else ' %d' % k))
        if dst.exists():
            try:
                with zipfile.ZipFile(dst) as z:
                    mf = [n for n in z.namelist() if n.endswith('manifest.json')][0]
                    same = json.loads(z.read(mf)).get('units', []) == units
            except Exception: same = False
            if not same: continue
        tmp = dst.with_suffix('.part'); shutil.copyfile(src, tmp); tmp.replace(dst)
        idx = out / 'readable_names.json'
        m = json.loads(idx.read_text()) if idx.exists() else {}
        m[pack.name] = dst.name; idx.write_text(json.dumps(m, indent=1, sort_keys=True))
        return dst
    raise ValueError('too many packs named ' + base)

if __name__ == '__main__':
    for p in finish(sys.argv[1]): print(p)
