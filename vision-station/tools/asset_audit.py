#!/usr/bin/env python3
"""Missing-asset audit for a Vision pack (read-only; real game data only).
    python3 tools/asset_audit.py <pack folder> [--json out.json] [--md out.md]
Every file the client will look up for the pack's banner and units is listed with:
  shipped    = the pack carries it (pack path)
  local      = the installed game data already has it (data pack + path)
  registered = it sits where the client's lookup finds it without a download (and where that is)
An asset is MISSING unless (shipped or local) and registered.  Client lookup paths are sourced in phase3/ASSET_AUDIT_7770001.md.
"""
import json, re, sys, zipfile
from pathlib import Path
ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'tools'))
from cpk_read import Cpk
DC = ROOT / 'data-cache'; RM = DC / 'remote'; M = DC / 'tables/static/mst_decoded'
GA = ROOT / 'research/tables/game-assets-r54.apk'
SRC = {
 'namelists': 'data-cache/pack_namelists.json (file lists of every exvius-offline data pack, src/data/latest.json)',
 'rules': 'research/tables/game-assets-r54.apk (assets/rules/summon/index.json, assets/rules/assets/banner_art/index.json)',
 'unit6_toc': 'data-cache/remote/unit6_r53_toc.json (TOC of content-r53 native/common_lang/sd/unit/Ver20_unit6_common.cpk)',
 'resource': 'data-cache/remote/content-r49 F_RESOURCE_MST + F_RESOURCE_VERSION_MST_LOCALIZE',
 'icon': 'data-cache/remote/content-r53 F_ICON_MST',
 'game_title': 'data-cache/remote/quest-raid-event-data-r36 native/mst/Ver69_91D3CfxA.dat (client F_GAME_TITLE_MST)',
 'ssbp': 'data-cache/remote/data-001 static/cpk_extract/common_lang/gacha/Ver31_gachaeffect1_common/gacha_animation.ssbp',
 'items': 'data-cache/tables/static/mst_decoded F_ITEM_MST / F_EQUIP_ITEM_MST / F_MATERIA_MST',
}
UNIT_FILES = ['unit_anime_{}.png', 'unit_atk_cgs_{}.csv', 'unit_cgg_{}.csv', 'unit_dead_cgs_{}.csv', 'unit_dying_cgs_{}.csv', 'unit_icon_{}.png',
              'unit_idle_cgs_{}.csv', 'unit_ills_{}.png', 'unit_jump_cgs_{}.csv', 'unit_limit_atk_cgs_{}.csv', 'unit_magic_atk_cgs_{}.csv',
              'unit_magic_standby_cgs_{}.csv', 'unit_move_cgs_{}.csv', 'unit_standby_cgs_{}.csv', 'unit_win_before_cgs_{}.csv', 'unit_win_cgs_{}.csv']
BANNER_DIR = 'en/sd/static_banner/gacha/'
_R = {}

def nd(p):
    for l in open(p, encoding='utf-8'):
        l = l.strip()
        if l: yield json.loads(l)

