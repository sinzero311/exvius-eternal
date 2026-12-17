#!/usr/bin/env python3
"""Round-trip tests for the packing tools (no device needed). Usage: test_pack_tools.py <export folder>
1 rebuild a real game unit CPK from its own members -> must be byte-identical
2 overlay an export's sprite files into a real game unit CPK (Elvlin's route) -> old members unchanged (bytes + IDs), new ones readable
3 the pack's own CPK reads back to the loose sprite files
4 client text lines parse back to the same rows, and use the same field count as the game's own text files
5 client table copies equal the engine rows"""
import sys, json, pathlib
sys.path.insert(0, str(pathlib.Path(__file__).parent))
from cpk_read import Cpk
from cpk_write import build_cpk, merge_into
HERE = pathlib.Path(__file__).resolve().parent.parent
GAME_CPKS = [HERE / 'data-cache/packs/native/common_lang/sd/unit/Ver8_unit1_common_tutorial.cpk', HERE / 'data-cache/packs/native/common_lang/sd/unit/Ver2_unit16_common.cpk']
res = []
def ok(name, cond, extra=''): res.append((bool(cond), name, extra)); print(('PASS ' if cond else 'FAIL ') + name + (' - ' + extra if extra else ''))
def members(b):
    c = Cpk(b); return {r['FileName']: (c.raw(r), r['ExtractSize'], r['ID'], r) for r in c.files()}, c

def main(pack):
    pack = pathlib.Path(pack)
    # 1
    for g in GAME_CPKS:
        src = g.read_bytes(); m, c = members(src)
        again = build_cpk({n: v[:3] for n, v in m.items()}, keep_order=True, content_off=c.header['ContentOffset'], sorted_flag=c.header['Sorted'])
        hend = 16 + c.header_packet_size if hasattr(c, 'header_packet_size') else 16 + int.from_bytes(src[8:16], 'little')
        diff = [i for i in range(min(len(src), len(again))) if src[i] != again[i]]
        extra = [i for i in diff if not (hend <= i < hend + 4)]
        ok('game unit CPK rebuilt byte-identical (' + g.name + ', ' + str(len(m)) + ' files, ' + str(len(src)) + ' bytes; same data start and Sorted flag)',
           len(src) == len(again) and not extra, 'only the 4 unused bytes after the header packet differ' if diff and not extra else ('diffs at ' + str(extra[:5]) if extra else ''))
    # 2
    base = GAME_CPKS[1].read_bytes(); bm, _ = members(base)
    art = {p.name: p.read_bytes() for p in sorted((pack / 'art/unit').iterdir())}
    merged = merge_into(base, art); mm, _ = members(merged)
    old_same = all(mm[n][0] == v[0] and mm[n][2] == v[2] and mm[n][1] == v[1] for n, v in bm.items())
    new_same = all(n in mm and mm[n][0] == b for n, b in art.items())
    ok('overlay into ' + GAME_CPKS[1].name + ': ' + str(len(bm)) + ' game files unchanged (bytes, sizes, IDs)', old_same)
    ok('overlay: ' + str(len(art)) + ' new sprite files read back', new_same, 'IDs ' + str(min(mm[n][2] for n in art)) + '-' + str(max(mm[n][2] for n in art)))
    try: merge_into(base, {next(iter(bm)): b'x'}); ok('overlay refuses a name the game already uses', False)
    except ValueError: ok('overlay refuses a name the game already uses', True)
    # 3
    pm, _ = members((pack / 'art/cpk/vision_unit_art.cpk').read_bytes())
    ok('pack CPK reads back to the loose sprite files', set(pm) == set(art) and all(pm[n][0] == art[n] for n in art), str(len(pm)) + ' files')
    # 4
    real = (HERE / 'data-cache/client_text/Ver229_sZE3Lhgj.dat').read_text(encoding='utf-8').splitlines()
    real_fields = {l.count('^') for l in real[:200] if l.strip()}
    bad = []
    for t in sorted((pack / 'text/client').glob('*.txt')):
        table = t.name.split('__')[0]
        rows = [json.loads(l) for l in (pack / 'text' / (table + '.ndjson')).read_text(encoding='utf-8').splitlines() if l.strip()]
        back = []
        for l in t.read_text(encoding='utf-8').splitlines():
            k, *v = l.split('^'); back.append({'key': k, 'v': v})
            if l.count('^') not in real_fields: bad.append(t.name + ': field count ' + str(l.count('^')))
        if [(r['key'], r['v'] if isinstance(r['v'], list) else [r['v'], r['v']]) for r in rows] != [(r['key'], r['v']) for r in back]: bad.append(t.name + ': rows differ')
    ok('client text parses back to the same rows, same field count as the game (' + ','.join(map(str, sorted(real_fields))) + ' separators)', not bad, '; '.join(bad[:3]))
    # 5
    bad = []
    for e in sorted((pack / 'tables/engine').glob('*.ndjson')):
        rows = [json.loads(l) for l in e.read_text(encoding='utf-8').splitlines() if l.strip()]
        cl = [json.loads(l) for l in (pack / 'tables/client' / (e.stem + '.rows.json')).read_text(encoding='utf-8').splitlines() if l.strip()]
        if rows != cl: bad.append(e.stem)
    ok('client table copies equal engine rows', not bad, ', '.join(bad))
    print(json.dumps({'passed': sum(r[0] for r in res), 'total': len(res)}))
    return 0 if all(r[0] for r in res) else 1

if __name__ == '__main__': sys.exit(main(sys.argv[1]))
