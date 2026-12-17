# Steamboat Pete Raid: design

Vision Forge, Dec 16, 2026 (ET). Design only: nothing here has been built into a pack, and nothing in /workspace/ffbe-fork was changed.
Machine-readable copy: raid/pete_raid.json. /workspace/ffbe-fork/docs/VISION-RAID-PACK-SPEC.md (DRAFT, loader 16 / u21) appeared at 7:05 PM ET on Dec 16, 2026, after the first draft. The JSON now has a pack_files section written in that format (see section 9).

## Real raids this is modeled on

| Real raid | Event id | What was taken from it |
|---|---|---|
| March on Ifrit | 722 | Difficulty names INT / ADV / PRO / ELT, recommended levels 5 / 28 / 50 / 85, base points 800 / 1,500 / 2,400 / 7,000, boss HP 55,000 / 250,000 / 1,500,000 / 4,000,000, 1 orb per fight |
| Destroy the Machine Lifeform (2022) | 9913 | The 59 milestone thresholds (500 to 3,750,000 points) and its 7 raid coin refunds; its box summon 9609913 (5 boxes, 400 coins per draw, 300 / 300 / 500 / 500 / 500 prizes) |

Sources: the installed game's raid rules (raid_archive.json, 109 raids), the r54 summon rules (rules/summon/full, 65 box banners), the decoded base-game item tables, the Vision Pack (7ad56ace), and the offline raid code server/exvius_raid_progress.py. Copies of the rule files are in raid/src-copy/. Wiki notes in /workspace/research/banners-raids/ are used only where marked 'wiki'.

Pete's existing bosses already use the March on Ifrit HP curve (parts 773501010 to 773501040: HP 55,000 / 250,000 / 1,500,000 / 4,000,000), and Steamboat Showdown (773601101 to 773601104) already uses the raid mission settings (recommended level 5 / 28 / 50 / 85, cost 1 orb). So the raid reuses those four boss parts unchanged.

## Proposed ids

| Thing | Id | Note |
|---|---|---|
| Event area | 773604000 | Event block 04, the next free block after 01, 02, 03 and 10 |
| Event dungeon | 773604100 | |
| Missions INT / ADV / PRO / ELT | 773604101 / 773604102 / 773604103 / 773604104 | |
| Pete Raid Coin | 776900001 | F_ITEM_MST; 7769xxxxx sits above the per-creation items 776 SSSS 0T |
| Coin summon banner | 7770011 (detail 77700111) | Next free after the unit banners 7770002 to 7770010 |
| Exchange shop | no id needed | The spec gives shops no id: shops are appended to permanent_shops.json and numbered by position. 773604500 was an earlier placeholder and is not used |
| Boss parts (reused) | 773501010, 773501020, 773501030, 773501040 | AI 773501000, art 773501400 |

Every proposed id was checked against the installed game rules, the r54 rules and Vision Pack 7ad56ace: 0 hits for each.

## 1. Difficulty levels

| # | Level | Mission | Recommended level | Cost | Pete HP | Base points (full damage) | Base coins at raid level 1 |
|---|---|---|---|---|---|---|---|
| 1 | INT | 773604101 | 5 | 1 orb | 55,000 | 800 | 80 |
| 2 | ADV | 773604102 | 28 | 1 orb | 250,000 | 1,500 | 150 |
| 3 | PRO | 773604103 | 50 | 1 orb | 1,500,000 | 2,400 | 240 |
| 4 | ELT | 773604104 | 85 | 1 orb | 4,000,000 | 7,000 | 700 |

Cost: 1 orb, with the same mission cost fields as real raid missions (B6kyCQ9M = 1, CQN15Hgr = 1, gQR24kST = 2). The offline code maps cost account 1 to its own orb family, kept apart from stamina. The wiki says real raids gave 5 raid orbs, 1 per hour, with a full refill for 100 Lapis or on rank up; the offline orb caps are local settings, so this design does not claim a cap.

