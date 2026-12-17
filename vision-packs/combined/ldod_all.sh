#!/bin/bash
# full LS/OD/fit rebuild + checks on combined/ldod_work/test.zip (Vision Forge)
set -u; cd /workspace/vision-forge; W=combined/ldod_work; OLD="exports/Vision Pack prev 7ad56ace.zip"; [ -f "$OLD" ] || OLD="exports/Vision Pack.zip"
python3 combined/ldod_build.py "$OLD" $W/stage1.zip | tail -1 || exit 1
python3 combined/ldod_fit.py $W/stage1.zip $W/test.zip || exit 1
python3 combined/ldod_post.py $W/test.zip $W/test2.zip || exit 1
mv $W/test2.zip $W/test.zip
python3 combined/ldod_check.py $W/test.zip | tee combined/reports/ldod_check.txt | head -3
rm -rf $W/unz $W/views; mkdir -p $W/unz; (cd $W/unz && unzip -q ../test.zip)
SRC=("ship=combined/lbfix/ship 7b950a2f lbfix.zip" "lion=combined/lbfix/lion 010507 lbfix.zip" "volt=exports/Voltron Pack.zip" "gijoe=combined/lbfix/gijoe lbfix.zip" "pete=exports-boss/pete-rightface-2026-12-16_004534/Pete Boss Pack.zip" "trials=exports-boss/Voltron Lion Trials.zip")
python3 combined/validate_combined.py $W/unz/vision-pack $W/views "--ldod-old=$OLD" "${SRC[@]}" > combined/reports/vc_lsod.txt 2>&1
python3 -c "import json;d=json.load(open('combined/reports/vc_lsod.txt'));print('validate_combined',d['ok'],d['passed'],'passed',len(d['failed']),'failed');[print('  F',f[:200]) for f in d['failed']]"
python3 combined/ldod_union.py "$OLD" $W/test.zip "${SRC[@]}" | tail -1
V=$W/views/units/vision-pack
python3 tools/validate_pack.py $V > combined/reports/vp_lsod.txt 2>&1; python3 -c "import json;d=json.load(open('combined/reports/vp_lsod.txt'));print('validate_pack',d['ok'],sum(c['ok'] for c in d['checks']),'/',len(d['checks']),d.get('errors',[])[:3])"
python3 tools/asset_audit.py $V > combined/reports/audit_lsod.txt 2>&1; echo "asset_audit: $(tail -1 combined/reports/audit_lsod.txt)"
python3 tools/asset_audit.py $V --real > combined/reports/audit_real_lsod.txt 2>&1; echo "asset_audit --real: $(tail -1 combined/reports/audit_real_lsod.txt)"
python3 tools/test_pack_tools.py $V > combined/reports/tpt_lsod.txt 2>&1; echo "test_pack_tools: $(tail -1 combined/reports/tpt_lsod.txt)"
python3 combined/anim_check.py $W/test.zip --json combined/reports/anim_check_lsod.json > combined/reports/anim_lsod.txt 2>&1; echo "anim_check: $(tail -1 combined/reports/anim_lsod.txt)"
