#!/usr/bin/env python3
"""Lion-O / Snake Eyes banner-preview LB fix (Vision Forge, sinzero311, personal use, 16 Dec 2026).
The LB row F_LIMITBURST_MST.5A8SmwyC (EffectFrame) of 777000217/227 and 777000717/727 was copied from the JP-only template LB 100043107
(Rasswell -Phantom of Ruin-, never on a Global banner). It used 3 effect groups that no real banner-previewed LB uses:
  5040280 lb_rarity_NV_effect_240F_light-blue  -> EMPTY group in r53 data (no effects, no sounds)
  8009813 8th_NV_raswel_LB1 / 8009814 8th_NV_raswel_LB_se  -> JP 8th-anniversary groups
They are swapped for the proven groups of the real Global NV LB 840000203 (Rhus -Ultimate Summon-, banner 9400258), which has the
SAME damage-frame list and the same a4hXTIm0 layout: 886001329 (non-empty light-blue 240F NV effect), 886002081 (LB_atk), 886002080 (LB_SE).
Every other group, the damage frames and all LB numbers stay as they were.
usage: fix_lb_preview.py <in.zip> <out.zip>   (only the two F_LIMITBURST_MST files change; other entries copied byte-for-byte)"""
import sys, zipfile
OLD = '0:5040280:1:4:0&0:5040285:1:4:0&0:5003760:2:4:0&0:8009813:1:1:0&0:8009814:1:4:0&205:5027942:2:1:0&205:5027951:1:1:0&221:5000341:1:1:0&240:5037160:2:7:0&240:5037380:1:7:0&240:5017692:2:7:0&240:5017703:1:7:0'
NEW = '0:886001329:1:4:0&0:5040285:1:4:0&0:5003760:2:4:0&0:886002081:1:1:0&0:886002080:2:4:0&205:5027942:2:1:0&205:5027951:1:1:0&221:5000341:1:1:0&240:5037160:2:7:0&240:5037380:1:7:0&240:5017692:2:7:0&240:5017703:1:7:0'
FILES = ('vision-pack/tables/engine/F_LIMITBURST_MST.ndjson', 'vision-pack/tables/client/F_LIMITBURST_MST.rows.json')
def main(src, dst):
    zi = zipfile.ZipFile(src); n = 0
    with zipfile.ZipFile(dst, 'w', zipfile.ZIP_DEFLATED) as zo:
        for i in zi.infolist():
            b = zi.read(i.filename)
            if i.filename in FILES:
                t = b.decode('utf-8'); c = t.count(OLD)
                assert c == 2, (i.filename, c)            # the two rows of one creation (17 + 27)
                t = t.replace(OLD, NEW); assert '5040280' not in t and '8009813' not in t and '8009814' not in t
                b = t.encode('utf-8'); n += c
            ni = zipfile.ZipInfo(i.filename, date_time=i.date_time); ni.compress_type = i.compress_type; ni.external_attr = i.external_attr; ni.create_system = i.create_system
            zo.writestr(ni, b, compress_type=i.compress_type)
    print('wrote', dst, 'rows fixed', n)
if __name__ == '__main__': main(*sys.argv[1:3])
