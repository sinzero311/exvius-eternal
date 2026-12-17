#!/usr/bin/env python3
"""Builds raid/pete_raid.json (Steamboat Pete Raid design, machine readable). Design data only; not a pack."""
import json

K_UNIT, K_ITEM, K_EQUIP, K_MATERIA = 10, 20, 21, 22  # reward kinds as used in raid_rewards.json / gacha box data

ITEMS = {  # id: (name, reward kind, source)
    'coin': ('776900001', 'Pete Raid Coin', K_ITEM),
    'mickey_shard': ('776000304', "Mickey's Shard", K_ITEM),
    'lion_shard': ('776000204', "Lion-O's Shard", K_ITEM),
    'pooh_shard': ('776000404', "Pooh's Shard", K_ITEM),
    'popeye_shard': ('776000504', "Popeye's Shard", K_ITEM),
    'snake_shard': ('776000704', "Snake Eyes's Shard", K_ITEM),
    'scarlett_shard': ('776000904', "Scarlett's Shard", K_ITEM),
    'wilhelm_frag': ('310001250', 'Imperial Shield Wilhelm Fragment', K_ITEM),
    'celeste_frag': ('310001210', 'Winged Officer Celeste Fragment', K_ITEM),
    'tm': ('904000101', 'Trust Moogle', K_UNIT),
    'tm5': ('904000104', 'Trust Moogle (5% All)', K_UNIT),
    'tm10': ('904000105', 'Trust Moogle (10% All)', K_UNIT),
    'stm': ('906000103', 'Super Trust Moogle', K_UNIT),
    'kmm': ('900020401', 'King Metal Minituar', K_UNIT),
    'tough': ('900000301', 'King Tough Pot', K_UNIT),
    'magi': ('900001301', 'King Magi Pot', K_UNIT),
    'power': ('900002301', 'King Power Pot', K_UNIT),
    'shield': ('900003301', 'King Shield Pot', K_UNIT),
    'smart': ('900004301', 'King Smart Pot', K_UNIT),
    'soul': ('900005301', 'King Soul Pot', K_UNIT),
    'burst': ('905000104', 'King Burst Pot', K_UNIT),
    'quartz': ('106200100', 'Star Quartz', K_ITEM),
    'pearl': ('293000100', 'Transcension Pearl', K_ITEM),
    'omni': ('900000001', 'Omniprism', K_ITEM),
    'elixir': ('101002100', 'Elixir', K_ITEM),
    'rhythm': ('776000301', 'Riverboat Rhythm', K_MATERIA),
    'key': ('776000302', 'Riverboat Cutlass', K_EQUIP),
    'quickstep': ('776000306', 'Quickstep Heart', K_MATERIA),
    'lionmane': ('776000201', 'Lionmane Saber', K_EQUIP),
    'pridebound': ('776000202', 'Pridebound Greatblade', K_EQUIP),
    'hum': ('776000401', 'Little Hum of Hope', K_MATERIA),
    'bonnet': ('776000402', 'Honeycomb Bonnet', K_EQUIP),
    'whiffle': ('776000501', 'Whiffle Hen Feather', K_EQUIP),
    'oldsalt': ('776000502', "Old Salt's Brawn", K_MATERIA),
    'ring': ('776000601', "Commander's Field Ring", K_EQUIP),
    'drills': ('776000602', "Veteran's Combat Drills", K_MATERIA),
    'katana': ('776000701', 'Shadow Katana', K_EQUIP),
    'nightops': ('776000702', 'Night Ops Armor', K_EQUIP),
    'plating': ('776000801', 'Lionguard Plating', K_EQUIP),
    'blazing': ('776000802', 'Blazing Sword', K_EQUIP),
    'crossbow': ('776000901', "Scarlett's Crossbow", K_EQUIP),
    'coat': ('776000902', 'Scarlet Field Coat', K_EQUIP),
    'swagger': ('776001001', 'Swagger Stick Blade', K_EQUIP),
    'wings': ('776001002', "Drill Instructor's Wings", K_MATERIA),
}

def rw(key, count):
    i, n, k = ITEMS[key]
    return {'kind': k, 'id': i, 'name': n, 'count': count}

