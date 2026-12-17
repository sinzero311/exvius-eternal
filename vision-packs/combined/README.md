# Combined shipping pack (Dec 16, 2026, ~1:10 AM ET)

exports/Vision Pack.zip = exports/20261216-010722-combined.zip, sha256 39ef335e596bebe68444ec9eb47521c772209b87f480283eda781ab641043839, 29,437,604 bytes.
Old shipping pack kept as exports/Vision Pack prev 7b950a2f.zip (copy, byte-identical).

Built by combined/merge_packs.py from:
- ship   exports/Vision Pack prev 7b950a2f.zip (Lion-O, Steamboat Mickey, Popeye; banners 7770002, 7770003 and 7770005)
- lion   exports/20261216-010507-777000227.zip: Lion-O re-exported (tools-node/build_lion_refix.mjs). Packs restored into the maker keep the
         old NVA files in c.nvaSheet, so the 22:17 ship export still had the solid-silhouette NVA Hurt pose. The awakened look was toggled
         off and on to drop nvaSheet and rebuild with the fixed awakened.js. Only unit_anime/unit_cgg_777000227 differ; every row is identical.
- volt   exports/Voltron Pack.zip (e951a814...): 777000817/827, banner 7770008
- gijoe  exports/G.I. Joe Pack.zip (1da0858f...): 777000617..777001027, banners 7770006/7/9/10
- pete   exports-boss/pete-rightface-2026-12-16_004534/Pete Boss Pack.zip (9e0ee594...): events 773601000, 773602000, 773603000
- trials exports-boss/Voltron Lion Trials.zip (5a7a29a1...): area 773610000, quests 773610101-105, switches 773610901-905, quest 5 pays 777000817

How it merges: line files are unioned (an id/key appearing with different content is an error), loose files are unioned (different bytes at
the same path is an error, except the named Lion-O override), the 3 CPKs are rebuilt from the loose folders with build_cpk, and the JSON
files are merged per key. Saveforge is regenerated with pack_finish.saveforge_entries.

Loader: the fork is u12. Re:BORN applies phase3/patches/VisionLoader-boss-events.patch (u13), then
voltron-event/patches/VisionLoader-trial-switches.patch (u14). Both apply cleanly to the fork's current VisionLoader.java (patch -p8).

Checks: combined/validate_combined.py (union proof, CPK read-back, collisions), tools/validate_pack.py on the units view,
tools/asset_audit.py (+ --real), tools/test_pack_tools.py, tools/validate_boss.py and voltron-event/tools/validate_trials.py on
per-fragment views taken from the combined pack (combined/frag_view.py), voltron-event/tools/trial_asset_audit.py, and
combined/fixtures/run_combined.sh (NV + Vision + boss phone checks + pack switch + upgrade from 7b950a2f). Output: combined/fixtures/out3.txt.
Previews: vf-preview-229 (summon list), 239 (event list), 263 (contents), 264 (Lion-O NVA Hurt fix).

## Dec 16 2026, 3:42 AM ET: min_loader 14
- exports/Vision Pack.zip = exports/20261216-034242-combined.zip, sha256 4700cf2d009381b23ef554abb5ec2a61b9c5bd8bb4bd55438a5c04af5ea2ff5a, 29,437,614 bytes.
- Made by combined/add_min_loader.py from 39ef335e: the manifest gains "min_loader": 14 (after "kind"). All 610 entries keep the same order, timestamps and compression; only vision-pack/manifest.json differs.
- The old pack was renamed to exports/Vision Pack prev 39ef335e.zip (39ef335e...). exports/20261216-010722-combined.zip is still there too.
- combined/merge_packs.py now always writes "min_loader": 14 (backup: combined/merge_packs.py.bak-before-minloader).
- The fork loader is now Re:BORN's u14 build with the min_loader check, so run_combined.sh skips the two patches when their changes are already present (backup: run_combined.sh.bak-u12fork).
- Refusal test: combined/fixtures/run_minloader.sh, output in out_minloader_refusal.txt.

## Dec 16 2026, 9:13 AM ET: Lion-O / Snake Eyes banner-preview LB fix
- exports/Vision Pack.zip = exports/20261216-091300-combined.zip, sha256 7ad56ace7c127233a152b7214e06b82c5191cd666341d24e2287b4a3c42630d4, 29,437,622 bytes, min_loader 14.
- Old pack kept as exports/Vision Pack prev 4700cf2d.zip. Drive 03: new "Vision Pack.zip" id 13L6pT5jPYhxp-l3Vu39tyO2Acwhti0Or; old one moved to 03/Old as "Vision Pack (prev 4700cf2d).zip".
- Cause: F_LIMITBURST_MST.5A8SmwyC of 777000217/227 and 777000717/727 (copied from JP-only template LB 100043107) used effect group 5040280 (EMPTY in r53)
  plus 8009813/8009814 (JP 8th-anniversary Rasswell groups). No real banner-previewed LB uses any of the three; the banner preview plays the LB ("1,5").