Later option: later raids, such as Destroy the Machine Lifeform (2022), use three levels, BGN / ADV / LGD (recommended 10 / 50 / 100, base points 800 / 2,400 / 7,000, boss HP 4,000,000 / 20,000,000 / 100,000,000). That would need three new Pete parts; 773501050, 773501060 and 773501070 are free. The four-level set is the default because it reuses Pete's existing parts.

## 2. Points and coins

The offline raid code scores a fight like this:

- Base points = the level's base points x damage dealt / Pete's HP. Damage past Pete's HP does not count, and a lost fight still earns points for the damage done.
- Level bonus = base points x (raid level - 1) x 8%. Points = base + level bonus.
- Pete Raid Coins = points / 10, rounded down.
- Raid level: in the offline game the shared damage is counted solo, and the level goes up every 40,000,000 shared damage. That number is marked as a local pacing choice in the code, not a historical value.

| Level | Raid level 1 | Raid level 5 | Raid level 10 |
|---|---|---|---|
| INT | 800 pts / 80 coins | 1,056 pts / 105 coins | 1,376 pts / 137 coins |
| ADV | 1,500 pts / 150 coins | 1,980 pts / 198 coins | 2,580 pts / 258 coins |
| PRO | 2,400 pts / 240 coins | 3,168 pts / 316 coins | 4,128 pts / 412 coins |
| ELT | 7,000 pts / 700 coins | 9,240 pts / 924 coins | 12,040 pts / 1,204 coins |

Bonus units: real later raids gave bonus units. The wiki for Destroy the Machine Lifeform (2022) lists +60% for that series' NV units, +30% for its 5-star units, and +40% for other NV units; the bonuses add up across the party, and a friend companion counts. Proposal: Steamboat Mickey (777000317 / 777000327) gives +50% coins (a design choice). The offline raid code has no party bonus-unit logic today, so this needs loader support; until then the raid works without it.

## 3. Pete Raid Coin

- Item id **776900001**, name **Pete Raid Coin**, F_ITEM_MST, stack limit 99,999 (same as the Ifrit and Engels raid coins).
- Row copied from the pack item Mickey's Shard 776000304 (same table shape as the u21 fixture coin). Icon: the shard icon for now; swap in a coin icon if one is drawn.
- Short description: 'A brass coin stamped with a riverboat wheel.'
- Long description: 'Earned by fighting Steamboat Pete in the Steamboat Pete Raid. Spend it in the Pete Raid Coin Summon or the Pete Raid Exchange.'
- Spent in the Pete Raid Coin Summon and the Pete Raid Exchange.

## 4. Milestone rewards

59 steps. The thresholds are exactly those of Destroy the Machine Lifeform (2022), and the seven Pete Raid Coin refunds use its amounts. Rewards are mailed, titled 'Steamboat Pete Raid: <threshold> points', as the offline raid code does.