def ref():
    if _R: return _R
    nl = json.load(open(DC / 'pack_namelists.json'))
    local = {}
    for pk, L in nl.items():
        for n, *_ in L:
            dev = 'files/' + n[7:] if n.startswith('native/') else 'files/exvius/data/static/' + n[7:] if n.startswith('static/') else None
            if dev: local.setdefault(dev, pk)
    _R['local'] = local
    _R['banner_loose'] = {}
    for dev, pk in local.items():
        # other local banner roots the engine serves by name (gacha_community art, extracted CPK banner/area pictures)
        if dev.startswith('files/' + BANNER_DIR) or (dev.endswith('.png') and dev.startswith(('files/exvius/data/static/gacha_community/art/', 'files/exvius/data/static/cpk_extract/'))):
            _R['banner_loose'].setdefault(dev.rsplit('/', 1)[1], []).append(dev)
    z = zipfile.ZipFile(GA)
    _R['art_index'] = set(json.loads(z.read('assets/rules/assets/banner_art/index.json')))
    _R['art_in_apk'] = {n[len('assets/rules/assets/banner_art/'):] for n in z.namelist() if n.startswith('assets/rules/assets/banner_art/') and not n.endswith('/')}
    idx = json.loads(z.read('assets/rules/summon/index.json'))
    _R['real_img_btn'] = {b['art'].get('img_btn') for b in idx['banners'] if b.get('art', {}).get('img_btn')}
    _R['real_anime'] = {(b['art'].get('anime_file'), b['art'].get('anime_name')) for b in idx['banners'] if b.get('art')}
    _R['banner_ids'] = {str(b['id']) for b in idx['banners']}
    _R['unit6_toc'] = set(json.load(open(RM / 'unit6_r53_toc.json')))
    res = {r['9ZCEWn0z']: r for r in nd(RM / 'content-r49/static/mst_decoded/F_RESOURCE_MST.ndjson')}
    ver = {r['9ZCEWn0z']: r['OzT5lSz3'] for r in nd(RM / 'content-r49/static/mst_decoded/F_RESOURCE_VERSION_MST_LOCALIZE.ndjson')}
    _R['res'] = res; _R['ver'] = ver
    _R['icon'] = {r['0HUPxDf1']: r['qtkvrS60'] for r in nd(RM / 'content-r53/static/mst_decoded/F_ICON_MST.ndjson')}
    gt = {}
    for l in open(RM / 'quest-raid-event-data-r36/native/mst/Ver69_91D3CfxA.dat', encoding='utf-8'):
        l = l.strip()
        if l:
            r = json.loads(l); gt[str(r['taQ69cIx'])] = r
    _R['game_title'] = gt
    _R['ssbp'] = (RM / 'data-001/static/cpk_extract/common_lang/gacha/Ver31_gachaeffect1_common/gacha_animation.ssbp').read_bytes()
    ids = {}
    for t, k in (('F_ITEM_MST', 'tL6G9egd'), ('F_EQUIP_ITEM_MST', None), ('F_MATERIA_MST', None)):
        rows = list(nd(M / (t + '.ndjson')))
        key = k or list(rows[0])[0]
        ids[t] = {str(r[key]) for r in rows}
        if t != 'F_ITEM_MST': _R.setdefault('item_icons', {})[t] = {str(r.get('0HUPxDf1')) for r in rows}
    _R['items'] = ids
    NV = DC / 'nv'   # read-only copies of the fork's NV / Vision Card tables (see server.py)
    _R['vc'] = {str(json.loads(l)['5giCMUd2']) for l in open(NV / 'Ver141_G9K8kLXz.dat', encoding='utf-8') if l.strip()}
    _R['unit_ids'] = {str(r['3HriTp6B']) for r in nd(M / 'F_UNIT_MST.ndjson')}
    # kind 23 (important item) ids handed out by real EX steps, e.g. 110260: accepted when a real F_NV_EX_CLASS_UP_MST row gives the same one
    _R['important'] = {q[1].strip() for l in open(NV / 'Ver213_0vf1STU2.utf8', encoding='utf-8') if l.strip() for e in str(json.loads(l).get('dX6cor8j') or '').split(',') for q in [e.split(':')] if len(q) > 2 and q[0].strip() == '23'}
    return _R

def resource_cpk(rid):
    R = ref(); r = R['res'].get(rid); v = R['ver'].get(rid)
    if not r or not v: return None, None
    folder = 'common_lang' if r['pJ56sAEo'].endswith('_common.cpk') else 'en'
    dev = 'files/%s/sd/%s/Ver%s_%s' % (folder, r['3LHdc6Qa'], v, r['pJ56sAEo'])
    return dev, 'F_RESOURCE_MST %s %s (dir %s) + F_RESOURCE_VERSION_MST_LOCALIZE version %s' % (rid, r['pJ56sAEo'], r['3LHdc6Qa'], v)

