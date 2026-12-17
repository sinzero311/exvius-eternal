"""Map F_UNIT_MST tokens -> UnitMst field names, from libgame.so (read only):
readParam strcmp chain -> handler -> store offset in UnitMst; UnitMst::getX getters -> offset."""
import re, json, sys
sys.path.insert(0, '/workspace/vision-forge/tools')
from disasm_readparam import disasm, ds, syms
def fn(name):
    for s in ds.iter_symbols():
        if s.name == name: return disasm(s['st_value'], s['st_size'])
def parse(lines):
    out = []
    for l in lines:
        m = re.match(r'([0-9a-f]+): (\S+) ?(.*?)(?: ; (.*))?$', l)
        out.append((int(m.group(1), 16), m.group(2), m.group(3), m.group(4) or ''))
    return out
# getters: offset read
getters = {}
for s in ds.iter_symbols():
    m = re.match(r'_ZNK?7UnitMst(\d+)((?:get|is|can)\w+)', s.name)
    if not m or not s['st_size'] or s['st_size'] > 64: continue
    nm = m.group(2)[:int(m.group(1))]
    for a, mn, op, note in parse(disasm(s['st_value'], s['st_size'])):
        mm = re.match(r'ldr\w*|add', mn)
        if mm and 'x0' in op.split(',')[1] if ',' in op else False:
            o = re.search(r'#(0x[0-9a-f]+|\d+)', op)
            getters.setdefault(int(o.group(1), 0) if o else 0, []).append((nm, mn))
            break
ins = parse(fn('_ZN15UnitMstResponse9readParamEiiPKcS1_b'))
idx = {a: i for i, (a, _, _, _) in enumerate(ins)}
pairs = []; tok = None
for a, mn, op, note in ins:
    if mn == 'add' and note.startswith("'"): tok = note.strip("'")
    if mn == 'cbz' and tok and op.startswith('w0'): pairs.append((tok, int(op.split('#')[1], 16))); tok = None
names = json.load(open('/workspace/vision-forge/research/F_UNIT_MST_fields.json'))
res = {}
for t, tgt in pairs:
    i = idx[tgt]; calls = []; offs = []
    for a, mn, op, note in ins[i:i + 60]:
        if mn == 'bl' and note: calls.append(note)
        if re.match(r'st(r|rb|rh|ur|urb|urh)$', mn) and 'sp' not in op and 'x29' not in op:
            o = re.search(r'\[x\d+(?:, #(0x[0-9a-f]+|\d+))?\]', op)
            if o: offs.append((mn, int(o.group(1), 0) if o.group(1) else 0))
        if mn in ('b', 'ret', 'b.al'): break
    setters = [re.sub(r'^_ZN7UnitMst\d+', '', c) for c in calls if c.startswith('_ZN7UnitMst') and 'C1' not in c]
    guess = []
    for mn, o in offs:
        for g in getters.get(o, []): guess.append(g[0])
    res[t] = {'known': names.get(t), 'setters': setters, 'stores': offs, 'getters': sorted(set(guess))}
json.dump(res, open('/workspace/vision-forge/research/F_UNIT_MST_readparam_map.json', 'w'), indent=1)
for t, v in res.items(): print(t, v['known'], v['setters'][:2], v['stores'][:3], v['getters'])