| Points | Reward |
|---|---|
| 500 | Pete Raid Coin x3,000 |
| 625 | Elixir x3 |
| 1,250 | Star Quartz x3 |
| 1,875 | Elixir x3 |
| 2,500 | Elixir x5 |
| 3,750 | Mickey's Shard x5 |
| 5,000 | Pete Raid Coin x4,500 |
| 7,500 | Elixir x5 |
| 10,000 | Star Quartz x5 |
| 15,000 | King Metal Minituar x3 |
| 20,000 | Lion-O's Shard x5 |
| 27,500 | Trust Moogle (5% All) x1 |
| 35,000 | Pete Raid Coin x5,000 |
| 45,000 | Pooh's Shard x5 |
| 55,000 | Trust Moogle (5% All) x1 |
| 70,000 | Popeye's Shard x5 |
| 85,000 | Snake Eyes's Shard x5 |
| 100,000 | Pete Raid Coin x5,500 |
| 125,000 | Trust Moogle (5% All) x1 |
| 150,000 | Scarlett's Shard x5 |
| 175,000 | Trust Moogle (5% All) x1 |
| 200,000 | Pete Raid Coin x7,000 |
| 225,000 | King Metal Minituar x10 |
| 250,000 | Imperial Shield Wilhelm Fragment x5 |
| 275,000 | Winged Officer Celeste Fragment x5 |
| 300,000 | Pete Raid Coin x8,000 |
| 325,000 | King Metal Minituar x5 |
| 355,000 | Pete Raid Coin x12,000 |
| 385,000 | Mickey's Shard x10 |
| 420,000 | Quickstep Heart x1 |
| 455,000 | Star Quartz x10 |
| 500,000 | Mickey's Shard x10 |
| 545,000 | King Tough Pot x1 |
| 600,000 | King Magi Pot x1 |
| 650,000 | King Power Pot x1 |
| 700,000 | Riverboat Rhythm x1 |
| 725,000 | King Shield Pot x1 |
| 750,000 | King Smart Pot x1 |
| 800,000 | King Soul Pot x1 |
| 850,000 | King Burst Pot x4 |
| 900,000 | Trust Moogle (10% All) x1 |
| 950,000 | King Tough Pot x1 |
| 1,000,000 | King Magi Pot x1 |
| 1,050,000 | Mickey's Shard x20 |
| 1,100,000 | King Power Pot x1 |
| 1,150,000 | Trust Moogle (10% All) x1 |
| 1,200,000 | King Shield Pot x1 |
| 1,300,000 | King Smart Pot x1 |
| 1,400,000 | Riverboat Cutlass x1 |
| 1,500,000 | Lion-O's Shard x10 |
| 1,600,000 | King Soul Pot x1 |
| 1,750,000 | King Burst Pot x1 |
| 1,950,000 | King Tough Pot x1 |
| 2,250,000 | King Magi Pot x1 |
| 2,550,000 | King Power Pot x1 |
| 2,850,000 | King Shield Pot x1 |
| 3,150,000 | King Smart Pot x1 |
| 3,450,000 | King Soul Pot x1 |
| 3,750,000 | King Burst Pot x1 |

Totals across all milestones: 45,000 Pete Raid Coins refunded, 45 Mickey's Shards.

The wiki says that after 3,750,000 points, that raid gave 5,000 raid coins for every 250,000 more points, up to 10,000,000. The installed milestone data stops at 3,750,000, so this repeat is listed as optional and depends on loader support.

Pete himself has no shard: he is a boss only, and the pack has no Pete unit or Pete shard item. So no Pete shards are given. If a Pete Vision unit is made later, its shard can replace some filler prizes.

## 5. Pete Raid Coin Summon (raid boxes)

Banner 7770011, 400 Pete Raid Coins per draw, 5 boxes. Real box summons: 65 in the r54 rules, 62 of them at 400 coins and 3 at 200; the most common layout is 5 boxes of 300 / 300 / 500 / 500 / 500 prizes.

Rules (from the offline box code, server/gacha_box.py and raid_summon.py):

- Prizes are drawn without replacement.
- You may move to the next box once every featured prize of the current box has been drawn; moving on is optional.
- No going back to an earlier box.
- After the last box an unlimited standard pool opens (same price per draw).
- Boxes do not reset; the standard pool never runs out.
- Batch draws: up to 50 per batch inside the boxes, up to 500 in the standard pool.

### Box 1: 300 prizes, 120,000 coins to empty

| Prize | Copies | Featured |
|---|---|---|
| Mickey's Shard x10 | 1 | yes |
| Super Trust Moogle x1 | 1 | yes |
| Riverboat Cutlass x1 | 1 |  |
| Riverboat Rhythm x1 | 1 |  |
| Omniprism x1 | 1 |  |
| Transcension Pearl x1 | 1 |  |
| King Tough Pot x1 | 3 |  |
| King Magi Pot x1 | 3 |  |
| King Power Pot x1 | 3 |  |
| King Shield Pot x1 | 3 |  |
| King Smart Pot x1 | 3 |  |
| King Soul Pot x1 | 3 |  |
| King Burst Pot x1 | 3 |  |
| King Metal Minituar x1 | 10 |  |
| Trust Moogle (5% All) x1 | 5 |  |
| Star Quartz x5 | 10 |  |
| Elixir x3 | 10 |  |
| Lion-O's Shard x5 | 20 |  |
| Pooh's Shard x5 | 20 |  |
| Popeye's Shard x5 | 20 |  |
| Snake Eyes's Shard x5 | 20 |  |
| Scarlett's Shard x5 | 20 |  |
| Imperial Shield Wilhelm Fragment x5 | 20 |  |
| Winged Officer Celeste Fragment x5 | 20 |  |
| Mickey's Shard x5 | 98 |  |

