#!/usr/bin/env python3
"""Adds a 'pack_files' section to pete_raid.json in the loader 16 format of
/workspace/ffbe-fork/docs/VISION-RAID-PACK-SPEC.md (DRAFT, Dec 16 2026 7:05 PM ET). Design data only."""
import json, copy
P = '/workspace/vision-forge/raid/pete_raid.json'
d = json.load(open(P))
COIN = '776900001'; AREA = '773604000'; DUNG = '773604100'; BANNER = '7770011'
PACK = '/workspace/vision-forge/raid/src-copy/pack/vision-pack/'

shard_row = None
for l in open(PACK + 'tables/engine/F_ITEM_MST.ndjson'):
    r = json.loads(l)
    if r['tL6G9egd'] == '776000304': shard_row = r
coin_row = copy.deepcopy(shard_row)
coin_row.update({'tL6G9egd': COIN, 'G4L0YIB2': 'Pete Raid Coin', 'Z0EN6jSh': '35900', 'QLfe23bu': '35900',
                 '9J6uRe8f': '99999', '0HUPxDf1': shard_row['0HUPxDf1']})
desc = d['coin']['long_description']

ev = d['event']
raid = {
  'event_id': AREA, 'dungeon_id': DUNG, 'dungeon_ids': [DUNG], 'name': ev['name'],
  'menu_background': 'vision_event_773604000.png', 'reward_banner_id': '977360400',
  'mission_points': {x['mission_id']: x['base_points_full_damage'] for x in d['difficulties']},
  'raid_coin': {'kind': 20, 'id': int(COIN)}, 'points_per_coin': 10, 'level_bonus_percent': 8,
  'solo_pacing': {'shared_hp_per_level': 40000000, 'authored': True},
  'personal_milestones': [{'points': s['points'], 'label': f"{s['reward']['name']} x{s['reward']['count']}",
                           'rewards': [{'kind': s['reward']['kind'], 'id': int(s['reward']['id']), 'count': s['reward']['count']}]}
                          for s in d['milestones']['steps']],
  'status': 'Vision Forge design: Steamboat Pete Raid (personal use)',
}
event_archive_entry = {
  'area': AREA, 'name': ev['name'], 'group': 'permanent', 'release': '2026-12-16', 'kind': 'vision boss',
  'collaboration': None, 'dungeons': [DUNG], 'missions': [x['mission_id'] for x in d['difficulties']],
  'first_dungeon': DUNG, 'first_mission': d['difficulties'][0]['mission_id'], 'banner_title': ev['name'],
  'filename': 'vision_event_773604000.png', 'source_page': None, 'date_source': None, 'vortex_tab': 0, 'vortex_category': 'event',
}
cs = d['coin_summon']
def entry(e):
    r = e['reward']
    out = {'reward': {'kind': r['kind'], 'id': int(r['id']), 'count': r['count']}, 'copies': e['copies'], 'label': r['name']}
    if e['featured']: out['featured'] = True
    return out
banner = {
  'id': BANNER, 'detail_id': BANNER + '1', 'type': 'box', 'name': cs['name'], 'name_override': True,
  'exe_type': 'primary', 'draws': 1, 'tab': 'limited', 'season': 'vision',
  'schedule': {'disp_order': int(BANNER), 'banner_type': 0, 'window': {'from': '2026-01-01 00:00:00', 'to': '2099-12-31 23:59:59'}},
  'art': {'banner': 'vision_banner_7770011.png', 'detail_banner': 'vision_banner_7770011_1.png',
          'anime_file': 'gacha_animation', 'anime_name': 'gacha_moogle_normal/anime'},
  'cost': {'kind': 'item', 'item_id': int(COIN), 'amount': 400, 'is_coin': True},
  'reward_pool': [{'kind': e['kind'], 'id': int(e['id']), 'count': e['count'], 'rate': e['rate']} for e in cs['standard_pool']['entries']],
  'rate_notice': 'LOCAL EVEN SPLIT for the standard pool; finite box slots use the designed quantities.',
  'box_base_id': 77700110,
  'boxes': [[entry(e) for e in b['contents']] for b in cs['boxes']],
  'raid_event_id': AREA, 'raid_currency_id': int(COIN),
  'source': 'vision-creation-station', 'provenance': 'Vision Forge raid design (personal use, sinzero311)',
}
links = {'links': [{'event_id': AREA, 'dungeon_id': DUNG, 'gacha_id': BANNER, 'banner_id': BANNER, 'name': cs['name']}]}
offers = {'currencies': {COIN: {'box': {'single_cost': 400, 'batch_limit': 50, 'standard_cost': 400, 'standard_batch_limit': 500}}}}
shop = {'shops': [{'name': d['exchange_shop']['name'], 'category': 5, 'currency': [20, COIN], 'reset_months': 0,
                   'products': [{'price': s['price_coins'], 'limit': s['buy_limit'],
                                 'reward': f"{s['item']['kind']}:{s['item']['id']}:{s['item']['count']}"} for s in d['exchange_shop']['items']]}]}

