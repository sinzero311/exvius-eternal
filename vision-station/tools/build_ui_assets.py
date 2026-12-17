#!/usr/bin/env python3
"""Copy the game's own UI art, font and sounds (from the fork's data packs, see data-cache) into web/assets.
Run tools/slice_atlas.py first. Personal use only; the files stay on this machine."""
import shutil, os, glob, json
from pathlib import Path
from PIL import Image
ROOT = Path(__file__).resolve().parents[1]
F = ROOT / 'data-cache/frames'; U = ROOT / 'data-cache/ui'; O = ROOT / 'web/assets'
(O / 'ui').mkdir(parents=True, exist_ok=True); (O / 'font').mkdir(exist_ok=True); (O / 'se').mkdir(exist_ok=True)
pick = {
 'bg.png': U / 'apk_common/image/ui/common/common_bg.png',
 'bg2.png': U / 'apk_common/image/ui/common/common_bg-2.png',
 'btn_blue.png': F / 'apk_common__common/button_middle1.png', 'btn_blue_on.png': F / 'apk_common__common/button_middle2.png',
 'btn_red.png': F / 'apk_common__common/button_middle_red1.png', 'btn_red_on.png': F / 'apk_common__common/button_middle_red2.png',
 'btn_long.png': F / 'apk_common__common/button_middle_long1.png', 'btn_long_on.png': F / 'apk_common__common/button_middle_long2.png',
 'btn_large.png': F / 'apk_common__common/button_large1.png', 'btn_large_on.png': F / 'apk_common__common/button_large2.png',
 'btn_mini.png': F / 'apk_common__common/button_mini1.png', 'btn_mini_on.png': F / 'apk_common__common/button_mini2.png',
 'btn_limit.png': F / 'apk_common__common/button_limit1.png', 'btn_trust.png': F / 'apk_common__common/button_trust1.png',
 'btn_ability.png': F / 'apk_common__common/button_ability_rank1_1.png',
 'btnR_blue.png': F / 'apk_common__common3/commonR_btnM_bg-blue-off.png', 'btnR_blue_on.png': F / 'apk_common__common3/commonR_btnM_bg-blue-on.png',
 'btnR_green.png': F / 'apk_common__common3/commonR_btnM_bg-green-off.png', 'btnR_red.png': F / 'apk_common__common3/commonR_btnM_bg-red-off.png',
 'btnR_navy.png': F / 'apk_common__common3/commonR_btnM_bg-navy-off.png',
 'back.png': F / 'apk_common__common3/commonR_btnBack_bg-off.png', 'back_on.png': F / 'apk_common__common3/commonR_btnBack_bg-on.png',
 'star.png': F / 'Ver202_resources__sort_ext2/sort_label_rare1_s2.png', 'star_off.png': F / 'Ver202_resources__sort_ext2/sort_label_rare1_s1.png',
 'nv.png': F / 'Ver202_resources__sort_ext4/sort_label_rarenv_s2.png', 'nv_off.png': F / 'Ver202_resources__sort_ext4/sort_label_rarenv_s1.png',
 'frame_gold.png': F / 'apk_common__common/common_frame_gold.png', 'frame_rainbow.png': F / 'apk_common__common/common_frame_rainbow.png',
 'frame_silver.png': F / 'apk_common__common/common_frame_silver.png', 'frame_bronze.png': F / 'apk_common__common/common_frame_bronze.png',
 'check_on.png': F / 'apk_common__common/checkbox_on.png', 'check_off.png': F / 'apk_common__common/checkbox_off.png',
 'radio_on.png': F / 'apk_common__common3/common_radiobutton_on.png', 'radio_off.png': F / 'apk_common__common3/common_radiobutton_off.png',
 'cursor.png': F / 'apk_common__common3/common_arrow_select.png', 'select_glow.png': F / 'apk_common__common3/common_select_corner_glow.png',
 'list_blue.png': F / 'apk_common__common3/common_list_blue.png', 'list_blue_tap.png': F / 'apk_common__common3/common_list_blue_tap.png',
 'subtitle_blue.png': F / 'apk_common__common3/common_sub_title_blue.png', 'sub_header.png': F / 'apk_common__common3/common_sub_header.png',
 'headline.png': F / 'apk_common__common2/windowR_headlineBg.png', 'abilitybg.png': F / 'apk_common__common/abilitybg.png',
 'header_bg.png': F / 'apk_common__header/mypage_header_bg.png', 'header_line.png': F / 'apk_common__header/mypage_header_line.png',
 'footer_bg.png': F / 'apk_common__footer/footer_bg.png', 'footer_btn_bg.png': F / 'apk_common__footer/footer_btn_bg.png',
 'gauge_base.png': F / 'apk_common__common3/common_gauge_base.png', 'gauge_blue_c.png': F / 'apk_common__common3/common_gauge_blue_center.png',
 'gauge_orange_c.png': F / 'apk_common__common3/common_gauge_orange_center.png',
 'arrow_l.png': F / 'apk_common__common3/common_btn_arrow_left.png', 'arrow_r.png': F / 'apk_common__common3/common_btn_arrow_right.png',
 'unknown.png': U / 'apk_common/image/icon/icon_unknown.png', 'limit_crystal.png': U / 'Ver273_resources_common/image/battle/battle_limit_crystal.png',
 'line_silver.png': F / 'apk_common__common/line_silver.png', 'badge_new.png': F / 'apk_common__common3/common_label_new.png',
 'element_bg.png': F / 'apk_common__common2/element_bg.png',
}
for i in range(1, 10):
    pick[f'att{i}.png'] = F / f'Ver273_resources_common__sort/sort_btn_att{i}_1.png'
    pick[f'att{i}_on.png'] = F / f'Ver273_resources_common__sort/sort_btn_att{i}_2.png'
