import zipfile, json, sys
S=sys.argv[1]
a=zipfile.ZipFile('exports/Vision Pack.zip'); b=zipfile.ZipFile('exports/%s-combined.zip'%S)
na=[i.filename for i in a.infolist()]; nb=[i.filename for i in b.infolist()]
print('same entry list and order:', na==nb, len(na))
print('entries with different bytes:', [n for n in na if a.read(n)!=b.read(n)])
print('metadata same (date/compress):', all((x.date_time,x.compress_type)==(y.date_time,y.compress_type) for x,y in zip(a.infolist(),b.infolist())))
ma=json.loads(a.read('vision-pack/manifest.json')); mb=json.loads(b.read('vision-pack/manifest.json'))
print('new min_loader:', mb.get('min_loader'), type(mb.get('min_loader')).__name__)
mb2=dict(mb); mb2.pop('min_loader',None); print('manifest identical apart from min_loader:', mb2==ma)
ta=a.read('vision-pack/manifest.json').decode(); tb=b.read('vision-pack/manifest.json').decode()
print('manifest text differs only by inserted line:', tb.replace(' "min_loader": 14,\n','',1)==ta)
