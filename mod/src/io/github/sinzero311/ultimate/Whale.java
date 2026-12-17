package io.github.sinzero311.ultimate;

import java.io.BufferedReader;
import java.io.File;
import java.io.FileInputStream;
import java.io.InputStreamReader;
import java.nio.charset.StandardCharsets;
import java.util.*;
import org.json.JSONArray;
import org.json.JSONObject;

/**
 * u18 Full Whale Mode, the part beyond money (CurrencyPatch does Lapis, Gil, Friend Points and energy). Runs while the game is closed:
 * at every app start (before the game reads its save) and from "Apply now" (which restarts the game). It only ever RAISES things:
 *  - Red Star Quartz and Log Quartz to the item cap (99,999, from F_ITEM_MST);
 *  - every owned unit to its max level (F_UNIT_MST max level, exp pattern total) and fully potted (pot cap + door cap, doors at cap);
 *  - the strongest Vision Cards (highest max-level stat total in F_VISION_CARD_MST, not Vision Creation ids) owned at max level.
 * Turning Whale off changes nothing back. A rolling backup of the save is made first; no backup, no change. Never throws.
 */
public final class Whale {
    private Whale() {}
    static final String[] QUARTZ = {"106211240", "106317500", "106200100"};   // Red Star Quartz, Log Quartz, Star Quartz
    static final String[] STATS = {"em5hx4FX", "L0MX7edB", "o7Ynu1XP", "6tyb58Kc", "Y9H6TWnv", "sa8Ewx3H"};
    static final int CARDS = 20;

    public static final class Result { public int money, quartz, units, cards, tickets, equip, materials; public boolean changed; public String note = "";
        public String toString() { return changed ? "Whale: money " + money + ", quartz " + quartz + ", units maxed " + units + ", kind-20 items " + materials + ", important items " + tickets + ", equipment to 2 " + equip + ", Vision Cards added/maxed " + cards : "Whale: nothing to change" + (note.isEmpty() ? "" : " (" + note + ")"); } }

    /** u22 (9163): marker of the last full Whale pass: the game tables, pack, save slot and app version it ran with (context) and every target it
     *  set (targets). It does NOT depend on the save's bytes (they change every play session): at the next start the save is only checked against
     *  the stored targets (one parse of the save, no game tables read). All met = nothing to do. Anything below its target, a unit that is not
     *  in the list yet, or a different context = the full pass runs again. Targets are only ever raised to, never lowered. */
    static final int MARK_REV = 2;
    static File marker(File filesDir) { return new File(filesDir, "exvius/vision/whale_done.json"); }
    static String stamp(File f) { return f.isFile() ? f.length() + ":" + f.lastModified() : "-"; }
    static String context(File filesDir, File save) {
        File mst = new File(filesDir, "exvius/data/static/mst_decoded");
        StringBuilder b = new StringBuilder("r" + MARK_REV);
        for (String t : new String[]{"F_ITEM_MST", "F_EQUIP_ITEM_MST", "F_VISION_CARD_MST", "F_UNIT_MST"}) b.append('|').append(stamp(new File(mst, t + ".ndjson")));
        b.append('|').append(stamp(new File(filesDir, "exvius/vision/pack.zip")));
        b.append('|').append(save.getPath());
        b.append('|').append(appVersion);
        return b.toString();
    }
    /** Set by the provider to the installed app's versionCode, so an app update always runs Whale once more. */
    public static volatile String appVersion = "";