for i in range(1, 10):
    pick[f'bad{i}.png'] = F / f'Ver273_resources_common__sort/sort_btn_badst{i}_1.png'
for icon in ['ssword','msword','lsword','jsword','wand','rod','bow','axe','hammer','spear','instrument','whip','throw','gun','mace','knucle','lshield','hshield','cap','helmet','clothes','larmor','harmor','robe','accessory']:
    pick[f'eq_{icon}.png'] = F / f'Ver273_resources_common__sort/sort_btn_{icon}_1.png'
    pick[f'eq_{icon}_on.png'] = F / f'Ver273_resources_common__sort/sort_btn_{icon}_2.png'
missing = []
for k, src in pick.items():
    if src.exists(): shutil.copy(src, O / 'ui' / k)
    else: missing.append((k, str(src)))
# 9-slice window from the game's window parts
W = U / 'apk_common/image/ui/window'
def win9(prefix, out, base='window_base.png'):
    lt = Image.open(W / f'{prefix}_corner_lt.png').convert('RGBA'); cw, ch = lt.size
    top = Image.open(W / f'{prefix}_line_top.png').convert('RGBA'); left = Image.open(W / f'{prefix}_line_left.png').convert('RGBA')
    mid = 16; S = Image.new('RGBA', (cw * 2 + mid, ch * 2 + mid), (0, 0, 0, 0))
    b = Image.open(W / base).convert('RGBA').resize((mid + cw, mid + ch)); S.paste(b, (cw // 2, ch // 2))
    S.paste(Image.open(W / f'{prefix}_line_top.png').convert('RGBA').resize((mid, top.size[1])), (cw, 0))
    bt = Image.open(W / f'{prefix}_line_bottom.png').convert('RGBA'); S.paste(bt.resize((mid, bt.size[1])), (cw, S.size[1] - bt.size[1]))
    S.paste(left.resize((left.size[0], mid)), (0, ch))
    rt = Image.open(W / f'{prefix}_line_right.png').convert('RGBA'); S.paste(rt.resize((rt.size[0], mid)), (S.size[0] - rt.size[0], ch))
    for n, (x, y) in {'lt': (0, 0), 'rt': (cw + mid, 0), 'lb': (0, ch + mid), 'rb': (cw + mid, ch + mid)}.items():
        im = Image.open(W / f'{prefix}_corner_{n}.png').convert('RGBA'); S.alpha_composite(im, (x, y))
    S.save(O / 'ui' / out); return cw, ch
info = {'window9': win9('window', 'window9.png'), 'sq9': win9('sq_window', 'sq9.png', 'sq_window_center.png'), 'result9': win9('result_bg', 'result9.png', 'result_bg_base.png')}
shutil.copy(ROOT / 'data-cache/apkassets/assets/font/FOT-SkipStd-E.otf', O / 'font/FOT-SkipStd-E.otf')
for k, v in {'ok': 'System_tutorial__se_system_common_ok_1', 'no': 'System_tutorial__se_system_common_no_1', 'move': 'System_tutorial__se_menu_reel_slide_1',
             'equip': 'System_tutorial__se_menu_change_equip_1', 'pick': 'System_tutorial__se_system_select_abirity', 'open': 'System_tutorial__se_system_magicopen_1',
             'save': 'System_tutorial__se_shop_common_buy_1', 'done': 'System_tutorial__se_menu_user_levelup_1', 'slash': 'SE_tutorial__se_attack_sword_slash_1',
             'heavy': 'SE_tutorial__se_attack_sword_heavyslash_1', 'magic': 'SE_tutorial__se_magic_heal_1', 'flash': 'SE_tutorial__se_special_flash_1',
             'up': 'SE_tutorial__se_special_status_up_1', 'crystal': 'System_tutorial__se_battle_get_crystal_1', 'boss': 'System_tutorial__se_battle_display_boss'}.items():
    shutil.copy(ROOT / f'data-cache/se/{v}.ogg', O / f'se/{k}.ogg')
json.dump({'slices': info, 'missing': missing}, open(O / 'ui/_info.json', 'w'), indent=1)
print('ui files', len(list((O / 'ui').glob('*.png'))), 'missing', missing, info)
