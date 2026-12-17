// Vision Forge: Neo Vision extras for a created NV / NVA unit. Every structure is copied from the kit unit's real rows:
//  - EX awakening: F_NV_EX_CLASS_UP_MST (token 0vf1STU2, libgame.so) keyed by NvSeriesId JPW8Vs40 + EX level f8vk4JrD (1-3);
//    7UR4J2SE gil, 3X2V5mxS stat bonus (6 values), KCk8u0am cost, dX6cor8j rewards, q4mpoKz2 line.
//    Reward kinds seen in dX6cor8j and handled by the fork server's unit_ex_class_up (exvius_actions_shops.py):
//    27 = Vision Card (the unit's own card at EX1 and EX3, plus the shared EXP card 900020101), 22 = materia (the EX+3 reward),
//    10 = trust moogle 906000103 whose 9th field is channel*1000000000 + unit id (channel 1 = the unit's STMR), 23 = important item, 20 = item.
//  - Own shard (EX cost item, real ones are 250xxxxxx per unit): F_ITEM_MST copy, id 776 SSSS 04.
//  - Own Vision Card: F_VISION_CARD_MST (G9K8kLXz, key 5giCMUd2; efb6J8AZ = art id), F_VISION_CARD_LV_ACQUIRE_MST (9uqRjwS6),
//    F_VISION_CARD_ABILITY_ACT_COND_MST (jTGeKc87), F_VISION_CARD_EXPLAIN_MST (y8G2PKDk), text F_TEXT_VISION_CARD_NAME / EXPLAIN_SHORT / EXPLAIN_LONG;
//    art vc_vignette_anime_/vc_vignette_icon_s_/vc_vignette_item_icon_<art id>.png + vc_cgg_/vc_cgs_<art id>.csv (layout of Elvlin's one-part card 873199001). Id 776 SSSS 05.
//  - Own EX+3 reward materia: F_MATERIA_MST copy of the kit's real one, id 776 SSSS 06.
import { unitId } from './model.js';
export const nvItemId = (c, t) => String(776000000 + c.no * 100 + t);   // 04 shard, 05 Vision Card, 06 EX+3 materia
export const SHARD_INDEX_BASE = 35000, CARD_INDEX_BASE = 30000, EXMAT_INDEX_BASE = 96000;
const EXP_CARD = '900020101';
const plain = r => { const o = { ...r }; delete o.provenance; delete o.source; return o; };
export function buildNvExtras(c, kit, keys, cardArt) {
  const nv = c.nv || {}, warn = [], tables = {}, text = {}, files = {}, info = {};
  const push = (t, r) => (tables[t] = tables[t] || []).push(r);
  const txt = (t, key, v) => { if (v) (text[t] = text[t] || []).push({ key, v: [v, v] }); };
  const nvId = unitId(c.no, 'NV'), nvaId = keys.includes('NV+') ? unitId(c.no, 'NV+') : null;
  const tNv = String(kit.unit['3HriTp6B']), tNva = kit.nva ? String(kit.nva['3HriTp6B']) : null;
  const sid = nvItemId(c, 4), cid = nvItemId(c, 5), mid = nvItemId(c, 6);
  const shard = kit.shard && kit.shard[0], card = kit.cards && kit.cards[0], mat = kit.ex3_materia && kit.ex3_materia[0];
  const xs = kit.exSrc || {}, mapId = v => (v === tNv || (xs.nv && v === xs.nv)) ? nvId : (((tNva && v === tNva) || (xs.nva && v === xs.nva)) && nvaId) ? nvaId : v;
  const mapCost = m => m.split(',').map(e => { const p = e.split(':'); if (shard && p[1] === shard.id) p[1] = sid; return p.join(':'); }).join(',');
  const mapRew = m => String(m || '').split(',').filter(e => e.trim()).map(e => {
    const p = e.split(':').map(x => x.trim());
    if (p[0] === '27' && card && p[1] === card.id) p[1] = cid;
    else if (p[0] === '22' && mat && p[1] === mat.id) p[1] = mid;
    else if (p[0] === '10' && p.length === 9) { const n = Number(p[8]), ch = n >= 1e9 ? 1 : 0; p[8] = String(ch * 1e9 + Number(mapId(String(n - ch * 1e9)))); }
    return p.join(':'); }).join(',');
  const exFor = (rows, id) => rows.forEach(r => push('F_NV_EX_CLASS_UP_MST', { ...plain(r), JPW8Vs40: id, KCk8u0am: mapCost(r.KCk8u0am), dX6cor8j: mapRew(r.dX6cor8j), q4mpoKz2: (nv.exLine || '').trim() }));
  if (kit.ex && kit.ex.length) exFor(kit.ex, nvId); else warn.push('The kit unit has no EX awakening rows to copy.');
  if (nvaId) { if (kit.ex_nva && kit.ex_nva.length) exFor(kit.ex_nva, nvaId); }
  info.nv_ex_levels = (kit.ex || []).length; info.nv_ex_copied_from = xs.nv || tNv; if (xs.nv) info.nv_ex_pattern_from = xs.nv;
  if (shard) {
    const nm = (nv.shardName || '').trim() || c.name + "'s Shard", ix = String(SHARD_INDEX_BASE + c.no);
    const d = (nv.shardDesc || '').trim() || 'A shard used to EX awaken ' + c.name + '.';
    push('F_ITEM_MST', { ...plain(shard.row), tL6G9egd: sid, G4L0YIB2: nm, Z0EN6jSh: ix, QLfe23bu: ix });
    for (const e of (shard.explain || [])) push('F_ITEM_EXPLAIN_MST', { ...plain(e), tL6G9egd: sid, T7aEx3Mj: d, VC9F3eJn: d });
    txt('F_TEXT_ITEM_NAME', 'MST_ITEM_NAME_' + sid, nm); txt('F_TEXT_ITEM_EXPLAIN_SHORT', 'MST_ITEM_SHORTDESCRIPTION_' + sid, d); txt('F_TEXT_ITEM_EXPLAIN_LONG', 'MST_ITEM_LONGDESCRIPTION_' + sid, d);
    Object.assign(info, { shard_item: sid, shard_copied_from: shard.id, shard_name: nm });
  }
  if (card) {
    const nm = (nv.cardName || '').trim() || c.name + "'s Vision", ix = String(CARD_INDEX_BASE + c.no);
    const d = (nv.cardDesc || '').trim() || 'A Vision Card made for ' + c.name + '.';
    push('F_VISION_CARD_MST', { ...plain(card.row), '5giCMUd2': cid, efb6J8AZ: cid, G4L0YIB2: nm, cnLF6Cz1: nm, Z0EN6jSh: ix, QLfe23bu: ix });
    // Card skills: the kit card's LV rows unlock real abilities (1Zsh27mS). With your own names (c.nv.cardSkills), each one becomes your own copy
    // 771 SSSS 9k (k = 1..), same row and effects as the real skill, with your name; the short text is the game's own wording for card skills.
    const csk = kit.cardSkills || {}, cnames = nv.cardSkills || []; let ck = 0; const renamedCard = {};
    for (const r of card.lv) {
      const row = { ...plain(r), '5giCMUd2': cid };
      row['1Zsh27mS'] = String(r['1Zsh27mS'] || '').split(',').map(a => {
        if (!a || a === '0') return a; ck++;
        const src = csk[a], nm = (cnames[ck - 1] || '').trim();
        if (!nm) return a;
        if (!src || !src.row) { warn.push('Kept the real card skill ' + a + ' (could not copy it).'); return a; }
        const nid = String(771000000 + c.no * 100 + 90 + ck);
        push('F_ABILITY_MST', { ...plain(src.row), Ga5V42LZ: nid, G4L0YIB2: nm });
        if (src.explain) push('F_ABILITY_EXPLAIN_MST', { ...plain(src.explain), Ga5V42LZ: nid, T7aEx3Mj: nm });
        txt('F_TEXT_ABILITY_NAME', 'MST_ABILITY_NAME_' + nid, nm);
        txt('F_TEXT_ABILITY_EXPLAIN_SHORT', 'MST_ABILITY_SHORTDESCRIPTION_' + nid, 'Refer to long description for full details');
        renamedCard[nid] = a; return nid; }).join(',');
      push('F_VISION_CARD_LV_ACQUIRE_MST', row);
    }
    if (Object.keys(renamedCard).length) info.card_skills_renamed = renamedCard;
    // act conditions name the card skill they belong to (a4hXTIm0): follow the renames, so a renamed card skill's condition points at the new copy
    const cardBack = Object.fromEntries(Object.entries(renamedCard).map(([n, o]) => [o, n]));
    for (const r of card.act) { const row = { ...plain(r), '5giCMUd2': cid }; if (row.a4hXTIm0 !== undefined) row.a4hXTIm0 = String(row.a4hXTIm0).split(',').map(x => cardBack[x.trim()] || x).join(','); push('F_VISION_CARD_ABILITY_ACT_COND_MST', row); }
    if (card.explain) { const e = { ...plain(card.explain) }; for (const k of Object.keys(e)) if (k !== '5giCMUd2') e[k] = ''; Object.assign(e, { '5giCMUd2': cid, T7aEx3Mj: d, VC9F3eJn: d, fYhnz5N9: d }); push('F_VISION_CARD_EXPLAIN_MST', e); }
    txt('F_TEXT_VISION_CARD_NAME', 'MST_VISION_CARD_NAME_' + cid, nm); txt('F_TEXT_VISION_CARD_EXPLAIN_SHORT', 'MST_VISION_CARD_EXPLAIN_SHORT_' + cid, d); txt('F_TEXT_VISION_CARD_EXPLAIN_LONG', 'MST_VISION_CARD_EXPLAIN_LONG_' + cid, d);
    if (cardArt) for (const [n, b] of Object.entries(cardArt)) files['art/visioncard/' + n.replace('ID', cid)] = b;
    else warn.push('No Vision Card picture was made.');
    Object.assign(info, { vision_card: cid, vision_card_copied_from: card.id, vision_card_name: nm, vision_card_given: 'EX+1 and EX+3 (dX6cor8j kind 27), like the kit unit' });
  } else warn.push('The kit unit gives no own Vision Card at EX, so none was copied.');
  if (mat) {
    const nm = (nv.matName || '').trim() || c.name + "'s Resolve", ix = String(EXMAT_INDEX_BASE + c.no), tx = mat.text || {};
    const sd = (nv.matDesc || '').trim() || tx.SHORTDESCRIPTION, ld = (nv.matDesc || '').trim() || tx.LONGDESCRIPTION || sd;
    push('F_MATERIA_MST', { ...plain(mat.row), H5jBL0Vf: mid, G4L0YIB2: nm, Z0EN6jSh: ix, QLfe23bu: ix });
    txt('F_TEXT_MATERIA_NAME', 'MST_MATERIA_NAME_' + mid, nm); txt('F_TEXT_MATERIA_EXPLAIN_SHORT', 'MST_MATERIA_SHORTDESCRIPTION_' + mid, sd); txt('F_TEXT_MATERIA_EXPLAIN_LONG', 'MST_MATERIA_LONGDESCRIPTION_' + mid, ld);
    Object.assign(info, { ex3_materia: mid, ex3_materia_copied_from: mat.id, ex3_materia_name: nm });
  } else warn.push('The kit unit has no EX+3 materia reward to copy.');
  if (nvaId && kit.nva_step) info.nva_step_copied_from = tNv + '->' + tNva;
  return { tables, text, files, warn, unitInfo: info };
}
// Vision Card art: one 192x256 picture shown as a single part (vc_cgg row "0,1,0,-256,0,0,100,0,0,0,192,256,0," and vc_cgs "0,0,0,10," as on card 873199001).
export const CARD_CGG = '0,1,0,-256,0,0,100,0,0,0,192,256,0,\n', CARD_CGS = '0,0,0,10,\n';