def audit(pack):
    pack = Path(pack); R = ref(); rows = []
    def add(group, used_by, name, device, shipped=None, local=None, registered=None, where='', note=''):
        rows.append({'group': group, 'used_by': used_by, 'file': name, 'device_path': device, 'shipped': shipped, 'local': local,
                     'registered': bool(registered), 'registered_where': where, 'ok': bool((shipped or local) and registered), 'note': note})
    man = json.loads((pack / 'manifest.json').read_text())
    art_idx = set(man.get('banner_art_index') or [])
    pfile = lambda rel: rel if (pack / rel).is_file() else None
    # ---------------------------------------------------------------- banner
    for bf in sorted((pack / 'rules/summon/full').glob('*.json')):
        b = json.loads(bf.read_text()); bid = str(b['id']); art = b.get('art', {})
        for key, d, what in (('banner', 'main', 'list picture (GachaTopScene, getBannerPath(true,0))'), ('detail_banner', 'main', 'detail picture (GachaDetailScene, getBannerPath(true,1); Elvlin\'s libgame.so rewrites gacha/sub/ to gacha/main/)')):
            n = art.get(key, ''); dev = 'files/' + BANNER_DIR + d + '/' + n
            loose = pfile('native/' + BANNER_DIR + d + '/' + n); inrules = pfile('rules/assets/banner_art/' + n)
            loc = R['local'].get(dev) or (('game-assets.apk rules:assets/banner_art/' + n) if n in R['art_index'] and n in R['art_in_apk'] else None) \
                  or (R['banner_loose'].get(n, [None])[0])
            where = []
            if loose: where.append(dev + ' (loose file: FileDownloadManager hook sees it on disk, no download)')
            if inrules and n in art_idx: where.append('rules:assets/banner_art/index.json (merged by loader; local engine serves it by name)')
            if loc: where.append('already in the installed game data')
            note = '' if where else ('only in rules/assets/banner_art/ and not in banner_art/index.json, no loose file: the engine will not serve it, client downloads -> "Connection error" -> title' if inrules else 'not shipped, not local')
            add('banner ' + bid, what, n, dev, loose or inrules, loc, where, '; '.join(where), note)
        af, an = art.get('anime_file', ''), art.get('anime_name', '')
        dev, reg = resource_cpk('114101')
        add('banner ' + bid, 'summon animation file (anime_file)', af + '.ssbp', dev, None, R['local'].get(dev), af == 'gacha_animation' and dev in R['local'], reg)
        okn = an.split('/')[0].encode() in R['ssbp'] and (af, an) in R['real_anime']
        add('banner ' + bid, 'summon animation name (anime_name)', an, dev, None, R['local'].get(dev) if okn else None, okn, 'scene inside gacha_animation.ssbp; used by real banners' if okn else '')
        btn = art.get('img_btn', '')
        add('banner ' + bid, 'banner button (img_btn)', btn, 'game-assets rules value', None, 'real banners use it' if btn in R['real_img_btn'] else None, btn in R['real_img_btn'], 'value used by real banners in rules/summon/index.json')
        bdev = 'files/exvius/data/static/cpk_extract/en/gacha/Ver58_gacha1/gacha_btn_r_1.png'
        add('banner ' + bid, 'summon button base for lapis cost (gacha_btn_r)', 'gacha_btn_r_1.png', bdev, None, R['local'].get(bdev), bdev in R['local'], 'en gacha1 CPK (extracted copy on disk)')
        add('banner ' + bid, 'banner name text MST_GACHA_NAME_' + bid, 'name: ' + str(b.get('name')), 'local engine hook (missing_gacha_names)', 'rules/summon/full/' + bid + '.json' if b.get('name') else None, None,
            bool(b.get('name')) and b.get('name_override') is True, 'name_override=true in the summon list row', '' if b.get('name_override') else 'needs name + name_override')
        for u in b.get('preview_units', [])[:1]:
            add('banner ' + bid, 'detail field unit (first preview unit)', 'unit_anime_%s.png + unit_cgg/idle' % u, 'unit6 CPK', 'art/cpk/vision_unit_art.cpk', None, True, 'see unit %s rows' % u)
        if bid in R['banner_ids']: add('banner ' + bid, 'banner id', bid, '-', None, None, False, '', 'id collides with a real banner')
    # ---------------------------------------------------------------- units
    cpkf = pack / 'art/cpk/vision_unit_art.cpk'; toc = set()
    if cpkf.exists(): toc = {r['FileName'] for r in Cpk(cpkf.read_bytes()).files()}
    cdev, creg = resource_cpk('101006')
    eng = lambda t: list(nd(pack / 'tables/engine' / (t + '.ndjson'))) if (pack / 'tables/engine' / (t + '.ndjson')).exists() else []
    units = eng('F_UNIT_MST'); own_items = {str(r['tL6G9egd']) for r in eng('F_ITEM_MST')}
    for u in units:
        uid = str(u['3HriTp6B']); g = 'unit ' + uid
        for pat in UNIT_FILES:
            n = pat.format(uid); inside = n in toc and cdev in R['local']
            add(g, 'battle sprite / icon / picture (unit6 CPK)', n, cdev + ' :: ' + n, pfile('art/unit/' + n) and 'art/unit/' + n + ' + art/cpk/vision_unit_art.cpk',
                ('real name collision!' if n in R['unit6_toc'] else None), inside, ('CPK TOC entry merged into ' + cdev.rsplit('/', 1)[1] + '; ' + creg) if inside else '',
                '' if inside else 'not in the pack CPK TOC' if n not in toc else 'unit6 CPK not in local data')
        root = str(u.get('woghJa61', '')); pack_ids = {str(x['3HriTp6B']) for x in units}
        acq = {str(x['woghJa61']) for x in eng('F_UNIT_SERIES_LV_ACQUIRE_MST')}
        okr = root in pack_ids and root in acq
        add(g, 'unit series root woghJa61 (awakening chain + skill learning rows)', root, 'F_UNIT_MST / F_UNIT_SERIES_LV_ACQUIRE_MST', 'tables/engine/F_UNIT_SERIES_LV_ACQUIRE_MST.ndjson' if okr else None, None, okr,
            'pack unit %s + its F_UNIT_SERIES_LV_ACQUIRE_MST rows' % root if okr else '', '' if okr else 'series root is not a pack unit with skill rows')
        gtid = str(u.get('taQ69cIx', '')); grow = R['game_title'].get(gtid)
        add(g, 'game title (series) GameTitleId taQ69cIx', gtid, 'F_GAME_TITLE_MST (client Ver69_91D3CfxA.dat)', None, 'F_GAME_TITLE_MST row' if grow else None, bool(grow),
            'F_GAME_TITLE_MST %s -> icon %s' % (gtid, grow.get('0HUPxDf1')) if grow else '', '' if grow else 'no F_GAME_TITLE_MST row for this id (the game title / series icon cannot resolve)')
        if grow:
            ic = str(grow.get('0HUPxDf1')); add(g, 'game title icon', R['icon'].get(ic, '?'), 'F_ICON_MST ' + ic, None, 'F_ICON_MST' if ic in R['icon'] else None, ic in R['icon'], 'F_ICON_MST ' + ic)
        for fld, kind in (('C74EmZ1I', 'STMR'), ('9mu4boy7', 'TMR')):
            v = u.get(fld) or ''
            if v:
                p = v.split(':'); t = 'F_EQUIP_ITEM_MST' if p[0] == '21' else 'F_MATERIA_MST'
                own = {str(x.get('J1YX9kmM') or x.get('H5jBL0Vf')): x for x in eng(t)}
                if p[1] in own:   # the unit's own 776 copy: shipped row + client token; its picture is the real item's icon id
                    ic = str(own[p[1]].get('0HUPxDf1')); ok = ic in R['item_icons'][t]
                    add(g, kind + ' (own item)', p[1], t, 'tables/engine/' + t + '.ndjson', t if ok else None, ok, 'pack %s row (client token %s), icon %s = a real item picture' % (t, {'F_EQUIP_ITEM_MST': 'S67QEJsz', 'F_MATERIA_MST': 'Af46DrVW'}[t], ic) if ok else 'icon %s not a real item picture' % ic)
                else:
                    ok = p[1] in R['items'][t]; add(g, kind, p[1], t, None, t if ok else None, ok, t + ' ' + p[1] if ok else '')
    for r in eng('F_UNIT_CLASS_UP_MST'):
        for m in r['KCk8u0am'].split(','):
            p = m.split(':'); iid = p[1]; ownr = iid in own_items; real = iid in R['items']['F_ITEM_MST']
            add('unit ' + str(r['3HriTp6B']), 'awakening material -> ' + str(r['t74crqAL']), iid, 'F_ITEM_MST', 'tables/engine/F_ITEM_MST.ndjson' if ownr else None,
                'F_ITEM_MST' if real else None, ownr or real, 'pack F_ITEM_MST row (client token 1CUX0Qwr)' if ownr else 'F_ITEM_MST' if real else '')
    # ---------------------------------------------------------------- Neo Vision extras: EX steps, own Vision Card art, shard, EX+3 materia
    own_vc = {str(r['5giCMUd2']): r for r in eng('F_VISION_CARD_MST')}
    own_ma = {str(r['H5jBL0Vf']) for r in eng('F_MATERIA_MST')}
    for r in eng('F_NV_EX_CLASS_UP_MST'):
        g = 'NV EX ' + str(r['JPW8Vs40']) + ' +' + str(r['f8vk4JrD'])
        for m in r['KCk8u0am'].split(','):
            iid = m.split(':')[1]; ownr = iid in own_items; real = iid in R['items']['F_ITEM_MST']
            add(g, 'EX cost item', iid, 'F_ITEM_MST', 'tables/engine/F_ITEM_MST.ndjson' if ownr else None, 'F_ITEM_MST' if real else None, ownr or real, 'own shard row' if ownr else 'real item' if real else '')
        for e in str(r.get('dX6cor8j') or '').split(','):
            q = [x.strip() for x in e.split(':')]
            if len(q) < 3: continue
            if q[0] == '27':
                ok = q[1] in own_vc or q[1] in R['vc']; add(g, 'EX reward Vision Card', q[1], 'F_VISION_CARD_MST', 'tables/engine/F_VISION_CARD_MST.ndjson' if q[1] in own_vc else None, 'F_VISION_CARD_MST' if q[1] in R['vc'] else None, ok, '')
            elif q[0] == '22':
                ok = q[1] in own_ma or q[1] in R['items']['F_MATERIA_MST']; add(g, 'EX reward materia (EX+3 reward)', q[1], 'F_MATERIA_MST', 'tables/engine/F_MATERIA_MST.ndjson' if q[1] in own_ma else None, 'F_MATERIA_MST' if q[1] in R['items']['F_MATERIA_MST'] else None, ok, '')
            elif q[0] == '10':
                ok = q[1] in R['unit_ids']; add(g, 'EX reward trust moogle unit', q[1], 'F_UNIT_MST', None, 'F_UNIT_MST' if ok else None, ok, 'target ' + (q[8] if len(q) == 9 else '-'))
            elif q[0] in ('20', '23'):
                ok = q[1] in R['items']['F_ITEM_MST'] or q[1] in R['important']; add(g, 'EX reward item (kind %s)' % q[0], q[1], 'F_ITEM_MST / F_IMPORTANT_ITEM_MST', None, 'real item' if ok else None, ok, '')
    vdev = 'common_lang/sd/visioncard/Ver*_visioncard*_common.cpk'
    for cid, r in own_vc.items():
        art = str(r.get('efb6J8AZ'))
        for n in ('vc_vignette_anime_%s.png', 'vc_vignette_icon_s_%s.png', 'vc_vignette_item_icon_%s.png', 'vc_cgg_%s.csv', 'vc_cgs_%s.csv'):
            n = n % art; f = pack / 'art/visioncard' / n; ok = f.exists() and (pack / 'art/cpk/vision_card_art.cpk').exists()
            add('vision card ' + cid, 'Vision Card picture / layout', n, vdev + ' :: ' + n, 'art/visioncard/' + n + ' + art/cpk/vision_card_art.cpk' if ok else None, None, ok,
                'merged into the newest visioncard CPK by VisionLoader-nv-extras.patch (same overlay as unit art)' if ok else 'missing')
    # ---------------------------------------------------------------- icons (abilities, LBs, items)
    for t, key in (('F_ABILITY_MST', 'Ga5V42LZ'), ('F_MAGIC_MST', 'QV1HE7Wq'), ('F_LIMITBURST_MST', 'PR2HIc71'), ('F_ITEM_MST', 'tL6G9egd')):
        for r in eng(t):
            ic = str(r.get('0HUPxDf1', ''))
            add('icons', '%s %s icon' % (t, r[key]), R['icon'].get(ic, '(no row)'), 'F_ICON_MST ' + ic, None, 'F_ICON_MST row ' + ic if ic in R['icon'] else None, ic in R['icon'], 'F_ICON_MST %s (shared with real rows; png inside the item CPKs)' % ic)
    miss = [r for r in rows if not r['ok']]
    return {'pack': pack.name, 'sources': SRC, 'total': len(rows), 'shipped': sum(1 for r in rows if r['shipped']), 'local': sum(1 for r in rows if r['local']),
            'registered': sum(1 for r in rows if r['registered']), 'missing': len(miss), 'missing_items': [{k: r[k] for k in ('group', 'used_by', 'file', 'note')} for r in miss], 'rows': rows}

