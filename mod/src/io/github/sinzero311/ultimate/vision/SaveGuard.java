package io.github.sinzero311.ultimate.vision;

import org.json.JSONArray;
import org.json.JSONObject;
import java.io.*;
import java.nio.charset.StandardCharsets;
import java.util.*;
import java.util.regex.Matcher;
import java.util.regex.Pattern;

/**
 * u15: keeps a save playable when it owns Vision things (units 777xxxxxx, items/gear/materia/cards 776xxxxxx and 771xxxxxx) that no installed
 * pack defines. The game's own engine refuses a whole save that names an unknown unit ("player state has coherence issue(s)"), which shows
 * "Your game has encountered a bug" on every start. Instead of refusing, those entries are MOVED, untouched, into
 * exvius/vision/quarantine/<save>.json before the game reads the save, and put back as soon as a pack that defines them is installed again.
 * Nothing outside the Vision id ranges is ever removed. A copy of the save is made first; if that copy fails, the save is not touched.
 * Runs at every app start, before the game screen (and after the Vision loader when a pack is installed). Never throws.
 */
public final class SaveGuard {
    private SaveGuard() {}

    static final Pattern VISION_UNIT = Pattern.compile("^777\\d{6}$");
    static final Pattern VISION_ITEM = Pattern.compile("^77[16]\\d{6}$");
    static final Pattern FIRST_ID = Pattern.compile("^\\{\\s*\"[^\"]+\"\\s*:\\s*\"?(77\\d{7})\"?\\s*[,}]");
    static final String[] TABLES = {"F_UNIT_MST", "F_ITEM_MST", "F_EQUIP_ITEM_MST", "F_MATERIA_MST", "F_VISION_CARD_MST"};

    public static final class Report { public int moved, restored, saves; public final List<String> lines = new ArrayList<>(); }

    static File qdir(File filesDir) { return new File(filesDir, "exvius/vision/quarantine"); }

    /** Vision ids (77xxxxxxx) that the game's installed engine tables define right now. */
    public static Set<String> knownVisionIds(File filesDir) {
        Set<String> ids = new HashSet<>();
        File d = new File(filesDir, "exvius/data/static/mst_decoded");
        for (String t : TABLES) {
            File f = new File(d, t + ".ndjson"); if (!f.isFile()) continue;
            try (BufferedReader r = new BufferedReader(new InputStreamReader(new FileInputStream(f), StandardCharsets.UTF_8))) {
                String line; while ((line = r.readLine()) != null) { if (line.indexOf("77") < 0) continue; Matcher m = FIRST_ID.matcher(line.trim()); if (m.find()) ids.add(m.group(1)); }
            } catch (Throwable ignored) {}
        }
        // Vision summon banners (777xxxx) the game serves now, from game-assets.apk rules/summon/index.json
        File ga = new File(filesDir, "exvius/data/static/client/game-assets.apk");
        if (ga.isFile()) try (java.util.zip.ZipFile z = new java.util.zip.ZipFile(ga)) {
            java.util.zip.ZipEntry e = z.getEntry("assets/rules/summon/index.json");
            if (e != null) { ByteArrayOutputStream b = new ByteArrayOutputStream(); try (InputStream in = z.getInputStream(e)) { byte[] buf = new byte[1 << 16]; int n; while ((n = in.read(buf)) > 0) b.write(buf, 0, n); }
                Matcher m = BANNER_IN_INDEX.matcher(new String(b.toByteArray(), StandardCharsets.ISO_8859_1)); while (m.find()) ids.add(m.group(1)); }
        } catch (Throwable ignored) {}
        return ids;
    }
    static final Pattern VISION_BANNER = Pattern.compile("^777\\d{4}$");
    static final Pattern BANNER_IN_INDEX = Pattern.compile("\"id\"\\s*:\\s*\"(777\\d{4})\"");