### Box 2: 300 prizes, 120,000 coins to empty

| Prize | Copies | Featured |
|---|---|---|
| Mickey's Shard x20 | 1 | yes |
| Quickstep Heart x1 | 1 | yes |
| Lionmane Saber x1 | 1 |  |
| Pridebound Greatblade x1 | 1 |  |
| Transcension Pearl x1 | 1 |  |
| Trust Moogle (10% All) x1 | 3 |  |
| King Burst Pot x1 | 10 |  |
| King Tough Pot x1 | 5 |  |
| King Magi Pot x1 | 5 |  |
| King Power Pot x1 | 5 |  |
| King Shield Pot x1 | 5 |  |
| King Smart Pot x1 | 5 |  |
| King Soul Pot x1 | 5 |  |
| King Metal Minituar x1 | 10 |  |
| Star Quartz x5 | 10 |  |
| Lion-O's Shard x5 | 20 |  |
| Pooh's Shard x5 | 20 |  |
| Popeye's Shard x5 | 20 |  |
| Snake Eyes's Shard x5 | 20 |  |
| Scarlett's Shard x5 | 20 |  |
| Imperial Shield Wilhelm Fragment x5 | 20 |  |
| Winged Officer Celeste Fragment x5 | 20 |  |
| Mickey's Shard x5 | 92 |  |

### Box 3: 500 prizes, 200,000 coins to empty

| Prize | Copies | Featured |
|---|---|---|
| Lion-O's Shard x20 | 1 | yes |
| Mickey's Shard x30 | 1 | yes |
| Little Hum of Hope x1 | 1 |  |
| Honeycomb Bonnet x1 | 1 |  |
| Whiffle Hen Feather x1 | 1 |  |
| Old Salt's Brawn x1 | 1 |  |
| Commander's Field Ring x1 | 1 |  |
| Veteran's Combat Drills x1 | 1 |  |
| Shadow Katana x1 | 1 |  |
| Night Ops Armor x1 | 1 |  |
| Lionguard Plating x1 | 1 |  |
| Blazing Sword x1 | 1 |  |
| Scarlett's Crossbow x1 | 1 |  |
| Scarlet Field Coat x1 | 1 |  |
| Swagger Stick Blade x1 | 1 |  |
| Drill Instructor's Wings x1 | 1 |  |
| Transcension Pearl x1 | 1 |  |
| Super Trust Moogle x1 | 1 |  |
| King Burst Pot x1 | 10 |  |
| King Tough Pot x1 | 8 |  |
| King Magi Pot x1 | 8 |  |
| King Power Pot x1 | 8 |  |
| King Shield Pot x1 | 8 |  |
| King Smart Pot x1 | 8 |  |
| King Soul Pot x1 | 8 |  |
| Trust Moogle (10% All) x1 | 5 |  |
| King Metal Minituar x1 | 15 |  |
| Star Quartz x5 | 15 |  |
| Elixir x3 | 15 |  |
| Lion-O's Shard x5 | 30 |  |
| Pooh's Shard x5 | 30 |  |
| Popeye's Shard x5 | 30 |  |
| Snake Eyes's Shard x5 | 30 |  |
| Scarlett's Shard x5 | 30 |  |
| Imperial Shield Wilhelm Fragment x5 | 30 |  |
| Winged Officer Celeste Fragment x5 | 30 |  |
| Mickey's Shard x5 | 164 |  |

