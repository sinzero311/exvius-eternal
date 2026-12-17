"""Slice cocos2d plist atlases (format 2/3) into single PNG frames. Read-only on inputs."""
import plistlib, re, os, sys, glob
from PIL import Image
def nums(s): return [int(float(x)) for x in re.findall(r'-?\d+\.?\d*', s)]
def slice_atlas(plist_path, out_dir):
    p = plistlib.load(open(plist_path, 'rb'))
    meta = p.get('metadata', {}); tex = meta.get('textureFileName') or meta.get('realTextureFileName') or os.path.basename(plist_path)[:-6] + '.png'
    img = Image.open(os.path.join(os.path.dirname(plist_path), os.path.basename(tex))).convert('RGBA')
    os.makedirs(out_dir, exist_ok=True); n = 0
    for name, f in p['frames'].items():
        if 'textureRect' in f:  # format 3
            x, y, w, h = nums(f['textureRect']); rot = f.get('textureRotated', False)
            sw, sh = nums(f['spriteSourceSize']); ox, oy = nums(f.get('spriteOffset', '{0,0}'))
        else:
            x, y, w, h = nums(f['frame']); rot = f.get('rotated', False)
            sw, sh = nums(f['sourceSize']); ox, oy = nums(f.get('offset', '{0,0}'))
        crop = img.crop((x, y, x + (h if rot else w), y + (w if rot else h)))
        if rot: crop = crop.rotate(90, expand=True)
        canvas = Image.new('RGBA', (sw, sh), (0, 0, 0, 0))
        px = (sw - w) // 2 + ox; py = (sh - h) // 2 - oy
        canvas.paste(crop, (px, py))
        canvas.save(os.path.join(out_dir, name if name.endswith('.png') else name + '.png')); n += 1
    return n
if __name__ == '__main__':
    root = sys.argv[1]; out = sys.argv[2]
    for pl in glob.glob(os.path.join(root, '**/*.plist'), recursive=True):
        try: print(slice_atlas(pl, os.path.join(out, os.path.relpath(pl, root).split('/')[0] + '__' + os.path.basename(pl)[:-6])), pl)
        except Exception as e: print('skip', pl, e)
