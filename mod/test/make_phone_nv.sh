#!/bin/bash
# Builds a fake phone data folder (real game table copies) with the NV / Vision Card client tables in the game's encrypted form (enc) or as plain rows (plain).
# Based on Vision Forge's phase3/fixture-nv/run_fixture_nv.sh (mk function). usage: make_phone_nv.sh <files dir> <enc|plain> <pack.zip>
set -u
VF=/workspace/vision-forge; EQ=/workspace/ffbe-equip/research/data/mst_decoded; NV=$VF/data-cache/nv
PACK=$(readlink -f "$3")
mk() {  # mk <files dir> <enc|plain>
F=$1; mkdir -p $F/mst $F/localized_texts/en $F/exvius/data/static/mst_decoded $F/exvius/data/static/text_decoded $F/exvius/data/static/client $F/common_lang/sd/unit $F/common_lang/sd/visioncard $F/exvius/vision
cp $VF/data-cache/tables/client/Ver*.dat $F/mst/; cp $VF/data-cache/client_text/Ver*.dat $F/localized_texts/en/
cp $VF/data-cache/tables/static/mst_decoded/*.ndjson $F/exvius/data/static/mst_decoded/; cp $VF/data-cache/tables/static/text_decoded/*.ndjson $F/exvius/data/static/text_decoded/
R=$VF/data-cache/remote/season5-data-r40
cp $R/native/mst/Ver26_jqv20D3o.dat $F/mst/; cp $R/static/mst_decoded/F_UNIT_SUB_CATEGORY_MST.ndjson $F/exvius/data/static/mst_decoded/; cp $R/static/text_decoded/F_TEXT_UNIT_SUB_CATEGORY_NAME.ndjson $F/exvius/data/static/text_decoded/
python3 - $R $F <<'PY'
import json,sys
R,F=sys.argv[1:]
with open(F+'/localized_texts/en/Ver20_nB9YJnWE.dat','w') as o:
    for l in open(R+'/static/text_decoded/F_TEXT_UNIT_SUB_CATEGORY_NAME.ndjson'):
        r=json.loads(l); o.write('^'.join([r['key']]+r['v'])+'\n')
PY
cp $VF/research/tables/game-assets-r54.apk $F/exvius/data/static/client/game-assets.apk
cp $VF/data-cache/packs/native/common_lang/sd/unit/Ver2_unit16_common.cpk $F/common_lang/sd/unit/Ver20_unit6_common.cpk
cp $NV/Ver1_visioncard1_common.cpk $F/common_lang/sd/visioncard/
cp $F/mst/Ver402_SsidX62G.dat $F/mst/Ver401_SsidX62G.dat
for t in S67QEJsz psuJ5VE2 Af46DrVW; do ls $F/mst/Ver*_$t.dat >/dev/null 2>&1 || echo '{"J1YX9kmM":"1"}' > $F/mst/Ver1_$t.dat; done
for t in XBS8hLZD EUsG7rlQ hWE8dJMC 7tfppWVS TpbDECdR Zfw0jmyn 1ZqISaBp 8GJBzdQV Hs9KVVnj VhkhtvDn IAPS1jOu 9NCIDltW E0NdslwL Nao9HYWk CD4giPVu 2Eg5s20D 8g18k8jD QEbXmDTD jDYeUTZA Shyx968X UfRusvh5; do ls $F/localized_texts/en/Ver*_$t.dat >/dev/null 2>&1 || printf 'MST_X_1^a^a\n' > $F/localized_texts/en/Ver1_$t.dat; done
for t in F_TEXT_ITEM_EQUIP_LONG F_TEXT_ITEM_EQUIP_SHORT F_TEXT_VISION_CARD_NAME F_TEXT_VISION_CARD_EXPLAIN_SHORT F_TEXT_VISION_CARD_EXPLAIN_LONG F_TEXT_MATERIA_EXPLAIN_LONG F_TEXT_MATERIA_EXPLAIN_SHORT; do [ -f $F/exvius/data/static/text_decoded/$t.ndjson ] || cp $R/static/text_decoded/$t.ndjson $F/exvius/data/static/text_decoded/ 2>/dev/null || cp /workspace/ffbe-equip/research/data/text_decoded/$t.ndjson $F/exvius/data/static/text_decoded/ 2>/dev/null || printf '{"key":"MST_X_1","value":"a"}\n' > $F/exvius/data/static/text_decoded/$t.ndjson; done
for t in F_NV_EX_CLASS_UP_MST F_VISION_CARD_MST F_VISION_CARD_LV_ACQUIRE_MST F_VISION_CARD_EXPLAIN_MST F_VISION_CARD_ABILITY_ACT_COND_MST F_EQUIP_ITEM_EXPLAIN_MST; do [ -f $F/exvius/data/static/mst_decoded/$t.ndjson ] || cp $EQ/$t.ndjson $F/exvius/data/static/mst_decoded/; done
python3 - $F $2 $NV <<'PY'
import json, sys
sys.path.insert(0, '/workspace/vision-forge/tools'); import pack_finish
F, mode, NV = sys.argv[1:]
src = {'0vf1STU2': ('Ver213_0vf1STU2.utf8', 'F_NV_EX_CLASS_UP_MST'), 'G9K8kLXz': ('Ver141_G9K8kLXz.dat', 'F_VISION_CARD_MST'), 'y8G2PKDk': ('Ver135_y8G2PKDk.dat', 'F_VISION_CARD_EXPLAIN_MST'),
       '9uqRjwS6': ('Ver136_9uqRjwS6.dat', 'F_VISION_CARD_LV_ACQUIRE_MST'), 'jTGeKc87': ('Ver196_jTGeKc87.dat', 'F_VISION_CARD_ABILITY_ACT_COND_MST')}
for tok, (fn, table) in src.items():
    rows = [l for l in open(NV + '/' + fn, encoding='utf-8').read().splitlines() if l.strip()]
    ver = fn.split('_')[0]
    if mode == 'enc':
        if tok == '0vf1STU2': data = open(NV + '/Ver213_0vf1STU2.dat', 'rb').read()
        else:
            key = pack_finish.MANIFEST[tok]['key']
            data = ('\n'.join(pack_finish.enc_line(key, l) for l in rows) + '\n').encode('latin-1')
    else: data = ('\n'.join(rows) + '\n').encode('utf-8')
    open(F + '/mst/%s_%s.dat' % (ver, tok), 'wb').write(data)
PY
cp "$PACK" $F/exvius/vision/pack.zip; }

rm -rf "$1"; mk "$1" "$2"
