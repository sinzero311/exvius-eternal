# Steamboat Pete Raid: progress notes (Vision Forge)

- 6:58 PM ET Dec 16: resumed. Earlier partial work = raid/src-copy/ only (read-only copies of r53/r54 rules, installed u16 game rules, Vision Pack 7ad56ace, dumps).
  Spec /workspace/ffbe-fork/docs/VISION-RAID-PACK-SPEC.md: does not exist (no docs folder in the fork).
  Highest preview number in previews/: 281. Raid previews will start at 400.
- Findings so far (sourced):
  - raid_archive.json (installed u16 rules): 109 raids; points_per_coin 10; level_bonus_percent 8; solo shared_hp_per_level 40,000,000 (authored offline pacing).
  - Early raids (March on Ifrit 722): INT/ADV/PRO/ELT, rec level 5/28/50/85, cost 1 orb (B6kyCQ9M=1, CQN15Hgr=1), points 800/1500/2400/7000, Ifrit HP 55k/250k/1.5M/4M.
  - Later raids (Destroy the Machine Lifeform (2022) 9913): BGN/ADV/LGD, rec 10/50/100, points 800/2400/7000, Engels HP 4M/20M/100M.
  - Pete bosses 773501010-040 HP 55k/250k/1.5M/4M (same as early raid curve). Steamboat Showdown uses the same raid mission settings (rec 5/28/50/85, cost 1 orb).
  - Scoring (exvius_raid_progress.py): base = mission points x damage/HP (capped at HP); + (level-1) x 8%; coins = points // 10; loss still scores. No party bonus-unit logic in the offline raid code.
  - Box summons: 49 box banners, 5 boxes each, 400 coins/pull (3 early ones 200), boxes ~300/300/500/500/500 prizes, advance when featured prizes drawn, no going back, unlimited standard pool after last box.
- Next: art, design md, pete_raid.json.
- 7:05 PM ET: art done in raid/art/ (tile 640x240 vision_event_773604000.png, coin summon 640x160 vision_banner_7770011.png, detail 640x392 vision_banner_7770011_1.png), script art/make_raid_art.py.
  Pete figure = pd-units/pete/src/pete_cutout.png (1928, no peg leg), mirrored to face left into the art like the existing Pete tiles.
- Decisions: 4 difficulties INT/ADV/PRO/ELT reusing Pete parts 773501010-040 (HP 55k/250k/1.5M/4M = early raid curve).
  Ids: event 773604xxx (EE 04), coin 776900001, banner 7770011. Rechecked free in game rules, r54 rules and pack 7ad56ace.
- Next: build_pete_raid.py -> pete_raid.json + design md, previews 400+.
- 7:05 PM ET: design md + pete_raid.json written (build_pete_raid.py, write_design.py). Previews rendered by make_previews.py.
- 7:07 PM ET: DONE. Design: raid/Steamboat Pete Raid design.md, raid/pete_raid.json. Art: raid/art/. Good previews: previews/vf-preview-418.png (art), 419 (difficulties/points/ids/milestones), 420 (boxes/shop).
  Earlier preview drafts 400-417 include layout drafts with overlapping text (401, 402, 405, 408, 411, 414, 417); left in place, not overwritten.
  Spec VISION-RAID-PACK-SPEC.md still absent. /workspace/ffbe-fork not edited.
- 7:09 PM ET: spec VISION-RAID-PACK-SPEC.md appeared (7:05 PM ET). Added pack_files section to pete_raid.json in loader 16 format (add_pack_files.py).
- 7:10 PM ET: design md updated with section 9 (loader 16 spec). Final.
- Note: re-running write_design.py regenerates the md WITHOUT section 9; run update steps after, or edit by hand. Build order: build_pete_raid.py, add_pack_files.py, write_design.py + section 9.
## 7:41 PM ET: Kingdom Key prizes/shop/milestones renamed to Riverboat Cutlass (item 776000302, same id). Backups in raid/bak-before-cutlass/. Previews vf-preview-424..426.
