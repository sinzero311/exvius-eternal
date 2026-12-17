#!/bin/bash
# Rebuilds a fake phone data folder from real copies, then exercises the Vision loader on it.
set -e; M=/workspace/ffbe-fork/mod; J=/workspace/android/jdk/bin; CP=/workspace/android/sdk/platforms/android-35/android.jar
rm -rf /tmp/vc /tmp/vt; mkdir -p /tmp/vc /tmp/vt
$J/javac --release 8 -Xlint:-options -d /tmp/vc -cp $CP $M/src/io/github/sinzero311/ultimate/vision/*.java
$J/javac --release 8 -Xlint:-options -d /tmp/vt -cp /tmp/vc:$M/testlib/json.jar $M/test/io/github/sinzero311/ultimate/vision/T*.java
# pure-logic tests (Extras show/hide and Apply-now rules)
mkdir -p /tmp/vt5 && $J/javac --release 8 -Xlint:-options -d /tmp/vt5 $M/src/io/github/sinzero311/ultimate/ExtrasRule.java $M/test/io/github/sinzero311/ultimate/T5.java && echo "== Extras / Apply-now rules" && $J/java -cp /tmp/vt5 io.github.sinzero311.ultimate.T5
RUN="$J/java -cp /tmp/vt:/tmp/vc:$M/testlib/json.jar io.github.sinzero311.ultimate.vision"
VF=/workspace/vision-forge
# usage: run_fixture.sh <pack.zip>
# The pack under test is the path given as the first argument (any Vision pack).
if [ "${1:-}" = "-h" ] || [ "${1:-}" = "--help" ]; then echo "usage: run_fixture.sh <pack.zip>"; exit 0; fi
PACK=$(readlink -f "${1:?usage: run_fixture.sh <pack.zip>}"); OLDPACK="${OLDPACK:-}"; [ -f "$PACK" ] || { echo "pack not found: $PACK"; exit 2; }
echo "pack under test: $PACK  sha256 $(sha256sum "$PACK" | cut -c1-16)"
F=/tmp/fx/files; rm -rf /tmp/fx; mkdir -p $F/mst $F/localized_texts/en $F/exvius/data/static/mst_decoded $F/exvius/data/static/text_decoded $F/exvius/data/static/client $F/common_lang/sd/unit $F/exvius/vision
cp $VF/data-cache/tables/client/Ver*.dat $F/mst/; cp $VF/data-cache/client_text/Ver*.dat $F/localized_texts/en/
cp $VF/data-cache/tables/static/mst_decoded/*.ndjson $F/exvius/data/static/mst_decoded/; cp $VF/data-cache/tables/static/text_decoded/*.ndjson $F/exvius/data/static/text_decoded/
cp $VF/research/tables/game-assets-r54.apk $F/exvius/data/static/client/game-assets.apk
cp $VF/data-cache/packs/native/common_lang/sd/unit/Ver2_unit16_common.cpk $F/common_lang/sd/unit/Ver20_unit6_common.cpk
cp $VF/data-cache/packs/native/common_lang/sd/unit/Ver2_unit16_common.cpk $F/common_lang/sd/unit/Ver3_unit6_common.cpk
cp $F/mst/Ver402_SsidX62G.dat $F/mst/Ver401_SsidX62G.dat
# Stand-ins for device files the data-cache lacks (they all exist on a real phone, per data-cache/pack_namelists.json): the client equipment, equipment-text and materia tables,
# so the TM/STM trust items have somewhere to land. Without these the fixture would skip those steps for a reason that has nothing to do with the loader.
python3 - "$F" <<'PY'
import json,sys
F=sys.argv[1]; VFD='/workspace/vision-forge/data-cache/tables/static/mst_decoded/'
rows=[json.dumps(json.loads(l),ensure_ascii=False,separators=(',',':')) for l in open(VFD+'F_EQUIP_ITEM_MST.ndjson',encoding='utf-8')]
for v in (391,392): open(F+'/mst/Ver%d_S67QEJsz.dat'%v,'w',encoding='utf-8').write('\n'.join(rows)+'\n')
for v in (324,325): open(F+'/mst/Ver%d_psuJ5VE2.dat'%v,'w').write('{"J1YX9kmM":"301000200","T7aEx3Mj":"a","VC9F3eJn":"b"}\n')
open(F+'/mst/Ver274_Af46DrVW.dat','w').write('{"x":"1"}\n')
open(F+'/exvius/data/static/mst_decoded/F_EQUIP_ITEM_EXPLAIN_MST.ndjson','w').write('{"J1YX9kmM":"301000200","T7aEx3Mj":"a","VC9F3eJn":"b"}\n')
for t in ('F_TEXT_ITEM_EQUIP_LONG','F_TEXT_ITEM_EQUIP_SHORT'):
    open(F+'/exvius/data/static/text_decoded/%s.ndjson'%t,'w').write('{"key":"MST_EQUIP_ITEM_X_301000200","value":"a"}\n')
for n in ('Ver239_CD4giPVu','Ver235_E0NdslwL','Ver232_Nao9HYWk'):
    open(F+'/localized_texts/en/%s.dat'%n,'w').write('MST_X_1^a^a\n')
PY
for t in XBS8hLZD EUsG7rlQ hWE8dJMC 7tfppWVS TpbDECdR Zfw0jmyn 1ZqISaBp 8GJBzdQV Hs9KVVnj VhkhtvDn IAPS1jOu 9NCIDltW; do printf 'MST_X_1^a^a\n' > $F/localized_texts/en/Ver1_$t.dat; done
# NV / Vision Card phones: packs with Vision Cards, NV tables or card art need the NV tables and card art file that a real phone has.
# FIXTURE_PHONE=nv (default when the pack carries any of those) adds them exactly as make_phone_nv.sh does (encrypted client tables);
# FIXTURE_PHONE=legacy keeps the older layout. FIXTURE_NV_MODE=plain uses plain rows instead of encrypted ones.
NVNEED=no; for n in $(unzip -Z1 "$PACK"); do case "$n" in *F_VISION_CARD*|*F_NV_EX*|*nv_vision_cards*|*art/visioncard/*|*UNIT_SUB_CATEGORY*) NVNEED=yes;; esac; done
PHONE="${FIXTURE_PHONE:-$([ "$NVNEED" = yes ] && echo nv || echo legacy)}"
if [ "$PHONE" = nv ]; then
  RNV=$VF/data-cache/remote/season5-data-r40; EQ=/workspace/ffbe-equip/research/data/mst_decoded; NV=$VF/data-cache/nv
  cp $RNV/native/mst/Ver26_jqv20D3o.dat $F/mst/; cp $RNV/static/mst_decoded/F_UNIT_SUB_CATEGORY_MST.ndjson $F/exvius/data/static/mst_decoded/; cp $RNV/static/text_decoded/F_TEXT_UNIT_SUB_CATEGORY_NAME.ndjson $F/exvius/data/static/text_decoded/
  python3 - $RNV $F <<'PY2'
import json,sys
R,F=sys.argv[1:]
with open(F+'/localized_texts/en/Ver20_nB9YJnWE.dat','w') as o:
    for l in open(R+'/static/text_decoded/F_TEXT_UNIT_SUB_CATEGORY_NAME.ndjson'):
        r=json.loads(l); o.write('^'.join([r['key']]+r['v'])+chr(10))
PY2
  mkdir -p $F/common_lang/sd/visioncard; cp $NV/Ver1_visioncard1_common.cpk $F/common_lang/sd/visioncard/
  for t in XBS8hLZD EUsG7rlQ hWE8dJMC 7tfppWVS TpbDECdR Zfw0jmyn 1ZqISaBp 8GJBzdQV Hs9KVVnj VhkhtvDn IAPS1jOu 9NCIDltW E0NdslwL Nao9HYWk CD4giPVu 2Eg5s20D 8g18k8jD QEbXmDTD jDYeUTZA Shyx968X UfRusvh5; do ls $F/localized_texts/en/Ver*_$t.dat >/dev/null 2>&1 || printf 'MST_X_1^a^a
' > $F/localized_texts/en/Ver1_$t.dat; done
  for t in F_TEXT_ITEM_EQUIP_LONG F_TEXT_ITEM_EQUIP_SHORT F_TEXT_VISION_CARD_NAME F_TEXT_VISION_CARD_EXPLAIN_SHORT F_TEXT_VISION_CARD_EXPLAIN_LONG F_TEXT_MATERIA_EXPLAIN_LONG F_TEXT_MATERIA_EXPLAIN_SHORT; do [ -f $F/exvius/data/static/text_decoded/$t.ndjson ] || cp $RNV/static/text_decoded/$t.ndjson $F/exvius/data/static/text_decoded/ 2>/dev/null || cp /workspace/ffbe-equip/research/data/text_decoded/$t.ndjson $F/exvius/data/static/text_decoded/ 2>/dev/null || printf '{"key":"MST_X_1","value":"a"}\n' > $F/exvius/data/static/text_decoded/$t.ndjson; done
  for t in F_NV_EX_CLASS_UP_MST F_VISION_CARD_MST F_VISION_CARD_LV_ACQUIRE_MST F_VISION_CARD_EXPLAIN_MST F_VISION_CARD_ABILITY_ACT_COND_MST F_EQUIP_ITEM_EXPLAIN_MST; do [ -f $F/exvius/data/static/mst_decoded/$t.ndjson ] || cp $EQ/$t.ndjson $F/exvius/data/static/mst_decoded/; done
  python3 - $F "${FIXTURE_NV_MODE:-enc}" $NV <<'PY2'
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
PY2
  echo "fake phone: NV layout (NV / Vision Card tables, card art file)"
else echo "fake phone: legacy layout"; fi
cp "$PACK" /tmp/fx/pack.zip
cp /tmp/fx/pack.zip $F/exvius/vision/pack.zip
# What the pack itself carries, so the checks below fit any pack (not only one test pack's):
PUNITS=$(unzip -p /tmp/fx/pack.zip '*/manifest.json' manifest.json 2>/dev/null | python3 -c 'import sys,json; print(" ".join(json.load(sys.stdin).get("units",[])))')
PITEMS=$(for n in $(unzip -Z1 /tmp/fx/pack.zip | grep 'tables/engine/F_EQUIP_ITEM_MST.ndjson'); do unzip -p /tmp/fx/pack.zip "$n"; done | grep -o '"776[0-9]\{6\}"' | tr -d '"' | sort -u | tr '
' ' ')
PITEMS_RE=$(echo $PITEMS | tr ' ' '
' | sed '/^$/d' | paste -sd'|' -); NITEMS=$(echo $PITEMS | wc -w)
PBAN=$(unzip -Z1 /tmp/fx/pack.zip | grep -oE 'rules/summon/full/777[0-9]{4}\.json' | sed 's#.*/##; s/\.json//' | sort -u); PBAN1=$(echo "$PBAN" | head -1)
PU1=$(echo $PUNITS | cut -d' ' -f1)
echo "pack units: $PUNITS | pack equipment ids: $PITEMS | pack banners: $(echo $PBAN | tr '
' ' ')"
(cd $F; find . -type f | sort | xargs sha256sum) > /tmp/fx/before.sha
mkdir -p /tmp/fx/orig; cp $F/mst/Ver39[12]_S67QEJsz.dat $F/mst/Ver32[45]_psuJ5VE2.dat $F/mst/Ver274_Af46DrVW.dat /tmp/fx/orig/
echo "== run 1"; $RUN.T2 $F > /tmp/fx/run1.txt; grep -v "^     " /tmp/fx/run1.txt | tail -4
NSTEPS=$(grep -o "Done: [0-9]* steps, 0 skipped" /tmp/fx/run1.txt | head -1 | grep -oE "[0-9]+" | head -1); [ -n "$NSTEPS" ] && echo "OK   $NSTEPS steps, 0 skipped" || echo "FAIL run 1 did not finish with 0 skipped: $(tail -1 /tmp/fx/run1.txt)"
snap(){ (cd $F; find . -type f -not -path "./exvius/vision/*" | sort | xargs sha256sum); }
snap > /tmp/fx/a1.sha; echo "== newest-version checks"; (cd $F; sha256sum mst/Ver401_SsidX62G.dat common_lang/sd/unit/Ver3_unit6_common.cpk | cut -c1-12; grep -c '"'"$PU1"'"' mst/Ver402_SsidX62G.dat mst/Ver401_SsidX62G.dat; cmp -s common_lang/sd/unit/Ver3_unit6_common.cpk common_lang/sd/unit/Ver20_unit6_common.cpk && echo "BAD: old unit6 changed" || echo "new unit6 changed, old unit6 untouched")
echo "== the pack's equipment rows ($PITEMS) are in the CLIENT equipment table and the engine"
for f in mst/Ver392_S67QEJsz.dat exvius/data/static/mst_decoded/F_EQUIP_ITEM_MST.ndjson; do if [ "$NITEMS" = 0 ]; then echo "(the pack has no equipment rows)"; break; fi; c=$(grep -cE '"('"$PITEMS_RE"')"' $F/$f || true); [ "$c" = "$NITEMS" ] && echo "OK   $f has all $NITEMS pack equipment rows" || echo "FAIL $f has $c of $NITEMS pack equipment rows"; done
c=$(grep -cE '"('"$PITEMS_RE"')"' $F/mst/Ver391_S67QEJsz.dat || true); [ "$c" = "0" ] && echo "OK   the older client equipment table (Ver391) is left alone" || echo "FAIL Ver391 changed"
echo "== run 2"; $RUN.T2 $F | tail -1; snap > /tmp/fx/a2.sha; cmp /tmp/fx/a1.sha /tmp/fx/a2.sha && echo "IDEMPOTENT: run 2 changed nothing"
echo "== remove"; $RUN.T3 $F remove | tail -1
(cd $F; find . -type f -not -path "./exvius/vision/*" | sort | xargs sha256sum) > /tmp/fx/a3.sha
(cd $F; grep -v "exvius/vision/" /tmp/fx/before.sha) | diff -q - /tmp/fx/a3.sha && echo "REMOVE RESTORED: every game file is byte-identical to the original"
echo "== corrupt pack"; echo hello > $F/exvius/vision/pack.zip; $RUN.T2 $F | tail -2; snap > /tmp/fx/a4.sha; diff -q /tmp/fx/a3.sha /tmp/fx/a4.sha && echo "game files untouched by a bad pack"
echo "== pack that tries to overwrite a real unit"
python3 - <<'PY'
import zipfile
z=zipfile.ZipFile('/tmp/fx/evil.zip','w'); z.writestr('manifest.json','{"schema":"vision-pack/2","units":[1]}')
z.writestr('tables/engine/F_UNIT_MST.ndjson','{"3HriTp6B":"100000102","x":"overwrite"}\n'); z.close()
PY
cp /tmp/fx/evil.zip $F/exvius/vision/pack.zip; $RUN.T2 $F | tail -3; snap > /tmp/fx/a5.sha; diff -q /tmp/fx/a3.sha /tmp/fx/a5.sha && echo "game files untouched by the evil pack"
echo "== game replaced a file after install, then remove must not downgrade it"
cp /tmp/fx/pack.zip $F/exvius/vision/pack.zip; $RUN.T2 $F >/dev/null; echo '{"3HriTp6B":"1"}' >> $F/exvius/data/static/mst_decoded/F_UNIT_CLASS_UP_MST.ndjson; $RUN.T3 $F remove | tail -2

echo "== banner pictures + pinning (the Summon list)"
cp /tmp/fx/pack.zip $F/exvius/vision/pack.zip; $RUN.T3 $F remove >/dev/null 2>&1 || true; cp /tmp/fx/pack.zip $F/exvius/vision/pack.zip; $RUN.T2 $F | tail -1
python3 $M/test/banner_check.py $F/exvius/data/static/client/game-assets.apk
echo "-- loose pictures where the client looks first (files/en/sd/static_banner/gacha/main|sub)"
for b in $PBAN; do for d in main sub; do for n in vision_banner_$b.png vision_banner_${b}_1.png; do f=$F/en/sd/static_banner/gacha/$d/$n; [ -s $f ] && head -c4 $f | tail -c3 | grep -q PNG && echo "OK   $d/$n is a loose png" || echo "FAIL $d/$n missing"; done; done; done
echo "== a banner whose own pictures are missing must be REFUSED (never shown with another banner's picture)"
$RUN.T3 $F remove >/dev/null 2>&1 || true
python3 - <<'PY'
import zipfile, json, os
zi = zipfile.ZipFile('/tmp/fx/pack.zip'); zo = zipfile.ZipFile('/tmp/fx/pack_noart.zip', 'w', zipfile.ZIP_DEFLATED)
for n in zi.namelist():
    if 'banner_art' in n: continue
    d = zi.read(n)
    if n.endswith('rules/summon/full/' + os.environ.get('PBAN1', '7770001') + '.json'):
        j = json.loads(d); j['art']['banner'] = 'does_not_exist.png'; j['art']['detail_banner'] = 'nope_1.png'; j['art']['anime_name'] = 'made/up'; d = json.dumps(j).encode()
    zo.writestr(n, d)
zo.close()
PY
export PBAN1; cp /tmp/fx/pack_noart.zip $F/exvius/vision/pack.zip; $RUN.T2 $F | grep -E "REFUSED|RESULT|no banner was added" | cut -c1-200
want=$(grep ' ./exvius/data/static/client/game-assets.apk' /tmp/fx/before.sha | cut -c1-64); got=$(sha256sum $F/exvius/data/static/client/game-assets.apk | cut -c1-64)
[ "$want" = "$got" ] && echo "OK   banner refused: game-assets.apk is exactly the original (no swapped picture, no half banner)" || echo "FAIL game-assets.apk changed for a refused banner"

echo "== UPGRADE FROM u3/u4: the OLD loader already marked game-assets done, pictures missing from the picture list"
OLDRUN="$J/java -cp /tmp/u4t:/tmp/u4cls:$M/testlib/json.jar io.github.sinzero311.ultimate.vision"
if [ -d /tmp/u4cls ]; then
  $RUN.T3 $F remove >/dev/null 2>&1 || true; cp /tmp/fx/pack.zip $F/exvius/vision/pack.zip
  $OLDRUN.T2 $F | tail -1
  python3 $M/test/make_u3_state.py $F
  echo "-- old (u4) loader on the u3-state files:"; $OLDRUN.T2 $F | tail -1
  python3 $M/test/banner_check.py $F/exvius/data/static/client/game-assets.apk >/tmp/fx/old_check.txt 2>&1 && echo "(unexpected) old loader already fine" || { echo "REPRODUCED: the old loader leaves the pictures out of the list:"; grep FAIL /tmp/fx/old_check.txt | head -3; }
fi
echo "-- new (u5) loader on the same u3-state files:"
$RUN.T3 $F remove >/dev/null 2>&1 || true; cp /tmp/fx/pack.zip $F/exvius/vision/pack.zip
if [ -d /tmp/u4cls ]; then $OLDRUN.T2 $F | tail -1 >/dev/null; python3 $M/test/make_u3_state.py $F oldformat; else $RUN.T2 $F >/dev/null; python3 $M/test/make_u3_state.py $F oldformat; fi
$RUN.T2 $F | tail -1
python3 $M/test/banner_check.py $F/exvius/data/static/client/game-assets.apk && echo "UPGRADE OK: pictures are in the list after installing over u3"
echo "-- same loader version, stamp valid, but the picture list is missing the pictures (safety net)"
$RUN.T2 $F >/dev/null; python3 $M/test/make_u3_state.py $F newformat
$RUN.T2 $F | tail -1
python3 $M/test/banner_check.py $F/exvius/data/static/client/game-assets.apk && echo "SAFETY NET OK"
echo "-- and once fixed, a normal start changes nothing"
$RUN.T2 $F | tail -1

echo "== save backups (last 5), pack-unit ownership, Remove keeps a copy"
rm -rf /tmp/fx/bk; mkdir -p /tmp/fx/bk; cp -r $F/exvius /tmp/fx/bk/ 2>/dev/null || true; rm -rf /tmp/fx/bk/exvius/state
$J/java -cp /tmp/vt:/tmp/vc:$M/testlib/json.jar io.github.sinzero311.ultimate.vision.T4 /tmp/fx/bk /tmp/fx/pack.zip

echo "== UPGRADE FROM THE OLD PACK (133219) TO THIS PACK: no stale lines of the old pack are left, and Remove still restores everything"
if [ -f "$OLDPACK" ]; then
  $RUN.T3 $F remove >/dev/null 2>&1 || true
  # earlier sections of this script replaced two game files on purpose (a "game update" test); put the pristine copies back so the byte-for-byte check below is fair
  cp $VF/research/tables/game-assets-r54.apk $F/exvius/data/static/client/game-assets.apk; cp $VF/data-cache/tables/static/mst_decoded/F_UNIT_CLASS_UP_MST.ndjson $F/exvius/data/static/mst_decoded/
  cp "$OLDPACK" $F/exvius/vision/pack.zip; $RUN.T2 $F | tail -1 | cut -c1-120
  cp /tmp/fx/pack.zip $F/exvius/vision/pack.zip; $RUN.T2 $F | tail -1 | cut -c1-120
  python3 - "$F" /tmp/fx/pack.zip <<'PY'
import sys, os, re, glob, zipfile
F, pack = sys.argv[1], sys.argv[2]
names = zipfile.ZipFile(pack).namelist()
shipped = set()
for n in names:
    m = re.search(r'text/client/(F_TEXT_[A-Z0-9_]+?)__([A-Za-z0-9]+)\.txt$', n)
    if m: shipped.add('tok:' + m.group(2))
    m = re.search(r'text/(F_TEXT_[A-Z0-9_]+)\.ndjson$', n)
    if m: shipped.add('eng:' + m.group(1))
bad = 0
for f in glob.glob(F + '/localized_texts/en/*') + glob.glob(F + '/exvius/data/static/text_decoded/*'):
    c = sum(1 for l in open(f, encoding='latin-1') if re.search(r'_77\d{7}', l[:200].split('^')[0] if '^' in l[:200] else l[:200]))
    if not c: continue
    base = os.path.basename(f)
    key = ('eng:' + base[:-7]) if base.endswith('.ndjson') else ('tok:' + re.sub(r'^Ver\d+_|\.dat$', '', base))
    if key not in shipped: bad += 1; print('FAIL stale Vision text lines (' + str(c) + ') left in', os.path.relpath(f, F))
print('OK   no stale old-pack text lines in files the new pack does not ship' if not bad else 'FAIL ' + str(bad) + ' file(s) with stale lines')
PY
  $RUN.T2 $F | tail -1 | cut -c1-120
  $RUN.T3 $F remove | tail -1
  (cd $F; find . -type f -not -path "./exvius/vision/*" | sort | xargs sha256sum) > /tmp/fx/a6.sha
  (cd $F; grep -v "exvius/vision/" /tmp/fx/before.sha) | diff - /tmp/fx/a6.sha > /tmp/fx/a6.diff && echo "OK   REMOVE after the upgrade: every game file is byte-identical to the original" || { echo "FAIL remove after the upgrade left differences"; head -8 /tmp/fx/a6.diff; }
else echo "(old pack not found, upgrade test skipped)"; fi

echo "== a phone that took the partial u8 install (2 equipment tables skipped, receipt stamped by the older loader) gets repaired"
$RUN.T3 $F remove >/dev/null 2>&1 || true; cp /tmp/fx/pack.zip $F/exvius/vision/pack.zip; $RUN.T2 $F >/dev/null
cp /tmp/fx/orig/* $F/mst/                       # the client equipment/materia tables as a u8 phone has them: without the TM/STM rows
python3 - $F <<'PY'
import sys, json, re
F = sys.argv[1]; rp = F + '/exvius/vision/receipt.json'; r = json.load(open(rp))
for sect in ('written', 'stamps'):
    d = r.get(sect, {})
    for k in list(d):
        if re.search(r'S67QEJsz|psuJ5VE2|Af46DrVW', k): del d[k]
for k, v in list(r.get('stamps', {}).items()): r['stamps'][k] = re.sub(r'\|L\d+', '|L8', v)
json.dump(r, open(rp, 'w'), indent=1); print('u8 partial-install state made (tables without TM/STM, stamps from loader version 8)')
PY
$RUN.T2 $F > /tmp/fx/run_u8.txt; tail -1 /tmp/fx/run_u8.txt | cut -c1-160; grep -q "Done: $NSTEPS steps, 0 skipped" /tmp/fx/run_u8.txt && echo "OK   redone: $NSTEPS steps, 0 skipped" || echo "FAIL not redone"
for f in mst/Ver392_S67QEJsz.dat; do if [ "$NITEMS" = 0 ]; then echo "(the pack has no equipment rows)"; break; fi; c=$(grep -cE '"('"$PITEMS_RE"')"' $F/$f || true); [ "$c" = "$NITEMS" ] && echo "OK   $f has the pack's $NITEMS equipment rows again" || echo "FAIL $f has $c of $NITEMS"; done
$RUN.T2 $F | tail -1 | cut -c1-120