    /** The stored targets when the marker belongs to this exact context, else null. */
    static JSONObject storedTargets(File filesDir, File save) {
        try { File m = marker(filesDir); if (!m.isFile()) return null;
            JSONObject j = new JSONObject(io.github.sinzero311.ultimate.vision.SaveGuard.read(m));
            return context(filesDir, save).equals(j.optString("context")) ? j.optJSONObject("targets") : null;
        } catch (Throwable t) { return null; }
    }
    static void remember(File filesDir, File save, JSONObject targets) {
        try { if (targets == null) return;
            JSONObject j = new JSONObject().put("context", context(filesDir, save)).put("targets", targets);
            File m = marker(filesDir); m.getParentFile().mkdirs();
            io.github.sinzero311.ultimate.vision.SaveGuard.atomic(m, j.toString());
        } catch (Throwable ignored) {}
    }
    /** For the start gate: true when a full pass is needed (no marker for this context, or the save is below a target). j = the parsed save (read only). */
    public static boolean pending(File filesDir, File save, JSONObject j) {
        JSONObject tg = storedTargets(filesDir, save);
        return tg == null || !targetsMet(j, tg);
    }
    /** Cheap check: is every stored target already met by this save? */
    static boolean targetsMet(JSONObject j, JSONObject tg) {
        JSONObject cur = j.optJSONObject("currencies"), tc = tg.optJSONObject("cur");
        if (cur != null && tc != null) for (Iterator<String> it = tc.keys(); it.hasNext();) { String k = it.next(); if (cur.has(k) && cur.optLong(k, 0) < tc.optLong(k)) return false; }
        JSONObject inv = j.optJSONObject("inventory");
        JSONArray its = inv == null ? null : inv.optJSONArray("items"), eqs = inv == null ? null : inv.optJSONArray("equipment");
        Map<String, Long> byType = new HashMap<>(), byId = new HashMap<>();
        if (its != null) for (int i = 0; i < its.length(); i++) { JSONObject e = its.optJSONObject(i); if (e == null) continue; String id = String.valueOf(e.opt("item_id"));
            if (!byId.containsKey(id)) byId.put(id, e.optLong("count", 0));   // quartz: the first entry with that id, as the pass uses
            String k = e.optInt("item_type", -1) + ":" + id; if (!byType.containsKey(k)) byType.put(k, e.optLong("count", 0)); }
        JSONObject ti = tg.optJSONObject("items");
        if (ti != null) for (Iterator<String> it = ti.keys(); it.hasNext();) { String k = it.next(); long cap = ti.optLong(k);
            Long have = k.startsWith("q:") ? byId.get(k.substring(2)) : byType.get(k); if (have == null || have < cap) return false; }
        JSONArray te = tg.optJSONArray("equip");
        if (te != null) { Map<String, Long> eq = new HashMap<>();
            if (eqs != null) for (int i = 0; i < eqs.length(); i++) { JSONObject e = eqs.optJSONObject(i); if (e != null) { String id = String.valueOf(e.opt("item_id")); if (!eq.containsKey(id)) eq.put(id, e.optLong("count", 0)); } }
            for (int i = 0; i < te.length(); i++) { Long h = eq.get(te.optString(i)); if (h == null || h < 2) return false; } }
        JSONObject tv = tg.optJSONObject("vc");
        if (tv != null) { Map<String, int[]> n = new HashMap<>(); JSONArray cards = j.optJSONArray("vision_cards");
            if (cards != null) for (int i = 0; i < cards.length(); i++) { JSONObject c = cards.optJSONObject(i); if (c == null) continue; String vc = c.optString("vc_id");
                int[] a = n.get(vc); if (a == null) { a = new int[]{0, Integer.MAX_VALUE}; n.put(vc, a); } a[0]++; a[1] = Math.min(a[1], c.optInt("level", 1)); }
            for (Iterator<String> it = tv.keys(); it.hasNext();) { String vc = it.next(); int[] a = n.get(vc); if (a == null || a[0] < 2 || a[1] < tv.optInt(vc)) return false; } }
        JSONObject tu = tg.optJSONObject("units"); JSONArray roster = j.optJSONArray("roster");
        if (roster != null) for (int i = 0; i < roster.length(); i++) { JSONObject u = roster.optJSONObject(i); if (u == null) continue;
            JSONArray t = tu == null ? null : tu.optJSONArray(u.optString("master_id"));
            if (t == null) return false;   // a unit the last pass did not know (pulled since): full pass
            if (t.length() == 0) continue;  // not in this game's data: the pass leaves it as is
            int max = t.optInt(0); if (max > 1 && u.optInt("level", 1) < max) return false;
            if (t.length() >= 13) { JSONArray pots = u.optJSONArray("stat_pots"), doors = u.optJSONArray("stat_doors");
                for (int s2 = 0; s2 < 6; s2++) { long pc = t.optLong(1 + 2 * s2), dc = t.optLong(2 + 2 * s2), hp = pots == null ? 0 : pots.optLong(s2, 0), hd = doors == null ? 0 : doors.optLong(s2, 0);
                    if (hd < dc || hp < pc + hd) return false; } } }
        return true;
    }

