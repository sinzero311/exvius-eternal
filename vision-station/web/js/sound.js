// The game's own system sounds (decoded from its CRI sound banks into OGG).
const cache = {}; let muted = false;
export function sound(name) { if (muted) return; try { const a = (cache[name] ||= new Audio('assets/se/' + name + '.ogg')); a.currentTime = 0; a.volume = 0.6; a.play().catch(() => {}); } catch (e) {} }
export function setMuted(m) { muted = m; }
