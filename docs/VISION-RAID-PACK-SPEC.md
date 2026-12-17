# Vision Raid pack format (loader 16, Exvius Eternal u21)

Status: DRAFT, written Dec 16, 2026 by the u21 builder. Progress notes are at the bottom.

## What a raid pack adds
A raid is a normal Vision boss event (vision_event_archive + vision_encounters + tables, as in loader 13/14) plus these optional rules files:

| Pack file | Merged into (game-assets.apk) | List key | Entry rule |
|---|---|---|---|
| rules/vision_raid_archive.json | assets/rules/raid_archive.json | "events" (array) | event_id = an event's area id (7736NNNNN). dungeon_id/dungeon_ids must be that event's dungeons, and mission_points keys must be its missions. raid_coin.id must be a pack item (776xxxxxx). Milestone rewards may use real game ids or pack ids. |
| rules/vision_raid_summon_links.json | assets/rules/raid_summon_links.json | "links" (array) | {event_id, dungeon_id, gacha_id, banner_id, name}. gacha_id/banner_id must be a pack banner (777NNNN) shipped in rules/summon/full/. |
| rules/vision_raid_summon_offers.json | assets/rules/raid_summon_offers.json | "currencies" (object) | key = the raid coin id (776xxxxxx) -> {"normal":{"single_cost":N,"batch_limit":N}} |
| rules/vision_shops.json | assets/rules/content/permanent_shops.json | "shops" (array) | {name, currency:[20,"776xxxxxx"], reset_months, products:[{price, limit, reward:"kind:id:count"}]}. limit = the buy limit per reset. The currency must be a pack item. |

- The raid coin is a normal pack item row (tables/client/F_ITEM_MST.rows.json, tables/engine/F_ITEM_MST.ndjson, text/F_TEXT_ITEM_NAME.ndjson, text/client/F_TEXT_ITEM_NAME__*.txt), with an id in 776xxxxxx (the save guard keeps 77[16]xxxxxx items).
- The raid's event must also be in rules/vision_event_archive.json, so it appears in the Vortex "Vision Events" tile (Event tab, first tile).
- manifest.json must say "min_loader": 16. Loader 15 (u18-u20) refuses it with "needs Vision loader 16" and changes nothing.
- Never use real game event, item or banner ids for new rows, and never the reserved internal test unit.
- Install inserts text after each list's opening bracket, using the game's original copy as the base. Remove restores the whole game-assets.apk byte-exact from the backup.

## Unverified on a phone (box has no ARM emulator)
- Whether the native raid screen accepts a 9-digit event_id (stock raids use 3-4 digit ids), and what reward_banner_id art it loads.
- Whether the native shop list shows a pack currency's name and icon.

## Progress notes
- [x] M1 spec written (this file).
- [x] M2 loader 16 (VisionLoader.mergeRaids, raidBase, LOADER_VERSION 16, apkHasOurs covers the raid files). Inserts use insertTop (top-level structural scan), because "events" in raid_archive.json is deeper than 4 KB. Saved copy of the u20 loader: /workspace/u21/VisionLoader.java.u20.
- [x] M3 test fixture: /workspace/u21/make_raid_fixture.py builds "/workspace/u21/Raid Test Pack.zip" (the Vision Pack plus a raid on 773603000, coin 776999001 "Pete Raid Coin", coin summon on banner 7770003, "Pete Raid Coin Exchange" shop with 4 products and limits 5/10/1/99, min_loader 16).
- [x] M3 fake phone (/workspace/u21/phone): install OK (126 steps, 0 failed), all 4 files are valid JSON with our entry first, the coin row is in F_ITEM_MST and the text, a second start changes nothing, and Remove is byte-identical to pristine.
- [ ] M4 u20 refuses min_loader 16; regression (min17 refusal for u21); build u21 (9160).
- [x] M3b The coin summon is its own pack banner (fixture 7770099, cost {kind:"item", item_id:776999001, amount:100, is_coin:true}, raid_event_id, raid_currency_id), because the reference server prices a coin summon from the banner's cost and raid_summon_offers[item_id]. The loader refuses a link whose banner doesn't cost a 776 coin.
- [x] M3c Shops are APPENDED at the end of permanent_shops.json, because shop and product ids are numbered by position (850001001+index, 940001000+index*1000), so stock shops and their buy-limit receipts keep their ids. Shop "category" must be 4 or 5, because category 6 (the default) turns a shop into a Lapis shop. Raids and links are inserted first, and stock order is kept (checked).
- [x] M3d Re-ran on a fresh fake phone: install 126/0 failed, second start changes nothing, Remove is byte-identical to pristine. u20 (loader 15) refusing min_loader 16 was already proven by regress_u18 ("needs Vision loader 16; this app has 15", nothing changed).
- [x] M4 regressions: regress_u21.sh (Vision Pack) and regress_u21_raid.sh (Raid Test Pack), both 0 failures; min17 refused with nothing changed; Remove byte-identical. Results in /workspace/u21/regress_u21*.txt.
- [x] M5 built u21: releases/"Exvius Eternal (u21).apk", sha256 6895c6d3a03f223199d488f756516434adec634f071e283d5a9e521357c1f59b, 42,633,785 bytes, vc 9160. Only the manifest and classes9.dex differ from u20.
- [ ] Left: in-game check on a phone (raid screen, coin drops, coin summon, shop list and limits); the real Pete Raid design from Vision Forge (min_loader 16, follow this spec); optional raid art (menu_background, reward_banner_id).

