// Browser platform pieces for the Vision Maker core (Android WebView; also testable in Node 24). Same results as node-env.mjs.
// deflate: web CompressionStream has no level setting, so the zip bytes differ from the desktop app's, but every file inside is identical.
// AES-128-CBC without padding = WebCrypto AES-CBC (which always adds a padding block) with that last 16-byte block removed. sinzero311, personal use.
const pipe = async (u8, stream) => new Uint8Array(await new Response(new Blob([u8]).stream().pipeThrough(stream)).arrayBuffer());
export const webEnv = {
  inflateRaw: u8 => pipe(u8, new DecompressionStream('deflate-raw')),
  deflateRaw: u8 => pipe(u8, new CompressionStream('deflate-raw')),
  gunzip: u8 => pipe(u8, new DecompressionStream('gzip')),
  aesCbcNoPad: async (key, iv, data) => { const k = await crypto.subtle.importKey('raw', key, 'AES-CBC', false, ['encrypt']); const out = new Uint8Array(await crypto.subtle.encrypt({ name: 'AES-CBC', iv }, k, data)); return out.subarray(0, data.length); },
  b64: u8 => { let s = ''; for (let i = 0; i < u8.length; i += 0x8000) s += String.fromCharCode.apply(null, u8.subarray(i, i + 0x8000)); return btoa(s); },
  unb64: s => { const b = atob(s), u = new Uint8Array(b.length); for (let i = 0; i < b.length; i++) u[i] = b.charCodeAt(i); return u; },
  sha256: async u8 => [...new Uint8Array(await crypto.subtle.digest('SHA-256', u8))].map(x => x.toString(16).padStart(2, '0')).join(''),
};
