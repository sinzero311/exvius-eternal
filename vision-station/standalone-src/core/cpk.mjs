// Port of tools/cpk_write.py build_cpk (+ cpk_read.unmask): byte-identical game-style CPK. Vision Maker core.
const te = new TextEncoder();
export function unmask(b) { const out = new Uint8Array(b.length); let m = 0x655f; for (let i = 0; i < b.length; i++) { out[i] = b[i] ^ (m & 0xff); m = Math.imul(m, 0x4115) >>> 0; } return out; }
const SIZES = { 0: 1, 1: 1, 2: 2, 3: 2, 4: 4, 5: 4, 6: 8, 7: 8, 8: 4, 9: 8, 10: 4, 11: 8 };
const ZERO = 0x10, CONST = 0x30, ROW = 0x50;
class Buf { constructor() { this.a = []; this.n = 0; } push(u8) { this.a.push(u8); this.n += u8.length; } byte(x) { this.push(Uint8Array.of(x)); }
  bytes() { const o = new Uint8Array(this.n); let p = 0; for (const x of this.a) { o.set(x, p); p += x.length; } return o; } get length() { return this.n; } }
function be(typ, v) { const b = new DataView(new ArrayBuffer(SIZES[typ]));
  switch (typ) { case 0: b.setUint8(0, v); break; case 1: b.setInt8(0, v); break; case 2: b.setUint16(0, v); break; case 3: b.setInt16(0, v); break; case 4: b.setUint32(0, v); break; case 5: b.setInt32(0, v); break;
    case 6: b.setBigUint64(0, BigInt(v)); break; case 7: b.setBigInt64(0, BigInt(v)); break; case 8: b.setFloat32(0, v); break; case 9: b.setFloat64(0, v); break; default: throw new Error('type ' + typ); }
  return new Uint8Array(b.buffer); }
const u32be = v => { const b = new DataView(new ArrayBuffer(4)); b.setUint32(0, v); return new Uint8Array(b.buffer); };
const u16be = v => { const b = new DataView(new ArrayBuffer(2)); b.setUint16(0, v); return new Uint8Array(b.buffer); };
export function utfBuild(name, cols, rows, mask = true) {
  const strings = new Buf(); strings.push(te.encode('<NULL>\0')); const spos = new Map([['<NULL>', 0]]);
  const s = v => { if (!spos.has(v)) { spos.set(v, strings.length); strings.push(te.encode(v + '\0')); } return spos.get(v); };
  s(name); const data = new Buf();
  const enc = (typ, v) => { if (typ <= 9) return be(typ, v); if (typ === 10) return u32be(s(v)); if (typ === 11) { const o = data.length; data.push(v); const r = new Uint8Array(8); r.set(u32be(o)); r.set(u32be(v.length), 4); return r; } throw new Error(typ); };
  const schema = new Buf();
  for (const [nm, st, typ, cst] of cols) { schema.byte(st | typ); schema.push(u32be(s(nm))); if (st === CONST) schema.push(enc(typ, cst)); }
  const rowlen = cols.reduce((a, [, st, t]) => a + (st === ROW ? SIZES[t] : 0), 0);
  const body = new Buf(); for (const r of rows) for (const [nm, st, typ] of cols) if (st === ROW) body.push(enc(typ, r[nm]));
  const rowsOff = 24 + schema.length, strOff = rowsOff + body.length;
  while ((strOff + strings.length) % 8) strings.byte(0);
  const dataOff = strOff + strings.length;
  const t = new Buf(); t.push(u16be(0)); t.push(u16be(rowsOff)); t.push(u32be(strOff)); t.push(u32be(dataOff)); t.push(u32be(spos.get(name))); t.push(u16be(cols.length)); t.push(u16be(rowlen)); t.push(u32be(rows.length));
  t.push(schema.bytes()); t.push(body.bytes()); t.push(strings.bytes()); t.push(data.bytes()); while (t.length % 8) t.byte(0);
  const out = new Buf(); out.push(te.encode('@UTF')); out.push(u32be(t.length)); out.push(t.bytes());
  return mask ? unmask(out.bytes()) : out.bytes();
}
const R = (n, t) => [n, ROW, t, null], Z = (n, t) => [n, ZERO, t, null];
const HEADER_COLS = [R('UpdateDateTime', 6), Z('FileSize', 6), R('ContentOffset', 6), R('ContentSize', 6), R('TocOffset', 6), R('TocSize', 6), Z('TocCrc', 4), Z('HtocOffset', 6), Z('HtocSize', 6),
  Z('EtocOffset', 6), Z('EtocSize', 6), Z('ItocOffset', 6), Z('ItocSize', 6), Z('ItocCrc', 4), Z('GtocOffset', 6), Z('GtocSize', 6), Z('GtocCrc', 4), Z('HgtocOffset', 6), Z('HgtocSize', 6),
  R('EnabledPackedSize', 6), R('EnabledDataSize', 6), Z('TotalDataSize', 6), Z('Tocs', 4), R('Files', 4), R('Groups', 4), R('Attrs', 4), Z('TotalFiles', 4), Z('Directories', 4),
  Z('Updates', 4), R('Version', 2), R('Revision', 2), R('Align', 2), R('Sorted', 2), R('EnableFileName', 2), Z('EID', 2), R('CpkMode', 4), R('Tvers', 10), Z('Comment', 10),
  R('Codec', 4), R('DpkItoc', 4), R('EnableTocCrc', 2), R('EnableFileCrc', 2), R('CrcMode', 4), R('CrcTable', 11)];