# ---- difficulties (template: early Global raids, March on Ifrit 722; same settings as Steamboat Showdown 773601101-104)
diffs = [
    # n, label, rec, boss part, hp, points
    (1, 'INT', 5, '773501010', 55000, 800),
    (2, 'ADV', 28, '773501020', 250000, 1500),
    (3, 'PRO', 50, '773501030', 1500000, 2400),
    (4, 'ELT', 85, '773501040', 4000000, 7000),
]
PPC = 10
difficulties = [{
    'n': n, 'label': lab, 'mission_id': '77360410%d' % n, 'mission_name': 'Steamboat Pete Raid - %s' % lab,
    'recommended_level': rec, 'cost': {'amount': 1, 'account': 'clsm (F_MISSION_MST CQN15Hgr=1, B6kyCQ9M=1, gQR24kST=2, same as real raid missions)'},
    'boss_part': part, 'boss_name': 'Steamboat Pete', 'boss_hp': hp, 'battle_bg': '100021',
    'base_points_full_damage': pts, 'base_coins_full_damage_level1': pts // PPC,
    'template_mission': '722010%d' % n,
} for n, lab, rec, part, hp, pts in diffs]

# ---- milestones: thresholds copied from Destroy the Machine Lifeform (2022) 9913 (59 steps, 500..3,750,000)
MS = [
 (500,'coin',3000),(625,'elixir',3),(1250,'quartz',3),(1875,'elixir',3),(2500,'elixir',5),(3750,'mickey_shard',5),
 (5000,'coin',4500),(7500,'elixir',5),(10000,'quartz',5),(15000,'kmm',3),(20000,'lion_shard',5),(27500,'tm5',1),
 (35000,'coin',5000),(45000,'pooh_shard',5),(55000,'tm5',1),(70000,'popeye_shard',5),(85000,'snake_shard',5),(100000,'coin',5500),
 (125000,'tm5',1),(150000,'scarlett_shard',5),(175000,'tm5',1),(200000,'coin',7000),(225000,'kmm',10),(250000,'wilhelm_frag',5),
 (275000,'celeste_frag',5),(300000,'coin',8000),(325000,'kmm',5),(355000,'coin',12000),(385000,'mickey_shard',10),(420000,'quickstep',1),
 (455000,'quartz',10),(500000,'mickey_shard',10),(545000,'tough',1),(600000,'magi',1),(650000,'power',1),(700000,'rhythm',1),
 (725000,'shield',1),(750000,'smart',1),(800000,'soul',1),(850000,'burst',4),(900000,'tm10',1),(950000,'tough',1),
 (1000000,'magi',1),(1050000,'mickey_shard',20),(1100000,'power',1),(1150000,'tm10',1),(1200000,'shield',1),(1300000,'smart',1),
 (1400000,'key',1),(1500000,'lion_shard',10),(1600000,'soul',1),(1750000,'burst',1),(1950000,'tough',1),(2250000,'magi',1),
 (2550000,'power',1),(2850000,'shield',1),(3150000,'smart',1),(3450000,'soul',1),(3750000,'burst',1),
]
milestones = [{'points': p, 'reward': rw(k, c)} for p, k, c in MS]

# ---- coin summon boxes (structure: 2022 raid box summons, 5 boxes, 400 coins per draw)
def box(n, entries):
    prizes = [{'reward': rw(k, c), 'copies': copies, 'featured': feat} for k, c, copies, feat in entries]
    total = sum(p['copies'] for p in prizes)
    return {'box': n, 'prizes': total, 'cost_to_empty': total * 400, 'contents': prizes}

