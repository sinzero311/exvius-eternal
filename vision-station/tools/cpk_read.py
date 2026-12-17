"""Minimal CRI CPK reader (read-only): @UTF tables (plain or masked), TOC, CRILAYLA. Vision Forge, personal use."""
import struct, sys, json

TYPES = {0:'>B',1:'>b',2:'>H',3:'>h',4:'>I',5:'>i',6:'>Q',7:'>q',8:'>f',9:'>d'}

def unmask(b):
    out = bytearray(len(b)); m = 0x655f
    for i, c in enumerate(b):
        out[i] = c ^ (m & 0xff); m = (m * 0x4115) & 0xffffffff
    return bytes(out)

def utf_table(b):
    if b[:4] != b'@UTF':
        b = unmask(b)
        if b[:4] != b'@UTF': raise ValueError('not a @UTF table')
    size = struct.unpack_from('>I', b, 4)[0]
    t = b[8:8 + size]
    rows_off = struct.unpack_from('>H', t, 2)[0]
    str_off, data_off, name_off = struct.unpack_from('>III', t, 4)
    ncol, rowlen, nrows = struct.unpack_from('>HHI', t, 16)
    def cstr(o):
        s = str_off + o; e = t.index(b'\0', s); return t[s:e].decode('utf-8', 'replace')
    def val(typ, pos):
        if typ in TYPES:
            f = TYPES[typ]; return struct.unpack_from(f, t, pos)[0], struct.calcsize(f)
        if typ == 0xA:
            return cstr(struct.unpack_from('>I', t, pos)[0]), 4
        if typ == 0xB:
            o, l = struct.unpack_from('>II', t, pos); return t[data_off + o:data_off + o + l], 8
        raise ValueError('type %x' % typ)
    pos = 24; cols = []
    for _ in range(ncol):
        fl = t[pos]; pos += 1
        nm = cstr(struct.unpack_from('>I', t, pos)[0]); pos += 4
        st, typ = fl & 0xF0, fl & 0x0F; const = None
        if st == 0x30:
            const, n = val(typ, pos); pos += n
        cols.append((nm, st, typ, const))
    rows = []
    for r in range(nrows):
        p = rows_off + r * rowlen; row = {}
        for nm, st, typ, const in cols:
            if st == 0x50:
                v, n = val(typ, p); p += n; row[nm] = v
            elif st == 0x30: row[nm] = const
            else: row[nm] = None
        rows.append(row)
    return rows

def crilayla(src):
    assert src[:8] == b'CRILAYLA'
    usize, hoff = struct.unpack_from('<II', src, 8)
    out = bytearray(usize + 0x100)
    out[:0x100] = src[hoff + 0x10:hoff + 0x110]
    inp = hoff + 0x10 - 1  # last byte of compressed data, read backward
    bitpool = 0; bits_left = 0; idx = inp
    def getbits(n):
        nonlocal bitpool, bits_left, idx
        v = 0
        while n:
            if bits_left == 0:
                bitpool = src[idx]; idx -= 1; bits_left = 8
            take = min(bits_left, n)
            v = (v << take) | ((bitpool >> (bits_left - take)) & ((1 << take) - 1))
            bits_left -= take; n -= take
        return v
    w = usize + 0x100 - 1; end = 0x100
    while w >= end:
        if getbits(1):
            off = getbits(13) + 3; ln = 3
            levels = [2, 3, 5, 8]; lvl = 0
            while True:
                b = levels[min(lvl, 3)]; v = getbits(b); ln += v
                if v != (1 << b) - 1: break
                lvl += 1
            for _ in range(ln):
                out[w] = out[w + off]; w -= 1
                if w < end: break
        else:
            out[w] = getbits(8); w -= 1
    return bytes(out)

class Cpk:
    def __init__(self, data):
        assert data[:4] == b'CPK ', 'not a CPK'
        self.data = data
        sz = struct.unpack_from('<Q', data, 8)[0]
        self.header = utf_table(data[16:16 + sz])[0]
        toc = self.header['TocOffset']; sz = struct.unpack_from('<Q', data, toc + 8)[0]
        self.toc = utf_table(data[toc + 16:toc + 16 + sz])
        self.base = min(toc, self.header.get('ContentOffset') or toc)
    def files(self):
        return self.toc
    def raw(self, row):
        o = self.base + row['FileOffset']; return self.data[o:o + row['FileSize']]
    def extract(self, row):
        b = self.raw(row)
        if b[:8] == b'CRILAYLA': b = crilayla(b)
        return b

if __name__ == '__main__':
    c = Cpk(open(sys.argv[1], 'rb').read())
    print(json.dumps({k: (v if not isinstance(v, bytes) else len(v)) for k, v in c.header.items()}, default=str)[:1500])
    for r in c.toc[:int(sys.argv[2]) if len(sys.argv) > 2 else 40]:
        print(r.get('DirName'), r.get('FileName'), r.get('FileSize'), r.get('ExtractSize'), r.get('UserString'), r.get('ID'))
    print('files', len(c.toc))