### Box 4: 500 prizes, 200,000 coins to empty

| Prize | Copies | Featured |
|---|---|---|
| Pooh's Shard x20 | 1 | yes |
| Mickey's Shard x30 | 1 | yes |
| Little Hum of Hope x1 | 1 |  |
| Honeycomb Bonnet x1 | 1 |  |
| Whiffle Hen Feather x1 | 1 |  |
| Old Salt's Brawn x1 | 1 |  |
| Commander's Field Ring x1 | 1 |  |
| Veteran's Combat Drills x1 | 1 |  |
| Shadow Katana x1 | 1 |  |
| Night Ops Armor x1 | 1 |  |
| Lionguard Plating x1 | 1 |  |
| Blazing Sword x1 | 1 |  |
| Scarlett's Crossbow x1 | 1 |  |
| Scarlet Field Coat x1 | 1 |  |
| Swagger Stick Blade x1 | 1 |  |
| Drill Instructor's Wings x1 | 1 |  |
| Transcension Pearl x1 | 1 |  |
| Super Trust Moogle x1 | 1 |  |
| King Burst Pot x1 | 10 |  |
| King Tough Pot x1 | 8 |  |
| King Magi Pot x1 | 8 |  |
| King Power Pot x1 | 8 |  |
| King Shield Pot x1 | 8 |  |
| King Smart Pot x1 | 8 |  |
| King Soul Pot x1 | 8 |  |
| Trust Moogle (10% All) x1 | 5 |  |
| King Metal Minituar x1 | 15 |  |
| Star Quartz x5 | 15 |  |
| Elixir x3 | 15 |  |
| Lion-O's Shard x5 | 30 |  |
| Pooh's Shard x5 | 30 |  |
| Popeye's Shard x5 | 30 |  |
| Snake Eyes's Shard x5 | 30 |  |
| Scarlett's Shard x5 | 30 |  |
| Imperial Shield Wilhelm Fragment x5 | 30 |  |
| Winged Officer Celeste Fragment x5 | 30 |  |
| Mickey's Shard x5 | 164 |  |

### Box 5: 500 prizes, 200,000 coins to empty

| Prize | Copies | Featured |
|---|---|---|
| Snake Eyes's Shard x20 | 1 | yes |
| Mickey's Shard x30 | 1 | yes |
| Little Hum of Hope x1 | 1 |  |
| Honeycomb Bonnet x1 | 1 |  |
| Whiffle Hen Feather x1 | 1 |  |
| Old Salt's Brawn x1 | 1 |  |
| Commander's Field Ring x1 | 1 |  |
| Veteran's Combat Drills x1 | 1 |  |
| Shadow Katana x1 | 1 |  |
| Night Ops Armor x1 | 1 |  |
| Lionguard Plating x1 | 1 |  |
| Blazing Sword x1 | 1 |  |
| Scarlett's Crossbow x1 | 1 |  |
| Scarlet Field Coat x1 | 1 |  |
| Swagger Stick Blade x1 | 1 |  |
| Drill Instructor's Wings x1 | 1 |  |
| Transcension Pearl x1 | 1 |  |
| Super Trust Moogle x1 | 1 |  |
| King Burst Pot x1 | 10 |  |
| King Tough Pot x1 | 8 |  |
| King Magi Pot x1 | 8 |  |
| King Power Pot x1 | 8 |  |
| King Shield Pot x1 | 8 |  |
| King Smart Pot x1 | 8 |  |
| King Soul Pot x1 | 8 |  |
| Trust Moogle (10% All) x1 | 5 |  |
| King Metal Minituar x1 | 15 |  |
| Star Quartz x5 | 15 |  |
| Elixir x3 | 15 |  |
| Lion-O's Shard x5 | 30 |  |
| Pooh's Shard x5 | 30 |  |
| Popeye's Shard x5 | 30 |  |
| Snake Eyes's Shard x5 | 30 |  |
| Scarlett's Shard x5 | 30 |  |
| Imperial Shield Wilhelm Fragment x5 | 30 |  |
| Winged Officer Celeste Fragment x5 | 30 |  |
| Mickey's Shard x5 | 164 |  |

