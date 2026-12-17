"""Minimal CRI CPK writer (uncompressed, filename TOC), mirroring the layout of the game's own unit CPKs
(e.g. Ver8_unit1_common_tutorial.cpk: CpkHeader + CpkTocInfo @UTF tables, XOR-masked, TOC at 0x800,
Align 8, EnableFileName 1, but Sorted 0: Elvlin fill_content_from_memorial.global_cpk_header found the Global client hides members of a writer-sorted CPK marked Sorted=1, CpkMode 1, Version 7 / Revision 14). Vision Forge, personal use."""
import struct, sys, os
sys.path.insert(0, os.path.dirname(__file__))
from cpk_read import unmask  # XOR mask is symmetric

SIZES = {0: 1, 1: 1, 2: 2, 3: 2, 4: 4, 5: 4, 6: 8, 7: 8, 8: 4, 9: 8, 10: 4, 11: 8}
FMT = {0: '>B', 1: '>b', 2: '>H', 3: '>h', 4: '>I', 5: '>i', 6: '>Q', 7: '>q', 8: '>f', 9: '>d'}
ZERO, CONST, ROW = 0x10, 0x30, 0x50

def utf_build(name, cols, rows, mask=True):
    """cols: [(name, storage, type, const)]; rows: list of dicts."""
    strings = bytearray(b'<NULL>\0'); spos = {'<NULL>': 0}
    def s(v):
        if v not in spos: spos[v] = len(strings); strings.extend(v.encode('utf-8') + b'\0')
        return spos[v]
    s(name)
    data = bytearray()
    def enc(typ, v):
        if typ in FMT: return struct.pack(FMT[typ], v)
        if typ == 10: return struct.pack('>I', s(v))
        if typ == 11:
            o = len(data); data.extend(v); return struct.pack('>II', o, len(v))
        raise ValueError(typ)
    schema = bytearray()
    for nm, st, typ, const in cols:
        schema.append(st | typ); schema += struct.pack('>I', s(nm))
        if st == CONST: schema += enc(typ, const)
    rowlen = sum(SIZES[t] for _, st, t, _ in cols if st == ROW)
    body = bytearray()
    for r in rows:
        for nm, st, typ, _ in cols:
            if st == ROW: body += enc(typ, r[nm])
    rows_off = 24 + len(schema)
    str_off = rows_off + len(body)
    while (str_off + len(strings)) % 8: strings.append(0)  # game tables start the data block on an 8-byte boundary
    data_off = str_off + len(strings)
    t = bytearray(struct.pack('>HHIIIHHI', 0, rows_off - 0, str_off, data_off, spos[name], len(cols), rowlen, len(rows)))
    # header layout: u16 version/encoding(0), u16 rows offset, u32 strings, u32 data, u32 table name, u16 cols, u16 row len, u32 rows
    t = bytearray(struct.pack('>H', 0) + struct.pack('>H', rows_off) + struct.pack('>III', str_off, data_off, spos[name]) +
                  struct.pack('>HHI', len(cols), rowlen, len(rows)))
    t += schema + body + strings + data
    while len(t) % 8: t.append(0)
    out = b'@UTF' + struct.pack('>I', len(t)) + bytes(t)
    return unmask(out) if mask else out

HEADER_COLS = [  # (name, storage, type, const) -- the game's CpkHeader column set and types
    ('UpdateDateTime', ROW, 6, None), ('FileSize', ZERO, 6, None), ('ContentOffset', ROW, 6, None), ('ContentSize', ROW, 6, None),
    ('TocOffset', ROW, 6, None), ('TocSize', ROW, 6, None), ('TocCrc', ZERO, 4, None), ('HtocOffset', ZERO, 6, None), ('HtocSize', ZERO, 6, None),
    ('EtocOffset', ZERO, 6, None), ('EtocSize', ZERO, 6, None), ('ItocOffset', ZERO, 6, None), ('ItocSize', ZERO, 6, None), ('ItocCrc', ZERO, 4, None),
    ('GtocOffset', ZERO, 6, None), ('GtocSize', ZERO, 6, None), ('GtocCrc', ZERO, 4, None), ('HgtocOffset', ZERO, 6, None), ('HgtocSize', ZERO, 6, None),
    ('EnabledPackedSize', ROW, 6, None), ('EnabledDataSize', ROW, 6, None), ('TotalDataSize', ZERO, 6, None), ('Tocs', ZERO, 4, None),
    ('Files', ROW, 4, None), ('Groups', ROW, 4, None), ('Attrs', ROW, 4, None), ('TotalFiles', ZERO, 4, None), ('Directories', ZERO, 4, None),
    ('Updates', ZERO, 4, None), ('Version', ROW, 2, None), ('Revision', ROW, 2, None), ('Align', ROW, 2, None), ('Sorted', ROW, 2, None),
    ('EnableFileName', ROW, 2, None), ('EID', ZERO, 2, None), ('CpkMode', ROW, 4, None), ('Tvers', ROW, 10, None), ('Comment', ZERO, 10, None),
    ('Codec', ROW, 4, None), ('DpkItoc', ROW, 4, None), ('EnableTocCrc', ROW, 2, None), ('EnableFileCrc', ROW, 2, None), ('CrcMode', ROW, 4, None),
    ('CrcTable', ROW, 11, None)]
