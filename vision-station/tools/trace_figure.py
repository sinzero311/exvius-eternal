#!/usr/bin/env python3
"""Trace (cut out) a figure from a real public-domain image: film frame or ink drawing on paper.
The figure keeps its ORIGINAL pixels; only the background is removed. No drawing, no generation.
How: ink = pixels darker than --ink; ink is thickened by --close px so small outline gaps close; the background is
flood-filled from the crop border through non-ink pixels; what the flood can't reach is the figure; only the piece
touching --seed is kept; the thickening is taken back off. --erase x0,y0,x1,y1 blanks boxes (props touching the figure).
usage: trace_figure.py SRC OUT.png --crop x0,y0,x1,y1 [--poly x,y,...] [--seed x,y] [--ink 90] [--close 2] [--erase ...] [--flip] [--rot deg]
"""
import argparse
from PIL import Image, ImageDraw, ImageFilter, ImageOps
ap = argparse.ArgumentParser(); ap.add_argument('src'); ap.add_argument('out')
ap.add_argument('--crop', required=True); ap.add_argument('--seed'); ap.add_argument('--ink', type=int, default=90)
ap.add_argument('--close', type=int, default=2); ap.add_argument('--erase', action='append', default=[])
ap.add_argument('--flip', action='store_true'); ap.add_argument('--rot', type=float, default=0); ap.add_argument('--gray', action='store_true'); ap.add_argument('--band', type=int, default=0, help='with --poly: the background may only be removed within this many px of the outline (keeps white faces that touch a light wall)'); ap.add_argument('--nofill', action='store_true', help='with --poly: the outline alone is the mask (film frames whose white parts touch a light wall)'); ap.add_argument('--poly', help='x,y,x,y,... outline drawn around the figure: everything outside it is background')
a = ap.parse_args()
box = tuple(int(v) for v in a.crop.split(','))
im = Image.open(a.src).convert('RGB').crop(box); L = im.convert('L')
for e in a.erase:
    x0, y0, x1, y1 = (int(v) for v in e.split(',')); ImageDraw.Draw(L).rectangle([x0 - box[0], y0 - box[1], x1 - box[0], y1 - box[1]], fill=255)
    ImageDraw.Draw(im).rectangle([x0 - box[0], y0 - box[1], x1 - box[0], y1 - box[1]], fill=(255, 255, 255))
if a.poly:
    pts = [int(v) for v in a.poly.split(',')]; pts = [(pts[i] - box[0], pts[i + 1] - box[1]) for i in range(0, len(pts), 2)]
    pm = Image.new('L', im.size, 0); ImageDraw.Draw(pm).polygon(pts, fill=255)
    L = Image.composite(L, Image.new('L', im.size, 255), pm); im = Image.composite(im, Image.new('RGB', im.size, (255, 255, 255)), pm)
ink = L.point(lambda v: 255 if v < a.ink else 0)
k = 2 * a.close + 1
thick = ink.filter(ImageFilter.MaxFilter(k)) if a.close else ink
open_ = thick.point(lambda v: 0 if v else 255)
if a.poly and a.band:   # pixels deeper inside the outline than --band are walls too
    near = pm.point(lambda v: 0 if v else 255).filter(ImageFilter.MaxFilter(2 * a.band + 1))
    open_ = Image.composite(open_, Image.new('L', im.size, 0), near)
m = ImageOps.expand(open_, 2, 255)   # 255 = open, 0 = wall
ImageDraw.floodfill(m, (0, 0), 128, thresh=0)
fig = m.crop((2, 2, m.width - 2, m.height - 2)).point(lambda v: 0 if v == 128 else 255)
if a.seed:
    sx, sy = (int(v) for v in a.seed.split(',')); sx -= box[0]; sy -= box[1]
    f2 = fig.copy(); ImageDraw.floodfill(f2, (sx, sy), 77, thresh=0); fig = f2.point(lambda v: 255 if v == 77 else 0)
if a.close: fig = fig.filter(ImageFilter.MinFilter(k))
if a.nofill and a.poly: fig = pm
for e in a.erase:   # erased boxes are never part of the figure
    x0, y0, x1, y1 = (int(v) for v in e.split(',')); ImageDraw.Draw(fig).rectangle([x0 - box[0], y0 - box[1], x1 - box[0], y1 - box[1]], fill=0)
src = im.convert('L').convert('RGB') if a.gray else im
out = Image.new('RGBA', im.size, (0, 0, 0, 0)); out.paste(src, (0, 0), fig)
bb = out.getbbox(); out = out.crop(bb)
if a.flip: out = ImageOps.mirror(out)
if a.rot: out = out.rotate(a.rot, expand=True, resample=Image.BICUBIC)
out.save(a.out); print(a.out, out.size)