Emptying all five boxes costs 840,000 Pete Raid Coins, the same as the real 2022 layout.

Mickey's Shards in the five boxes: 3,530. NV EX ranks cost 50 / 100 / 200 shards (350 total per unit), so the boxes plus milestones cover Mickey's EX ranks with room to spare.

### Standard pool (after box 5, unlimited)

Rates are a local even split across the entries, not a published rate (the real standard-pool rates in the data are also marked as local estimates).

| Prize |
|---|
| Mickey's Shard x2 |
| Lion-O's Shard x2 |
| Pooh's Shard x2 |
| Popeye's Shard x2 |
| Snake Eyes's Shard x2 |
| Scarlett's Shard x2 |
| Imperial Shield Wilhelm Fragment x2 |
| Winged Officer Celeste Fragment x2 |
| King Metal Minituar x1 |
| Trust Moogle x1 |
| Trust Moogle (5% All) x1 |
| Star Quartz x3 |
| Elixir x1 |
| King Tough Pot x1 |
| King Magi Pot x1 |
| King Power Pot x1 |
| King Shield Pot x1 |
| King Smart Pot x1 |
| King Soul Pot x1 |
| King Burst Pot x1 |
| Transcension Pearl x1 |

## 6. Pete Raid Exchange (shop with buy limits)

No raid-coin exchange shop was found in the game data (real raids spent coins in raid summons). Prices and limits are design choices; the price + buy limit shape follows the permanent exchange shops (EX Coin Shop, Special Exchange). The loader 16 spec supports pack shops paid with a pack coin.

| # | Item | Price (Pete Raid Coins) | Buy limit |
|---|---|---|---|
| 1 | Mickey's Shard x10 | 1,500 | 35 |
| 2 | Lion-O's Shard x10 | 2,000 | 25 |
| 3 | Pooh's Shard x10 | 2,000 | 25 |
| 4 | Popeye's Shard x10 | 2,000 | 25 |
| 5 | Snake Eyes's Shard x10 | 2,000 | 25 |
| 6 | Scarlett's Shard x10 | 2,000 | 25 |
| 7 | Imperial Shield Wilhelm Fragment x10 | 2,000 | 25 |
| 8 | Winged Officer Celeste Fragment x10 | 2,000 | 25 |
| 9 | Transcension Pearl x1 | 20,000 | 3 |
| 10 | Super Trust Moogle x1 | 15,000 | 2 |
| 11 | Trust Moogle (10% All) x1 | 3,000 | 10 |
| 12 | Trust Moogle (5% All) x1 | 1,500 | 10 |
| 13 | King Tough Pot x1 | 1,500 | 10 |
| 14 | King Magi Pot x1 | 1,500 | 10 |
| 15 | King Power Pot x1 | 1,500 | 10 |
| 16 | King Shield Pot x1 | 1,500 | 10 |
| 17 | King Smart Pot x1 | 1,500 | 10 |
| 18 | King Soul Pot x1 | 1,500 | 10 |
| 19 | King Burst Pot x1 | 1,500 | 10 |
| 20 | King Metal Minituar x5 | 2,000 | 10 |
| 21 | Star Quartz x10 | 1,000 | 20 |
| 22 | Elixir x5 | 300 | 30 |
| 23 | Riverboat Rhythm x1 | 10,000 | 1 |
| 24 | Riverboat Cutlass x1 | 20,000 | 1 |
| 25 | Quickstep Heart x1 | 25,000 | 1 |
| 26 | Lionmane Saber x1 | 15,000 | 1 |
| 27 | Pridebound Greatblade x1 | 25,000 | 1 |
| 28 | Little Hum of Hope x1 | 15,000 | 1 |
| 29 | Honeycomb Bonnet x1 | 25,000 | 1 |
| 30 | Whiffle Hen Feather x1 | 15,000 | 1 |
| 31 | Old Salt's Brawn x1 | 25,000 | 1 |
| 32 | Commander's Field Ring x1 | 15,000 | 1 |
| 33 | Veteran's Combat Drills x1 | 25,000 | 1 |
| 34 | Shadow Katana x1 | 15,000 | 1 |
| 35 | Night Ops Armor x1 | 25,000 | 1 |
| 36 | Lionguard Plating x1 | 15,000 | 1 |
| 37 | Blazing Sword x1 | 25,000 | 1 |
| 38 | Scarlett's Crossbow x1 | 15,000 | 1 |
| 39 | Scarlet Field Coat x1 | 25,000 | 1 |
| 40 | Swagger Stick Blade x1 | 15,000 | 1 |
| 41 | Drill Instructor's Wings x1 | 25,000 | 1 |