boxes = [
 box(1, [('mickey_shard',10,1,True), ('stm',1,1,True),
         ('key',1,1,False), ('rhythm',1,1,False), ('omni',1,1,False), ('pearl',1,1,False),
         ('tough',1,3,False), ('magi',1,3,False), ('power',1,3,False), ('shield',1,3,False), ('smart',1,3,False), ('soul',1,3,False), ('burst',1,3,False),
         ('kmm',1,10,False), ('tm5',1,5,False), ('quartz',5,10,False), ('elixir',3,10,False),
         ('lion_shard',5,20,False), ('pooh_shard',5,20,False), ('popeye_shard',5,20,False), ('snake_shard',5,20,False), ('scarlett_shard',5,20,False),
         ('wilhelm_frag',5,20,False), ('celeste_frag',5,20,False), ('mickey_shard',5,98,False)]),
 box(2, [('mickey_shard',20,1,True), ('quickstep',1,1,True),
         ('lionmane',1,1,False), ('pridebound',1,1,False), ('pearl',1,1,False), ('tm10',1,3,False), ('burst',1,10,False),
         ('tough',1,5,False), ('magi',1,5,False), ('power',1,5,False), ('shield',1,5,False), ('smart',1,5,False), ('soul',1,5,False),
         ('kmm',1,10,False), ('quartz',5,10,False),
         ('lion_shard',5,20,False), ('pooh_shard',5,20,False), ('popeye_shard',5,20,False), ('snake_shard',5,20,False), ('scarlett_shard',5,20,False),
         ('wilhelm_frag',5,20,False), ('celeste_frag',5,20,False), ('mickey_shard',5,92,False)]),
]
others_gear = [('hum',1),('bonnet',1),('whiffle',1),('oldsalt',1),('ring',1),('drills',1),('katana',1),('nightops',1),
               ('plating',1),('blazing',1),('crossbow',1),('coat',1),('swagger',1),('wings',1)]
for n, feat_shard in ((3, 'lion_shard'), (4, 'pooh_shard'), (5, 'snake_shard')):
    entries = [(feat_shard, 20, 1, True), ('mickey_shard', 30, 1, True)]
    entries += [(g, c, 1, False) for g, c in others_gear]
    entries += [('pearl',1,1,False), ('stm',1,1,False), ('burst',1,10,False),
                ('tough',1,8,False), ('magi',1,8,False), ('power',1,8,False), ('shield',1,8,False), ('smart',1,8,False), ('soul',1,8,False),
                ('tm10',1,5,False), ('kmm',1,15,False), ('quartz',5,15,False), ('elixir',3,15,False),
                ('lion_shard',5,30,False), ('pooh_shard',5,30,False), ('popeye_shard',5,30,False), ('snake_shard',5,30,False), ('scarlett_shard',5,30,False),
                ('wilhelm_frag',5,30,False), ('celeste_frag',5,30,False), ('mickey_shard',5,164,False)]
    # featured shard should not also be a filler line with the same id? allowed, but merge to keep it simple
    merged = []
    for e in entries:
        for m in merged:
            if m[0] == e[0] and m[1] == e[1] and not m[3] and not e[3]:
                break
        merged.append(e)
    boxes.append(box(n, merged))

standard_pool = [
 ('mickey_shard',2), ('lion_shard',2), ('pooh_shard',2), ('popeye_shard',2), ('snake_shard',2), ('scarlett_shard',2),
 ('wilhelm_frag',2), ('celeste_frag',2), ('kmm',1), ('tm',1), ('tm5',1), ('quartz',3), ('elixir',1),
 ('tough',1), ('magi',1), ('power',1), ('shield',1), ('smart',1), ('soul',1), ('burst',1), ('pearl',1),
]
std_rate = round(1/len(standard_pool), 6)

# ---- exchange shop (design; no raid-coin exchange shop found in the game data)
SHOP = [
 ('mickey_shard',10,1500,35), ('lion_shard',10,2000,25), ('pooh_shard',10,2000,25), ('popeye_shard',10,2000,25),
 ('snake_shard',10,2000,25), ('scarlett_shard',10,2000,25), ('wilhelm_frag',10,2000,25), ('celeste_frag',10,2000,25),
 ('pearl',1,20000,3), ('stm',1,15000,2), ('tm10',1,3000,10), ('tm5',1,1500,10),
 ('tough',1,1500,10), ('magi',1,1500,10), ('power',1,1500,10), ('shield',1,1500,10), ('smart',1,1500,10), ('soul',1,1500,10), ('burst',1,1500,10),
 ('kmm',5,2000,10), ('quartz',10,1000,20), ('elixir',5,300,30),
 ('rhythm',1,10000,1), ('key',1,20000,1), ('quickstep',1,25000,1),
 ('lionmane',1,15000,1), ('pridebound',1,25000,1), ('hum',1,15000,1), ('bonnet',1,25000,1), ('whiffle',1,15000,1), ('oldsalt',1,25000,1),
 ('ring',1,15000,1), ('drills',1,25000,1), ('katana',1,15000,1), ('nightops',1,25000,1), ('plating',1,15000,1), ('blazing',1,25000,1),
 ('crossbow',1,15000,1), ('coat',1,25000,1), ('swagger',1,15000,1), ('wings',1,25000,1),
]
shop = [{'slot': i, 'item': rw(k, c), 'price_coins': p, 'buy_limit': lim} for i, (k, c, p, lim) in enumerate(SHOP, 1)]