def to_md(rep):
    L = ['| group | used by | file | device path | shipped | local | registered (where) | status |', '|---|---|---|---|---|---|---|---|']
    for r in rep['rows']:
        L.append('| %s | %s | %s | %s | %s | %s | %s | %s |' % (r['group'], r['used_by'], r['file'], r['device_path'], r['shipped'] or '-', r['local'] or '-',
                 ('yes: ' + r['registered_where']) if r['registered'] else 'NO', 'ok' if r['ok'] else '**MISSING** ' + r['note']))
    return '\n'.join(L)

def real_banner_check():
    """Same banner-picture rules applied to every real banner in the r54 summon list (should be 0 missing)."""
    R = ref(); idx = json.loads(zipfile.ZipFile(GA).read('assets/rules/summon/index.json')); miss = []
    for b in idx['banners']:
        for k, d in (('banner', 'main'), ('detail_banner', 'main')):
            n = b['art'][k]
            if not ('files/' + BANNER_DIR + d + '/' + n in R['local'] or n in R['banner_loose'] or (n in R['art_index'] and n in R['art_in_apk'])): miss.append((b['id'], n))
    return len(idx['banners']), miss

if __name__ == '__main__':
    a = sys.argv[1:]
    if a and a[0] == '--real':
        n, miss = real_banner_check(); print('real banners %d, pictures missing %d' % (n, len(miss))); [print('  ', m) for m in miss[:20]]; sys.exit(1 if miss else 0)
    rep = audit(a[0])
    if '--json' in a: Path(a[a.index('--json') + 1]).write_text(json.dumps(rep, indent=1))
    if '--md' in a: Path(a[a.index('--md') + 1]).write_text(to_md(rep) + '\n')
    print('assets %d  shipped %d  local %d  registered %d  MISSING %d' % (rep['total'], rep['shipped'], rep['local'], rep['registered'], rep['missing']))
    for m in rep['missing_items']: print('  MISSING', m['group'], '|', m['used_by'], '|', m['file'], '|', m['note'])
    sys.exit(1 if rep['missing'] else 0)
