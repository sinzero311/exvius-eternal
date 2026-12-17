// Zip read/write for packs (Vision Maker core). Inflate/deflate come from the platform (env).
const te = new TextEncoder();
let CRC;
export function crc32(b) { if (!CRC) { CRC = new Uint32Array(256); for (let n = 0; n < 256; n++) { let c = n; for (let k = 0; k < 8; k++) c = c & 1 ? 0xEDB88320 ^ (c >>> 1) : c >>> 1; CRC[n] = c >>> 0; } }
  let c = 0xFFFFFFFF; for (let i = 0; i < b.length; i++) c = CRC[(c ^ b[i]) & 0xFF] ^ (c >>> 8); return (c ^ 0xFFFFFFFF) >>> 0; }
// returns Map name -> Uint8Array (files only, in central-directory order)
export async function readZip(u8, env) {
  const dv = new DataView(u8.buffer, u8.byteOffset, u8.byteLength); let e = u8.length - 22;
  while (e >= 0 && dv.getUint32(e, true) !== 0x06054b50) e--; if (e < 0) throw new Error('That file is not a zip file.');
  let n = dv.getUint16(e + 10, true), off = dv.getUint32(e + 16, true); const out = new Map(), dec = new TextDecoder();
  for (let k = 0; k < n; k++) {
    if (dv.getUint32(off, true) !== 0x02014b50) throw new Error('broken zip');
    const method = dv.getUint16(off + 10, true), csize = dv.getUint32(off + 20, true), nlen = dv.getUint16(off + 28, true), xlen = dv.getUint16(off + 30, true), clen = dv.getUint16(off + 32, true), lho = dv.getUint32(off + 42, true);
    const name = dec.decode(u8.subarray(off + 46, off + 46 + nlen)); off += 46 + nlen + xlen + clen;
    if (name.endsWith('/')) continue;
    const ds = lho + 30 + dv.getUint16(lho + 26, true) + dv.getUint16(lho + 28, true), raw = u8.subarray(ds, ds + csize);
    out.set(name, method === 0 ? raw.slice() : method === 8 ? await env.inflateRaw(raw) : (() => { throw new Error('zip method ' + method); })());
  }
  return out;
}
// files: [[name, Uint8Array]] in the order to write; deflated like Python's ZIP_DEFLATED
export async function writeZip(files, env) {
  const parts = [], central = []; let off = 0;
  for (const [name, data] of files) {
    const nm = te.encode(name), crc = crc32(data), comp = await env.deflateRaw(data), useDef = comp.length < data.length, body = useDef ? comp : data;
    const h = new DataView(new ArrayBuffer(30)); h.setUint32(0, 0x04034b50, true); h.setUint16(4, 20, true); h.setUint16(6, 0x0800, true); h.setUint16(8, useDef ? 8 : 0, true);
    h.setUint16(10, 0, true); h.setUint16(12, 0x5921, true); h.setUint32(14, crc, true); h.setUint32(18, body.length, true); h.setUint32(22, data.length, true); h.setUint16(26, nm.length, true);
    parts.push(new Uint8Array(h.buffer), nm, body);
    const c = new DataView(new ArrayBuffer(46)); c.setUint32(0, 0x02014b50, true); c.setUint16(4, 20, true); c.setUint16(6, 20, true); c.setUint16(8, 0x0800, true); c.setUint16(10, useDef ? 8 : 0, true);
    c.setUint16(14, 0x5921, true); c.setUint32(16, crc, true); c.setUint32(20, body.length, true); c.setUint32(24, data.length, true); c.setUint16(28, nm.length, true); c.setUint32(38, 0x81A40000, true); c.setUint32(42, off, true);
    central.push(new Uint8Array(c.buffer), nm); off += 30 + nm.length + body.length;
  }
  const csize = central.reduce((a, b) => a + b.length, 0), n = files.length;
  const e = new DataView(new ArrayBuffer(22)); e.setUint32(0, 0x06054b50, true); e.setUint16(8, n, true); e.setUint16(10, n, true); e.setUint32(12, csize, true); e.setUint32(16, off, true);
  const all = [...parts, ...central, new Uint8Array(e.buffer)], total = all.reduce((a, b) => a + b.length, 0), u8 = new Uint8Array(total); let p = 0;
  for (const a of all) { u8.set(a, p); p += a.length; } return u8;
}
// the pack folder inside a zip: Map rel -> bytes (prefix = folder that holds manifest.json)
export function packView(files) {
  const mf = [...files.keys()].find(n => n === 'manifest.json' || (n.endsWith('/manifest.json') && n.split('/').length === 2));
  if (!mf) throw new Error('That zip is not a Vision pack (there is no manifest.json inside).');
  const pre = mf.slice(0, -'manifest.json'.length), out = new Map();
  for (const [n, b] of files) if (n.startsWith(pre)) out.set(n.slice(pre.length), b);
  return out;
}