- Fix: combined/fix_lb_preview.py swaps them for 886001329 / 886002081 / 886002080 from real LB 840000203 (Rhus -Ultimate Summon-, banner 9400258,
  same damage frames). Patched fragments in combined/lbfix/ (ship, lion, gijoe). Only the 4 LB lines (engine + client) and manifest "made" differ from 4700cf2d.
- New check: combined/anim_check.py (sprite / attack / LB / skills; LB groups must be non-empty and used by a real previewed LB). Old pack 8 FAIL, new 0 FAIL, 4 WARN (Mickey/Popeye late buff effects, copied from their real templates).
- run_combined.sh: banner_check path moved to the fork copy (BetaBot's copy was cleaned up and the fixture silently printed "0 OK, 0 FAIL"). Backup run_combined.sh.bak-before-bcpath.
- Outputs: reports/vc_lbfix.txt, reports/audit_lbfix.json, reports/anim_check_lbfix.json, fixtures/out_lbfix.txt, fixtures/out_minloader_lbfix.txt.

## Dec 16 2026, ~9:50 AM ET: script repoint + anim_check hardening (pack 7ad56ace unchanged)
- voltron/fixtures/run_fixture_nv.sh, gijoe/fixtures/run_fixture_nv.sh: banner_check now uses our own phase3/fixture-lib/banner_check.py
  (byte-identical to the fork's mod/test copy) and exits if it is missing. Backups *.bak-before-repoint.
- phase3/test/player_category_test.sh: harness B = phase3/fixture-lib (our copy of json.jar, T2, T3). The fork loader already has the
  Player Created category, so the base is our saved u9 loader from before that patch: phase3/test/loader-before-category/. Backup .bak-before-repoint.
- combined/anim_check.py (backup anim_check.py.bak-before-global): attack, LB and skill effect groups must be among the groups Global r53 units use
  (Global = master name plain ASCII, not ending in " JP"; attacks, LBs, learned skills; 6,324 groups + the "none" id = BetaBot's 6,325).
  Sound ids in those groups must be sounds Global units' groups use. Skills include each unit's learned skills (pack + base-game ability/magic),
  all pack skill rows and vision-card skills. A skill group no Global unit uses is a WARN (BetaBot: low risk, battle only); attack/LB ones FAIL.
  4700cf2d: 12 FAIL (Lion-O + Snake Eyes LB), 9 WARN. 7ad56ace: 505 checks, 0 FAIL, 9 WARN.

## Dec 16 2026, 7:30 PM ET: Leader Skills, Overdrives, no Brave Shift, ability fit (min_loader 17)
- exports/Vision Pack.zip = exports/20261216-193050-combined.zip, sha256 17dd99c7b3ede70a76eb8124c9c40b6b861e04115cef2b3f20e0c6ed427531a1, 32,234,297 bytes. Previous pack: exports/Vision Pack prev 7ad56ace.zip.
- Rebuild: bash combined/ldod_all.sh (ldod_build.py -> ldod_fit.py -> all checks). Log: combined/reports/ldod_changes.json. Notes: combined/LDOD_PROGRESS.md.
- Needs loader 17: combined/patches/apply_ls_od.py on VisionLoader.java (CLIENT_TOKENS F_LEADER_SKILL_MST hJRV5oB0 + F_OVER_DRIVE_MST 4vVe2hpL, OUR_ART allows _OD, LOADER_VERSION 17).
- Maker: tools/ldod_maker.py + /api/ldod/catalog + web/js/ldod.js; validate_pack has the LS/OD/Brave Shift rule.

## Dec 16 2026, 7:5x PM ET: Leader Skills back to the real Global pattern
- LS "fit stats" change undone: every Vision LS copies a real Global LS (ATK = MAG, DEF = SPR). Sgt. Slaughter raised from 750% to 1500% (Val's real LS 1800003710).
- Trust item explain field VC9F3eJn and vision_units tmr_desc/stmr_desc no longer carry "Works like the real ..."; Pridebound Greatblade text no longer says "both hands" (it is one-handed, fUnkv59o 0).