    public static Result apply(final File filesDir, final File save) {
        final Result[] out = {new Result()};
        try {
            if (save == null || !save.isFile()) { out[0].note = "no save"; return out[0]; }
            JSONObject tg = storedTargets(filesDir, save);
            if (tg != null && targetsMet(new JSONObject(io.github.sinzero311.ultimate.vision.SaveGuard.read(save)), tg)) { out[0].note = "already applied (all targets met)"; return out[0]; }
            final File mst = new File(filesDir, "exvius/data/static/mst_decoded");
            final JSONObject[] targets = {null};
            // edit made on the save as read, made again on the newest save if the game saved meanwhile (SaveWrite), backup first, atomic rename
            io.github.sinzero311.ultimate.vision.SaveWrite.commit(filesDir, save, "before-whale", StandardCharsets.UTF_8, new io.github.sinzero311.ultimate.vision.SaveWrite.Edit() {
                @Override public String edit(String text) throws Exception {
                    Result r = new Result(); JSONObject j = new JSONObject(text), t = new JSONObject();
                    edit(j, mst, r, t); out[0] = r; targets[0] = t;
                    return r.changed ? j.toString(1) : null;
                }});
            remember(filesDir, save, targets[0]);
        } catch (Throwable t) { out[0].changed = false; out[0].note = "skipped: " + t; }
        return out[0];
    }

