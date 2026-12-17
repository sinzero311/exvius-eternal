package io.github.sinzero311.ultimate;

import java.io.File;
import java.io.InputStream;
import java.io.ByteArrayOutputStream;
import java.nio.charset.StandardCharsets;
import java.util.*;
import java.util.zip.ZipEntry;
import java.util.zip.ZipFile;
import org.json.JSONArray;
import org.json.JSONObject;

/**
 * u22: raid bonus units. The game's raid scoring has no bonus-unit logic, so the app pays it: at each app start, for every raid of the
 * installed Vision pack that lists bonus units (game-assets rules/vision_raid_bonus.json, written by the loader), every raid battle the save
 * has recorded (exvius_raid_progress.personal_events[event].receipts, one per battle, with the coins it paid) that was not handled yet gets
 * floor(coins x percent / 100) extra coins when a bonus unit is OWNED (in the roster) at that time. Several bonus units: the best percent counts.
 * Each battle is handled once (save key vision_raid_bonus.{event}.done); a battle handled without a bonus unit is not paid later.
 * Never lowers anything; coins stop at the item's cap. Backup first, atomic write (same rules as Whale).
 */
public final class RaidBonus {
    private RaidBonus() {}
    public static final class Result { public int battles, paidBattles; public long coins; public boolean changed; public String note = "";
        public String toString() { return changed ? "Raid bonus: " + paidBattles + " of " + battles + " new raid battle(s) paid, +" + coins + " coin(s)" : "Raid bonus: nothing to do" + (note.isEmpty() ? "" : " (" + note + ")"); } }

    public static Result apply(File filesDir, File save) {
        Result res = new Result();
        try {
            if (save == null || !save.isFile()) { res.note = "no save"; return res; }
            JSONObject cfg = config(new File(filesDir, "exvius/data/static/client/game-assets.apk"));
            if (cfg == null) { res.note = "no raid with bonus units installed"; return res; }
            final JSONObject fcfg = cfg; final Map<String, Long> caps = caps(new File(filesDir, "exvius/data/static/mst_decoded/F_ITEM_MST.ndjson"));
            final Result[] out = {res};
            // u22 (9163): made on the save as read and again on the newest save if the game saved meanwhile; backup first, atomic rename (SaveWrite)
            io.github.sinzero311.ultimate.vision.SaveWrite.commit(filesDir, save, "before-raid-bonus", StandardCharsets.UTF_8, new io.github.sinzero311.ultimate.vision.SaveWrite.Edit() {
                @Override public String edit(String text) throws Exception { Result r = new Result(); JSONObject j = new JSONObject(text); edit(j, fcfg, caps, r); out[0] = r; return r.changed ? j.toString(1) : null; } });
            res = out[0];
        } catch (Throwable t) { res.changed = false; res.note = "skipped: " + t; }
        return res;
    }

    /** For the start gate: is a raid with bonus units installed? */
    public static boolean configured(File filesDir) { try { return config(new File(filesDir, "exvius/data/static/client/game-assets.apk")) != null; } catch (Throwable t) { return false; } }
    /** For the start gate: does the save have raid battles not handled yet? j = the parsed save (it is changed: pass a copy you no longer need). */
    public static boolean pending(File filesDir, JSONObject j) {
        try { JSONObject cfg = config(new File(filesDir, "exvius/data/static/client/game-assets.apk")); if (cfg == null) return false;
            Result r = new Result(); edit(j, cfg, new HashMap<String, Long>(), r); return r.changed; } catch (Throwable t) { return true; }
    }

    static JSONObject config(File apk) throws Exception {
        if (!apk.isFile()) return null;
        try (ZipFile z = new ZipFile(apk)) {
            ZipEntry e = z.getEntry("assets/rules/vision_raid_bonus.json"); if (e == null) return null;
            try (InputStream in = z.getInputStream(e)) { ByteArrayOutputStream o = new ByteArrayOutputStream(); byte[] b = new byte[8192]; int n; while ((n = in.read(b)) > 0) o.write(b, 0, n); return new JSONObject(new String(o.toByteArray(), StandardCharsets.UTF_8)); }
        }
    }