Buy limits never reset (permanent event). Buying every slot out costs 1,066,500 coins.

Shard items used: Mickey's Shard 776000304, Lion-O's Shard 776000204, Pooh's Shard 776000404, Popeye's Shard 776000504, Snake Eyes's Shard 776000704, Scarlett's Shard 776000904. Voltron and Duke use the real Imperial Shield Wilhelm Fragment 310001250, and Sgt. Slaughter uses the real Winged Officer Celeste Fragment 310001210, so those two fragments stand in for their shards.

## 7. Raid banner art

| File | Size | Use |
|---|---|---|
| raid/art/vision_event_773604000.png | 640x240 | Event tile, same style as the existing Pete event tiles (grayscale riverboat, Pete on the right, white title with black outline) |
| raid/art/vision_banner_7770011.png | 640x160 | Coin summon list banner, same style as the Vision summon banners |
| raid/art/vision_banner_7770011_1.png | 640x392 | Coin summon detail banner, same style, with story text |

Pete is the 1928 Steamboat Willie design from pd-units/pete/src/pete_cutout.png: two legs and boots, no peg leg. The later peg-leg drawing pete_sprite_src_a.jpg was not used. On the right side of the art Pete is mirrored to face left into the picture, as the existing Pete tiles do. Made by raid/art/make_raid_art.py. Banner text is original.

## 8. Making raids automatically for any created unit or enemy

the owner wants 'Add a Raid' and 'Add a Clash of Wills' checkboxes in the maker later. This design is split into fields that change per subject and fields that stay fixed, so a generator can fill it in for any created unit or enemy.

### Per-subject fields