    static void edit(JSONObject j, File mst, Result res) throws Exception { edit(j, mst, res, new JSONObject()); }
    static void edit(JSONObject j, File mst, Result res, JSONObject tg) throws Exception {
        JSONObject tCur = new JSONObject(), tItems = new JSONObject(), tUnits = new JSONObject(), tVc = new JSONObject(); JSONArray tEq = new JSONArray();
        tg.put("cur", tCur).put("items", tItems).put("units", tUnits).put("vc", tVc).put("equip", tEq);
        // 0. every money type in the save's currencies block (Lapis free and paid, Gil, Friend Points; CurrencyPatch does the same for the first three)
        JSONObject cur = j.optJSONObject("currencies");
        if (cur != null) { Map<String, Long> caps = new HashMap<>(); caps.put("lapis_free", 9_999_999L); caps.put("lapis_paid", 9_999_999L); caps.put("gil", 999_999_999L); caps.put("friend_point", 999_999L);
            for (Map.Entry<String, Long> e : caps.entrySet()) tCur.put(e.getKey(), e.getValue());
            for (Map.Entry<String, Long> e : caps.entrySet()) if (cur.has(e.getKey()) && cur.optLong(e.getKey(), 0) < e.getValue()) { cur.put(e.getKey(), e.getValue()); res.money++; res.changed = true; } }
        // 1. quartz
        File fi = new File(mst, "F_ITEM_MST.ndjson"); if (!fi.isFile()) warn("F_ITEM_MST.ndjson is missing: quartz not raised");
        Map<String, JSONObject> items = rows(fi, "tL6G9egd", new HashSet<>(Arrays.asList(QUARTZ)));
        for (String id : QUARTZ) if (fi.isFile() && !items.containsKey(id)) warn("quartz item " + id + " is not in F_ITEM_MST: left as is");
        JSONObject inv = j.optJSONObject("inventory"); if (inv == null) { inv = new JSONObject(); j.put("inventory", inv); }
        JSONArray its = inv.optJSONArray("items"); if (its == null) { its = new JSONArray(); inv.put("items", its); }
        for (String id : QUARTZ) {
            JSONObject m = items.get(id); if (m == null) continue;   // not in this game's data: leave it
            long cap = num(m.optString("9J6uRe8f"), 99999); tItems.put("q:" + id, cap);
            JSONObject have = null;
            for (int i = 0; i < its.length(); i++) { JSONObject e = its.optJSONObject(i); if (e != null && id.equals(String.valueOf(e.opt("item_id")))) { have = e; break; } }
            if (have == null) { its.put(new JSONObject().put("item_type", 20).put("item_id", Long.parseLong(id)).put("count", cap)); res.quartz++; res.changed = true; }
            else if (have.optLong("count", 0) < cap) { have.put("count", cap); res.quartz++; res.changed = true; }
        }
        // 2. units
        JSONArray roster = j.optJSONArray("roster");
        if (roster != null && roster.length() > 0) {
            Set<String> ids = new HashSet<>(); for (int i = 0; i < roster.length(); i++) { JSONObject u = roster.optJSONObject(i); if (u != null) ids.add(u.optString("master_id")); }
            File fu = new File(mst, "F_UNIT_MST.ndjson"); if (!fu.isFile()) warn("F_UNIT_MST.ndjson is missing: unit levels and pots not raised");
            Map<String, JSONObject> units = rows(fu, "3HriTp6B", ids);
            int unknown = 0, notMaxed = 0;
            for (int i = 0; i < roster.length(); i++) {
                JSONObject u = roster.optJSONObject(i); if (u == null) continue;
                JSONObject m = units.get(u.optString("master_id")); if (m == null) { unknown++; tUnits.put(u.optString("master_id"), new JSONArray()); continue; }   // not in this game's data (e.g. a unit of a removed pack)
                boolean ch = false;
                int max = (int) num(m.optString("aU3o2D4t"), 0);
                long total = WhaleExp.totalAt(m.optString("0W7g6YXS"), max);   // built-in EXP table (the phone has no F_UNIT_EXP_PATTERN_MST)
                if (max > 1 && total < 0) warn("unit " + u.optString("master_id") + ": no EXP data for pattern " + m.optString("0W7g6YXS") + " at level " + max + "; level not raised");
                if (max > 1 && total >= 0 && u.optInt("level", 1) < max) {
                    if (total >= 0) { u.put("level", max); u.put("exp", 0); u.put("total_exp", Math.max(total, u.optLong("total_exp", 0))); ch = true; }
                }
                JSONArray pots = u.optJSONArray("stat_pots"), doors = u.optJSONArray("stat_doors");
                long[] np = new long[6], nd = new long[6]; boolean ok = true, up = false;
                for (int s = 0; s < 6; s++) {
                    String[] d = m.optString(STATS[s]).split(",");
                    if (d.length < 4) { ok = false; break; }
                    long potCap = num(d[2], 0), doorCap = num(d[3], 0);
                    long hp = pots == null ? 0 : pots.optLong(s, 0), hd = doors == null ? 0 : doors.optLong(s, 0);
                    nd[s] = Math.max(hd, doorCap); np[s] = Math.max(hp, potCap + nd[s]);
                    if (nd[s] != hd || np[s] != hp) up = true;
                }
                { JSONArray tt = new JSONArray(); tt.put(max > 1 && total >= 0 ? max : 0);
                  if (ok) for (int s = 0; s < 6; s++) { String[] d = m.optString(STATS[s]).split(","); tt.put(num(d[2], 0)); tt.put(num(d[3], 0)); }
                  tUnits.put(u.optString("master_id"), tt); }
                if (ok && up) { JSONArray a = new JSONArray(), b = new JSONArray(); for (int s = 0; s < 6; s++) { a.put(np[s]); b.put(nd[s]); } u.put("stat_pots", a); u.put("stat_doors", b); ch = true; }
                if (ch) { res.units++; res.changed = true; }
                if (max > 1 && u.optInt("level", 1) < max) notMaxed++;
            }
            if (unknown > 0) warn(unknown + " roster unit(s) not in F_UNIT_MST: left as is");
            if (notMaxed > 0) warn(notMaxed + " roster unit(s) still below max level after Whale");
        }
        // 1b. raid coins, tickets, coupons, quartz and other currency-like items (kind 20), and every important item (kind 23: tickets, coins, licenses, passes...),
        //     from the lists built into the app, each to its own max. Only raised, never lowered.
        List<String> packItems = new ArrayList<>();
        Map<String, Long> curItems = parseCaps(join(WhaleLists.ALL_ITEMS)), impItems = parseCaps(WhaleLists.IMPORTANT_ITEMS);
        if (fi.isFile()) {
            Set<String> present = idsIn(fi, "tL6G9egd"); int missing = 0;
            for (String id : new ArrayList<>(curItems.keySet())) if (!present.contains(id)) { curItems.remove(id); missing++; }
            if (missing > 0) warn(missing + " item(s) of the built-in list are not in this game's F_ITEM_MST: skipped");
        }
        if (fi.isFile()) { Map<String, JSONObject> pr = allRows(fi, "tL6G9egd"); for (Map.Entry<String, JSONObject> e : pr.entrySet()) if (e.getKey().startsWith("776") && !curItems.containsKey(e.getKey())) { curItems.put(e.getKey(), num(e.getValue().optString("9J6uRe8f"), 99999)); packItems.add(e.getKey()); } }   // the installed pack's own items
        for (Map.Entry<String, Long> e : curItems.entrySet()) tItems.put("20:" + e.getKey(), e.getValue());
        for (Map.Entry<String, Long> e : impItems.entrySet()) tItems.put("23:" + e.getKey(), e.getValue());
        res.materials = raiseItems(its, 20, curItems, res) - res.quartz; if (res.materials < 0) res.materials = 0;
        res.tickets += raiseItems(its, 23, impItems, res);
        // 2b. 2 of every equipment item (built-in list + the installed pack's 776 equipment, which is in the phone's F_EQUIP_ITEM_MST)
        File fe = new File(mst, "F_EQUIP_ITEM_MST.ndjson");
        List<String> equip = new ArrayList<>(Arrays.asList(WhaleLists.EQUIPMENT.split(",")));
        if (!fe.isFile()) warn("F_EQUIP_ITEM_MST.ndjson is missing: pack equipment not checked");
        else { Set<String> present = idsIn(fe, "J1YX9kmM"); int missing = 0;
            for (Iterator<String> x = equip.iterator(); x.hasNext();) if (!present.contains(x.next())) { x.remove(); missing++; }
            if (missing > 0) warn(missing + " equipment item(s) of the built-in list are not in this game's F_EQUIP_ITEM_MST: skipped");
            for (String id : present) if (id.startsWith("776") && !equip.contains(id)) equip.add(id); }
        for (String id : equip) tEq.put(id);
        JSONArray eqs = inv.optJSONArray("equipment"); if (eqs == null) { eqs = new JSONArray(); inv.put("equipment", eqs); }
        Map<String, JSONObject> eqHave = new HashMap<>(); for (int i = 0; i < eqs.length(); i++) { JSONObject e = eqs.optJSONObject(i); if (e != null) eqHave.put(String.valueOf(e.opt("item_id")), e); }
        for (String id : equip) {
            JSONObject e = eqHave.get(id);
            if (e == null) { eqs.put(new JSONObject().put("item_id", Long.parseLong(id)).put("count", 2)); res.equip++; res.changed = true; }
            else if (e.optLong("count", 0) < 2) { e.put("count", 2); res.equip++; res.changed = true; }
        }
        // 3. 2 copies of every Vision Card at max level (built-in list + the installed pack's 776 cards). Copies already owned are raised to max level; never more than 2 added.
        File fc = new File(mst, "F_VISION_CARD_MST.ndjson"); if (!fc.isFile()) warn("F_VISION_CARD_MST.ndjson is missing: pack Vision Cards not checked");
        Map<String, Long> vcs = parseCaps(WhaleLists.VISION_CARDS);
        if (fc.isFile()) {
            Map<String, JSONObject> present = allRows(fc, "5giCMUd2"); int missing = 0;
            for (String id : new ArrayList<>(vcs.keySet())) if (!present.containsKey(id)) { vcs.remove(id); missing++; }
            if (missing > 0) warn(missing + " Vision Card(s) of the built-in list are not in this game's F_VISION_CARD_MST: skipped");
            for (Map.Entry<String, JSONObject> e : present.entrySet()) if (e.getKey().startsWith("776")) vcs.put(e.getKey(), num(e.getValue().optString("aU3o2D4t"), 1));
        }
        for (Map.Entry<String, Long> v : vcs.entrySet()) tVc.put(v.getKey(), v.getValue().intValue());
        JSONArray cards = j.optJSONArray("vision_cards"); if (cards == null) { cards = new JSONArray(); j.put("vision_cards", cards); }
        Set<String> used = new HashSet<>(); for (int i = 0; i < cards.length(); i++) { JSONObject c = cards.optJSONObject(i); if (c != null) used.add(c.optString("user_vc_id")); }
        long inst = System.currentTimeMillis();
        for (Map.Entry<String, Long> v : vcs.entrySet()) {
            String vc = v.getKey(); int cap = v.getValue().intValue(); int n = 0;
            for (int i = 0; i < cards.length(); i++) { JSONObject c = cards.optJSONObject(i); if (c == null || !vc.equals(c.optString("vc_id"))) continue; n++;
                if (c.optInt("level", 1) < cap) { c.put("level", cap); c.remove("exp"); c.remove("total_exp"); res.cards++; res.changed = true; } }   // exp fields left out = consistent "exactly at this level"
            while (n < 2) { while (used.contains(String.valueOf(inst))) inst++; String id = String.valueOf(inst++); used.add(id);
                cards.put(new JSONObject().put("user_vc_id", id).put("vc_id", vc).put("level", cap)); n++; res.cards++; res.changed = true; }
        }
    }

