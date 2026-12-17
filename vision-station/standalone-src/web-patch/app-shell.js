// Vision Maker screens (the standalone app): Your Vision Pack, using a newer Vision Pack, the saved-file panel.
// Added to the maker page by standalone/tools/build.mjs. sinzero311, personal use.
let C = null; export let BASE = null;
export async function setup(ctx) { C = ctx; await refresh(); }
async function refresh() { try { BASE = await (await fetch('api/base/info')).json(); window.VM_BASE_NOS = BASE.nos; } catch (e) { BASE = null; window.VM_BASE_NOS = []; } }
const forms = () => BASE ? BASE.creations.reduce((a, c) => a + c.forms.length, 0) : 0;
const top = c => c.forms[c.forms.length - 1];
export function homeHtml() {
  const e = C.esc;
  if (!BASE) return '<div class="win"><h3 class="o">Your Vision Pack</h3><p class="note red">Your Vision Pack could not be opened. Choose it again from Your Vision Pack.</p></div>';
  return '<div class="win"><h3 class="o">Your Vision Pack</h3>' +
    '<div class="vm-strip">' + BASE.creations.map(c => '<img src="api/base/icon/' + top(c).id + '.png" alt="' + e(c.name) + '" title="' + e(c.name) + '">').join('') + '</div>' +
    '<p class="note">' + BASE.creations.length + ' units, ' + BASE.bosses + ' bosses and ' + BASE.events + ' events are already in it. New units you make are added to it, and nothing already in it changes.</p>' +
    '<button class="btn big f" data-act="mypack">See Your Vision Pack</button>' +
    '<button class="btn big f" data-act="mkpack">Make Vision Pack</button></div>';
}
export function stepsHtml() {
  return '<div class="sect o">Put it in the game</div><div class="note">' +
    '<b class="gold">On a Windows PC:</b> copy "Vision Pack.zip" to your phone\'s <b>Download</b> folder (USB cable), or upload it to Google Drive and download it on the phone.<br>' +
    '<b class="gold">On the phone:</b> open Exvius Ultimate, tap the lightning button, then <b>Install a pack</b>, and pick "Vision Pack.zip". Close the game and open it again.</div>';
}
export function viewMyPack() {
  const e = C.esc, b = BASE;
  if (!b) { C.frame({ title: 'Your Vision Pack', sub: '', body: '<div class="win"><p class="note red">Your Vision Pack could not be opened.</p><button class="btn big f" data-act="basebuiltin">Use the Built-in Vision Pack</button></div>' }); return; }
  C.frame({ title: 'Your Vision Pack', sub: b.creations.length + ' units · ' + forms() + ' unit forms', body:
    '<div class="win"><h3 class="o">Units in Your Pack</h3><p class="note">These stay exactly as they are. To make a changed version, tap a unit and choose "Make a Copy". The copy is a new unit with its own number.</p>' +
    '<div class="grid">' + b.creations.map(c => '<button class="tile f" data-act="basecopy" data-no="' + c.no + '"><span class="rr o">' + e(String(top(c).rarity)) + '</span>' +
      '<img class="icon" src="api/base/icon/' + top(c).id + '.png" onerror="this.src=\'' + C.UI + 'unknown.png\'"><span class="nm o">' + e(c.name) + '</span></button>').join('') + '</div>' +
    '<p class="note">Also in it: ' + b.bosses + ' bosses, ' + b.events + ' events and ' + b.banners + ' summon banners.</p></div>' +
    '<div class="win"><h3 class="o">Which Pack</h3><p class="note">' + (b.builtIn ? 'This is the Vision Pack that came with Vision Maker' : 'You chose this Vision Pack yourself') + ' (code ' + e(b.sha) + ', made ' + e(String(b.made).slice(0, 10)) + ').</p>' +
    '<button class="btn big f" data-act="basepick">Use a Newer Vision Pack</button>' +
    '<p class="note">Got a newer "Vision Pack.zip" (for example from Google Drive)? Pick it here and new units are added to that one instead.</p>' +
    (b.builtIn ? '' : '<button class="btn wide f" data-act="basebuiltin">Go Back to the Built-in Pack</button>') + '</div>' });
}
export function savedHtml(res) {
  const e = C.esc;
  if (!res.saved) return '<p class="note red">Nothing was saved, so your game stays safe. Fix the items marked red and press Make Vision Pack again.</p>';
  return '<div class="sect o">Saved</div><p class="note">Your pack is saved as <span class="gold">Vision Pack.zip</span> in your <b>Downloads</b> folder. It has every unit (' + res.units + ' unit forms), boss and event. An older Vision Pack.zip there was renamed, not deleted.</p>' +
    '<button class="btn wide f" data-act="showfile">Show the File</button>' + stepsHtml();
}
async function post(path) { const r = await fetch('api/' + path, { method: 'POST' }); return r.json(); }
export const acts = {
  mypack: () => { C.sound('ok'); C.go('mypack'); },
  mkpack: async () => {
    if (C.S.lib.length) { C.sound('ok'); C.go('library'); C.toast('Open any unit, go to its Finish tab and press <b class="gold">Make Vision Pack</b>. Every unit in My Units goes in.', 6000); return; }
    C.toast('Making your Vision Pack…', 8000);
    try { const res = await C.api('export', { name: 'Vision', unit: '0', files: {} }); C.sound(res.saved ? 'done' : 'no'); C.showReport(res); } catch (e) { C.sound('no'); C.toast('Could not make the pack: ' + C.esc(e.message || e), 6000); }
  },
  basepick: async () => { const r = await post('base/pick'); if (r.canceled) return; if (r.error) { C.sound('no'); C.toast(C.esc(r.error), 6000); return; }
    await refresh(); C.sound('done'); C.toast('Now using the Vision Pack you chose (' + BASE.creations.length + ' units).'); C.render(); },
  basebuiltin: async () => { await post('base/builtin'); await refresh(); C.sound('ok'); C.toast('Back to the built-in Vision Pack.'); C.render(); },
  showfile: async () => { await post('show'); C.sound('ok'); },
  basecopy: async el => {
    const no = Number(el.dataset.no), cr = BASE.creations.find(c => c.no === no); if (!cr) return;
    if (!confirm('Make a copy of ' + cr.name + ' to change? The one in your pack stays as it is.')) return;
    try {
      const buf = await (await fetch('api/base/zip')).arrayBuffer(); const got = await C.store.importFile(buf, C.S.cat);
      const c = got.find(x => Number(x.no) === no); if (!c) throw new Error('That unit could not be opened.');
      c.no = await C.store.nextNo(); c.name = (c.name + ' Copy').slice(0, 40); await C.store.put(c); C.S.lib = await C.store.listAll();
      C.sound('done'); C.toast('Copy made: ' + C.esc(c.name) + '.'); C.S.stack = ['home']; await C.openCreation(c);
    } catch (e) { C.sound('no'); C.toast(C.esc(e.message || e), 6000); }
  },
};