    /** Vision ids a save owns that are NOT in known (units in the roster, items, gear, cards). Used by the install screen warning too. */
    public static Set<String> orphans(File filesDir, Set<String> known) {
        Set<String> out = new TreeSet<>();
        for (File s : SaveBackup.saves(filesDir)) {
            try { JSONObject j = new JSONObject(read(s)); collect(j, known, out); } catch (Throwable ignored) {}
        }
        return out;
    }
    private static void collect(JSONObject j, Set<String> known, Set<String> out) {
        JSONArray roster = j.optJSONArray("roster");
        if (roster != null) for (int i = 0; i < roster.length(); i++) { JSONObject u = roster.optJSONObject(i); if (u == null) continue; String id = u.optString("master_id"); if (VISION_UNIT.matcher(id).matches() && !known.contains(id)) out.add(id); }
        JSONObject inv = j.optJSONObject("inventory");
        if (inv != null) for (String k : new String[]{"items", "carry_items", "equipment"}) { JSONArray a = inv.optJSONArray(k); if (a == null) continue;
            for (int i = 0; i < a.length(); i++) { JSONObject e = a.optJSONObject(i); if (e == null) continue; String id = String.valueOf(e.opt("item_id")); if (VISION_ITEM.matcher(id).matches() && !known.contains(id)) out.add(id); } }
        JSONObject g = j.optJSONObject("gacha");
        if (g != null) for (Iterator<String> it = g.keys(); it.hasNext();) { JSONObject sub = g.optJSONObject(it.next()); if (sub == null) continue;
            for (Iterator<String> k = sub.keys(); k.hasNext();) { String id = k.next(); if (VISION_BANNER.matcher(id).matches() && !known.contains(id)) out.add(id); } }
        JSONObject pr = j.optJSONObject("progress"); JSONArray ug = pr == null ? null : pr.optJSONArray("unit_guide");
        if (ug != null) for (int i = 0; i < ug.length(); i++) { String id = String.valueOf(ug.opt(i)); if (VISION_UNIT.matcher(id).matches() && !known.contains(id)) out.add(id); }
        JSONArray vc = j.optJSONArray("vision_cards");
        if (vc != null) for (int i = 0; i < vc.length(); i++) { JSONObject e = vc.optJSONObject(i); if (e == null) continue; String id = String.valueOf(e.opt("vc_id")); if (VISION_ITEM.matcher(id).matches() && !known.contains(id)) out.add(id); }
    }

    /** The whole step: for every save, put back what is defined again, then move out what is not. */
    public static Report run(File filesDir, VisionLoader.Log log) {
        Report rep = new Report();
        try {
            if (!new File(filesDir, "exvius/data/static/mst_decoded/F_UNIT_MST.ndjson").isFile()) return rep;   // game data not installed yet: cannot tell what is defined, touch nothing
            Set<String> known = knownVisionIds(filesDir);
            for (File s : SaveBackup.saves(filesDir)) {
                rep.saves++;
                try { one(filesDir, s, known, rep, log); }
                catch (Throwable t) { say(log, rep, "save guard: " + s.getName() + " left as it was (" + t + ")"); }
            }
        } catch (Throwable t) { say(log, rep, "save guard skipped: " + t); }
        return rep;
    }

    private static void say(VisionLoader.Log log, Report rep, String l) { rep.lines.add(l); if (log != null) try { log.i(l); } catch (Throwable ignored) {} }

    static File qfile(File filesDir, File save) {
        File st = SaveBackup.stateDir(filesDir);
        String name = save.getParentFile().equals(st) ? "slot1" : "slot-" + save.getParentFile().getName();
        return new File(qdir(filesDir), name + ".json");
    }