    static String join(String[] a) { StringBuilder b = new StringBuilder(); for (String x : a) { if (b.length() > 0) b.append(','); b.append(x); } return b.toString(); }
    static Map<String, Long> parseCaps(String list) { Map<String, Long> m = new LinkedHashMap<>(); for (String e : list.split(",")) { String[] f = e.split(":"); m.put(f[0], f.length > 1 ? num(f[1], 1) : 1L); } return m; }
    static int raiseItems(JSONArray its, int type, Map<String, Long> caps, Result res) throws Exception {
        Map<String, JSONObject> have = new HashMap<>();
        for (int i = 0; i < its.length(); i++) { JSONObject e = its.optJSONObject(i); if (e != null && e.optInt("item_type", -1) == type) have.put(String.valueOf(e.opt("item_id")), e); }
        int n = 0;
        for (Map.Entry<String, Long> c : caps.entrySet()) {
            JSONObject e = have.get(c.getKey()); long cap = c.getValue();
            if (e == null) { its.put(new JSONObject().put("item_type", type).put("item_id", Long.parseLong(c.getKey())).put("count", cap)); n++; res.changed = true; }
            else if (e.optLong("count", 0) < cap) { e.put("count", cap); n++; res.changed = true; }
        }
        return n;
    }
    static Set<String> idsIn(File f, String key) throws Exception { return allRows(f, key).keySet(); }
    static Map<String, JSONObject> allRows(File f, String key) throws Exception {
        Map<String, JSONObject> out = new LinkedHashMap<>();
        try (BufferedReader r = new BufferedReader(new InputStreamReader(new FileInputStream(f), StandardCharsets.UTF_8))) {
            String line; while ((line = r.readLine()) != null) { line = line.trim(); if (line.isEmpty()) continue; JSONObject o = new JSONObject(line); out.put(o.optString(key), o); }
        }
        return out;
    }