d['status'] = ('design only, not a pack. Follows /workspace/ffbe-fork/docs/VISION-RAID-PACK-SPEC.md (DRAFT, loader 16 / u21, '
               'appeared Dec 16 2026 7:05 PM ET): see pack_files.')
d['pack_files'] = {
  'spec': '/workspace/ffbe-fork/docs/VISION-RAID-PACK-SPEC.md',
  'manifest': {'min_loader': 16, 'banners_add': [BANNER], 'banner_art_index_add': ['vision_banner_7770011.png', 'vision_banner_7770011_1.png']},
  'rules/vision_raid_archive.json': {'events': [raid]},
  'rules/vision_event_archive.json (entry to add)': event_archive_entry,
  'rules/vision_raid_summon_links.json': links,
  'rules/vision_raid_summon_offers.json': offers,
  'rules/summon/full/7770011.json': banner,
  'rules/vision_shops.json': shop,
  'coin_item_rows': {
    'tables/engine/F_ITEM_MST.ndjson': coin_row,
    'tables/client/F_ITEM_MST.rows.json': coin_row,
    'tables/engine/F_ITEM_EXPLAIN_MST.ndjson': {'tL6G9egd': COIN, 'T7aEx3Mj': desc, 'VC9F3eJn': desc},
    'text/F_TEXT_ITEM_NAME.ndjson': {'key': 'MST_ITEM_NAME_' + COIN, 'v': ['Pete Raid Coin', 'Pete Raid Coin']},
    'text/F_TEXT_ITEM_EXPLAIN_SHORT.ndjson': {'key': 'MST_ITEM_SHORTDESCRIPTION_' + COIN, 'v': [d['coin']['short_description']] * 2},
    'text/F_TEXT_ITEM_EXPLAIN_LONG.ndjson': {'key': 'MST_ITEM_LONGDESCRIPTION_' + COIN, 'v': [desc] * 2},
    'note': 'Row copied from Mickey Shard 776000304 (a pack F_ITEM_MST row). Icon 0HUPxDf1 is the shard icon for now; swap in a coin icon if one is drawn. Sort/index 35900 is a design choice. Client text files (text/client/F_TEXT_ITEM_*__*.txt) get the same lines with ^ separators.',
  },
  'art': {'native/en/sd/area/vision_event_773604000.png': 'raid/art/vision_event_773604000.png',
          'rules/assets/banner_art/vision_banner_7770011.png': 'raid/art/vision_banner_7770011.png',
          'rules/assets/banner_art/vision_banner_7770011_1.png': 'raid/art/vision_banner_7770011_1.png'},
  'event_rows_needed': 'The raid needs its own Vision boss event 773604000/773604100 with missions 773604101-104 (tables, vision_encounters, vision_event_art), built like Steamboat Showdown 773601xxx but pointing at the same Pete parts 773501010-040. Not generated here (design only).',
  'spec_gaps': [
    'The spec text shows offers as {"normal": {...}}; the u21 fixture coin summon is a normal banner. Real box summons use a "box" offer (single_cost, batch_limit, standard_cost, standard_batch_limit) and banner type "box" with boxes + box_base_id (server/gacha_box.py, raid_summon.py). Box support for pack banners is not confirmed by the spec.',
    'Fallback if box banners are not supported for packs: a normal coin summon on 7770011 with the standard pool as its pool, offers {"normal": {"single_cost": 400, "batch_limit": 50}}.',
    'reward_banner_id 977360400 follows the u21 fixture pattern (9 + event id without its last digit: 977360300 for 773603000); free in game, r54, pack and fixture.',
    'Shop: category 5 and reset_months 0 (0 = no reset, used by 84 of 86 permanent shops). Spec: category must be 4 or 5; shops are appended.',
    'Spec says never use the reserved internal test unit; none is used.',
    'The u21 test fixture uses coin 776999001 "Pete Raid Coin" and banner 7770099 on event 773603000. The fixture is a test only; if it were ever installed next to this raid, the two coins would share a name.',
  ],
}
json.dump(d, open(P, 'w'), indent=1, ensure_ascii=False)
print('ok', len(raid['personal_milestones']), [sum(e['copies'] for e in b) for b in banner['boxes']])
