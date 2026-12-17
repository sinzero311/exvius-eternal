p='/workspace/vision-forge/combined/merge_packs.py'; s=open(p).read()
old="    man = {'schema': base['schema'], 'kind': 'combined', 'made_by': 'sinzero311',"
assert s.count(old)==1
s=s.replace(old,"    # min_loader 14: boss/event/switch content needs loader u14 (Re:BORN's v14+ loader refuses a pack asking for a newer loader before any change; no field = installs)\n    man = {'schema': base['schema'], 'kind': 'combined', 'min_loader': 14, 'made_by': 'sinzero311',")
open(p,'w').write(s)
