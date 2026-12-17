"""Which real abilities a Vision unit can show in battle (learned + reachable through enhance/unlock/multi-cast references).
Reference positions (effect type, param index) are whitelisted from the r53 data; plain numbers in other positions are NOT ids."""
import json, re
M='/workspace/vision-forge/data-cache/tables/static/mst_decoded/'
REF_POS = {('130',0),('157',0),('103',0),('1014',0),('100',0),('100',1),('132',0),('132',5),('136',0),('10007',0),('73',0),('73',1),('73',2),
           ('56',0),('1026',0),('1026',1),('1026',2),('168',2),('168',4),('71',0),('49',2),('50',2),('66',0),('1023',10)} | {('102',i) for i in range(1,12)}
def nd(p): return [json.loads(l) for l in open(p, encoding='utf-8') if l.strip()]
_RAB = None
def real_abilities():
    global _RAB
    if _RAB is None: _RAB = {r['Ga5V42LZ']: r for r in nd(M+'F_ABILITY_MST.ndjson')}
    return _RAB
def ref_slots(row, known):
    """[(part index, type, token index within part split on , & :, id)] for whitelisted ability references."""
    out = []
    types = (row.get('2kq0BpnD') or '').split('@'); params = (row.get('Ha9G5sCS') or '').split('@')
    for pi, (ty, pa) in enumerate(zip(types, params)):
        toks = re.split(r'[,&:]', pa)
        for ti, t in enumerate(toks):
            if (ty, ti) in REF_POS and t in known and len(t) >= 6: out.append((pi, ty, ti, t))
    return out
def remap_row(row, mp, known):
    """Replace whitelisted reference tokens found in mp (old id -> new id). Returns (new row, count)."""
    types = (row.get('2kq0BpnD') or '').split('@'); params = (row.get('Ha9G5sCS') or '').split('@'); n = 0
    newp = []
    for ty, pa in zip(types, params):
        parts = re.split(r'([,&:])', pa); ti = 0; res = []
        for p in parts:
            if p in (',', '&', ':'): res.append(p); continue
            if (ty, ti) in REF_POS and p in mp and len(p) >= 6: res.append(mp[p]); n += 1
            else: res.append(p)
            ti += 1
        newp.append(''.join(res))
    newp += params[len(types):]
    if n: row = dict(row); row['Ha9G5sCS'] = '@'.join(newp)
    return row, n
def closure(start, pack_rows):
    RAB = real_abilities(); known = set(RAB) | set(pack_rows); seen = set(); todo = list(start); found = set()
    while todo:
        i = todo.pop()
        if i in seen: continue
        seen.add(i); row = pack_rows.get(i) or RAB.get(i)
        if not row: continue
        if i in RAB and i not in pack_rows: found.add(i)
        for _, _, _, t in ref_slots(row, known): todo.append(t)
    return found