    /** The CARDS strongest cards: highest max level, then highest total of max stats; Vision Creation ids (77...) excluded. */
    static List<JSONObject> bestCards(File f) throws Exception {
        List<JSONObject> all = new ArrayList<>();
        if (!f.isFile()) return all;
        try (BufferedReader r = new BufferedReader(new InputStreamReader(new FileInputStream(f), StandardCharsets.UTF_8))) {
            String line; while ((line = r.readLine()) != null) { line = line.trim(); if (line.isEmpty()) continue; JSONObject m = new JSONObject(line); if (m.optString("5giCMUd2").startsWith("77")) continue; all.add(m); }
        }
        Collections.sort(all, new Comparator<JSONObject>() { public int compare(JSONObject a, JSONObject b) {
            int c = Long.compare(num(b.optString("aU3o2D4t"), 0), num(a.optString("aU3o2D4t"), 0)); if (c != 0) return c;
            c = Long.compare(power(b), power(a)); if (c != 0) return c;
            return Long.compare(num(b.optString("5giCMUd2"), 0), num(a.optString("5giCMUd2"), 0)); } });
        return all.subList(0, Math.min(CARDS, all.size()));
    }
    static long power(JSONObject m) { long t = 0; for (String s : STATS) { String[] d = m.optString(s).split(","); if (d.length > 1) t += num(d[1], 0); } return t; }

