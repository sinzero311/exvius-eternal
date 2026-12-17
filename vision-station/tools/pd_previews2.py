#!/usr/bin/env python3
"""Preview sheets for the shipping Vision Pack (Lion-O, Steamboat Mickey, Pooh Bear, Popeye), from /tmp/pd_prev2 shots. Next free vf-preview numbers 109-149, never overwrites."""
import os, zipfile, io
from PIL import Image, ImageDraw
VF='/workspace/vision-forge'; P=VF+'/previews'; S='/tmp/pd_prev2'
Z=zipfile.ZipFile(VF+'/exports/20261215-221757-777000227.zip')
nums=iter(i for i in range(109,150) if not os.path.exists('%s/vf-preview-%d.png'%(P,i)))
def save(im,label):
    i=next(nums); im.save('%s/vf-preview-%d.png'%(P,i)); print(i,label)
def fit(im,h): im=im.convert('RGBA'); return im.resize((max(1,int(im.width*h/im.height)),h),Image.LANCZOS)
def row(ims,h=900,title=''):
    ims=[fit(i,h) for i in ims]; W=sum(i.width for i in ims)+20*(len(ims)+1); out=Image.new('RGB',(W,h+60),(24,34,64)); x=20
    for i in ims: out.paste(i,(x,40),i); x+=i.width+20
    ImageDraw.Draw(out).text((20,12),title,fill=(255,255,255)); return out
for no,name,ban in [(2,'Lion-O','7770002'),(3,'Steamboat Mickey','7770003'),(4,'Pooh Bear','7770004'),(5,'Popeye','7770005')]:
    o=lambda t: Image.open('%s/%d-%s.png'%(S,no,t))
    save(row([o('look'),o('awakened'),o('battle')],title=name+': Look tab (6-pose split) | NV / NVA awakened look | battle preview  (shipping pack build)'),name+' poses')
    b=[Image.open(io.BytesIO(Z.read('vision-pack/native/en/sd/static_banner/gacha/%s/vision_banner_%s.png'%(k,ban)))) for k in ('main','sub')]
    save(row([o('stats'),o('skills'),o('skills2'),o('trust')],title=name+': stats | skills | skills (scrolled) | trust items'),name+' unit page')
    if no==2: save(row(b,h=300,title=name+': summon banner %s (detail | list)'%ban),name+' banner')