TOC_COLS = [('DirName', CONST, 10, ''), ('FileName', ROW, 10, None), ('FileSize', ROW, 4, None), ('ExtractSize', ROW, 4, None),
            ('FileOffset', ROW, 6, None), ('ID', ROW, 4, None), ('UserString', CONST, 10, '<NULL>')]

def align(n, a): return (n + a - 1) // a * a

def build_cpk(files, align_to=8, tvers='CPKMC2.49.30, DLL3.24.00', keep_order=False, content_off=None, sorted_flag=0):
    """files: {name: bytes} or {name: (raw_bytes, extract_size, id)} (raw may be CRILAYLA-packed, as in game CPKs).
    TOC and data in name order (or the given order with keep_order=True, used when merging into a game CPK)."""
    names = list(files) if keep_order else sorted(files)
    ent = {}
    used = {v[2] for v in files.values() if isinstance(v, tuple)}
    nid = (max(used) + 1) if used else 0
    for n in names:
        v = files[n]
        if isinstance(v, tuple): ent[n] = v
        else:
            while nid in used: nid += 1
            ent[n] = (v, len(v), nid); used.add(nid)
    toc_off = 0x800
    def toc_bytes(offs):
        rows = [{'FileName': n, 'FileSize': len(ent[n][0]), 'ExtractSize': ent[n][1], 'FileOffset': offs[i], 'ID': ent[n][2]} for i, n in enumerate(names)]
        t = utf_build('CpkTocInfo', TOC_COLS, rows)
        return b'TOC ' + struct.pack('<I', 0) + struct.pack('<Q', len(t)) + t
    probe = toc_bytes([0] * len(names))  # fixed-width rows: size does not depend on offsets
    # CRI's packer pads between TOC and data by a rule we have not pinned down; 2048 alignment is a valid layout.
    # content_off / sorted_flag let the test rebuild a game CPK exactly to prove every other byte matches.
    content_off = content_off or align(toc_off + len(probe), 0x800)
    # game CPKs list the TOC by name but lay the data out in ID order
    data_order = sorted(names, key=lambda n: ent[n][2]); at, pos = {}, content_off
    for n in data_order:
        at[n] = pos - toc_off; pos = align(pos + len(ent[n][0]), align_to)
    offs = [at[n] for n in names]
    toc = toc_bytes(offs)
    assert len(toc) == len(probe)
    packed = sum(len(ent[n][0]) for n in names); full = sum(ent[n][1] for n in names)
    # game CPKs: EnabledPackedSize = 2*sum(ExtractSize), EnabledDataSize = sum(FileSize)+sum(ExtractSize)
    hdr_row = {'UpdateDateTime': 0, 'ContentOffset': content_off, 'ContentSize': pos - content_off, 'TocOffset': toc_off, 'TocSize': len(toc),
               'EnabledPackedSize': 2 * full, 'EnabledDataSize': packed + full, 'Files': len(names), 'Groups': 0, 'Attrs': 0,
               'Version': 7, 'Revision': 14, 'Align': align_to, 'Sorted': sorted_flag, 'EnableFileName': 1, 'CpkMode': 1, 'Tvers': tvers,
               'Codec': 0, 'DpkItoc': 0, 'EnableTocCrc': 0, 'EnableFileCrc': 0, 'CrcMode': 0, 'CrcTable': b''}
    h = utf_build('CpkHeader', HEADER_COLS, [hdr_row])
    out = bytearray(b'CPK ' + struct.pack('<I', 0) + struct.pack('<Q', len(h)) + h)
    # Game CPKs carry 4 more bytes right after the header packet (file-specific, not a plain CRC32; outside every table,
    # readers skip them). We leave them zero.
    assert len(out) <= toc_off - 6
    out += b'\0' * (toc_off - 6 - len(out)) + b'(c)CRI'
    out += toc
    out += b'\0' * (content_off - len(out))
    for k, n in enumerate(data_order):
        assert len(out) == toc_off + at[n]
        out += ent[n][0]
        if k < len(data_order) - 1: out += b'\0' * (align(len(out), align_to) - len(out))  # game CPKs end right after the last file
    return bytes(out)

def merge_into(base_bytes, new_files):
    """Overlay copy of a game CPK with extra members: every existing member keeps its raw bytes, sizes and CRI ID
    (the same rule Elvlin's restore_jp_art.py checks); new members get the next IDs. Refuses name clashes."""
    from cpk_read import Cpk
    c = Cpk(base_bytes); files = {}
    for r in c.files():
        if r.get('DirName'): raise ValueError('base CPK uses directories; not supported')
        files[r['FileName']] = (c.raw(r), r['ExtractSize'], r['ID'])
    clash = sorted(set(files) & set(new_files))
    if clash: raise ValueError('names already in the base CPK: ' + ', '.join(clash[:5]))
    nid = max(v[2] for v in files.values()) + 1 if files else 0
    for n in sorted(new_files):
        files[n] = (new_files[n], len(new_files[n]), nid); nid += 1
    return build_cpk(files, keep_order=True)

if __name__ == '__main__':
    src, dst = sys.argv[1], sys.argv[2]
    files = {f: open(os.path.join(src, f), 'rb').read() for f in sorted(os.listdir(src)) if os.path.isfile(os.path.join(src, f))}
    open(dst, 'wb').write(build_cpk(files)); print(dst, len(files), 'files')