## u22 / loader 17 (Steamboat Pete raid), started 7:25 PM ET Dec 16
- [x] P0 read the design (/workspace/vision-forge/raid/Steamboat Pete Raid design.md section 9, pete_raid.json pack_files). IDs: event 773604000, dungeon 773604100, missions 773604101-104, coin 776900001, banner 7770011 (detail 77700111, box_base_id 77700110), reward_banner_id 977360400.
- Findings: the event rows for 773604xxx are not in the design ("not generated here"), so the test pack builder must clone Steamboat Showdown 773601xxx -> 773604xxx. The game's raid scoring (embedded server in libgame) has no party bonus-unit logic for raid coins, so the +50% Mickey bonus has to be granted by the app (Java) at the next start, from the save's exvius_raid_progress.personal_events[event].points. Plan: RaidBonus.java reads bonus_units from the installed pack's rules/vision_raid_archive.json, and if a bonus unit is OWNED it grants floor(points/points_per_coin * pct/100) minus what it already granted (a marker per slot), with a backup and the save guard.
- [x] P1 loader 17 code (7:35 PM ET): VisionLoader LOADER_VERSION 17. Coin banners (cost kind item, item_id 776xxxxxx) are checked by checkCoinBanner: reward_pool of {kind 10/20/21/22/23/27/30/50, id, count}, no reserved test unit; u21-style coin banners with a Vision unit "pool" still accepted. Box banners: type "box", 1-8 boxes, box_base_id = id x 10, every box has a featured prize. The summon list entry gets the game's own shape (boxes [[]...], box_stock [[prizes, copies]...], no reward_pool). Box fallback: if the game's summon list has no type-box banner with box_base_id, the banner is rewritten as a normal coin summon and its "box" offer becomes {"normal": {single_cost, batch_limit}}. Raid archive: each raid's coin must be unique; bonus_units [{unit_ids, coin_bonus_percent 1-200}] are checked and copied to game-assets rules/vision_raid_bonus.json (sidecar; apkHasOurs knows it).
- [x] P2 RaidBonus.java (UltimateProvider, every start, before Whale): pays floor(coins x pct/100) per new raid battle receipt when a bonus unit is owned; marker vision_raid_bonus.{event}.done/paid_coins; capped at the coin's F_ITEM_MST max; backup "before-raid-bonus" + atomic write. Tested /workspace/u22/tests/RBTest.java: no Mickey = 0, Mickey owned = +177 for 100+255, rerun = nothing, cap honoured.
- [x] P3 test pack /workspace/u22/make_pete_pack.py -> /workspace/u22/Steamboat Pete Raid Test Pack.zip (min_loader 17; event 773604xxx cloned from 773601xxx). Installs on the fake phone; box sim /workspace/u22/tests/box_sim.py with the game's gacha_box rules: 5 boxes 77700110-114 drain exactly (300/300/500/500/500), 840,000 coins, 3,530 Mickey's Shards, then standard draws.
- Fixture coin 776999001 renamed "Test Raid Coin" (make_raid_fixture.py), still min_loader 16.
- Note: Vision Forge's current exports/Vision Pack.zip (re-exported 7:19 PM ET Dec 16) already says min_loader 17, so only u22 installs it. Its unit art step skips (unit_anime_777000217_OD.png outside the reserved range) on this loader too, same as the plain pack.
- [x] P4 Vision Forge's loader change for Leader Skills + Overdrives (combined/patches/apply_ls_od.py) folded into loader 17 too, because the current Vision Pack (17dd99c7) says min_loader 17 for it: F_LEADER_SKILL_MST + F_OVER_DRIVE_MST client tokens, _OD art names allowed.
- [x] P5 BUILT u22 (7:37 PM ET): releases/"Exvius Eternal (u22).apk" (= exvius-ultimate-v0.2.11-u22.apk), sha256 1692026db44ac9b5cbe3967375867ab327cc01f4ac28b5f2b886748ab4a6f0dd, 42,637,881 bytes, versionCode 9161, offline.2.11-u22, cert d7d5287b...c089. u20/u21 apks untouched. Build script mod/build_u22.sh.
- [x] P6 regression (u14-notes/u15-test/regress_u22.sh, output /workspace/u22/regress_u22.txt): enc+plain phones: Pete pack installs, second start changes nothing, box sim passes on the installed files, min18 refused with nothing changed, Remove = every game file byte-identical (only the 4 empty static_banner folders stay, same as u15-u21). Fresh: min18 refused, min14 installs. Chain old -> u21 fixture (min16) -> Vision Pack (min17) -> Pete -> fixture -> Remove: each swap leaves only the current pack's raid/banners/shop/bonus file; Remove byte-identical. Box fallback (game without box summons, /workspace/u22/tfb): normal coin summon + "normal" offer, Remove byte-identical. Vision Events tile lists Steamboat Pete Raid (order 4).
- Unverified without a phone: the native box screens with a pack banner (ids 77700110-114, entry ids 77700110001+), the coin summon reached from the raid menu, whether the real phone has Ver*_hJRV5oB0.dat / Ver*_4vVe2hpL.dat (else LS/OD tables skip), the coin icon.