    static Map<String, JSONObject> rows(File f, String key, Set<String> want) throws Exception {
        Map<String, JSONObject> out = new HashMap<>();
        if (!f.isFile()) return out;
        try (BufferedReader r = new BufferedReader(new InputStreamReader(new FileInputStream(f), StandardCharsets.UTF_8))) {
            String line; while ((line = r.readLine()) != null) {
                int q = line.indexOf("\"" + key + "\""); if (q < 0) continue;
                int a = line.indexOf('"', line.indexOf(':', q) + 1), b = a < 0 ? -1 : line.indexOf('"', a + 1); if (b < 0) continue;
                String id = line.substring(a + 1, b); if (!want.contains(id) || out.containsKey(id)) continue;
                out.put(id, new JSONObject(line.trim()));
            }
        }
        return out;
    }
    static Map<String, Map<Integer, Long>> patterns(File f, Set<String> want) throws Exception {
        Map<String, Map<Integer, Long>> out = new HashMap<>();
        if (!f.isFile()) return out;
        try (BufferedReader r = new BufferedReader(new InputStreamReader(new FileInputStream(f), StandardCharsets.UTF_8))) {
            String line; while ((line = r.readLine()) != null) { line = line.trim(); if (line.isEmpty()) continue;
                JSONObject o = new JSONObject(line); String p = o.optString("0W7g6YXS"); if (!want.contains(p)) continue;
                Map<Integer, Long> m = out.get(p); if (m == null) { m = new HashMap<>(); out.put(p, m); }
                m.put((int) num(o.optString("7wV3QZ80"), 0), num(o.optString("93fnYUJG"), 0)); }
        }
        return out;
    }
    /** Loud in the app log and in the result note. */
    static void warn(String msg) { try { android.util.Log.w("ExviusEternal", "Whale WARNING: " + msg); } catch (Throwable ignored) {} System.err.println("Whale WARNING: " + msg); }

    static long num(String s, long def) { try { return Long.parseLong(s.trim()); } catch (Throwable t) { return def; } }
}