    private static void one(File filesDir, File save, Set<String> known, Report rep, VisionLoader.Log log) throws Exception {
        String text = read(save);
        JSONObject j = new JSONObject(text);
        File qf = qfile(filesDir, save);
        JSONObject q = new JSONObject();
        if (qf.isFile()) {
            try { q = new JSONObject(read(qf)); }
            catch (Throwable bad) {   // u18: an unreadable kept-aside file must not lock the profile: put it aside (kept for help) and start a fresh one
                File aside = new File(qf.getPath() + ".unreadable-" + System.currentTimeMillis());
                if (!qf.renameTo(aside)) throw new IOException("unreadable kept-aside file could not be moved: " + qf.getName());
                say(log, rep, "save guard: " + qf.getName() + " could not be read; kept as " + aside.getName() + " and a fresh one is made");
            }
        }
        // u18: a kill between the guard's two writes (kept-aside file first, then the save) leaves a save that is exactly what it was
        // BEFORE that run (before_sha). The kept-aside file is then ahead of the save: use the one from before that run ("previous").
        boolean interrupted = false;
        if (qf.isFile() && !q.optString("written_sha").equals(sha(text)) && q.optString("before_sha").equals(sha(text))) {
            JSONObject pv = q.optJSONObject("previous"); q = pv == null ? new JSONObject() : pv; interrupted = true;
            say(log, rep, "save guard: an earlier run was cut short; " + qf.getName() + " is taken as it was before that run");
        }
        // byte-exact way back: the save is still exactly what the guard wrote, and everything kept aside is defined again -> the original file comes back as it was
        File orig = new File(qf.getPath().replace(".json", ".original.json"));
        if (!interrupted && qf.isFile() && orig.isFile() && q.optString("written_sha").equals(sha(text)) && allKnown(q, known)) {
            SaveBackup.backup(filesDir, save, "before-save-guard-restore");
            atomicIf(save, text, read(orig)); orig.delete(); qf.delete(); rep.restored++;
            say(log, rep, "save guard: " + save.getParentFile().getName() + "/" + save.getName() + ": original save put back exactly (the pack is installed again)");
            return;
        }
        JSONArray qUnits = arr(q, "units"), qItems = arr(q, "items"), qCards = arr(q, "vision_cards"), qMembers = arr(q, "party_members"), qGear = arr(q, "unit_slots"), qGuide = arr(q, "unit_guide"), qBump = arr(q, "gear_added"), qBan = arr(q, "banner_counters");
        int restored = 0, moved = 0;

        // ---- 1. put back what an installed pack defines again
        JSONArray roster = j.optJSONArray("roster");
        Set<String> have = new HashSet<>(); if (roster != null) for (int i = 0; i < roster.length(); i++) { JSONObject u = roster.optJSONObject(i); if (u != null) have.add(u.optString("instance_id")); }
        JSONArray keepU = new JSONArray();
        for (int i = 0; i < qUnits.length(); i++) { JSONObject u = qUnits.getJSONObject(i);
            if (known.contains(u.optString("master_id")) && roster != null) { if (!have.contains(u.optString("instance_id"))) { roster.put(u); have.add(u.optString("instance_id")); restored++; } }
            else keepU.put(u); }
        JSONObject inv = j.optJSONObject("inventory");
        JSONArray keepI = new JSONArray();
        for (int i = 0; i < qItems.length(); i++) { JSONObject e = qItems.getJSONObject(i); JSONArray a = inv == null ? null : inv.optJSONArray(e.optString("list"));
            if (a != null && known.contains(String.valueOf(e.getJSONObject("entry").opt("item_id")))) { addItem(a, e.getJSONObject("entry")); restored++; } else keepI.put(e); }
        JSONArray cards = j.optJSONArray("vision_cards");
        JSONArray keepC = new JSONArray();
        for (int i = 0; i < qCards.length(); i++) { JSONObject e = qCards.getJSONObject(i);
            if (cards != null && known.contains(String.valueOf(e.opt("vc_id")))) { if (!hasCard(cards, e.optString("user_vc_id"))) cards.put(e); restored++; } else keepC.put(e); }
        JSONArray keepM = new JSONArray();
        for (int i = 0; i < qMembers.length(); i++) { JSONObject m = qMembers.getJSONObject(i);
            if (have.contains(m.getJSONObject("member").optString("instance_id")) && !isUnknownUnit(roster, m.getJSONObject("member").optString("instance_id"), known)) { if (putMember(j, m)) restored++; } else keepM.put(m); }
        JSONArray keepG = new JSONArray();
        for (int i = 0; i < qGear.length(); i++) { JSONObject g = qGear.getJSONObject(i);
            if (known.contains(g.optString("value"))) { restoreSlot(roster, g); restored++; } else keepG.put(g); }

        JSONArray guide = j.optJSONObject("progress") == null ? null : j.getJSONObject("progress").optJSONArray("unit_guide");
        JSONArray keepGd = new JSONArray();
        for (int i = 0; i < qGuide.length(); i++) { String id = qGuide.getString(i);
            if (known.contains(id) && guide != null) { if (!contains(guide, id)) guide.put(id); restored++; } else keepGd.put(id); }
        JSONArray keepB = new JSONArray();
        for (int i = 0; i < qBump.length(); i++) { JSONObject b = qBump.getJSONObject(i);   // gear counts raised while its wearer was kept aside: take the raise back once the wearer is back
            if (have.contains(b.optString("instance_id")) && !isUnknownUnit(roster, b.optString("instance_id"), known)) { addEquipCount(inv, b.optString("item_id"), -b.optLong("added")); restored++; } else keepB.put(b); }

        JSONObject gacha = j.optJSONObject("gacha");
        JSONArray keepBan = new JSONArray();
        for (int i = 0; i < qBan.length(); i++) { JSONObject b = qBan.getJSONObject(i); JSONObject sub = gacha == null ? null : gacha.optJSONObject(b.optString("field"));
            if (sub != null && known.contains(b.optString("banner"))) { if (!sub.has(b.optString("banner"))) sub.put(b.optString("banner"), b.get("value")); restored++; } else keepBan.put(b); }

        // ---- 2. move out what nothing defines (whole entries, unchanged)
        Set<String> gone = new HashSet<>();
        if (roster != null && inv != null) {   // gear worn by a unit that is kept aside stays owned: owned = max(inventory count, wearers), so raise the count by what the leaving wearers held
            Map<String, Integer> before = wearers(roster, null, known), after = wearers(roster, known, known);
            for (int i = 0; i < roster.length(); i++) { JSONObject u = roster.optJSONObject(i); if (u == null || !isOrphan(u, known)) continue;
                JSONObject eq = u.optJSONObject("equipment"); if (eq == null) continue;
                Set<String> seen = new HashSet<>();
                for (Iterator<String> it = eq.keys(); it.hasNext();) { String v = String.valueOf(eq.opt(it.next())); if (v.equals("0") || v.isEmpty() || !seen.add(v)) continue;
                    long e = equipCount(inv, v); long ob = Math.max(e, before.getOrDefault(v, 0)), oa = Math.max(e, after.getOrDefault(v, 0));
                    if (ob > oa) { long add = ob - e; addEquipCount(inv, v, add); keepB.put(new JSONObject().put("instance_id", u.optString("instance_id")).put("item_id", v).put("added", add)); } } } }
        if (roster != null) { JSONArray stay = new JSONArray();
            for (int i = 0; i < roster.length(); i++) { JSONObject u = roster.optJSONObject(i);
                if (u != null && VISION_UNIT.matcher(u.optString("master_id")).matches() && !known.contains(u.optString("master_id"))) { keepU.put(u); gone.add(u.optString("instance_id")); moved++; say(log, rep, "save guard: unit " + u.optString("master_id") + " kept aside (no installed pack has it)"); }
                else stay.put(roster.get(i)); }
            j.put("roster", stay); roster = stay; }
        JSONObject party = j.optJSONObject("party");
        JSONArray decks = party == null ? null : party.optJSONArray("decks");
        if (decks != null && !gone.isEmpty()) for (int d = 0; d < decks.length(); d++) { JSONObject deck = decks.optJSONObject(d); if (deck == null) continue; JSONArray mem = deck.optJSONArray("members"); if (mem == null) continue;
            JSONArray stay = new JSONArray();
            for (int i = 0; i < mem.length(); i++) { JSONObject m = mem.optJSONObject(i); if (m != null && gone.contains(m.optString("instance_id"))) { keepM.put(new JSONObject().put("deck", deck.opt("id")).put("member", m)); } else stay.put(mem.get(i)); }
            deck.put("members", stay); }
        if (roster != null) for (int i = 0; i < roster.length(); i++) { JSONObject u = roster.optJSONObject(i); if (u == null) continue;   // a kept unit wearing Vision gear nothing defines: the slot is emptied and remembered
            JSONObject eq = u.optJSONObject("equipment");
            if (eq != null) for (Iterator<String> it = eq.keys(); it.hasNext();) { String k = it.next(); String v = String.valueOf(eq.opt(k)); if (VISION_ITEM.matcher(v).matches() && !known.contains(v)) { keepG.put(new JSONObject().put("instance_id", u.optString("instance_id")).put("kind", "equipment").put("slot", k).put("value", v)); eq.put(k, "0"); moved++; } }
            JSONArray mat = u.optJSONArray("materia");
            if (mat != null) for (int k = 0; k < mat.length(); k++) { String v = String.valueOf(mat.opt(k)); if (VISION_ITEM.matcher(v).matches() && !known.contains(v)) { keepG.put(new JSONObject().put("instance_id", u.optString("instance_id")).put("kind", "materia").put("slot", String.valueOf(k)).put("value", v)); mat.put(k, "0"); moved++; } } }
        if (inv != null) for (String k : new String[]{"items", "carry_items", "equipment"}) { JSONArray a = inv.optJSONArray(k); if (a == null) continue; JSONArray stay = new JSONArray();
            for (int i = 0; i < a.length(); i++) { JSONObject e = a.optJSONObject(i); String id = e == null ? "" : String.valueOf(e.opt("item_id"));
                if (VISION_ITEM.matcher(id).matches() && !known.contains(id)) { keepI.put(new JSONObject().put("list", k).put("entry", e)); moved++; say(log, rep, "save guard: item " + id + " kept aside"); } else stay.put(a.get(i)); }
            inv.put(k, stay); }
        if (cards != null) { JSONArray stay = new JSONArray();
            for (int i = 0; i < cards.length(); i++) { JSONObject e = cards.optJSONObject(i); String id = e == null ? "" : String.valueOf(e.opt("vc_id"));
                if (VISION_ITEM.matcher(id).matches() && !known.contains(id)) { keepC.put(e); moved++; } else stay.put(cards.get(i)); }
            j.put("vision_cards", stay); }

        if (guide != null) { JSONArray stay = new JSONArray();
            for (int i = 0; i < guide.length(); i++) { String id = String.valueOf(guide.opt(i)); if (VISION_UNIT.matcher(id).matches() && !known.contains(id)) { keepGd.put(id); moved++; } else stay.put(guide.get(i)); }
            j.getJSONObject("progress").put("unit_guide", stay); }
        if (roster != null) for (int i = 0; i < roster.length(); i++) { JSONObject u = roster.optJSONObject(i); if (u == null) continue; String fg = u.optString("first_get_unit_id", "");
            if (VISION_UNIT.matcher(fg).matches() && !known.contains(fg)) { keepG.put(new JSONObject().put("instance_id", u.optString("instance_id")).put("kind", "first_get").put("slot", "").put("value", fg)); u.put("first_get_unit_id", JSONObject.NULL); moved++; } }
        if (gacha != null) for (Iterator<String> it = gacha.keys(); it.hasNext();) { String field = it.next(); JSONObject sub = gacha.optJSONObject(field); if (sub == null) continue;
            List<String> drop = new ArrayList<>(); for (Iterator<String> k = sub.keys(); k.hasNext();) { String id = k.next(); if (VISION_BANNER.matcher(id).matches() && !known.contains(id)) drop.add(id); }
            for (String id : drop) { keepBan.put(new JSONObject().put("field", field).put("banner", id).put("value", sub.get(id))); sub.remove(id); moved++; } }
        if (moved == 0 && restored == 0) return;
        JSONObject counts = j.optJSONObject("counts");   // the engine checks these totals against the roster
        if (counts != null && roster != null) { int st = 0; for (int i = 0; i < roster.length(); i++) { JSONObject u = roster.optJSONObject(i); if (u != null && u.optInt("storage_state", 0) != 0) st++; }
            if (counts.has("unit")) counts.put("unit", roster.length()); if (counts.has("storage")) counts.put("storage", st); }
        // a copy of the save first; no copy, no change
        try { SaveBackup.backup(filesDir, save, "before-save-guard"); } catch (IOException e) { say(log, rep, "save guard: no backup copy could be made, the save was NOT changed (" + e.getMessage() + ")"); return; }
        JSONObject nq = new JSONObject().put("note", "Vision things this save owns that no installed pack defines. Kept unchanged; they go back into the save when a pack that has them is installed.")
            .put("units", keepU).put("items", keepI).put("vision_cards", keepC).put("party_members", keepM).put("unit_slots", keepG).put("unit_guide", keepGd).put("gear_added", keepB).put("banner_counters", keepBan);
        boolean empty = keepU.length() + keepI.length() + keepC.length() + keepM.length() + keepG.length() + keepGd.length() + keepB.length() + keepBan.length() == 0;
        // order: when moving out, the quarantine is written BEFORE the save (nothing can be lost); when only putting back, the save first
        if (!interrupted && qf.isFile() && !q.optString("written_sha").equals(sha(text))) orig.delete();   // the game wrote the save since: the kept original is out of date, merge only from now on
        String out = j.toString(1);
        nq.put("written_sha", sha(out));
        // u18: the kept-aside file is ALWAYS written first, with the save's sha from before this run and the kept-aside state from before this run,
        // so a kill before the save write is undone on the next start (see "interrupted" above) and nothing is ever counted twice.
        JSONObject before = new JSONObject(q.toString()); before.remove("previous");
        nq.put("before_sha", sha(text)); nq.put("previous", before);
        if (moved > 0 && !orig.isFile() && !qf.isFile()) atomic(orig, text);   // first time: the untouched original is kept too
        atomic(qf, nq.toString(1)); atomicIf(save, text, out);
        if (empty) { qf.delete(); orig.delete(); }
        rep.moved += moved; rep.restored += restored;
        say(log, rep, "save guard: " + save.getParentFile().getName() + "/" + save.getName() + ": " + moved + " kept aside, " + restored + " put back");
    }

