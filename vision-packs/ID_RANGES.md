# Vision Creation Station: reserved ID ranges (for Re:BORN)

Written Dec 15, 2026 (ET) by Vision Forge. Status: **proposed, verified against all data on hand; Re:BORN please confirm before Phase 3.**
Rule: anything whose ID starts with **77** belongs to the Vision Creation Station. Nobody else (Global, JP, Elvlin's JP/community imports) uses 77x anywhere we looked.

## Why 77x is safe (evidence)
Surveyed every ID set I could get. None has a 9-digit ID starting 770–779, or a 7-digit banner ID starting 77:
| Source | What | Max ID seen | 9-digit prefixes in use |
|---|---|---|---|
| Elvlin data r54, F_UNIT_MST (pack content-r53, 3,937 rows) | units | 906000105 | 100–110, 199, 201–258, 301–351, 401, **700**, 800, 810, 820, 891, 892, 900–906 |
| aEnigmatic/ffbe units.json (Global datamine) | units + forms | 906000105 | same family; 7xx only 700 |
| aEnigmatic/ffbe-jp units.json (JP datamine) | units + forms | 906000105 | same family; 7xx only 700 |
| Save Forge catalog (gl/jp/cm tags) | units, equipment, materia, items, key items, vision cards | items 1300000007, materia 1820000487 | no 77x |
| Save Forge unit_details | abilities (23,505), magic (242), LBs (3,417), learn lists | 1840010075 | no 77x |
| Elvlin game-assets.apk r54, rules/summon/index.json | 1,080 banners | 9700001 | banner prefixes 1x–97x; 7-digit 77xxxxx unused |
Elvlin's own reserved import domains (from source/exvius/recover_jp_unit_content.py, complete_earlier_jp_vfx_bindings.py, restore_jp_art path):
810/820/891/892 (units), 830 (abilities), 835 (magic), 840 (LB), 850 (effect groups, shop), 860 (effects), 870 (equip), 871 (materia), 872 (items), 873 (vision cards), 879/880 (icons), 881–883, 1800000000–1919999999 (enemies/groups), 9800000000000+ (mail). 77x avoids all of them.
All proposed IDs are below 2,147,483,647 (fits a signed 32-bit int, which the client uses for many IDs).

## Units (F_UNIT_MST key 3HriTp6B)
**777 SSSS F R** = 777000000 – 777999999
- 777 = Vision Creation Station marker
- SSSS = creation number 0001–9999 (one per created character; all its rarities/forms share it)
- F = form digit, same habit as the game (Rain: 100000102–106 base, 100000107 7★, 100000117 NV, 100000127 NV-A): 0 = base line, 1 = NV, 2 = NV awakened/EX, 3–9 = extra forms (Brave Shift form, duo partner)
- R = rarity digit 1–7 (NV forms use 7, as the game does)
- Example: creation 0002 "Lion-O" 5★/6★/7★ = 777000205 / 777000206 / 777000207, NV = 777000217
- Series root (woghJa61, "BaseUnitId") = the lowest-rarity ID of the creation, as in the game.
- Battle unit ID (PR2HIc71) = the unit ID, as in the game.

## Skills and other tables
| Table | Range | Notes |
|---|---|---|
| F_ABILITY_MST (abilities, passives) | 771000000 – 771999999 | 771 SSSS NN: creation SSSS, ability slot NN |
| F_MAGIC_MST (spells) | 772000000 – 772999999 | only for brand-new spells; prefer reusing the game's 5-digit spell IDs |
| F_LIMITBURST_MST (+ LB levels) | 773000000 – 773999999 | RESERVED (unused). Phase 2 decision: a custom unit's LB id = its unit id (777...), the game's own convention: PR2HIc71 equals the unit id for 3153 of 3881 playable units in F_UNIT_MST. |
| F_EFFECT_GROUP_MST | 774000000 – 774999999 | only if a new visual-effect group is needed |
| F_EFFECT_MST | 775000000 – 775999999 | same |
| F_EQUIP_ITEM_MST (TMR / STMR gear) | 776000000 – 776999999 | 776 SSSS 0T: T=1 TMR, 2 STMR |
| F_MATERIA_MST (materia TMR) | 778000000 – 778999999 | |
| F_ITEM_MST (custom tokens, awakening mats) | 779000000 – 779999999 | |
| F_VISION_CARD_MST | 770000000 – 770999999 | stretch |
| F_ICON_MST icon IDs (0HUPxDf1) | 770900000 – 770999999 | carved from the VC block so icons never collide |
| Summon banners (rules/summon id) | 7770001 – 7779999 | 7 digits; detail_id = banner id × 10 + n (77700011 …) |
| Unit GameId (taQ69cIx, the "series" filter) | 77701 – 77799 | real values are 10001–90010 (83 used); 77701 = "Vision Creation Station", 77702 = "80s Saturday Morning" |
| Text keys | MST_UNIT_NAME_<id>, MST_LIMITBURST_NAME_<id>, MST_ABILITY_NAME_<id> … | follow the IDs above, so they never collide either |

## Still to confirm in Phase 2 (not guessed)
- DONE (Phase 2): CountId = DispOrder (Z0EN6jSh, UnitMst::getDispOrder; sort key, max 90125, 538 duplicate groups). BitNumber = Index (QLfe23bu, UnitMst::getIndex; getDispDict = Index >= 0; max 8476, 7 duplicates). Vision uses DispOrder 7770000 + no*10 + slot and Index 9000 + (no-1)*8 + slot, both new and unique. Still to check on a device (Phase 3): the library screen accepts Index 9000+. Full list: research/F_UNIT_MST_FIELD_MAP.md.
- Character tables (F_CHARACTER_MST, F_UNIT_CHARACTER_MST) ID scheme: not decoded yet.

## Marker for era lock / randomizer
- Any unit ID 777xxxxxx = created unit. Code can test 'id / 1000000 == 777'.
- Also listed in the exported 'vision_units.json' with flags (see PLAN.md §Export).


## GameTitleId (Dec 15 2026)
77701 and 77702 are retired: no F_GAME_TITLE_MST row exists for either. Units use the template's real GameTitleId (Rain: 11001 FFBE), and the era lives only in vision_units.json.

## Round 6 (3:05 PM fixes)
- Unit number shown as "No." on the unit page = DispOrder (Z0EN6jSh). Was 7770000 + no*10 + slot (7 digits, ran into the stars on the S24, device test 4). Now 9000 + (no-1)*8 + slot, same as Index. Real units: 2851 of 3937 use 4 digits, max 90125; no real unit uses 9000-9999. The validator checks each Vision number is at most 4 digits and unused.
- Unit ids stay 777 SSSS NN (unchanged).
- Trust rewards: own F_EQUIP_ITEM_MST / F_MATERIA_MST rows 776 SSSS 01 (TMR) and 776 SSSS 02 (STMR); 03 stays the prism. Each row is a copy of a chosen real item (stats, effects, icon 0HUPxDf1). Index/DispOrder 95000 + no*2 (+1 for STMR); the real maximum is 90843.

## Unit categories (Dec 15 2026): "Player Created"
Game side (libgame.so UnitSubCategoryMstList / UnitSubCategoryMst; research/mst_manifest_from_libgame.json): client table F_UNIT_SUB_CATEGORY_MST (token jqv20D3o, file Ver26_jqv20D3o.dat, plain JSON rows SVT5aU9n id, G4L0YIB2 name, Z0EN6jSh sort order; parseObject reads id and order as 32-bit ints), the same rows in the engine copy static/mst_decoded/F_UNIT_SUB_CATEGORY_MST.ndjson, the English name in F_TEXT_UNIT_SUB_CATEGORY_NAME (client token nB9YJnWE, key MST_UNIT_SUB_CATEGORY_NAME_<id>, v = [en, en]), and each unit lists its categories in F_UNIT_MST GPUkhv72 (comma list).
- **770800001** = "Player Created", in the Vision 77x block (carved from the 770 vision-card stretch range: **770800000 - 770899999 = unit categories**). 9 digits so the loader's 77xxxxxxx row filter (ROW_ID / TEXT_KEY_ID) already treats it as ours and Remove cleans it. Real category ids are 8 digits, 10000001 - 90000010 (78 rows), so no clash. Below 2,147,483,647.
- Every unit made in the Vision maker carries it (the maker adds it; the exporter adds it again if missing; the validator fails a pack where a unit lacks it).
- Loader: needs only VisionLoader-player-category.patch (adds the client table token jqv20D3o to CLIENT_TOKENS). Text needs nothing: the client text file token comes from the pack's own file name. Without the patch that one step is skipped ("partly applied") and the unit carries an id with no row, which real units already do (30011014 on 10 and 40000036 on 14 real unit lines have no row).

## Neo Vision (NV / NVA) and NV extras (added Dec 15 2026, Lion-O pack)
- Unit ids: NV = 777 SSSS 17 (slot 3), NV+ / NVA = 777 SSSS 27 (slot 4). DispOrder / Index = 9000 + (No-1)*8 + slot (Lion-O No. 2: 9011, 9012).
- 776 SSSS 0T items per creation: 01 TMR, 02 STMR, 03 awakening prism (not used by NV chains), 04 NV shard (F_ITEM_MST, copy of the template's real 250xxxxxx shard),
  05 Vision Card (F_VISION_CARD_MST 5giCMUd2 = efb6J8AZ art id), 06 EX+3 materia (F_MATERIA_MST). Sort/index bases: shard 35000+No, card 30000+No, materia 96000+No.
- Banner ids: 7770002 Lion-O ("Lion-O Summon"). Next free: 7770003.
- Real-data facts used (all from the game tables):
  - F_UNIT_MST 5Mgpv8hJ NvType: 1 = NV (1085 rows, aU3o2D4t MaxLv 120, 19ykfMgL 4 materia), 2 = NV+/NVA (251 rows, MaxLv 130, 5 materia, 50 LB levels); every NV row has 9fW0TePj Rare 7.
  - NV -> NVA is its own row plus an F_UNIT_CLASS_UP_MST step (153 steps, all 3,000,000 gil + one item x300). 923 of 1085 NvType-1 rows have ENwn42DV 40 over a 50-level LB.
    Vision Forge gives each form its own LB id (the game's NVA rows point at the NV LB); the validator allows NV ENwn42DV 40 over 50 LB rows.
  - EX awakening: F_NV_EX_CLASS_UP_MST (client token 0vf1STU2), keyed JPW8Vs40 + f8vk4JrD 1-3; 7UR4J2SE gil, 3X2V5mxS stat bonus, KCk8u0am cost, dX6cor8j rewards
    (27 Vision Card, 22 materia, 10 trust moogle 906000103 with channel*1e9+unit, 23 important item, 20 item). NVA rows have their own EX rows too.
  - Vision Card: F_VISION_CARD_MST G9K8kLXz, _LV_ACQUIRE_MST 9uqRjwS6, _EXPLAIN_MST y8G2PKDk, _ABILITY_ACT_COND_MST jTGeKc87; texts jDYeUTZA / Shyx968X / UfRusvh5;
    art vc_vignette_anime_/icon_s_ (192x256), vc_vignette_item_icon_ (112x112), vc_cgg_/vc_cgs_ csv, in common_lang/sd/visioncard/Ver*_visioncardN_common.cpk.
  - NV -> NVA stat scaling: median NV/NVA ratio over the 153 real steps (research/rarity_stat_presets.json nv_to_nva).
- Loader: phase3/patches/VisionLoader-nv-extras.patch adds the 5 client tokens, the encrypted-table path (tables/client_enc/<table>__<token>.lines) and the card-art CPK step.

## Combined packs, card skills, NV summon cards, level curves (Dec 15, 2026)
- One pack holds every creation in the station (default whenever the library has more than one); readable name "Vision Pack.zip".
- Summon banner per creation: 7770000 + book No. (Lion-O 7770002). Pools hold NV (NvType 1) and normal units only, never NVA (NvType 2).
- Renamed Vision Card skills: 771 SSSS 9k (k = 1..3), own F_ABILITY_MST/EXPLAIN copies of the real card skills (Lion-O: 771000291-293).
- rules/nv_vision_cards.json: pack entries (777 ids only) merged by the loader (VisionLoader-nv-cards.patch) into assets/rules/nv_vision_cards.json of game-assets.apk; Remove restores the apk.
- ExpPattern/GrowthType come from research/unit_curves.json (most common pair per MaxLv:NvType in real F_UNIT_MST); validator checks every pair exists in F_UNIT_GROW_MST / F_UNIT_EXP_PATTERN_MST.

## Voltron reservation (Dec 15 2026, 8:4x PM ET, Vision Forge Voltron job)
- Creation **No. 8** (Nos. 3-5 left for Steamboat Mickey, Pooh Bear, Popeye; 6-7 left free as a gap, e.g. for Pete if he ever becomes a playable unit).
- Units: NV **777000817**, NVA **777000827**. DispOrder/Index 9059 (NV), 9060 (NVA).
- Items: 776000801 TMR, 776000802 STMR, 776000804 shard, 776000805 Vision Card, 776000806 EX+3 materia. Renamed skills 7710008NN, card skills 771000891-893.
- Banner **7770008** ("Voltron Summon"), detail 77700081.
- Standalone test pack only ("Voltron Pack.zip", exports/20261215-205501-777000827); to be merged into the combined Vision Pack later. No shard item 776000804: the template (Wilhelm) has no per-unit 250xxxxxx shard; its real EX costs use 310001250 and 293000100, copied as-is.

## Boss maker: monsters and events (Dec 15 2026, ~8:30 PM ET, Vision Forge Pete-boss job)
Carved from the unused LB reserve 773 (773000000-773499999 stays reserved for LB). All 9-digit, all below 2^31.
tools/validate_boss.py checks every id below against the battle index TSVs, the client tables, the text tables,
event_encounters/event_battles/event_archive/event_art/responses (repo and r54 game-assets copies) and the unit exports: no clashes.
- **Boss block 7735BBxxx** (BB = boss No., Pete = 01):
  - 7735BB000 enemy AI id (F_AI_MST 8a6gAwN9), shared by every tier. Pete: 773501000.
  - 7735BB0T0 enemy part/monster per tier T (1 INT, 2 ADV, 3 PRO, 4 ELT). Pete: 773501010 / 020 / 030 / 040.
  - 7735BB100 skill set (A5x02C6a); 7735BB1SS skills (6E5u1xrs), SS = slot. Pete: 773501100, 773501101-105.
  - 7735BB400 bestiary / art id (V9j8wJcC; files monster_*_7735BB400.*). Pete: 773501400.
- **Event block 7736EExxx** (EE = event No.):
  - 7736EE000 area, 7736EE100 dungeon, 7736EE10N quests (N = 1-9).
  - 7736EE2NC challenges (N = quest, C = 0-9), 7736EE3NW battle groups, 7736EE4NW lotteries (W = wave).
  - Event 01 "Steamboat Showdown": 773601000 / 773601100 / quests 773601101-104 (INT/ADV/PRO/ELT).
  - Event 02 "Riverboat Rumble": 773602000 / 773602100 / quests 773602101 (PRO), 773602102 (ELT).
- Event 03 "Clash of Wills: Steamboat Pete" (added Dec 15 2026, ~11:48 PM ET): area 773603000, dungeon 773603100, quests 773603101-105 (Tier 1-5), challenges 773603210-253, battle groups/lotteries 773603311-351 / 773603411-451. Layout copied from the first real Clash of Wills (area 7100).
- Next free: boss 02 (773502xxx), event 04 (773604xxx).
- Real 3-digit areas 770-779 and the real event area 777 / dungeon 77701 / quest 7770101 exist, so boss and event ids are always 9 digits.

## Voltron Lion Trials (Dec 15 2026, ~9:50 PM ET, Vision Forge lion-trials job)
Same scheme as the Boss maker blocks above. Checked free by voltron-event/tools/validate_trials.py (battle index, client tables, text tables,
rules files, unit exports, the Pete fragments) and against the real F_SWITCH_MST (r53 engine, r54 client).
- **Bosses 11-15** (one tier each, T = 1): Red Lion 11, Blue Lion 12, Green Lion 13, Yellow Lion 14, Black Lion 15.
  - AI 7735BB000: 773511000, 773512000, 773513000, 773514000, 773515000.
  - Part/monster 7735BB010: 773511010, 773512010, 773513010, 773514010, 773515010.
  - Skill set 7735BB100 and skills 7735BB101-106: 773511100/101-106 ... 773515100/101-106.
  - Bestiary/art 7735BB400: 773511400, 773512400, 773513400, 773514400, 773515400.
- **Event 10 "Voltron Lion Trials"**: area 773610000, dungeon 773610100, quests 773610101-105, challenges 773610210-213 ... 773610250-253,
  battle groups 773610311/321/331/341/351, lotteries 773610411/421/431/441/451.
- **New: quest-unlock switches 7736EE9NN** (F_SWITCH_MST 8vAYn3IX): 773610901-905 = type 101, bits 99701-99705 (above the r53 maximum 99395; unused in r54).
- Bosses 02-10 and events 04-09 left free (event 03 = Pete "Clash of Wills: Steamboat Pete", 773603xxx).