doc = {
 'schema': 'vision-raid-design/1',
 'status': 'design only, not a pack; convert to the loader format once /workspace/ffbe-fork/docs/VISION-RAID-PACK-SPEC.md exists (not present on Dec 16, 2026)',
 'made_by': 'Vision Forge (sinzero311)',
 'event': {
   'event_no': 4, 'name': 'Steamboat Pete Raid', 'tile_title': 'STEAMBOAT PETE RAID', 'tile_sub': 'Raid Boss: Steamboat Pete',
   'area_id': '773604000', 'dungeon_id': '773604100', 'duration': 'permanent (personal use; authored)',
   'boss': {'name': 'Steamboat Pete', 'ai': '773501000', 'art': '773501400', 'skills': ['773501101','773501102','773501103','773501104','773501105'],
            'reused_from': 'Clash of Wills: Steamboat Pete (event 773603000) and Steamboat Showdown (event 773601000)'},
   'tile_art': 'raid/art/vision_event_773604000.png',
 },
 'modeled_on': [
   {'event_id': '722', 'name': 'March on Ifrit', 'used_for': 'difficulty names INT/ADV/PRO/ELT, recommended levels 5/28/50/85, base points 800/1500/2400/7000, boss HP 55,000/250,000/1,500,000/4,000,000, 1 orb per fight'},
   {'event_id': '9913', 'name': 'Destroy the Machine Lifeform (2022)', 'used_for': 'milestone thresholds (59 steps, 500 to 3,750,000) and coin refunds; box summon 9609913: 5 boxes, 400 coins per draw, 300/300/500/500/500 prizes'},
 ],
 'difficulties': difficulties,
 'points': {
   'formula': 'base = mission base points x min(damage, boss HP) / boss HP; bonus = base x (level - 1) x 8 / 100; points = base + bonus; coins = points // 10',
   'source': 'server/exvius_raid_progress.py (offline raid logic) and raid_archive.json: points_per_coin 10, level_bonus_percent 8',
   'loss_still_scores': True, 'overkill_capped_at_boss_hp': True,
   'points_per_coin': PPC, 'level_bonus_percent': 8,
   'solo_level': {'shared_hp_per_level': 40000000, 'authored': True, 'note': 'offline solo pacing used by every installed raid; a local choice, not a historical value'},
   'bonus_units': {
     'proposed': [{'unit_ids': ['777000317','777000327'], 'name': 'Steamboat Mickey', 'coin_bonus_percent': 50}],
     'real_reference': 'Destroy the Machine Lifeform (2022) wiki: featured-series NV +60%, 5-star +30%; other NV +40%; bonus units multiply currency, cumulative, friend companion counts',
     'loader_support': 'none today: the offline raid scoring has no party bonus-unit logic, so this needs loader v15 support or stays inactive'},
 },
 'coin': {
   'item_id': '776900001', 'name': 'Pete Raid Coin', 'table': 'F_ITEM_MST',
   'row_template': {'copied_from': '106301000 (Ifrit Raid Coin)', 'note': 'same item row shape; icon: reuse the Ifrit Raid Coin icon 106301000 unless a coin icon is drawn'},
   'short_description': 'A brass coin stamped with a riverboat wheel.',
   'long_description': 'Earned by fighting Steamboat Pete in the Steamboat Pete Raid. Spend it in the Pete Raid Coin Summon or the Pete Raid Exchange.',
   'stack_limit': 99999,
   'id_note': 'Raid coins sit in 7769xxxxx, above the per-creation items 776 SSSS 0T (creation 9999 ends at 776999909). Collision check: 0 hits in installed game rules, r54 rules and Vision Pack 7ad56ace.',
 },
 'milestones': {'count': len(milestones), 'delivery': 'mailbox, titled "<event name>: <threshold> points" (as the offline raid code does)',
                'threshold_source': 'Destroy the Machine Lifeform (2022) 9913 personal milestones', 'steps': milestones,
                'repeat_after_last': {'proposed': True, 'every_points': 250000, 'reward': rw('coin', 5000), 'until_points': 10000000,
                                      'source': 'wiki for 9913 only; not in the installed raid_rewards.json, so loader support is unknown'}},
 'coin_summon': {
   'banner_id': '7770011', 'detail_id': '77700111', 'name': 'Steamboat Pete Raid Coin Summon',
   'art': {'banner': 'raid/art/vision_banner_7770011.png', 'detail_banner': 'raid/art/vision_banner_7770011_1.png'},
   'cost_per_draw': {'item_id': '776900001', 'amount': 400}, 'draws': 1,
   'batch_limit_in_boxes': 50, 'standard_batch_limit': 500,
   'rules': ['Prizes are drawn without replacement.',
             'You may move to the next box once every featured prize of the current box has been drawn; moving on is optional.',
             'No going back to an earlier box.',
             'After the last box an unlimited standard pool opens (same price per draw).',
             'Boxes do not reset; the standard pool never runs out.'],
   'rules_source': 'server/gacha_box.py and raid_summon.py; box sizes and 400-coin price from the 65 real box banners in r54 rules/summon/full (62 cost 400, 3 cost 200)',
   'boxes': boxes,
   'standard_pool': {'note': 'rates are a local even split, not a published rate', 'entries': [dict(rw(k, c), rate=std_rate) for k, c in standard_pool]},
 },
 'exchange_shop': {
   'shop_id': '773604500', 'name': 'Pete Raid Exchange', 'currency_item_id': '776900001',
   'note': 'No raid-coin exchange shop was found in the game data (real raids spent coins in raid summons). Prices and limits are design choices; the price + buy limit shape follows the permanent exchange shops (EX Coin Shop, Special Exchange). Loader support depends on the raid pack spec.',
   'limit_reset': 'never (permanent event)', 'items': shop,
 },
 'per_unit_generation': {
   'purpose': 'Fields a future maker fills when "Add a Raid" is ticked for any created unit or enemy. Everything not listed is fixed template data.',
   'per_subject': {
     'subject.kind': 'unit or enemy', 'subject.name': 'display name', 'subject.boss_parts': 'existing boss tier parts, or a boss built from the unit',
     'subject.boss_hp': 'per difficulty (reuse tier HP when it matches a real curve)', 'subject.art': 'figure/cutout for banner and tile, facing',
     'ids.event_no': 'next free 7736 EE block', 'ids.coin_item': 'next free 776 9xxxxN', 'ids.coin_banner': 'next free 777xxxx',
     'names.event': '"<Name> Raid"', 'names.coin': '"<Name> Raid Coin"', 'names.shop': '"<Name> Raid Exchange"',
     'bonus_units': 'linked created unit(s) and bonus %', 'featured_shards': 'shard item ids of linked units (own 776 SSSS 04 or the real fragment the unit uses)',
     'featured_gear': 'TMR/STMR item ids of linked units', 'text.descriptions': 'coin and banner text', 'art.tile/art.banner': 'generated from subject art'},
   'fixed_template': ['difficulty labels, recommended levels, orb cost', 'base points per difficulty', 'points_per_coin 10, level bonus 8%',
                      'milestone thresholds', 'box count, box sizes, 400 coins per draw, advance rules', 'shop slot layout, prices and buy limits'],
   'clash_of_wills': 'Separate checkbox. Existing model: Clash of Wills: Steamboat Pete, event 773603000, 5 tiers, cost kind 50, recommended levels 100/125/150/175/200. Not part of this raid design.',
 },
}

# checks
for b in boxes:
    assert b['prizes'] in (300, 500), (b['box'], b['prizes'])
assert len(milestones) == 59 and milestones[0]['points'] == 500 and milestones[-1]['points'] == 3750000
assert all(milestones[i]['points'] < milestones[i+1]['points'] for i in range(len(milestones)-1))
json.dump(doc, open('pete_raid.json', 'w'), indent=1, ensure_ascii=False)
for b in boxes:
    print('box', b['box'], b['prizes'], b['cost_to_empty'], 'featured', [c['reward']['name'] for c in b['contents'] if c['featured']])
print('milestones', len(milestones), 'coin refunds', sum(m['reward']['count'] for m in milestones if m['reward']['id']=='776900001'))
print('shop', len(shop), 'buy-all cost', sum(s['price_coins']*s['buy_limit'] for s in shop))