    private static boolean isUnknownUnit(JSONArray roster, String iid, Set<String> known) {
        if (roster == null) return true;
        for (int i = 0; i < roster.length(); i++) { JSONObject u = roster.optJSONObject(i); if (u != null && iid.equals(u.optString("instance_id"))) { String m = u.optString("master_id"); return VISION_UNIT.matcher(m).matches() && !known.contains(m); } }
        return true;
    }
    private static boolean putMember(JSONObject j, JSONObject m) throws Exception {
        JSONObject party = j.optJSONObject("party"); JSONArray decks = party == null ? null : party.optJSONArray("decks"); if (decks == null) return false;
        for (int d = 0; d < decks.length(); d++) { JSONObject deck = decks.optJSONObject(d); if (deck == null || !String.valueOf(deck.opt("id")).equals(String.valueOf(m.opt("deck")))) continue;
            JSONArray mem = deck.optJSONArray("members"); if (mem == null) return false; JSONObject x = m.getJSONObject("member");
            for (int i = 0; i < mem.length(); i++) { JSONObject y = mem.optJSONObject(i); if (y == null) continue; if (y.optString("instance_id").equals(x.optString("instance_id")) || y.optInt("disp_order", -1) == x.optInt("disp_order", -2)) return true; }   // seat taken: leave it as the player has it now
            mem.put(x); return true; }
        return true;
    }
    private static void restoreSlot(JSONArray roster, JSONObject g) throws Exception {
        if (roster == null) return;
        for (int i = 0; i < roster.length(); i++) { JSONObject u = roster.optJSONObject(i); if (u == null || !u.optString("instance_id").equals(g.optString("instance_id"))) continue;
            if ("first_get".equals(g.optString("kind"))) { if (u.isNull("first_get_unit_id") || u.optString("first_get_unit_id").isEmpty()) u.put("first_get_unit_id", g.optString("value")); }
            else if ("equipment".equals(g.optString("kind"))) { JSONObject eq = u.optJSONObject("equipment"); if (eq != null && "0".equals(String.valueOf(eq.opt(g.optString("slot"))))) eq.put(g.optString("slot"), g.optString("value")); }
            else { JSONArray mat = u.optJSONArray("materia"); int k = Integer.parseInt(g.optString("slot")); if (mat != null && k < mat.length() && "0".equals(String.valueOf(mat.opt(k)))) mat.put(k, g.optString("value")); } }
    }
    private static void addItem(JSONArray a, JSONObject e) throws Exception {
        for (int i = 0; i < a.length(); i++) { JSONObject x = a.optJSONObject(i); if (x == null) continue;
            if (String.valueOf(x.opt("item_id")).equals(String.valueOf(e.opt("item_id"))) && String.valueOf(x.opt("item_type")).equals(String.valueOf(e.opt("item_type")))) { x.put("count", x.optLong("count") + e.optLong("count")); return; } }
        a.put(e);
    }
    private static boolean allKnown(JSONObject q, Set<String> known) {
        try {
            JSONArray u = arr(q, "units"); for (int i = 0; i < u.length(); i++) if (!known.contains(u.getJSONObject(i).optString("master_id"))) return false;
            JSONArray it = arr(q, "items"); for (int i = 0; i < it.length(); i++) if (!known.contains(String.valueOf(it.getJSONObject(i).getJSONObject("entry").opt("item_id")))) return false;
            JSONArray c = arr(q, "vision_cards"); for (int i = 0; i < c.length(); i++) if (!known.contains(String.valueOf(c.getJSONObject(i).opt("vc_id")))) return false;
            JSONArray g = arr(q, "unit_slots"); for (int i = 0; i < g.length(); i++) if (!known.contains(g.getJSONObject(i).optString("value"))) return false;
            JSONArray gd = arr(q, "unit_guide"); for (int i = 0; i < gd.length(); i++) if (!known.contains(gd.getString(i))) return false;
            JSONArray b = arr(q, "banner_counters"); for (int i = 0; i < b.length(); i++) if (!known.contains(b.getJSONObject(i).optString("banner"))) return false;
            return true;
        } catch (Exception e) { return false; }
    }
    static String sha(String s) {
        try { java.security.MessageDigest d = java.security.MessageDigest.getInstance("SHA-256"); StringBuilder sb = new StringBuilder(); for (byte x : d.digest(s.getBytes(StandardCharsets.UTF_8))) sb.append(String.format("%02x", x)); return sb.toString(); }
        catch (Exception e) { return ""; }
    }
    private static boolean isOrphan(JSONObject u, Set<String> known) { String m = u.optString("master_id"); return VISION_UNIT.matcher(m).matches() && !known.contains(m); }
    /** item id -> how many units wear it (skipOrphans != null: units kept aside are not counted). */
    private static Map<String, Integer> wearers(JSONArray roster, Set<String> skipOrphans, Set<String> known) {
        Map<String, Integer> w = new HashMap<>();
        for (int i = 0; i < roster.length(); i++) { JSONObject u = roster.optJSONObject(i); if (u == null || (skipOrphans != null && isOrphan(u, known))) continue; JSONObject eq = u.optJSONObject("equipment"); if (eq == null) continue;
            for (Iterator<String> it = eq.keys(); it.hasNext();) { String v = String.valueOf(eq.opt(it.next())); if (!v.equals("0") && !v.isEmpty()) w.put(v, w.getOrDefault(v, 0) + 1); } }
        return w;
    }
    private static long equipCount(JSONObject inv, String id) { JSONArray a = inv.optJSONArray("equipment"); if (a != null) for (int i = 0; i < a.length(); i++) { JSONObject x = a.optJSONObject(i); if (x != null && String.valueOf(x.opt("item_id")).equals(id)) return x.optLong("count"); } return 0; }
    private static void addEquipCount(JSONObject inv, String id, long d) throws Exception {
        if (inv == null || d == 0) return; JSONArray a = inv.optJSONArray("equipment"); if (a == null) { a = new JSONArray(); inv.put("equipment", a); }
        for (int i = 0; i < a.length(); i++) { JSONObject x = a.optJSONObject(i); if (x != null && String.valueOf(x.opt("item_id")).equals(id)) { x.put("count", Math.max(0, x.optLong("count") + d)); return; } }
        if (d > 0) a.put(new JSONObject().put("item_id", Long.parseLong(id)).put("count", d));
    }
    private static boolean contains(JSONArray a, String id) { for (int i = 0; i < a.length(); i++) if (id.equals(String.valueOf(a.opt(i)))) return true; return false; }
    private static boolean hasCard(JSONArray cards, String id) { for (int i = 0; i < cards.length(); i++) { JSONObject x = cards.optJSONObject(i); if (x != null && id.equals(x.optString("user_vc_id"))) return true; } return false; }
    private static JSONArray arr(JSONObject o, String k) { JSONArray a = o.optJSONArray(k); return a == null ? new JSONArray() : a; }

