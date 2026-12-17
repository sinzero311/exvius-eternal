#!/usr/bin/env python3
"""Inventory of every Vision unit's learned skills (Vision Forge, personal use). usage: ldod_inventory.py <pack.zip> [--json out]"""
import json, sys, zipfile, collections
M='/workspace/vision-forge/data-cache/tables/static/mst_decoded/'; T='/workspace/vision-forge/data-cache/tables/static/text_decoded/'
def nd(p): return [json.loads(l) for l in open(p, encoding='utf-8') if l.strip()]
def ndt(t): return [json.loads(l) for l in t.splitlines() if l.strip()]
z=zipfile.ZipFile(sys.argv[1]); pre='vision-pack/'
P=lambda r: z.read(pre+r).decode('utf-8') if pre+r in z.namelist() else ''
PU=ndt(P('tables/engine/F_UNIT_MST.ndjson'))
PAB={r['Ga5V42LZ']:r for r in ndt(P('tables/engine/F_ABILITY_MST.ndjson'))}
pm=ndt(P('tables/engine/F_MAGIC_MST.ndjson')); MK=list(pm[0].keys())[0] if pm else None
PMG={r[MK]:r for r in pm}
PN={r['key']:r['v'][0] for r in ndt(P('text/F_TEXT_ABILITY_NAME.ndjson'))}
PN.update({r['key']:r['v'][0] for r in ndt(P('text/F_TEXT_MAGIC_NAME.ndjson'))})
RAB={r['Ga5V42LZ']:r for r in nd(M+'F_ABILITY_MST.ndjson')}
rm=nd(M+'F_MAGIC_MST.ndjson'); RMK=list(rm[0].keys())[0]; RMG={r[RMK]:r for r in rm}
RN={r['key']:r['v'][0] for r in nd(T+'F_TEXT_ABILITY_NAME.ndjson')}
RN.update({r['key']:r['v'][0] for r in nd(T+'F_TEXT_MAGIC_NAME.ndjson')})
realnames=collections.defaultdict(set)
for k,v in RN.items():
    if v: realnames[v.strip().lower()].add(k)
ACQ=ndt(P('tables/engine/F_UNIT_SERIES_LV_ACQUIRE_MST.ndjson'))
out={}
for u in PU:
    uid=u['3HriTp6B']; ser=u['woghJa61']; nvt=u['5Mgpv8hJ']
    rows=[r for r in ACQ if r['woghJa61']==ser]
    lst=[]
    for r in rows:
        for s in r['1Zsh27mS'].split(','):
            if not s: continue
            kind='ability' if (s in PAB or s in RAB) else 'magic'
            key=('MST_ABILITY_NAME_' if kind=='ability' else 'MST_MAGIC_NAME_')+s
            src='pack' if (s in PAB or s in PMG) else 'real'
            nm=PN.get(key) if src=='pack' else RN.get(key)
            row=PAB.get(s) or RAB.get(s) or PMG.get(s) or RMG.get(s) or {}
            hit=[k for k in realnames.get((nm or '').strip().lower(),()) if '_77' not in k]
            lst.append(dict(id=s,kind=kind,src=src,name=nm,real_name_match=bool(hit),lv=r.get('7wV3QZ80'),nvt=r.get('5Mgpv8hJ'),exlv=r.get('f8vk4JrD'),passive=row.get('52KBR9qV'),cost=row.get('Isb1GDe2')))
    out[uid]=dict(name=u['G4L0YIB2'],series=ser,nvtype=nvt,skills=lst)
if '--json' in sys.argv: json.dump(out,open(sys.argv[sys.argv.index('--json')+1],'w'),indent=1)
seen=set()
for uid,o in out.items():
    if o['series'] in seen: continue
    seen.add(o['series'])
    print('##',uid,o['name'],'skills',len(o['skills']))
    for s in o['skills']: print('  ',s['id'],s['src'],s['kind'],'nvt'+str(s['nvt']),'ex'+str(s['exlv']),'lv'+str(s['lv']),'T'+str(s['passive']),'*COPY*' if s['real_name_match'] else '',s['name'])