const TOC_COLS = [['DirName', CONST, 10, ''], R('FileName', 10), R('FileSize', 4), R('ExtractSize', 4), R('FileOffset', 6), R('ID', 4), ['UserString', CONST, 10, '<NULL>']];
const align = (n, a) => Math.ceil(n / a) * a;
const cmp = (a, b) => (a < b ? -1 : a > b ? 1 : 0);
const le = (v, n) => { const b = new DataView(new ArrayBuffer(n)); if (n === 4) b.setUint32(0, v, true); else b.setBigUint64(0, BigInt(v), true); return new Uint8Array(b.buffer); };
// files: Map or [[name, bytes]] ; same as build_cpk(files) with defaults (name order, ids 0.., Sorted 0)
export function buildCpk(files, alignTo = 8, tvers = 'CPKMC2.49.30, DLL3.24.00') {
  const m = new Map(files instanceof Map ? files : files); const names = [...m.keys()].sort(cmp);
  const ent = new Map(names.map((n, i) => [n, [m.get(n), m.get(n).length, i]]));
  const tocOff = 0x800;
  const tocBytes = offs => { const rows = names.map((n, i) => ({ FileName: n, FileSize: ent.get(n)[0].length, ExtractSize: ent.get(n)[1], FileOffset: offs[i], ID: ent.get(n)[2] }));
    const t = utfBuild('CpkTocInfo', TOC_COLS, rows); const o = new Buf(); o.push(te.encode('TOC ')); o.push(le(0, 4)); o.push(le(t.length, 8)); o.push(t); return o.bytes(); };
  const probe = tocBytes(names.map(() => 0)); const contentOff = align(tocOff + probe.length, 0x800);
  const order = [...names].sort((a, b) => ent.get(a)[2] - ent.get(b)[2]), at = new Map(); let pos = contentOff;
  for (const n of order) { at.set(n, pos - tocOff); pos = align(pos + ent.get(n)[0].length, alignTo); }
  const toc = tocBytes(names.map(n => at.get(n))); if (toc.length !== probe.length) throw new Error('toc size');
  const packed = names.reduce((a, n) => a + ent.get(n)[0].length, 0), full = names.reduce((a, n) => a + ent.get(n)[1], 0);
  const hdr = { UpdateDateTime: 0, ContentOffset: contentOff, ContentSize: pos - contentOff, TocOffset: tocOff, TocSize: toc.length, EnabledPackedSize: 2 * full, EnabledDataSize: packed + full,
    Files: names.length, Groups: 0, Attrs: 0, Version: 7, Revision: 14, Align: alignTo, Sorted: 0, EnableFileName: 1, CpkMode: 1, Tvers: tvers, Codec: 0, DpkItoc: 0, EnableTocCrc: 0, EnableFileCrc: 0, CrcMode: 0, CrcTable: new Uint8Array(0) };
  const h = utfBuild('CpkHeader', HEADER_COLS, [hdr]);
  let lastEnd = contentOff; for (const n of order) lastEnd = tocOff + at.get(n) + ent.get(n)[0].length;
  const total = Math.max(lastEnd, contentOff), out = new Uint8Array(total);
  out.set(te.encode('CPK ')); out.set(le(h.length, 8), 8); out.set(h, 16);
  if (16 + h.length > tocOff - 6) throw new Error('cpk header too big');
  out.set(te.encode('(c)CRI'), tocOff - 6); out.set(toc, tocOff);
  for (const n of order) out.set(ent.get(n)[0], tocOff + at.get(n));
  return out;
}
// list member names of a CPK we built (for the read-back check)
export function cpkNames(b) {
  const dv = new DataView(b.buffer, b.byteOffset, b.byteLength), tocLen = Number(dv.getBigUint64(0x808, true));
  const t = unmask(b.subarray(0x810, 0x810 + tocLen)); const td = new DataView(t.buffer);
  const tt = t.subarray(8), d = new DataView(tt.buffer, tt.byteOffset); const strOff = d.getUint32(4), rowsOff = d.getUint16(2), ncol = d.getUint16(16), rowlen = d.getUint16(18), nrows = d.getUint32(20);
  const dec = new TextDecoder(), cstr = o => { const s = strOff + o; let e = s; while (tt[e]) e++; return dec.decode(tt.subarray(s, e)); };
  // FileName is the first ROW column (after DirName const) in our layout
  const out = []; for (let r = 0; r < nrows; r++) out.push(cstr(d.getUint32(rowsOff + r * rowlen))); return out;
}