| Field | What the generator fills in | Pete value |
|---|---|---|
| subject.kind | unit or enemy | enemy (boss) |
| subject.name | display name | Steamboat Pete |
| subject.boss_parts | existing boss tier parts, or a boss built from the unit | 773501010 to 773501040 |
| subject.boss_hp | per difficulty (reuse tier HP when it matches a real curve) | 55,000 / 250,000 / 1,500,000 / 4,000,000 |
| subject.art | figure/cutout for banner and tile, facing | pete_cutout.png, faces right, mirrored on the right side |
| ids.event_no | next free 7736 EE block | 04 (773604xxx) |
| ids.coin_item | next free 776 9xxxxN | 776900001 |
| ids.coin_banner | next free 777xxxx | 7770011 |
| names.event | "<Name> Raid" | Steamboat Pete Raid |
| names.coin | "<Name> Raid Coin" | Pete Raid Coin |
| names.shop | "<Name> Raid Exchange" | Pete Raid Exchange |
| bonus_units | linked created unit(s) and bonus % | Steamboat Mickey 777000317 / 777000327, +50% |
| featured_shards | shard item ids of linked units (own 776 SSSS 04 or the real fragment the unit uses) | Mickey's Shard 776000304 first; other Vision shards as filler |
| featured_gear | TMR/STMR item ids of linked units | Riverboat Rhythm 776000301, Riverboat Cutlass 776000302, Quickstep Heart 776000306 |
| text.descriptions | coin and banner text | coin and banner text above |
| art.tile/art.banner | generated from subject art | raid/art/*.png |

### Fixed template fields

- difficulty labels, recommended levels, orb cost
- base points per difficulty
- points_per_coin 10, level bonus 8%
- milestone thresholds
- box count, box sizes, 400 coins per draw, advance rules
- shop slot layout, prices and buy limits

Id allocation for new subjects: take the next free event block 7736 EE (05 onward), the next free coin 776900002 onward, and the next free banner 7770012 onward, each checked against the game and the pack.

Clash of Wills: Separate checkbox. Existing model: Clash of Wills: Steamboat Pete, event 773603000, 5 tiers, cost kind 50, recommended levels 100/125/150/175/200. Not part of this raid design.

## Open points

- Loader 16 (u21) raid pack format: see section 9. Box summons for pack banners are not confirmed by the spec.
- Bonus units and the repeating coin reward after 3,750,000 points need loader support that does not exist today.
- The exchange shop is a design addition; no raid-coin shop exists in the real data. The loader 16 spec does support pack shops paid with a pack coin (rules/vision_shops.json).

## 9. Loader 16 pack format (VISION-RAID-PACK-SPEC.md)

The spec says a raid pack is a normal Vision boss event plus optional rules files, and manifest.json must say min_loader 16. The pack_files section of pete_raid.json holds these files ready to copy:

| Pack file | Content for this raid |
|---|---|
| manifest.json | min_loader 16; add banner 7770011 and its two art files |
| rules/vision_raid_archive.json | one event: event_id 773604000, dungeon 773604100, mission_points 800 / 1,500 / 2,400 / 7,000, raid_coin 776900001, points_per_coin 10, level_bonus_percent 8, 59 personal milestones, menu_background vision_event_773604000.png, reward_banner_id 977360400 |
| rules/vision_event_archive.json | add the Steamboat Pete Raid entry so it shows in the Vortex Vision Events tile |
| rules/vision_raid_summon_links.json | 773604000 / 773604100 -> banner 7770011 |
| rules/vision_raid_summon_offers.json | 776900001 -> box offer: 400 per draw, batch 50, standard pool 400 per draw, batch 500 |
| rules/summon/full/7770011.json | box banner, cost 400 of item 776900001, 5 boxes (300/300/500/500/500), box_base_id 77700110, standard pool |
| rules/vision_shops.json | Pete Raid Exchange, category 5, currency [20, 776900001], reset_months 0, 41 products as kind:id:count with price and limit |
| coin item rows and text | F_ITEM_MST (engine + client), F_ITEM_EXPLAIN_MST, F_TEXT_ITEM_NAME and descriptions |
| art | native/en/sd/area/vision_event_773604000.png, rules/assets/banner_art/vision_banner_7770011.png and _1.png |

Gaps and choices:

- The spec text shows offers as {"normal": {...}}; the u21 fixture coin summon is a normal banner. Real box summons use a "box" offer (single_cost, batch_limit, standard_cost, standard_batch_limit) and banner type "box" with boxes + box_base_id (server/gacha_box.py, raid_summon.py). Box support for pack banners is not confirmed by the spec.
- Fallback if box banners are not supported for packs: a normal coin summon on 7770011 with the standard pool as its pool, offers {"normal": {"single_cost": 400, "batch_limit": 50}}.
- reward_banner_id 977360400 follows the u21 fixture pattern (9 + event id without its last digit: 977360300 for 773603000); free in game, r54, pack and fixture.
- Shop: category 5 and reset_months 0 (0 = no reset, used by 84 of 86 permanent shops). Spec: category must be 4 or 5; shops are appended.
- The u21 test fixture uses coin 776999001 "Pete Raid Coin" and banner 7770099 on event 773603000. The fixture is a test only; if it were ever installed next to this raid, the two coins would share a name.
- The raid needs its own Vision boss event 773604000/773604100 with missions 773604101-104 (tables, vision_encounters, vision_event_art), built like Steamboat Showdown 773601xxx but pointing at the same Pete parts 773501010-040. Not generated here (design only).
