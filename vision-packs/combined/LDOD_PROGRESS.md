# LS/OD/BS/names job progress (Dec 16 2026)
Done (6:50 PM ET):
- combined/ldod_names.py: themed names for all 9 units + English explains for JP/blank real texts
- combined/ldod_build.py <in.zip> <out.zip>: copies every real learned/referenced ability to 771{code}{band}{seq} ids with themed names, adds LS (F_LEADER_SKILL_MST, cat 770800001), OD (F_OVER_DRIVE_MST ex0/ex1 + _OD art), rZhG3M4b=92 on all 18, Slaughter 7 wrestling moves (3 NV ex0, 4 NVA ex1), Slaughter b42ICFMc -> 4:20:150, min_loader 15. Log: combined/reports/ldod_changes.json
- combined/ldod_check.py <zip>: LS/OD/BS/name rules. test zip combined/ldod_work/test.zip = 1593 OK 0 FAIL
- Fork VisionLoader LOADER_VERSION already 15; tables F_LEADER_SKILL_MST (hJRV5oB0) and F_OVER_DRIVE_MST (4vVe2hpL) NOT in its whitelist -> Re:BORN must add.
Next: loader test patch, run checks, export + backup, maker rules (web/server.py/tools), previews 300+, Drive upload, report.
- loader: fork is now LOADER_VERSION 16 (u21 raids). Pack uses min_loader 17; loader change = combined/patches/apply_ls_od.py (fixture applies it).
- 7:2x PM: build+ldod_check+validate_combined(--ldod-old)+validate_pack+audit --real+test_pack_tools+anim_check+run_combined(130/0)+run_minloader17 pass on combined/ldod_work/test.zip. Next: rerun run_combined after vision_units change, export, maker.
- 7:08 PM: steering added BetaBot fit review (/workspace/betabot/ability-fit-review.md): explain rewrites, LS stat fit, per-unit fixes, ailments, supports. Maker work (server.py/web) not started yet.
- plan: A explain describer, B LS stat fit, C dedupe+Lion-O swaps, D-H item fixes, I ailments, J supports (protect/shell/regen/LB fill)
- 7:30 PM: writing combined/ldod_fit.py (post-pass on ldod_build output): BetaBot fixes. Haste/Slow DO exist in r53 as skills: Hastega (Tidus 1800007119 = fill LB + LB fill rate), Slow (Roca 241845 = enemy accuracy down); Stop = type 88 (Auron Threaten 1820000149).

## 19:4x fit pass done (rebuild script: combined/ldod_all.sh)
- ldod_fit: rarity check = skill tier <= 10 (real NV kits at rarity 7 learn tiers 1-10). Same-kind duplicate names dropped (Lion-O 2).
- Trust items re-copied from real items (validate_pack requires real copies): Mickey STM = 302016200 Resuscitation sword (Kingdom Key icon dropped), Scarlett TM = 312007500 Elven Bow, Pooh TM = materia 504212360. validate_pack allows a restriction naming only our 77 units; validate_combined ignores *_copied_from/_icon_from in ldod mode.
- All checks green on ldod_work/test.zip: ldod_check 1656/0, vc 56/0, vp 39/39, audit 0 missing, tpt 8/8, anim 0 FAIL 15 WARN.
- NEXT: run_combined.sh + run_minloader17.sh on test.zip, then maker, previews 300+, export, Drive.
## 19:25 real Haste/Slow per BetaBot correction
- Haste = 241840 (real, all allies phys accuracy + LB fill, groups Global-used) for Mickey/Pooh/Scarlett/Slaughter; Slow 241845 (Roca) for Scarlett Pin-Down Bolt; Stop = Steal Time 202610 (Thief) for Mickey Anchor Drop; Voltron keeps real Hastega 1800007119. Sleep = PNK-2 Sleep Missile 229017, Regen = 912082 (Myra). 1380440 Slow rejected (effect group 8009856 not Global-used).
- All checks green again (anim 9 WARN = same as old pack). Next: run_combined + minloader17 (bg, logs fixtures/out_lsod2.txt, out_minloader17b.txt).
## 19:5x maker done
- tools/ldod_maker.py (catalogs/apply/check), server.py (/api/ldod/catalog; export applies LS/OD, friendly 400 if missing), validate_pack rule check (40 checks), web/js/ldod.js + main.js/model.js (Skills tab LS/OD windows, picker with pictures + plain English, checklist + export block). Backups *.bak-before-lsod. standalone/ untouched.
- Shots in combined/ldod_work/shot/*.png (playwright-core local there). Maker server for shots: port 8801 (mine).
- run_combined.sh ALL PASS (out_lsod2.txt), run_minloader17 PASS (out_minloader17b.txt).
- NEXT: preview sheets (next free number), backup + export, Drive.
## 19:35 DONE: exported 17dd99c7 (32,234,297 B), Drive new id 1O_cuI5lNHJ5CMSslAdNcCwHmQwfSCArj, old moved to 03/Old as 'Vision Pack (prev 7ad56ace).zip'. Previews 421-423.
## 19:55 LS revert done; raid Kingdom Key -> Riverboat Cutlass; previews 424-432
- 20:12 ET: be0af68a review fixes via ldod_post.py (Pooh Slow=241845, Second Helping text, Popeye old breaks removed, metadata labels/name). OD engine note written: combined/patches/OD_ENGINE_NOTE.md. New pack 4dec5353 exported; backup 'Vision Pack prev be0af68a.zip'. Next: Drive.