    public static String read(File f) throws IOException {
        try (InputStream in = new FileInputStream(f)) { ByteArrayOutputStream b = new ByteArrayOutputStream(); byte[] buf = new byte[1 << 16]; int n; while ((n = in.read(buf)) > 0) b.write(buf, 0, n); return new String(b.toByteArray(), StandardCharsets.UTF_8); }
    }
    public static void atomic(File f, String s) throws IOException { atomicIf(f, null, s); }
    /** u22 (9163): like atomic, but only when the file still holds exactly "expected" right before the rename (null = no check);
     *  otherwise nothing is written (the game saved meanwhile; the next start looks again). Under SaveWrite.WRITE_LOCK, and refused
     *  on the startup thread once the game has started. */
    public static void atomicIf(File f, String expected, String s) throws IOException {
        SaveWrite.guard();
        f.getParentFile().mkdirs(); File tmp = new File(f.getPath() + ".guard.tmp");
        try (FileOutputStream o = new FileOutputStream(tmp)) { o.write(s.getBytes(StandardCharsets.UTF_8)); o.getFD().sync(); }
        synchronized (SaveWrite.WRITE_LOCK) {
            try { SaveWrite.guard(); } catch (IOException g) { tmp.delete(); throw g; }
            if (expected != null && !(f.isFile() && read(f).equals(expected))) { tmp.delete(); throw new IOException(f.getName() + " changed meanwhile (the game saved); left for the next start"); }
            if (!tmp.renameTo(f)) { tmp.delete(); throw new IOException("rename failed for " + f.getName()); }
        }
    }
}
