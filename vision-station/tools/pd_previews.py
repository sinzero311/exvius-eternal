#!/usr/bin/env python3
"""Preview sheets for Steamboat Mickey, Pooh Bear, Popeye: vf-preview-109.. (never overwrites; skips numbers in use, stops at 149)."""
import os, zipfile, io
from PIL import Image, ImageDraw
VF='/workspace/vision-forge'; P=VF+'/previews'; PD=VF+'/pd-units'
Z=zipfile.ZipFile(VF+'/exports/Vision Pack.zip')
nums=iter(i for i in range(109,150) if not os.path.exists('%s/vf-preview-%d.png'%(P,i)))
made=[]
def save(im,label):
    i=next(nums); f='%s/vf-preview-%d.png'%(P,i); im.save(f); made.append((i,label)); print(i,label)
def fit(im,h): im=im.convert('RGBA'); return im.resize((max(1,int(im.width*h/im.height)),h),Image.LANCZOS)
def row(ims,h=420,bg=(24,34,64),title=''):
    ims=[fit(i,h) for i in ims]; W=sum(i.width for i in ims)+20*(len(ims)+1); out=Image.new('RGB',(W,h+60),bg); x=20
    for i in ims: out.paste(i,(x,40),i); x+=i.width+20
    ImageDraw.Draw(out).text((20,12),title,fill=(255,255,255)); return out
def first(k,names):
    for n in names:
        for e in ('png','jpg'):
            f='%s/%s/art/%s.%s'%(PD,k,n,e)
            if os.path.exists(f): return Image.open(f)
U=[('mickey','Steamboat Mickey',3,'7770003','mickey/ref/sw_96.jpg','01-mickey-split'),('pooh','Pooh Bear',4,'7770004','pooh/ref/ref_pooh_crop.png','04-pooh-split'),('popeye','Popeye',5,'7770005','popeye/ref/ref_popeye_punch.png','07-popeye-split')]
for k,name,no,ban,ref,split in U:
    save(row([Image.open(PD+'/'+ref), first(k,['sprite']), first(k,['summon','sprite'])],title=name+': public-domain source (left) | Step-1 sprite | summon picture'),name+' source vs sprite')
    sp=Image.open('/tmp/pd_ui/%s.png'%split).crop((40,225,540,640)); aw=Image.open('/tmp/pd_ui/%s.png'%split.replace('split','awakened').replace('01-','03-').replace('04-','06-').replace('07-','09-')).crop((40,640,600,880))
    bt=Image.open('/tmp/pd_prev/%d-battle.png'%no)
    save(row([sp,aw,bt],h=520,title=name+': 6-pose split (Ready, Attack, Cast, Hurt, KO, Victory) | NV / NVA awakened look | battle preview'),name+' poses')
    b1=Image.open(io.BytesIO(Z.read('vision-pack/native/en/sd/static_banner/gacha/main/vision_banner_%s.png'%ban))); b2=Image.open(io.BytesIO(Z.read('vision-pack/native/en/sd/static_banner/gacha/sub/vision_banner_%s.png'%ban)))
    save(row([b1,b2],h=300,title=name+': summon banner %s (detail 640x392 | list 640x160)'%ban),name+' banner')
    save(row([Image.open('/tmp/pd_prev/%d-%s.png'%(no,t)) for t in ('stats','skills','skills2')],h=900,title=name+': unit page, stats and skills (from the shipping pack build)'),name+' unit page')
print(made)