    /** item caps (9J6uRe8f) of the pack's 776 items in the phone's F_ITEM_MST; missing = 99999 */
    static Map<String, Long> caps(File f) {
        Map<String, Long> m = new HashMap<>();
        if (!f.isFile()) return m;
        try (java.io.BufferedReader r = new java.io.BufferedReader(new java.io.InputStreamReader(new java.io.FileInputStream(f), StandardCharsets.UTF_8))) {
            for (String l; (l = r.readLine()) != null;) { if (!l.contains("\"776")) continue; JSONObject o = new JSONObject(l); String id = o.optString("tL6G9egd"); if (id.startsWith("776")) try { m.put(id, Long.parseLong(o.optString("9J6uRe8f"))); } catch (NumberFormatException ignored) {} }
        } catch (Exception ignored) {}
        return m;
    }

    static void edit(JSONObject j, JSONObject cfg, Map<String, Long> caps, Result res) throws Exception {
        Set<String> owned = new HashSet<>(); JSONArray roster = j.optJSONArray("roster");
        if (roster != null) for (int i = 0; i < roster.length(); i++) { JSONObject u = roster.optJSONObject(i); if (u != null) owned.add(u.optString("master_id")); }
        JSONObject prog = j.optJSONObject("exvius_raid_progress"); JSONObject pe = prog == null ? null : prog.optJSONObject("personal_events");
        if (pe == null) { res.note = "no raid battles yet"; return; }
        JSONArray evs = cfg.optJSONArray("events"); if (evs == null) return;
        for (int i = 0; i < evs.length(); i++) {
            JSONObject ev = evs.getJSONObject(i); String eid = ev.optString("event_id");
            JSONObject saved = pe.optJSONObject(eid); JSONObject receipts = saved == null ? null : saved.optJSONObject("receipts"); if (receipts == null) continue;
            int pct = 0; JSONArray us = ev.optJSONArray("units");
            for (int k = 0; us != null && k < us.length(); k++) { JSONObject u = us.getJSONObject(k); if (owned.contains(u.optString("unit_id"))) pct = Math.max(pct, u.optInt("percent", 0)); }
            JSONObject mark = j.optJSONObject("vision_raid_bonus"); if (mark == null) { mark = new JSONObject(); }
            JSONObject me = mark.optJSONObject(eid); if (me == null) me = new JSONObject();
            JSONArray done = me.optJSONArray("done"); if (done == null) done = new JSONArray();
            Set<String> seen = new HashSet<>(); for (int k = 0; k < done.length(); k++) seen.add(done.optString(k));
            List<String> ids = new ArrayList<>(); for (Iterator<String> it = receipts.keys(); it.hasNext();) ids.add(it.next()); Collections.sort(ids);
            long extra = 0; int fresh = 0, paid = 0;
            for (String rid : ids) { if (seen.contains(rid)) continue; fresh++; done.put(rid);
                long c = receipts.getJSONObject(rid).optLong("coins", 0);
                long add = pct > 0 && c > 0 ? c * pct / 100 : 0;
                if (add > 0) { extra += add; paid++; } }
            if (fresh == 0) continue;
            res.battles += fresh; res.paidBattles += paid; res.changed = true;
            long granted = 0;
            if (extra > 0) {
                JSONObject coin = ev.getJSONObject("coin"); String cid = String.valueOf(coin.opt("id")); int kind = coin.optInt("kind", 20);
                long cap = caps.containsKey(cid) ? caps.get(cid) : 99999L;
                JSONObject inv = j.optJSONObject("inventory"); if (inv == null) { inv = new JSONObject(); j.put("inventory", inv); }
                JSONArray its = inv.optJSONArray("items"); if (its == null) { its = new JSONArray(); inv.put("items", its); }
                JSONObject have = null; for (int k = 0; k < its.length(); k++) { JSONObject e = its.optJSONObject(k); if (e != null && cid.equals(String.valueOf(e.opt("item_id"))) && e.optInt("item_type", kind) == kind) { have = e; break; } }
                long before = have == null ? 0 : have.optLong("count", 0), after = Math.max(before, Math.min(cap, before + extra));
                if (have == null) its.put(new JSONObject().put("item_type", kind).put("item_id", Long.parseLong(cid)).put("count", after)); else have.put("count", after);
                granted = after - before; res.coins += granted;
            }
            me.put("done", done); me.put("paid_coins", me.optLong("paid_coins", 0) + granted); mark.put(eid, me); j.put("vision_raid_bonus", mark);
        }
    }
}
