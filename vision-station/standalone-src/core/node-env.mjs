// Node platform pieces for the Vision Maker core (Electron main process and box tests).
import zlib from 'node:zlib';
import crypto from 'node:crypto';
export const nodeEnv = {
  inflateRaw: async u8 => new Uint8Array(zlib.inflateRawSync(u8)),
  deflateRaw: async u8 => new Uint8Array(zlib.deflateRawSync(u8, { level: 6 })),
  aesCbcNoPad: async (key, iv, data) => { const c = crypto.createCipheriv('aes-128-cbc', key, iv); c.setAutoPadding(false); return new Uint8Array(Buffer.concat([c.update(data), c.final()])); },
  b64: u8 => Buffer.from(u8).toString('base64'),
  unb64: s => new Uint8Array(Buffer.from(s, 'base64')),
  sha256: async u8 => crypto.createHash('sha256').update(u8).digest('hex'),
};
