// Vision Creation Station: Leader Skill + Overdrive for Neo Vision units (standing rule: every NV unit gets both, picked from real
// r53 Global templates shown with the real unit's picture and plain English; the server copies them under your unit's ids with your names).
let CAT = null;
export async function catalog(api) { if (!CAT) CAT = await api('ldod/catalog'); return CAT; }
export const isNv = (c, M) => M.chainKeys(c)[0] === 'NV';
export function missing(c) { const out = []; if (!(c.ls && c.ls.from)) out.push('Leader Skill'); if (!(c.od && c.od.from)) out.push('Overdrive'); return out; }
export function payload(list, M) {   // { series root id: { ls, od } } for every NV creation in the pack
  const out = {};
  for (const c of list) if (isNv(c, M)) out[M.unitId(c.no, M.chainKeys(c)[0])] = { ls: c.ls ? { from: c.ls.from, name: c.ls.name || '', desc: c.ls.desc || '' } : null, od: c.od ? { from: c.od.from, name: c.od.name || '' } : null };
  return out;
}
// the real unit's list icon when the maker has it; otherwise the game's own NV badge (LS) or Limit crystal (OD) instead of a "?"
const pic = (iconSrc, x, UI, kind) => { const fb = UI + (kind === 'ls' ? 'nv.png' : 'limit_crystal.png');
  return '<img class="icon" loading="lazy" src="' + (x.has_pic === false ? fb : iconSrc(x.pic)) + '" onerror="this.src=\'' + fb + '\'" style="width:72px;height:72px;object-fit:contain">'; };
export function windows(c, { esc, UI, iconSrc }) {
  const ls = c.ls, od = c.od;
  return '<div class="win" id="w_ls"><h3 class="o">Leader Skill</h3>' +
    (ls ? '<input class="field f" id="lsname" maxlength="40" value="' + esc(ls.name || '') + '" placeholder="Leader Skill name">' +
      '<div class="ab" style="margin-top:10px">' + pic(iconSrc, ls, UI, 'ls') + '<span class="t o">' + esc(ls.plain) + '<span class="d">Works like ' + esc(ls.unit) + '\'s Leader Skill</span></span>' +
      '<button class="btn small f" data-act="lspick">Change</button></div>'
      : '<p class="note red">Neo Vision units need a Leader Skill.</p><button class="btn wide f" data-act="lspick">Choose a Leader Skill</button>') +
    '<p class="note">Boosts your party\'s Player Created units while this unit leads. It copies a real Leader Skill; the name is yours.</p></div>' +
    '<div class="win" id="w_od"><h3 class="o">Overdrive</h3>' +
    (od ? '<input class="field f" id="odname" maxlength="40" value="' + esc(od.name || '') + '" placeholder="Overdrive name">' +
      '<div class="ab" style="margin-top:10px">' + pic(iconSrc, od, UI, 'od') + '<span class="t o">' + esc(od.plain) + '<span class="d">NVA: ' + esc(od.plain_plus) + '<br>Works like ' + esc(od.unit) + '\'s Overdrive</span></span>' +
      '<button class="btn small f" data-act="odpick">Change</button></div>'
      : '<p class="note red">Neo Vision units need an Overdrive.</p><button class="btn wide f" data-act="odpick">Choose an Overdrive</button>') +
    '<p class="note">Fills during battle, then the whole party gets the boost. Your NVA form uses the stronger "+" version. Neo Vision units have no Brave Shift.</p></div>';
}
export function picker(kind, cat, { esc, UI, iconSrc }, filt = 'all') {
  const L = kind === 'ls' ? cat.leader_skills : cat.overdrives;
  const F = [];   // real stat-boost Leader Skills are few (14), so one list
  const keep = x => kind !== 'ls' || filt === 'all' || (filt === 'phys' && x.stats[0] >= x.stats[2] && x.stats[0] > 0) || (filt === 'mag' && x.stats[2] > 0) || (filt === 'tank' && x.stats[1] >= 500);
  return '<div class="win" style="margin:0"><h3 class="o">' + (kind === 'ls' ? 'Choose a Leader Skill' : 'Choose an Overdrive') + '</h3>' +
    '<p class="note">Each one is a real game ' + (kind === 'ls' ? 'Leader Skill' : 'Overdrive') + ' (picture = the unit that has it). You name your own copy next.</p>' +
    (F.length ? '<div class="row wrap" style="margin:8px 0">' + F.map(([k, l]) => '<button class="chip f' + (filt === k ? ' on' : '') + '" data-act="ldfilt" data-k="' + kind + '" data-v="' + k + '">' + l + '</button>').join('') + '</div>' : '') +
    L.filter(keep).map((x, i) => '<button class="li f" data-act="ldsel" data-k="' + kind + '" data-i="' + L.indexOf(x) + '">' + pic(iconSrc, x, UI, kind) +
      '<span class="t o">' + esc(x.plain) + '<span class="d">' + (kind === 'od' ? 'NVA: ' + esc(x.plain_plus) + '<br>' : '') + esc(x.unit) + '</span></span></button>').join('') +
    '<button class="btn wide f" data-act="close" style="margin-top:8px">Close</button></div>';
}
export function choose(c, kind, x) {
  if (kind === 'ls') c.ls = { from: x.id, pic: x.pic, has_pic: x.has_pic, unit: x.unit, plain: x.plain, stats: x.stats, name: (c.ls && c.ls.name) || '' };
  else c.od = { from: x.series, pic: x.pic, has_pic: x.has_pic, unit: x.unit, plain: x.plain, plain_plus: x.plain_plus, name: (c.od && c.od.name) || '' };
}
