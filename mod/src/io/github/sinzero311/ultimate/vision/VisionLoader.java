package io.github.sinzero311.ultimate.vision;

import java.io.*;
import java.nio.charset.StandardCharsets;
import java.security.MessageDigest;
import java.util.*;
import java.util.regex.Matcher;
import java.util.regex.Pattern;
import java.util.zip.CRC32;
import java.util.zip.ZipEntry;
import java.util.zip.ZipFile;
import org.json.JSONArray;
import org.json.JSONObject;

/**
 * Vision Creation Station loader.
 * On every start it merges the installed "vision pack" (a zip made by the creator) into the game's own tables, text, art and summon list.
 * Rules it never breaks:
 *   - It only ever adds or removes rows whose ID is in the reserved 77x range. Every other row is left alone.
 *   - Before touching a game file it keeps a copy of the original (exvius/vision/backups).
 *   - Each step is separate. If one fails it is skipped, written to exvius/vision/log.txt, and the game starts normally.
 *   - Running it twice gives the same result (old 77x rows are removed before the pack's rows are added).
 */
public final class VisionLoader {
    public interface Log { void i(String line); }

    public static final class Result {
        public boolean packFound, anyChange, refused; public int steps, failed; public String packName = "";
        public final List<String> notes = new ArrayList<>();
        public String summary() { return refused ? "This Vision Pack needs a newer Exvius Eternal. Please install the latest APK first. Nothing was changed." : !packFound ? "No Vision pack installed." : (failed == 0 ? "Vision pack ready (" + packName + ")." : "Vision pack partly applied: " + failed + " step(s) skipped, see log."); }
    }

    // client table name -> file token (from the game's own table list)
    static final Map<String, String> CLIENT_TOKENS = new LinkedHashMap<>();
    static {
        String[][] t = {{"F_UNIT_MST", "SsidX62G"}, {"F_LIMITBURST_MST", "c5T4PIyL"}, {"F_LIMITBURST_LV_MST", "0EvyjKh8"}, {"F_UNIT_SERIES_LV_ACQUIRE_MST", "Eb5ewi87"},
            {"F_ABILITY_MST", "TK61DudV"}, {"F_ABILITY_EXPLAIN_MST", "7FGj2bCh"}, {"F_UNIT_EXPLAIN_MST", "Da62x85q"}, {"F_UNIT_CLASS_UP_MST", "60FtuAhp"},
            {"F_MAGIC_MST", "6J8jwSDW"}, {"F_MAGIC_EXPLAIN_MST", "8qbVQUx5"},
            // own awakening items (776 SSSS 03), from libgame.so like the rest
            {"F_ITEM_MST", "1CUX0Qwr"}, {"F_ITEM_EXPLAIN_MST", "E7YMdK3P"},
            // own trust rewards (776 SSSS 01 TMR, 02 STMR): equipment or materia, tokens from libgame.so (research/mst_manifest_from_libgame.json)
            {"F_EQUIP_ITEM_MST", "S67QEJsz"}, {"F_EQUIP_ITEM_EXPLAIN_MST", "psuJ5VE2"}, {"F_MATERIA_MST", "Af46DrVW"},
            // own category "Player Created" (id 770800001) put on every created unit: the game's unit category table (libgame.so UnitSubCategoryMstList, key SVT5aU9n)
            {"F_UNIT_SUB_CATEGORY_MST", "jqv20D3o"},
            // Neo Vision extras: EX awakening steps (776 shard / card / materia rewards) and the unit's own Vision Card; tokens from libgame.so (research/mst_manifest_from_libgame.json)
            {"F_NV_EX_CLASS_UP_MST", "0vf1STU2"}, {"F_VISION_CARD_MST", "G9K8kLXz"}, {"F_VISION_CARD_LV_ACQUIRE_MST", "9uqRjwS6"},
            {"F_VISION_CARD_EXPLAIN_MST", "y8G2PKDk"}, {"F_VISION_CARD_ABILITY_ACT_COND_MST", "jTGeKc87"},
            // Boss maker (u13): event areas, dungeons, quests, challenges, enemy AI, enemy skill sets and bestiary entries; tokens from the installed client's
            // Ver*_<token>.dat names (all plain JSON rows in data r49-r54). Our ids are 7735xxxxx (boss) and 7736xxxxx (event), checked by tools/validate_boss.py.
            {"F_AREA_MST", "Fvix6V0n"}, {"F_DUNGEON_MST", "1Bj4oy5Q"}, {"F_MISSION_MST", "24Eka6wL"}, {"F_CHALLENGE_MST", "GL9t6cMF"},
            {"F_AI_MST", "PCm9K3no"}, {"F_MONSTER_SKILL_SET_MST", "B9K8ULHc"}, {"F_MONSTER_DICTIONARY_MST", "1r6jb9wB"},
            // Lion Trials (u14): quest-unlock switches (F_SWITCH_MST, id 7736EE9NN, type 101 bits 99701+); token and EncodeKey from libgame.so (research/mst_manifest_from_libgame.json).
            // Plain JSON rows in data r54 (Ver404_T46RpNZH.dat); the pack also carries tables/client_enc/F_SWITCH_MST__T46RpNZH.lines for an encrypted copy.
            {"F_SWITCH_MST", "T46RpNZH"},
            // Leader Skills and Overdrives (Vision loader 17): plain JSON rows in data r53 (content-003 Ver61_hJRV5oB0.dat, season5-data-r40 Ver4_4vVe2hpL.dat).
            // Leader skill ids 7718xxxxx; Overdrive rows are keyed by the unit series 777xxxxxx (2 rows each: EX 0 = NV form, EX 1 = NV+ form).
            {"F_LEADER_SKILL_MST", "hJRV5oB0"}, {"F_OVER_DRIVE_MST", "4vVe2hpL"}};
        for (String[] r : t) CLIENT_TOKENS.put(r[0], r[1]);
    }
    static final Pattern ROW_ID = Pattern.compile("^\\{\\s*\"[^\"]+\"\\s*:\\s*\"?(77\\d{7})\"?\\s*[,}]");
    static final Pattern TEXT_KEY_ID = Pattern.compile("_(77\\d{7})(?:_|$)");
    static final Pattern ENGINE_TEXT_KEY = Pattern.compile("^\\{\\s*\"key\"\\s*:\\s*\"([^\"]*)\"");
    static final Pattern OUR_ART = Pattern.compile("_77\\d{7}(?:_OD)?\\.(?:png|csv)$");   // Overdrive art keeps the game's own _OD suffix
    static final int ROWS = 0, TEXT = 1, TEXT_JSON = 2;

    /** Bump when a new build must re-check files an older build already marked as done (u5: banner pictures in the summon picture list). */
    public static final int LOADER_VERSION = 17;   // u22: raid box summons (coin banners with boxes), raid bonus units (app-side coin bonus)   // u21: Vision raids (raid_archive, coin summon links/offers, exchange shops)   // the Vision loader version; a pack whose manifest says min_loader above this is refused   // u14: Lion Trials quest-unlock switches (F_SWITCH_MST client rows)   // u13: Boss maker events (rules/vision_encounters + event list + event tiles) and enemy art in monster1b_common   // u12: NV summon cards (rules/nv_vision_cards.json) merged into game-assets.apk   // u11: encrypted-table rows and card art are recorded so a kill mid-install or a pack switch leaves nothing behind; every swap is written ahead in the receipt
    /** Test hook only (mod/test/KillTest): killAt = N makes the Nth file operation of a run throw Killed, as if the game process died right there. -1 = off (the shipped state). */
    public static int killAt = -1, ticks = 0;
    public static final class Killed extends Error { public Killed() { super("simulated kill"); } }
    static void tick() { if (killAt < 0) return; ticks++; if (ticks == killAt) throw new Killed(); }
    private static final Object LOCK = new Object();
    private String packStamp = "";
    private final Set<String> touched = new HashSet<>();   // game files this run's pack steps already handled
    private final File files, vdir; private final Log log; private final Result res = new Result();
    private ZipFile zip; private String prefix = "";
    private JSONObject receipt;

    private VisionLoader(File filesDir, Log log) { files = filesDir; vdir = new File(filesDir, "exvius/vision"); this.log = log; }

    public static File packFile(File filesDir) { return new File(filesDir, "exvius/vision/pack.zip"); }

    /** Runs everything. Never throws. */
    public static Result run(File filesDir, Log log) {
        synchronized (LOCK) {
            VisionLoader v = new VisionLoader(filesDir, log);
            try { v.go(); } catch (Killed k) { throw k; } catch (Throwable t) { v.fail("loader", t); }
            v.finish();
            return v.res;
        }
    }

    // ---------------------------------------------------------------------------------------------- main flow
    private void go() throws Exception {
        File pack = packFile(files);
        if (!pack.isFile()) { log.i("No Vision pack installed; nothing to do."); return; }
        if (!new File(files, "exvius/data/static/mst_decoded/F_UNIT_MST.ndjson").isFile() || !sub("mst").isDirectory()) {
            log.i("The game's data is not installed yet; the Vision pack waits."); return;
        }
        res.packFound = true;
        receipt = readJson(new File(vdir, "receipt.json"));
        packStamp = pack.length() + ":" + pack.lastModified() + "|L" + LOADER_VERSION;
        zip = new ZipFile(pack);
        try {
            prefix = findPrefix();
            JSONObject man = new JSONObject(new String(entry("manifest.json"), StandardCharsets.UTF_8));
            if (!String.valueOf(man.optString("schema")).startsWith("vision-pack/")) throw new IOException("This is not a Vision pack (no vision-pack manifest).");
            String tooNew = minLoaderProblem(man);
            if (tooNew != null) { log.i(tooNew); res.refused = true; return; }   // refuse BEFORE touching anything: no backup, no game file, no receipt
            res.packName = man.optJSONArray("units") == null ? "pack" : man.getJSONArray("units").length() + " unit(s)";
            log.i("Vision pack: " + res.packName + ", made " + man.optString("made") + " for " + man.optString("game_data"));
            Set<String> names = entryNames();
            // 1 + 2: client and engine tables
            for (String n : names) {
                final String full = n;
                String rel = strip(n);
                Matcher m = Pattern.compile("^tables/(client|engine)/(F_[A-Z0-9_]+?)(?:\\.rows\\.json|\\.ndjson)$").matcher(rel);
                if (!m.find()) continue;
                final String kind = m.group(1), table = m.group(2);
                step("table " + kind + " " + table, new Job() { public void run() throws Exception {
                    File target;
                    if (kind.equals("client")) {
                        String token = CLIENT_TOKENS.get(table);
                        if (token == null) throw new IOException("unknown client table (skipped)");
                        target = find(sub("mst"), "^Ver\\d+_" + token + "\\.dat$");
                        // Some installed tables are the game's encrypted form (one base64 AES line per row, e.g. Ver213_0vf1STU2.dat). Plain rows would not parse there:
                        // use the pack's encrypted copy (tables/client_enc/<table>__<token>.lines, made with the table's own key) and put it after the game's lines.
                        if (!plainRows(target)) {
                            String enc = null; for (String e2 : entryNames()) if (strip(e2).equals("tables/client_enc/" + table + "__" + token + ".lines")) enc = e2;
                            if (enc == null) throw new IOException("the game's copy is encrypted and the pack has no encrypted rows (skipped)");
                            mergeEncLines(target, lines(enc)); return;
                        }
                    } else {
                        target = new File(files, "exvius/data/static/mst_decoded/" + table + ".ndjson");
                        // u22 hotfix: a phone without the engine copy of F_OVER_DRIVE_MST gets it seeded from its own client Overdrive table (same rows), so the pack's Overdrives go in.
                        if (!target.isFile() && table.equals("F_OVER_DRIVE_MST")) seedEngineOverDrive(target);
                    }
                    mergeLines(target, lines(full), ROWS);
                }});
            }
            // 3 + 4: text (client and engine)
            for (String n : names) {
                final String full = n; String rel = strip(n);
                Matcher c = Pattern.compile("^text/client/(F_TEXT_[A-Z0-9_]+?)__([A-Za-z0-9]+)\\.txt$").matcher(rel);
                Matcher e = Pattern.compile("^text/(F_TEXT_[A-Z0-9_]+?)\\.ndjson$").matcher(rel);
                if (c.find()) {
                    final String token = c.group(2);
                    step("text client " + c.group(1), new Job() { public void run() throws Exception {
                        mergeLines(find(sub("localized_texts/en"), "^Ver\\d+_" + token + "\\.dat$"), lines(full), TEXT);
                    }});
                } else if (e.find()) {
                    final String table = e.group(1);
                    step("text engine " + table, new Job() { public void run() throws Exception {
                        mergeLines(new File(files, "exvius/data/static/text_decoded/" + table + ".ndjson"), lines(full), TEXT_JSON);
                    }});
                }
            }
            // 4b: lines of the PREVIOUS pack in files the new pack no longer touches (e.g. text files it dropped). Only when every step above worked.
            if (res.failed == 0) cleanOldLines();
            // 5: art
            step("unit art (CPK)", new Job() { public void run() throws Exception { mergeArt(); } });
            // 5b: Vision Card pictures (art/visioncard) -> the newest game visioncard CPK, same overlay as the unit art
            if (hasEntry("art/visioncard/")) step("vision card art (CPK)", new Job() { public void run() throws Exception { mergeCardArt(); } });
            // 6: loose banner pictures (files/en/sd/static_banner/gacha/main|sub), where the client looks first
            step("banner pictures (loose)", new Job() { public void run() throws Exception { installLooseBanners(); } });
            // 6b: Boss maker enemy art (art/monster) -> the newest game monster1b_common CPK; event tiles -> files/en/sd/area, where the event list looks first
            if (hasEntry("art/monster/")) step("boss enemy art (CPK)", new Job() { public void run() throws Exception { mergeMonsterArt(); } });
            step("event tiles (loose)", new Job() { public void run() throws Exception { installLooseEventTiles(); } });
            // 7: summon banner
            step("summon banner", new Job() { public void run() throws Exception { mergeRules(); } });
            // 8: art files of the previous pack that this pack does not use (card art, unit art, summon list): the game's own copy goes back. Only when every step above worked.
            if (res.failed == 0) { try { cleanOldArt(); } catch (Killed k) { throw k; } catch (Throwable t) { log.i("     old pack art could not be cleaned (left as it is): " + t); } }
        } finally { try { zip.close(); } catch (IOException ignored) {} }
        writeJson(new File(vdir, "receipt.json"), receipt);
    }

    /** The game keeps client data under filesDir; some builds put it one folder lower, under native/. */
    private File sub(String p) { File a = new File(files, p), b = new File(files, "native/" + p); return a.isDirectory() || !b.isDirectory() ? a : b; }

    /** True when this exact pack was already merged into this exact file (the file has not changed since). Saves re-reading big files on every start. */
    private boolean fresh(File f) {
        JSONObject st = receipt.optJSONObject("stamps");
        return st != null && (packStamp + "|" + f.length() + ":" + f.lastModified()).equals(st.optString(relative(f), ""));
    }
    private void mark(File f) throws Exception {
        JSONObject st = receipt.optJSONObject("stamps"); if (st == null) { st = new JSONObject(); receipt.put("stamps", st); }
        st.put(relative(f), packStamp + "|" + f.length() + ":" + f.lastModified());
    }

    private void saveReceipt() throws Exception { writeJson(new File(vdir, "receipt.json"), receipt); }
    private JSONObject writtenObj() throws Exception { JSONObject w = receipt.optJSONObject("written"); if (w == null) { w = new JSONObject(); receipt.put("written", w); } return w; }
    /** Puts tmp in place of target. The receipt is saved FIRST with what the file will be, so a kill right after the swap is recognised on the next start
     *  (the game's saved original copy is kept, and Remove knows the file is ours). Rename replaces the file in one step. */
    private void swap(File tmp, File target, String rel, String writtenValue, String curValue, String what) throws Exception {
        JSONObject w = writtenObj(), pv = receipt.optJSONObject("prev"); if (pv == null) { pv = new JSONObject(); receipt.put("prev", pv); }
        if (ours(rel, curValue)) pv.put(rel, curValue); else pv.remove(rel);   // the file as it is right now, if it is ours (so a kill before the swap still knows it)
        w.put(rel, writtenValue); saveReceipt(); tick();
        if (!tmp.renameTo(target)) { tmp.delete(); throw new IOException(what); }
        tick();
        pv.remove(rel);   // swapped: only the new value describes the file now (saved with the next receipt write)
    }
    /** True when the file is exactly what we wrote: the receipt's value, or (after a kill between the written-ahead receipt and the swap) the value from before. */
    private boolean ours(String rel, String now) { return isOurs(receipt, rel, now); }
    static boolean isOurs(JSONObject receipt, String rel, String now) {
        JSONObject w = receipt.optJSONObject("written"), pv = receipt.optJSONObject("prev");
        return (w != null && now.equals(w.optString(rel, ""))) || (pv != null && pv.has(rel) && now.equals(pv.optString(rel, "")));
    }

    private interface Job { void run() throws Exception; }
    private void step(String name, Job j) {
        res.steps++;
        try { j.run(); log.i("OK   " + name); }
        catch (Killed k) { throw k; } catch (Throwable t) { fail(name, t); }
    }
    private void fail(String name, Throwable t) { res.failed++; res.notes.add(name); log.i("SKIP " + name + ": " + t.getClass().getSimpleName() + " " + t.getMessage()); }
    private void finish() { log.i("Done: " + res.steps + " steps, " + res.failed + " skipped."); }

    // ---------------------------------------------------------------------------------------------- pack access
    private Set<String> entryNames() {
        Set<String> s = new TreeSet<>();
        for (Enumeration<? extends ZipEntry> e = zip.entries(); e.hasMoreElements(); ) { ZipEntry z = e.nextElement(); if (!z.isDirectory() && z.getName().startsWith(prefix)) s.add(z.getName()); }
        return s;
    }
    private String strip(String n) { return n.substring(prefix.length()); }
    private String findPrefix() throws IOException {
        for (Enumeration<? extends ZipEntry> e = zip.entries(); e.hasMoreElements(); ) {
            String n = e.nextElement().getName();
            if (n.equals("manifest.json")) return "";
            if (n.endsWith("/manifest.json") && n.indexOf('/') == n.lastIndexOf('/')) return n.substring(0, n.indexOf('/') + 1);
        }
        throw new IOException("The zip has no manifest.json.");
    }
    private byte[] entry(String rel) throws IOException {
        ZipEntry z = zip.getEntry(prefix + rel); if (z == null) throw new FileNotFoundException(rel);
        if (z.getSize() > 200L * 1024 * 1024) throw new IOException("file too big: " + rel);
        try (InputStream in = zip.getInputStream(z)) { return readAll(in); }
    }
    private List<String> lines(String fullName) throws IOException {
        byte[] b; try (InputStream in = zip.getInputStream(zip.getEntry(fullName))) { b = readAll(in); }
        List<String> out = new ArrayList<>();
        for (String l : new String(b, StandardCharsets.ISO_8859_1).split("\r?\n")) if (!l.trim().isEmpty()) out.add(l);
        return out;
    }

    // ---------------------------------------------------------------------------------------------- rows and text
    /** Looks only at the start of the line (the ID or text key is always first), so big tables are scanned quickly. */
    private static boolean isCustomBytes(byte[] lb, int kind) { return isCustom(new String(lb, 0, Math.min(lb.length, 200), StandardCharsets.ISO_8859_1), kind); }
    private static boolean isCustom(String line, int kind) {
        if (kind == ROWS) return ROW_ID.matcher(line).find();
        if (kind == TEXT) { int i = line.indexOf('^'); return TEXT_KEY_ID.matcher(i < 0 ? line : line.substring(0, i)).find(); }
        Matcher m = ENGINE_TEXT_KEY.matcher(line); return m.find() && TEXT_KEY_ID.matcher(m.group(1)).find();
    }

    /** Engine F_OVER_DRIVE_MST missing: copy the phone's client Overdrive table (plain JSON rows, identical content) into its place and remember that we created the file, so Remove deletes it again. */
    private void seedEngineOverDrive(File target) throws Exception {
        File client;
        try { client = find(sub("mst"), "^Ver\\d+_" + CLIENT_TOKENS.get("F_OVER_DRIVE_MST") + "\\.dat$"); } catch (FileNotFoundException e) { return; }   // no client table either: the step is skipped as before
        if (!plainRows(client)) return;
        target.getParentFile().mkdirs();
        copy(client, target);
        JSONArray cr = receipt.optJSONArray("created"); if (cr == null) { cr = new JSONArray(); receipt.put("created", cr); }
        String rel = relative(target); boolean has = false; for (int i = 0; i < cr.length(); i++) if (rel.equals(cr.optString(i))) has = true;
        if (!has) cr.put(rel);
        saveReceipt();
        log.i("     " + rel + ": was missing; made from the phone's client Overdrive table " + client.getName());
    }

    /** Old 77x lines out, the pack's lines in, everything else byte for byte as it was. */
    void mergeLines(File target, List<String> add, int kind) throws Exception {
        if (target == null || !target.isFile()) throw new FileNotFoundException("game file not found");
        for (String l : add) if (!isCustom(l, kind)) throw new IOException("pack line is outside the reserved ID range; table skipped to protect game rows");
        String rel = relative(target); touched.add(rel);
        if (fresh(target)) return;
        File tmp = new File(target.getPath() + ".vision.tmp");
        MessageDigest curSha = MessageDigest.getInstance("SHA-256"), outSha = MessageDigest.getInstance("SHA-256");
        boolean crlf = false; long removed = 0, kept = 0;
        final byte[] NL = {'\n'}, CRNL = {'\r', '\n'};
        try (InputStream in = new FileInputStream(target); OutputStream out = new BufferedOutputStream(new FileOutputStream(tmp), 1 << 16)) {
            byte[] buf = new byte[1 << 16]; ByteArrayOutputStream carry = new ByteArrayOutputStream(); int n;
            while ((n = in.read(buf)) > 0) {
                curSha.update(buf, 0, n);
                int start = 0;
                for (int i = 0; i < n; i++) {
                    if (buf[i] != '\n') continue;
                    byte[] lb;
                    if (carry.size() > 0) { carry.write(buf, start, i - start); lb = carry.toByteArray(); carry.reset(); } else lb = Arrays.copyOfRange(buf, start, i);
                    start = i + 1;
                    boolean cr = lb.length > 0 && lb[lb.length - 1] == '\r'; if (cr) { crlf = true; lb = Arrays.copyOf(lb, lb.length - 1); }
                    if (isCustomBytes(lb, kind)) removed++;
                    else { kept++; byte[] e = cr ? CRNL : NL; out.write(lb); out.write(e); outSha.update(lb); outSha.update(e); }
                }
                carry.write(buf, start, n - start);
            }
            if (carry.size() > 0) { // last line had no newline
                byte[] lb = carry.toByteArray();
                if (isCustomBytes(lb, kind)) removed++; else { kept++; out.write(lb); out.write(NL); outSha.update(lb); outSha.update(NL); }
            }
            for (String l : add) { byte[] b = l.getBytes(StandardCharsets.ISO_8859_1); byte[] nl = crlf ? CRNL : NL; out.write(b); out.write(nl); outSha.update(b); outSha.update(nl); }
        }
        String curHex = hex(curSha.digest()), outHex = hex(outSha.digest());
        JSONObject written = receipt.optJSONObject("written"); if (written == null) { written = new JSONObject(); receipt.put("written", written); }
        if (curHex.equals(outHex)) { tmp.delete(); written.put(rel, curHex); mark(target); log.i("     " + rel + ": already up to date (" + add.size() + " rows)"); return; }
        // keep an untouched copy of the game's own file (taken when the file is new to us or the game replaced it)
        File bak = new File(vdir, "backups/" + rel.replace('/', '_') + ".orig");
        if (!bak.isFile() || !ours(rel, curHex)) {
            bak.getParentFile().mkdirs();
            if (removed == 0) copy(target, bak); else { /* file already had 77x rows from an older pack: keep a cleaned copy */ copyWithout(target, bak, kind); }
        }
        swap(tmp, target, rel, outHex, curHex, "could not swap in the new file");
        written.put(rel, outHex); mark(target); res.anyChange = true;
        log.i("     " + rel + ": removed " + removed + " old, added " + add.size() + ", kept " + kept);
    }

    /** An upgrade can drop whole files (the new pack has no F_TEXT_UNIT_AFFINITY...). Their old Vision lines would stay in the game's file for good, harmless but untidy:
     *  take them out again with the same merge (nothing added). The game's own lines stay byte for byte, and Remove still restores the original. */
    private void cleanOldLines() {
        cleanOldEnc();
        JSONObject written = receipt.optJSONObject("written"); if (written == null) return;
        List<String> rels = new ArrayList<>(); for (Iterator<String> it = written.keys(); it.hasNext();) rels.add(it.next());
        for (String rel : rels) {
            if (touched.contains(rel) || (receipt.optJSONObject("enc") != null && receipt.optJSONObject("enc").has(rel))) continue;
            int kind = rel.contains("localized_texts/") ? TEXT : rel.contains("text_decoded/") ? TEXT_JSON : (rel.contains("mst_decoded/") || rel.startsWith("mst/") || rel.contains("/mst/")) ? ROWS : -1;
            if (kind < 0) continue;
            File f = new File(files, rel); if (!f.isFile()) continue;
            try { mergeLines(f, new ArrayList<String>(), kind); } catch (Killed k) { throw k; } catch (Throwable t) { log.i("     old pack lines in " + rel + " could not be cleaned (left as they are): " + t); }
        }
    }

    /** A kill right after a swap used to leave a file that already holds our art with no receipt entry (so Remove would skip it). If our saved original copy is there, claim it again. */
    private void claimIfOurs(File target) throws Exception {
        JSONObject written = writtenObj(); String rel = relative(target);
        File bak = new File(vdir, "backups/" + rel.replace('/', '_') + ".orig");
        if (bak.isFile() && !written.has(rel)) written.put(rel, target.length() + ":" + target.lastModified());
    }

    /** Art files (unit art, Vision Card art, the summon list in game-assets.apk) an OLD pack changed that the new pack does not touch: put the game's own copy back.
     *  Only when the file is still exactly what we wrote (the game has not replaced it since). */
    private void cleanOldArt() throws Exception {
        JSONObject written = receipt.optJSONObject("written"); if (written == null) return;
        List<String> rels = new ArrayList<>(); for (Iterator<String> it = written.keys(); it.hasNext();) rels.add(it.next());
        for (String rel : rels) {
            if (touched.contains(rel) || !(rel.endsWith(".cpk") || rel.endsWith(".apk"))) continue;
            File f = new File(files, rel), bak = new File(vdir, "backups/" + rel.replace('/', '_') + ".orig");
            if (f.isFile() && bak.isFile() && ours(rel, f.length() + ":" + f.lastModified())) {
                copy(bak, f); res.anyChange = true; log.i("     old pack's changes in " + rel + " put back (this pack does not use that file)");
            }
            written.remove(rel); JSONObject st = receipt.optJSONObject("stamps"); if (st != null) st.remove(rel);
            if (bak.isFile()) bak.delete();
        }
        saveReceipt();
    }

    /** Encrypted tables: take the previous pack's rows out again (the game's own rows stay byte for byte). */
    private void cleanOldEnc() {
        JSONObject encAll = receipt.optJSONObject("enc"); if (encAll == null) return;
        List<String> rels = new ArrayList<>(); for (Iterator<String> it = encAll.keys(); it.hasNext();) rels.add(it.next());
        for (String rel : rels) {
            if (touched.contains(rel)) continue;
            File f = new File(files, rel);
            try {
                if (f.isFile()) { mergeEncLines(f, new ArrayList<String>()); }
                encAll.remove(rel); JSONObject nl = receipt.optJSONObject("encnl"); if (nl != null) nl.remove(rel);
            } catch (Killed k) { throw k; } catch (Throwable t) { log.i("     old pack rows in " + rel + " could not be cleaned (left as they are): " + t); }
        }
    }

    /** The game's file without our 77x lines; every other byte (CRLF line ends, a missing last newline) stays exactly as it was. */
    private void copyWithout(File src, File dst, int kind) throws IOException {
        File tmp = new File(dst.getPath() + ".part");
        try (InputStream in = new BufferedInputStream(new FileInputStream(src), 1 << 16); OutputStream o = new BufferedOutputStream(new FileOutputStream(tmp), 1 << 16)) {
            ByteArrayOutputStream line = new ByteArrayOutputStream(); int c;
            while (true) {
                c = in.read();
                if (c != '\n' && c >= 0) { line.write(c); continue; }
                if (c < 0 && line.size() == 0) break;
                byte[] lb = line.toByteArray(); line.reset(); int len = lb.length; if (len > 0 && lb[len - 1] == '\r') len--;
                if (!isCustomBytes(Arrays.copyOf(lb, len), kind)) { o.write(lb); if (c == '\n') o.write('\n'); }
                if (c < 0) break;
            }
        }
        tick(); moveOver(tmp, dst); tick();
    }

    // ---------------------------------------------------------------------------------------------- unit art -> game unit CPK
    private void mergeArt() throws Exception {
        Map<String, byte[]> add = new TreeMap<>();
        for (String n : entryNames()) {
            String rel = strip(n);
            if (rel.startsWith("art/unit/") && !rel.endsWith("/")) add.put(rel.substring("art/unit/".length()), entry(rel));
        }
        if (add.isEmpty()) { log.i("     no unit art in this pack"); return; }
        for (String n : add.keySet()) if (!OUR_ART.matcher(n).find()) throw new IOException("art file outside the reserved ID range: " + n);
        File dir = sub("common_lang/sd/unit");
        File target = pickUnitCpk(dir);
        if (target == null) throw new FileNotFoundException("no game unit art pack found in " + dir);
        touched.add(relative(target));
        if (fresh(target)) return;
        if (Cpk.holdsExactly(target, add, OUR_ART)) { claimIfOurs(target); mark(target); log.i("     " + target.getName() + ": art already inside"); return; }
        File bak = new File(vdir, "backups/" + relative(target).replace('/', '_') + ".orig");
        File tmp = new File(target.getPath() + ".vision.tmp");
        String rel = relative(target); JSONObject written = receipt.optJSONObject("written"); if (written == null) { written = new JSONObject(); receipt.put("written", written); }
        String stamp = target.length() + ":" + target.lastModified();
        // If this is not the file we wrote last time (first run, or the game replaced it), keep it as the untouched original.
        if (!bak.isFile() || (!ours(rel, stamp) && !(Cpk.cleanBackup(bak, OUR_ART) && Cpk.hasOurs(target, OUR_ART)))) { bak.getParentFile().mkdirs(); copy(target, bak); }   // receipt lost: keep a clean saved copy while the file still holds our art
        Cpk.merge(bak, add, OUR_ART, tmp);
        // Check what we wrote before using it.
        if (!Cpk.holdsExactly(tmp, add, OUR_ART)) { tmp.delete(); throw new IOException("the new art pack did not read back correctly"); }
        swap(tmp, target, rel, tmp.length() + ":" + tmp.lastModified(), stamp, "could not swap in the new art pack");
        written.put(rel, target.length() + ":" + target.lastModified()); mark(target); res.anyChange = true;
        log.i("     " + target.getName() + ": added " + add.size() + " art files");
    }

    private boolean hasEntry(String prefix) throws IOException { for (String n : entryNames()) if (strip(n).startsWith(prefix) && !strip(n).endsWith("/")) return true; return false; }
    /** True when the installed table holds plain JSON rows (first non-empty line starts with '{'); false for the encrypted form. */
    static boolean plainRows(File f) throws IOException {
        try (BufferedReader r = new BufferedReader(new InputStreamReader(new FileInputStream(f), StandardCharsets.ISO_8859_1))) {
            String l; while ((l = r.readLine()) != null) { l = l.trim(); if (!l.isEmpty()) return l.startsWith("{"); } }
        return true;
    }
    /** Encrypted table: the game's untouched copy (taken the first time) + the pack's rows after it. Running twice changes nothing; Remove puts the copy back.
     *  Kill-safe: the encryption has a fixed IV, so the pack's rows are the same bytes every time. They are (a) taken out again whenever the saved original is made
     *  (so a file that already holds our rows is never mistaken for the game's original) and (b) written to the receipt before the swap (so a pack switch, or a
     *  receipt lost in a kill, still knows which rows are ours). */
    void mergeEncLines(File target, List<String> add) throws Exception {
        String rel = relative(target); touched.add(rel);
        if (fresh(target)) return;
        JSONObject written = writtenObj();
        JSONObject encAll = receipt.optJSONObject("enc"); if (encAll == null) { encAll = new JSONObject(); receipt.put("enc", encAll); }
        JSONObject encNl = receipt.optJSONObject("encnl"); if (encNl == null) { encNl = new JSONObject(); receipt.put("encnl", encNl); }
        Set<String> ours = new HashSet<>(add); JSONArray prev = encAll.optJSONArray(rel);
        if (prev != null) for (int i = 0; i < prev.length(); i++) ours.add(prev.getString(i));
        File bak = new File(vdir, "backups/" + rel.replace('/', '_') + ".orig");
        String cur = sha(target);
        if (!bak.isFile() || !ours(rel, cur)) { bak.getParentFile().mkdirs(); copyWithoutLines(target, bak, ours, encNl.optBoolean(rel, false)); }
        boolean addNl = lastByte(bak) != '\n' && bak.length() > 0;
        File tmp = new File(target.getPath() + ".vision.tmp");
        try (InputStream in = new FileInputStream(bak); OutputStream o = new BufferedOutputStream(new FileOutputStream(tmp), 1 << 16)) {
            byte[] buf = new byte[1 << 16]; int n; while ((n = in.read(buf)) > 0) o.write(buf, 0, n);
            if (addNl) o.write('\n');
            for (String l : add) { o.write(l.getBytes(StandardCharsets.ISO_8859_1)); o.write('\n'); }
        }
        String out = sha(tmp);
        JSONArray mine = new JSONArray(); for (String l : add) mine.put(l);
        if (out.equals(cur)) { tmp.delete(); written.put(rel, cur); encAll.put(rel, mine); if (addNl && !add.isEmpty()) encNl.put(rel, true); mark(target); log.i("     " + rel + ": already up to date (" + add.size() + " encrypted rows)"); return; }
        JSONArray all = new JSONArray(); for (String l : ours) all.put(l);
        encAll.put(rel, all); if (addNl && !ours.isEmpty()) encNl.put(rel, true);       // written ahead: every row that may be in the file
        swap(tmp, target, rel, out, cur, "could not swap in the new file");
        encAll.put(rel, mine);                                                            // now only this pack's rows are in it
        written.put(rel, out); mark(target); res.anyChange = true;
        log.i("     " + rel + ": encrypted table, added " + add.size() + " rows after the game's own");
    }
    static int lastByte(File f) throws IOException {
        try (RandomAccessFile r = new RandomAccessFile(f, "r")) { if (r.length() == 0) return -1; r.seek(r.length() - 1); return r.read(); }
    }
    /** Copy src to dst without the lines in drop (exact match, ignoring a trailing CR); every other byte stays as it was. addedNl: we once added a newline to a file that had none;
     *  when rows were dropped, take that newline back off so the copy is the game's original byte for byte. */
    static int copyWithoutLines(File src, File dst, Set<String> drop, boolean addedNl) throws IOException {
        File tmp = new File(dst.getPath() + ".part"); int dropped = 0;
        try (InputStream in = new BufferedInputStream(new FileInputStream(src), 1 << 16); OutputStream o = new BufferedOutputStream(new FileOutputStream(tmp), 1 << 16)) {
            ByteArrayOutputStream line = new ByteArrayOutputStream(); int c;
            while (true) {
                c = in.read();
                if (c != '\n' && c >= 0) { line.write(c); continue; }
                if (c < 0 && line.size() == 0) break;
                byte[] lb = line.toByteArray(); line.reset(); int len = lb.length; if (len > 0 && lb[len - 1] == '\r') len--;
                String t = new String(lb, 0, len, StandardCharsets.ISO_8859_1);
                if (!t.isEmpty() && drop.contains(t)) dropped++; else { o.write(lb); if (c == '\n') o.write('\n'); }
                if (c < 0) break;
            }
        }
        if (dropped > 0 && addedNl && lastByte(tmp) == '\n') { try (RandomAccessFile r = new RandomAccessFile(tmp, "rw")) { r.setLength(r.length() - 1); } }
        tick(); moveOver(tmp, dst); tick();
        return dropped;
    }
    static void moveOver(File tmp, File dst) throws IOException {
        if (!tmp.renameTo(dst)) { dst.delete(); if (!tmp.renameTo(dst)) throw new IOException("copy failed"); }   // rename replaces in one step; delete only if the phone refuses that
    }
    // ---------------------------------------------------------------------------------------------- Vision Card art -> game visioncard CPK
    private void mergeCardArt() throws Exception {
        Map<String, byte[]> add = new TreeMap<>();
        for (String n : entryNames()) { String rel = strip(n); if (rel.startsWith("art/visioncard/") && !rel.endsWith("/")) add.put(rel.substring("art/visioncard/".length()), entry(rel)); }
        for (String n : add.keySet()) if (!OUR_ART.matcher(n).find()) throw new IOException("card art file outside the reserved ID range: " + n);
        File dir = sub("common_lang/sd/visioncard");
        File[] fs = dir.listFiles(); File target = null; int best = -1;
        Pattern p = Pattern.compile("^Ver(\\d+)_visioncard(\\d+)_common\\.cpk$");
        if (fs != null) for (File f : fs) { Matcher m = p.matcher(f.getName()); if (!m.find()) continue; int score = Integer.parseInt(m.group(2)) * 100000 + Integer.parseInt(m.group(1)); if (score > best) { best = score; target = f; } }
        if (target == null) throw new FileNotFoundException("no game visioncard art pack found in " + dir);
        touched.add(relative(target));
        if (fresh(target)) return;
        if (Cpk.holdsExactly(target, add, OUR_ART)) { claimIfOurs(target); mark(target); log.i("     " + target.getName() + ": card art already inside"); return; }
        File bak = new File(vdir, "backups/" + relative(target).replace('/', '_') + ".orig");
        File tmp = new File(target.getPath() + ".vision.tmp");
        String rel = relative(target); JSONObject written = receipt.optJSONObject("written"); if (written == null) { written = new JSONObject(); receipt.put("written", written); }
        String stamp = target.length() + ":" + target.lastModified();
        if (!bak.isFile() || (!ours(rel, stamp) && !(Cpk.cleanBackup(bak, OUR_ART) && Cpk.hasOurs(target, OUR_ART)))) { bak.getParentFile().mkdirs(); copy(target, bak); }   // receipt lost: keep a clean saved copy while the file still holds our art
        Cpk.merge(bak, add, OUR_ART, tmp);
        if (!Cpk.holdsExactly(tmp, add, OUR_ART)) { tmp.delete(); throw new IOException("the new card art pack did not read back correctly"); }
        swap(tmp, target, rel, tmp.length() + ":" + tmp.lastModified(), stamp, "could not swap in the new card art pack");
        written.put(rel, target.length() + ":" + target.lastModified()); mark(target); res.anyChange = true;
        log.i("     " + target.getName() + ": added " + add.size() + " card art files");
    }

    static File pickUnitCpk(File dir) {
        File[] fs = dir.listFiles(); if (fs == null) return null;
        File best = null; long bestUnit = -1;
        Pattern p = Pattern.compile("^Ver(\\d+)_unit(\\d+)_common\\.cpk$");
        for (File f : fs) {
            Matcher m = p.matcher(f.getName()); if (!m.find()) continue;
            int unit = Integer.parseInt(m.group(2)), ver = Integer.parseInt(m.group(1));
            // Elvlin's community/JP art lives in unit6 (his restore_jp_art default is the newest one); use it when present, else the highest numbered unit pack.
            long score = (unit == 6 ? 1000000L : unit) * 100000L + ver;
            if (score > bestUnit) { bestUnit = score; best = f; }
        }
        return best;
    }

    // ---------------------------------------------------------------------------------------------- banner (game-assets.apk)
    private void mergeRules() throws Exception {
        Map<String, byte[]> add = new TreeMap<>(); List<JSONObject> banners = new ArrayList<>(); JSONObject nvCards = null, visEnc = null, visArch = null, visArt = null, raidArch = null, raidLinks = null, raidOffers = null, raidShops = null;
        for (String n : entryNames()) {
            String rel = strip(n);
            if (!rel.startsWith("rules/") || rel.endsWith("/")) continue;
            byte[] b = entry(rel);
            if (rel.equals("rules/nv_vision_cards.json")) { nvCards = new JSONObject(new String(b, StandardCharsets.UTF_8)); continue; }
            // Boss maker: battle bundles, event list entries and event tile entries, each merged into the game's own file below
            if (rel.equals("rules/vision_encounters.json")) { visEnc = new JSONObject(new String(b, StandardCharsets.UTF_8)); continue; }
            if (rel.equals("rules/vision_event_archive.json")) { visArch = new JSONObject(new String(b, StandardCharsets.UTF_8)); continue; }
            if (rel.equals("rules/vision_event_art.json")) { visArt = new JSONObject(new String(b, StandardCharsets.UTF_8)); continue; }
            // u21 Vision raids (docs/VISION-RAID-PACK-SPEC.md): each merged into the game's own raid / coin summon / shop file below
            if (rel.equals("rules/vision_raid_archive.json")) { raidArch = new JSONObject(new String(b, StandardCharsets.UTF_8)); continue; }
            if (rel.equals("rules/vision_raid_summon_links.json")) { raidLinks = new JSONObject(new String(b, StandardCharsets.UTF_8)); continue; }
            if (rel.equals("rules/vision_raid_summon_offers.json")) { raidOffers = new JSONObject(new String(b, StandardCharsets.UTF_8)); continue; }
            if (rel.equals("rules/vision_shops.json")) { raidShops = new JSONObject(new String(b, StandardCharsets.UTF_8)); continue; }
            if (rel.startsWith("rules/vision_battle_index/")) continue;   // the same rows as the bundles, kept for checking only
            if (rel.startsWith("rules/summon/full/")) {
                JSONObject j = new JSONObject(new String(b, StandardCharsets.UTF_8));
                if (!String.valueOf(j.optString("id")).matches("777\\d{4}")) throw new IOException("banner id outside 7770001-7779999");
                if (coinBanner(j)) checkCoinBanner(j);   // u22: a raid coin summon (normal or box), paid with a pack coin; its prizes are items/units, not a Vision unit pool
                else {
                JSONArray pool = j.optJSONArray("pool"); if (pool == null || pool.length() == 0) throw new IOException("banner has no pool");
                for (int i = 0; i < pool.length(); i++) if (!pool.getJSONObject(i).getString("unit_id").matches("77\\d{7}")) throw new IOException("banner pool has a non-Vision unit");
                }
                banners.add(j);
            } else if (!rel.startsWith("rules/assets/banner_art/")) throw new IOException("unexpected rules file: " + rel);
            add.put("assets/" + rel, b);
        }
        final boolean raids = raidArch != null || raidLinks != null || raidOffers != null || raidShops != null;
        if (raids && visArch == null) throw new IOException("raid files need rules/vision_event_archive.json (the raid is a Vision event)");
        final boolean events = visEnc != null || visArch != null || visArt != null || raids, haveBanners = !banners.isEmpty();
        if (!haveBanners && !events) { log.i("     no banner in this pack"); return; }
        if (!haveBanners) log.i("     no banner in this pack; boss events only");
        // A banner whose own pictures are not in the pack is REFUSED. It is never shown with another banner's picture.
        final String packArtDir = "assets/rules/assets/banner_art/"; Set<String> packArt = new HashSet<>();
        for (Map.Entry<String, byte[]> pe : add.entrySet()) {
            String pk = pe.getKey(); if (!pk.startsWith(packArtDir)) continue; String pn = pk.substring(packArtDir.length()); byte[] pb = pe.getValue();
            if (!pn.contains("/") && pb.length >= 24 && (pb[0] & 0xff) == 0x89 && pb[1] == 'P' && pb[2] == 'N' && pb[3] == 'G') packArt.add(pn);
        }
        for (Iterator<JSONObject> it = banners.iterator(); it.hasNext();) {
            JSONObject rb = it.next(); JSONObject ra = rb.optJSONObject("art");
            String rbn = ra == null ? "" : ra.optString("banner", ""), rdn = ra == null ? "" : ra.optString("detail_banner", "");
            if (!packArt.contains(rbn) || !packArt.contains(rdn)) { log.i("     banner " + rb.optString("id") + " REFUSED, not added: its picture(s) are missing from the pack (list: '" + rbn + "', detail: '" + rdn + "')"); it.remove(); }
        }
        if (haveBanners && banners.isEmpty()) throw new IOException("no banner was added: its pictures are missing from the pack");
        File apk = new File(files, "exvius/data/static/client/game-assets.apk");
        if (!apk.isFile()) throw new FileNotFoundException("game-assets.apk not found");
        // already done? Only trust the stamp when the pictures and the summon entries really are in the file (an older build marked it done without the picture list).
        touched.add(relative(apk));
        if (fresh(apk) && (!haveBanners || bannerComplete(apk, add, banners))) return;
        int added = 0;
        if (haveBanners) {
        byte[] idxBytes; String indexName = "assets/rules/summon/index.json";
        try (ZipFile gz = new ZipFile(apk)) { ZipEntry ie = gz.getEntry(indexName); if (ie == null) throw new IOException("summon list not found in game-assets"); try (InputStream in = gz.getInputStream(ie)) { idxBytes = readAll(in); } }
        JSONObject idx = new JSONObject(new String(idxBytes, StandardCharsets.UTF_8));
        // u22: box coin summons need the game's raid box support (its own raid summons are type "box" with box_base_id). Without it, the
        // raid design's fallback: the same banner as a NORMAL coin summon whose pool is its reward_pool, and its offer becomes "normal".
        boxFallbackCoins.clear();
        if (!gameHasBoxes(idxBytes)) for (ListIterator<JSONObject> li = banners.listIterator(); li.hasNext();) { JSONObject bb = li.next(); if (!bb.has("boxes")) continue;
            JSONObject nb = asNormalCoinSummon(bb); li.set(nb); add.put("assets/rules/summon/full/" + bb.optString("id") + ".json", nb.toString(1).getBytes(StandardCharsets.UTF_8));
            boxFallbackCoins.add(String.valueOf(bb.getJSONObject("cost").opt("item_id")));
            log.i("     box summon " + bb.optString("id") + ": this game has no raid box summons, added as a normal coin summon (fallback)"); }
        JSONArray all = idx.getJSONArray("banners"), outBanners = new JSONArray();
        for (int i = 0; i < all.length(); i++) { JSONObject b = all.getJSONObject(i); if (!b.optString("id").startsWith("777")) outBanners.put(b); }
        // ---- art safety: the game only serves banner pictures that are listed in banner_art/index.json, and every file a banner row names must exist.
        final String artDir = "assets/rules/assets/banner_art/", artIndexName = artDir + "index.json";
        Set<String> inApk = new HashSet<>(); byte[] artIdxBytes = null;
        try (ZipFile gz = new ZipFile(apk)) {
            for (Enumeration<? extends ZipEntry> en = gz.entries(); en.hasMoreElements();) { String n = en.nextElement().getName(); if (n.startsWith(artDir) && !n.endsWith("/") && !n.equals(artIndexName)) inApk.add(n.substring(artDir.length())); }
            ZipEntry ae = gz.getEntry(artIndexName); if (ae == null) throw new IOException("banner picture list not found in game-assets");
            try (InputStream in = gz.getInputStream(ae)) { artIdxBytes = readAll(in); }
        }
        JSONArray oldArtIdx = new JSONArray(new String(artIdxBytes, StandardCharsets.UTF_8));
        Set<String> deliverable = new LinkedHashSet<>(); // names the game will really serve
        for (int i = 0; i < oldArtIdx.length(); i++) { String n = oldArtIdx.getString(i); if (inApk.contains(n) && !n.startsWith("vision_banner_")) deliverable.add(n); }
        Set<String> ours = new LinkedHashSet<>();
        for (String k : add.keySet()) if (k.startsWith(artDir)) {
            String n = k.substring(artDir.length());
            byte[] pb = add.get(k);
            if (n.contains("/") || pb.length < 24 || (pb[0] & 0xff) != 0x89 || pb[1] != 'P' || pb[2] != 'N' || pb[3] != 'G') { log.i("     banner picture skipped (not a png): " + n); continue; }
            ours.add(n);
        }
        // anything in add/ under banner_art that is not a usable png must not be shipped
        for (Iterator<String> it = add.keySet().iterator(); it.hasNext();) { String k = it.next(); if (k.startsWith(artDir) && !ours.contains(k.substring(artDir.length()))) it.remove(); }
        deliverable.addAll(ours);
        // known-good animation / button names, taken from the game's own banners
        Map<String, Integer> animFiles = new HashMap<>(), animNames = new HashMap<>(), imgBtns = new HashMap<>();
        for (int i = 0; i < all.length(); i++) {
            JSONObject b0 = all.getJSONObject(i); if (b0.optString("id").startsWith("777")) continue; JSONObject a0 = b0.optJSONObject("art"); if (a0 == null) continue;
            count(animFiles, a0.optString("anime_file", "")); count(animNames, a0.optString("anime_name", "")); count(imgBtns, a0.optString("img_btn", ""));
        }
        JSONObject first = new JSONObject();
        List<String> newIds = new ArrayList<>();
        for (JSONObject b : banners) {
            JSONObject e = new JSONObject(b.toString());
            if (e.has("boxes")) {   // u22: list entry like the game's own raid boxes: empty box lists plus box_stock [prizes, copies]; the full prize lists stay in summon/full
                JSONArray bx = e.getJSONArray("boxes"), empty = new JSONArray(), stock = new JSONArray();
                for (int q = 0; q < bx.length(); q++) { JSONArray one = bx.getJSONArray(q); int copies = 0; for (int w = 0; w < one.length(); w++) copies += one.getJSONObject(w).getInt("copies"); empty.put(new JSONArray()); stock.put(new JSONArray().put(one.length()).put(copies)); }
                e.put("boxes", empty); e.put("box_stock", stock);
            }
            e.remove("reward_pool");
            for (String k : new String[]{"pool", "season", "historical_window", "pool_authored", "rate_notice", "region", "required_original_featured_units", "sources", "source", "provenance"}) e.remove(k);
            if (!e.has("release")) { String from = e.optJSONObject("schedule") == null ? "" : e.getJSONObject("schedule").optJSONObject("window") == null ? "" : e.getJSONObject("schedule").getJSONObject("window").optString("from", ""); e.put("release", from.length() >= 10 ? from.substring(0, 10) : "2026-01-01"); }
            // every file the row names must exist and be served (a banner that lacks its own pictures was already refused above)
            JSONObject art = e.optJSONObject("art"); if (art == null) { art = new JSONObject(); e.put("art", art); }
            String bn = art.optString("banner", ""), dn = art.optString("detail_banner", "");
            if (!deliverable.contains(bn) || !deliverable.contains(dn)) throw new IOException("banner " + e.optString("id") + " has a picture that would not be served; banner not added");
            art.put("banner", bn); art.put("detail_banner", dn); art.remove("detail_extra");
            art.put("anime_file", pick(art.optString("anime_file", ""), animFiles, "gacha_animation"));
            art.put("anime_name", pick(art.optString("anime_name", ""), animNames, "gacha_moogle_rare/anime"));
            art.put("img_btn", pick(art.optString("img_btn", ""), imgBtns, "gacha_btn_n"));
            // always at the top of the list, and on the first (Standard) tab
            e.remove("tab");
            JSONObject sch = e.optJSONObject("schedule"); if (sch == null) { sch = new JSONObject(); e.put("schedule", sch); }
            sch.put("disp_order", 99999999);
            outBanners.put(e); newIds.add(e.getString("id")); added++;
        }
        idx.put("banners", outBanners);
        // pinned FIRST in the Permanent list (the one the Summon screen opens on) and in Season 4; old Vision ids are removed first
        JSONArray groups = idx.getJSONArray("groups");
        for (int i = 0; i < groups.length(); i++) {
            JSONObject g = groups.getJSONObject(i); JSONArray ids = g.getJSONArray("ids"), keep = new JSONArray();
            for (int k = 0; k < ids.length(); k++) if (!String.valueOf(ids.get(k)).startsWith("777")) keep.put(ids.get(k));
            String gid = g.getString("id");
            if (gid.equals("standard") || gid.equals("season4")) { JSONArray merged = new JSONArray(); for (String id : newIds) merged.put(id); for (int k = 0; k < keep.length(); k++) merged.put(keep.get(k)); keep = merged; }
            g.put("ids", keep); g.put("count", keep.length());
        }
        JSONArray newArtIdx = new JSONArray(); for (String n : deliverable) newArtIdx.put(n);
        add.put(artIndexName, newArtIdx.toString().getBytes(StandardCharsets.UTF_8));
        add.put(indexName, idx.toString().getBytes(StandardCharsets.UTF_8));
        }
        // NV summon cards: the pack's entries (Vision units only) go into the game's assets/rules/nv_vision_cards.json, the table the server reads
        // for the Vision Card a summoned NV unit comes with. Built from the game's copy minus older Vision (777) entries; Remove puts the whole apk back.
        if (nvCards != null) {
            String nvName = "assets/rules/nv_vision_cards.json"; JSONObject base = new JSONObject();
            try (ZipFile gz = new ZipFile(apk)) { ZipEntry ne = gz.getEntry(nvName); if (ne != null) try (InputStream in = gz.getInputStream(ne)) { base = new JSONObject(new String(readAll(in), StandardCharsets.UTF_8)); } }
            JSONObject bu = base.optJSONObject("units"); if (bu == null) { bu = new JSONObject(); base.put("units", bu); }
            List<String> old = new ArrayList<>(); for (Iterator<String> it = bu.keys(); it.hasNext();) { String k = it.next(); if (k.startsWith("777")) old.add(k); }
            for (String k : old) bu.remove(k);
            JSONObject pu = nvCards.optJSONObject("units"); if (pu == null) throw new IOException("nv_vision_cards.json has no units");
            List<String> pk = new ArrayList<>(); for (Iterator<String> it = pu.keys(); it.hasNext();) pk.add(it.next()); Collections.sort(pk);
            for (String k : pk) { if (!k.matches("777\\d{6}")) throw new IOException("NV card entry outside the Vision range: " + k); bu.put(k, pu.getJSONObject(k)); }
            add.put(nvName, base.toString(1).getBytes(StandardCharsets.UTF_8));
            log.i("     NV summon cards: " + pk.size() + " Vision unit(s) for rules/nv_vision_cards.json");
        }
        // Boss maker events: inserted as TEXT right after the opening bracket of each file's list (event_encounters.json is ~26 MB, too big to parse on a
        // phone). The base is the game's original copy (our saved backup when game-assets already holds our changes), so nothing is ever inserted twice.
        if (events) {
            File evBak = new File(vdir, "backups/" + relative(apk).replace('/', '_') + ".orig");
            File base = evBak.isFile() && (ours(relative(apk), apk.length() + ":" + apk.lastModified()) || (bakIsCleanApk(evBak) && apkHasOurs(apk))) ? evBak : apk;   // receipt lost: the saved original is still the base
            try (ZipFile gz = new ZipFile(base)) {
                if (visEnc != null) { JSONObject ms = visEnc.getJSONObject("missions"); add.put("assets/rules/event_encounters.json", insertEntries(zipBytes(gz, "assets/rules/event_encounters.json"), "missions", '{', objectEntries(ms, "mission"))); log.i("     boss quests: " + ms.length() + " for rules/event_encounters.json"); }
                if (visArch != null) { JSONArray ev = visArch.getJSONArray("events"); List<String> parts = new ArrayList<>();
                    for (int i = 0; i < ev.length(); i++) { if (!ev.getJSONObject(i).optString("area").matches(BOSS_EVENT_ID)) throw new IOException("event outside the boss event range: " + ev.getJSONObject(i).optString("area")); parts.add(ev.getJSONObject(i).toString()); }
                    add.put("assets/rules/event_archive.json", insertEntries(zipBytes(gz, "assets/rules/event_archive.json"), "events", '[', parts)); log.i("     boss events: " + ev.length() + " for rules/event_archive.json"); }
                if (visArt != null) add.put("assets/rules/event_art.json", insertEntries(zipBytes(gz, "assets/rules/event_art.json"), "events", '{', objectEntries(visArt.getJSONObject("events"), "event tile")));
                // u18: the Vortex tiles come from rules/event_banner_tree.json, not from event_archive.json. Without an entry there the Vision events
                // were in no Vortex tile at all. Add our own "Vision Events" tile, FIRST on the Event tab and always shown, holding every pack event.
                if (visArch != null && gz.getEntry("assets/rules/event_banner_tree.json") != null) {
                    byte[] tree = visionTree(zipBytes(gz, "assets/rules/event_banner_tree.json"), visArch.getJSONArray("events"), entryNames());
                    if (tree != null) { add.put("assets/rules/event_banner_tree.json", tree); log.i("     Vortex: Vision Events tile added (first on the Event tab)"); }
                }
                if (raids) mergeRaids(gz, add, visArch, banners, raidArch, raidLinks, raidOffers, raidShops);
            }
        }
        // up to date already?
        if (zipHasAll(apk, add)) { claimIfOurs(apk); mark(apk); log.i("     game-assets.apk: banner already inside"); return; }
        File bak = new File(vdir, "backups/" + relative(apk).replace('/', '_') + ".orig");
        File tmp = new File(apk.getPath() + ".vision.tmp");
        JSONObject written = receipt.optJSONObject("written"); if (written == null) { written = new JSONObject(); receipt.put("written", written); }
        String rel = relative(apk), stamp = apk.length() + ":" + apk.lastModified();
        if (!bak.isFile() || (!ours(rel, stamp) && !(bakIsCleanApk(bak) && apkHasOurs(apk)))) { bak.getParentFile().mkdirs(); copy(apk, bak); }   // receipt lost: keep a clean saved copy while game-assets still holds our banners/cards/events
        ZipPatch.rewrite(bak, tmp, add);
        if (!zipHasAll(tmp, add)) { tmp.delete(); throw new IOException("the patched summon list did not read back correctly"); }
        swap(tmp, apk, rel, tmp.length() + ":" + tmp.lastModified(), stamp, "could not swap in game-assets");
        written.put(rel, apk.length() + ":" + apk.lastModified()); mark(apk); res.anyChange = true;
        log.i("     game-assets.apk: " + added + " banner(s), " + (events ? "boss events, " : "") + add.size() + " file(s) written");
    }


    // ---------------------------------------------------------------------------------------------- loose banner pictures
    /** Every real banner's pictures are loose files under files/en/sd/static_banner/gacha/main (list) and sub (detail). The client checks that
     *  path before it downloads anything, so a loose copy never triggers a download. Ours are listed in the receipt so Remove can delete them. */
    static final Pattern LOOSE_BANNER = Pattern.compile("^native/en/sd/static_banner/gacha/(main|sub)/(vision_banner_777\\d{4}(?:_\\d+)?\\.png)$");
    private void installLooseBanners() throws Exception {
        Map<String, byte[]> want = new TreeMap<>();
        for (String n : entryNames()) {
            Matcher m = LOOSE_BANNER.matcher(strip(n)); if (!m.find()) continue;
            byte[] b = entry(strip(n));
            if (b.length < 24 || (b[0] & 0xff) != 0x89 || b[1] != 'P' || b[2] != 'N' || b[3] != 'G') throw new IOException("not a png: " + strip(n));
            want.put("en/sd/static_banner/gacha/" + m.group(1) + "/" + m.group(2), b);
        }
        JSONArray old = receipt.optJSONArray("loose"); JSONArray now = new JSONArray(); int wrote = 0, gone = 0;
        if (old == null) { old = strayLoose("en/sd/static_banner/gacha/main", "vision_banner_777"); JSONArray o2 = strayLoose("en/sd/static_banner/gacha/sub", "vision_banner_777"); for (int i = 0; i < o2.length(); i++) old.put(o2.get(i)); }   // receipt lost: loose pictures an earlier pack left are still ours
        // write ahead: list every picture we may write (and the old ones) before touching any, so a kill part-way still leaves Remove a full list
        { Set<String> ahead = new TreeSet<>(want.keySet()); if (old != null) for (int i = 0; i < old.length(); i++) ahead.add(old.getString(i));
          JSONArray pre = new JSONArray(); for (String k : ahead) pre.put(k);
          if (!ahead.isEmpty() && (old == null || !old.toString().equals(pre.toString()))) { receipt.put("loose", pre); saveReceipt(); } }
        if (old != null) for (int i = 0; i < old.length(); i++) { String rel = old.getString(i); if (!want.containsKey(rel)) { File f = new File(files, rel); if (f.isFile() && f.getName().startsWith("vision_banner_777") && f.delete()) gone++; } }
        for (Map.Entry<String, byte[]> e : want.entrySet()) {
            File f = new File(files, e.getKey());
            if (!(f.isFile() && f.length() == e.getValue().length && Arrays.equals(readFile(f), e.getValue()))) {
                f.getParentFile().mkdirs(); File tmp = new File(f.getPath() + ".vision.tmp");
                try (OutputStream o = new FileOutputStream(tmp)) { o.write(e.getValue()); }
                tick(); if (f.exists()) f.delete();
                if (!tmp.renameTo(f)) { tmp.delete(); throw new IOException("could not write " + e.getKey()); }
                if (!Arrays.equals(readFile(f), e.getValue())) throw new IOException("banner picture did not read back: " + e.getKey());
                wrote++; res.anyChange = true;
            }
            now.put(e.getKey());
        }
        receipt.put("loose", now);
        if (want.isEmpty() && gone == 0) { log.i("     no loose banner pictures in this pack"); return; }
        log.i("     static_banner: " + want.size() + " picture(s) in place, " + wrote + " written, " + gone + " old removed");
    }

    // ---------------------------------------------------------------------------------------------- Boss maker (u13)
    static final String BOSS_EVENT_ID = "7736\\d{5}";
    static final Pattern BOSS_ART = Pattern.compile("^monster_(?:anime|cgg|idle_cgs|atk_cgs|icon)_7735\\d{5}\\.(?:png|csv)$");
    static final Pattern OUR_BOSS_KEY = Pattern.compile("\"773[56]\\d{5}\"\\s*:");
    static byte[] zipBytes(ZipFile z, String name) throws IOException {
        ZipEntry e = z.getEntry(name); if (e == null) throw new FileNotFoundException(name + " not found in game-assets");
        try (InputStream in = z.getInputStream(e)) { return readAll(in); }
    }
    /** "id":{...} texts for every key of o; every key must be a boss event id (7736xxxxx). */
    static List<String> objectEntries(JSONObject o, String what) throws Exception {
        List<String> keys = new ArrayList<>(); for (Iterator<String> it = o.keys(); it.hasNext();) keys.add(it.next()); Collections.sort(keys);
        List<String> out = new ArrayList<>();
        for (String k : keys) { if (!k.matches(BOSS_EVENT_ID)) throw new IOException(what + " outside the boss event range: " + k); out.add(JSONObject.quote(k) + ":" + o.getJSONObject(k).toString()); }
        return out;
    }
    static final String RAID_ITEM = "776\\d{6}";
    /** u21: raid rows, coin summon links and offers, and exchange shops, each inserted after the opening bracket of the game's own list (base = the original copy). */
    /** A stock raid/shop file from the base copy; refuses one that already holds a 77xxxxxxx id (not the original). */
    static byte[] raidBase(ZipFile gz, String n) throws Exception {
        byte[] b = zipBytes(gz, n);
        if (Pattern.compile("\"77\\d{7}\"").matcher(new String(b, StandardCharsets.ISO_8859_1)).find()) throw new IOException(n + " already holds Vision entries (base is not the original)");
        return b;
    }
    final Set<String> boxFallbackCoins = new HashSet<>();
    void mergeRaids(ZipFile gz, Map<String, byte[]> add, JSONObject visArch, List<JSONObject> banners, JSONObject ra, JSONObject rl, JSONObject ro, JSONObject rs) throws Exception {
        Map<String, JSONObject> evs = new HashMap<>(); JSONArray va = visArch.getJSONArray("events");
        for (int i = 0; i < va.length(); i++) evs.put(va.getJSONObject(i).optString("area"), va.getJSONObject(i));
        Map<String, JSONObject> byId = new HashMap<>(); for (JSONObject b : banners) byId.put(b.optString("id"), b); Set<String> bannerIds = byId.keySet();
        if (ra != null) { JSONArray ev = ra.getJSONArray("events"); List<String> parts = new ArrayList<>(); Set<String> coinsSeen = new HashSet<>(); JSONArray bonus = new JSONArray();
            for (int i = 0; i < ev.length(); i++) { JSONObject e = ev.getJSONObject(i); String id = e.optString("event_id"); JSONObject v = evs.get(id);
                if (!id.matches(BOSS_EVENT_ID) || v == null) throw new IOException("raid " + id + " is not one of this pack's Vision events");
                JSONArray ds = v.optJSONArray("dungeons"); Set<String> dset = new HashSet<>(); if (ds != null) for (int k = 0; k < ds.length(); k++) dset.add(ds.optString(k));
                if (!dset.contains(e.optString("dungeon_id"))) throw new IOException("raid " + id + ": dungeon_id is not one of the event's dungeons");
                JSONObject coin = e.optJSONObject("raid_coin"); if (coin != null && !String.valueOf(coin.opt("id")).matches(RAID_ITEM)) throw new IOException("raid " + id + ": raid_coin must be a pack item (776xxxxxx)");
                if (coin != null && !coinsSeen.add(String.valueOf(coin.opt("id")))) throw new IOException("raid " + id + ": its coin " + coin.opt("id") + " is already another raid's coin (every raid needs its own coin)");
                JSONArray bu = e.optJSONArray("bonus_units");   // u22: [{unit_ids: [777xxxxxx...], coin_bonus_percent: 1-200}], paid by the app (RaidBonus) at the next start
                if (bu != null) { if (coin == null) throw new IOException("raid " + id + ": bonus_units need a raid_coin");
                    JSONArray units = new JSONArray(); int pct = 0;
                    for (int k = 0; k < bu.length(); k++) { JSONObject u = bu.getJSONObject(k); JSONArray ids = u.getJSONArray("unit_ids"); int p = u.optInt("coin_bonus_percent", 0);
                        if (p < 1 || p > 200) throw new IOException("raid " + id + ": coin_bonus_percent must be 1-200");
                        for (int q = 0; q < ids.length(); q++) { String uid = ids.optString(q); if (!uid.matches("777\\d{6}") || uid.matches(RESERVED_TEST)) throw new IOException("raid " + id + ": bonus unit " + uid + " must be a Vision unit (777xxxxxx), never the reserved test unit"); units.put(new JSONObject().put("unit_id", uid).put("percent", p)); } }
                    bonus.put(new JSONObject().put("event_id", id).put("coin", coin).put("units", units)); }
                parts.add(e.toString()); }
            if (bonus.length() > 0) { add.put("assets/rules/" + RAID_BONUS_FILE, new JSONObject().put("version", 1).put("events", bonus).toString(1).getBytes(StandardCharsets.UTF_8)); log.i("     raid bonus units: " + bonus.length() + " raid(s)"); }
            add.put("assets/rules/raid_archive.json", insertTop(raidBase(gz, "assets/rules/raid_archive.json"), "events", '[', parts)); log.i("     raids: " + ev.length() + " for rules/raid_archive.json"); }
        if (rl != null) { JSONArray ls = rl.getJSONArray("links"); List<String> parts = new ArrayList<>();
            for (int i = 0; i < ls.length(); i++) { JSONObject l = ls.getJSONObject(i);
                if (!evs.containsKey(l.optString("event_id"))) throw new IOException("coin summon link for an event not in this pack: " + l.optString("event_id"));
                if (!bannerIds.contains(l.optString("gacha_id")) || !bannerIds.contains(l.optString("banner_id"))) throw new IOException("coin summon link must point at a pack banner (777NNNN): " + l.optString("gacha_id"));
                JSONObject cost = byId.get(l.optString("gacha_id")).optJSONObject("cost");
                if (cost == null || !"item".equals(cost.optString("kind")) || !String.valueOf(cost.opt("item_id")).matches(RAID_ITEM)) throw new IOException("coin summon banner " + l.optString("gacha_id") + " must cost a pack coin: cost {kind: item, item_id: 776xxxxxx}");
                parts.add(l.toString()); }
            add.put("assets/rules/raid_summon_links.json", insertTop(raidBase(gz, "assets/rules/raid_summon_links.json"), "links", '[', parts)); log.i("     coin summons: " + ls.length() + " for rules/raid_summon_links.json"); }
        if (ro != null) { JSONObject cs = ro.getJSONObject("currencies");
            List<String> parts = new ArrayList<>(); List<String> keys = new ArrayList<>(); for (Iterator<String> it = cs.keys(); it.hasNext();) keys.add(it.next()); Collections.sort(keys);
            for (String k : keys) { if (!k.matches(RAID_ITEM)) throw new IOException("coin summon offer currency must be a pack item (776xxxxxx): " + k);
                JSONObject o = new JSONObject(cs.getJSONObject(k).toString());
                if (boxFallbackCoins.contains(k) && o.has("box") && !o.has("normal")) { JSONObject bo = o.getJSONObject("box"); o.remove("box"); o.put("normal", new JSONObject().put("single_cost", bo.opt("single_cost")).put("batch_limit", bo.opt("batch_limit"))); }
                for (Iterator<String> vi = o.keys(); vi.hasNext();) { String vk = vi.next(); JSONObject v = o.getJSONObject(vk);
                    if (!vk.equals("box") && !vk.equals("normal")) throw new IOException("coin summon offer " + k + ": only \"normal\" and \"box\" offers exist");
                    if (v.optInt("single_cost", 0) <= 0 || v.optInt("batch_limit", 0) <= 0 || (vk.equals("box") && (v.optInt("standard_cost", 0) <= 0 || v.optInt("standard_batch_limit", 0) <= 0))) throw new IOException("coin summon offer " + k + "/" + vk + ": costs and batch limits must be above 0"); }
                parts.add(JSONObject.quote(k) + ":" + o.toString()); }
            add.put("assets/rules/raid_summon_offers.json", insertTop(raidBase(gz, "assets/rules/raid_summon_offers.json"), "currencies", '{', parts)); log.i("     coin summon offers: " + cs.length()); }
        if (rs != null) { JSONArray sh = rs.getJSONArray("shops"); List<String> parts = new ArrayList<>();
            for (int i = 0; i < sh.length(); i++) { JSONObject s = sh.getJSONObject(i); JSONArray c = s.optJSONArray("currency");
                if (c == null || c.length() != 2 || !String.valueOf(c.opt(1)).matches(RAID_ITEM)) throw new IOException("shop currency must be [20, \"776xxxxxx\"]: " + s.optString("name"));
                int cat = s.optInt("category", 6); if (cat != 4 && cat != 5) throw new IOException("shop category must be 4 or 5 (6 means a Lapis shop): " + s.optString("name"));
                JSONArray pr = s.optJSONArray("products"); if (pr == null || pr.length() == 0) throw new IOException("shop has no products: " + s.optString("name"));
                for (int k = 0; k < pr.length(); k++) { JSONObject p = pr.getJSONObject(k); if (p.optInt("price", 0) <= 0 || !p.optString("reward").matches("\\d+:\\d+:\\d+")) throw new IOException("shop product needs price > 0 and reward kind:id:count: " + s.optString("name")); if (p.optString("reward").matches("10:7770001" + "0[5-7]:\\d+")) throw new IOException("the reserved test unit is never sold"); }
                parts.add(s.toString()); }
            add.put("assets/rules/content/permanent_shops.json", appendTop(raidBase(gz, "assets/rules/content/permanent_shops.json"), "shops", parts)); log.i("     exchange shops: " + sh.length() + " for rules/content/permanent_shops.json"); }
    }
    // ---------------------------------------------------------------------------------------------- u22 raid coin summons
    static final String RESERVED_TEST = "7770001" + "0[5-7]";
    public static final String RAID_BONUS_FILE = "vision_raid_bonus.json";
    static boolean coinBanner(JSONObject j) { JSONObject c = j.optJSONObject("cost"); return c != null && "item".equals(c.optString("kind")) && String.valueOf(c.opt("item_id")).matches(RAID_ITEM); }
    static void checkReward(JSONObject r, String where) throws Exception {
        String kind = String.valueOf(r.opt("kind")), id = String.valueOf(r.opt("id"));
        if (!kind.matches("10|20|21|22|23|27|30|50")) throw new IOException(where + ": reward kind " + kind + " is not allowed");
        if (!id.matches("\\d+") || r.optLong("count", 0) <= 0) throw new IOException(where + ": reward needs a numeric id and a count above 0");
        if (id.matches(RESERVED_TEST)) throw new IOException(where + ": the reserved test unit is never a prize");
    }
    /** A coin banner: cost {kind:item, item_id:776xxxxxx}, a reward_pool, and for type "box" five-or-fewer boxes of {reward, copies, featured} with box_base_id = id x 10. */
    static void checkCoinBanner(JSONObject j) throws Exception {
        String id = j.optString("id");
        if (j.optJSONObject("cost").optInt("amount", 0) <= 0) throw new IOException("coin summon " + id + ": cost amount must be above 0");
        JSONArray rp = j.optJSONArray("reward_pool");
        if (rp == null && !j.has("boxes")) {   // u21-style coin summon: a Vision unit pool paid with the coin (loader 16 packs keep working)
            JSONArray pool = j.optJSONArray("pool"); if (pool == null || pool.length() == 0) throw new IOException("coin summon " + id + " has no reward_pool and no pool");
            for (int i = 0; i < pool.length(); i++) { String u = pool.getJSONObject(i).getString("unit_id"); if (!u.matches("77\\d{7}") || u.matches(RESERVED_TEST)) throw new IOException("coin summon pool has a non-Vision unit or the reserved test unit"); }
            return;
        }
        if (rp == null || rp.length() == 0) throw new IOException("coin summon " + id + " has no reward_pool");
        for (int i = 0; i < rp.length(); i++) checkReward(rp.getJSONObject(i), "coin summon " + id);
        if ("box".equals(j.optString("type")) || j.has("boxes")) {
            JSONArray bx = j.optJSONArray("boxes"); if (bx == null || bx.length() == 0 || bx.length() > 8) throw new IOException("box summon " + id + " needs 1-8 boxes");
            if (!String.valueOf(j.opt("box_base_id")).equals(id + "0")) throw new IOException("box summon " + id + ": box_base_id must be " + id + "0 (its boxes are " + id + "0.." + id + (bx.length() - 1) + ")");
            for (int q = 0; q < bx.length(); q++) { JSONArray one = bx.getJSONArray(q); boolean featured = false;
                if (one.length() == 0) throw new IOException("box summon " + id + ": box " + (q + 1) + " is empty");
                for (int w = 0; w < one.length(); w++) { JSONObject e = one.getJSONObject(w); checkReward(e.getJSONObject("reward"), "box summon " + id + " box " + (q + 1)); if (e.optInt("copies", 0) <= 0) throw new IOException("box summon " + id + ": copies must be above 0"); featured |= e.optBoolean("featured"); }
                if (!featured) throw new IOException("box summon " + id + ": box " + (q + 1) + " has no featured prize (the box could never advance)"); }
            if (!"box".equals(j.optString("type"))) throw new IOException("box summon " + id + ": type must be \"box\"");
        }
    }
    /** True when the game's summon list holds the game's own raid box summons (type box with box_base_id), so its server serves box banners. */
    static boolean gameHasBoxes(byte[] index) {
        String t = new String(index, StandardCharsets.ISO_8859_1);
        return t.contains("\"box_base_id\"") && (t.contains("\"type\": \"box\"") || t.contains("\"type\":\"box\""));
    }
    /** The fallback the raid design asks for: the box banner as a NORMAL coin summon with the standard pool as its pool. */
    static JSONObject asNormalCoinSummon(JSONObject j) throws Exception {
        JSONObject n = new JSONObject(j.toString()); n.put("type", "normal"); n.remove("boxes"); n.remove("box_base_id"); n.remove("box_stock"); n.put("detail_id", j.optString("detail_id", j.optString("id") + "1"));
        return n;
    }

    static final String VISION_TILE = "vision_events";
    /** u18: event_banner_tree.json with a "Vision Events" root (first, Event tab, always shown), its folder with one child per pack event, and the event areas. */
    byte[] visionTree(byte[] base, JSONArray events, Set<String> packNames) throws Exception {
        String all = new String(base, StandardCharsets.ISO_8859_1);
        if (all.contains("\"" + VISION_TILE + "\"")) throw new IOException("the Vortex list already holds a Vision tile (base is not the original)");
        JSONArray kids = new JSONArray(); List<String> areas = new ArrayList<>(); String first = null, firstPic = null;
        for (int i = 0; i < events.length(); i++) {
            JSONObject e = events.getJSONObject(i); String area = e.optString("area");
            if (!area.matches(BOSS_EVENT_ID)) continue;
            if (first == null) { first = area; firstPic = e.optString("filename", "vision_event_" + area + ".png"); }
            String dungeon = e.optString("first_dungeon", e.optJSONArray("dungeons") != null && e.getJSONArray("dungeons").length() > 0 ? e.getJSONArray("dungeons").getString(0) : "");
            kids.put(new JSONObject().put("area_id", area).put("dungeon_id", dungeon).put("label", e.optString("name", e.optString("banner_title", "Vision Event")))
                .put("filename", e.optString("filename", "vision_event_" + area + ".png")).put("release", e.optString("release", "")).put("season", "permanent").put("source", "permanent").put("order", i));
            areas.add(JSONObject.quote(area));
        }
        if (first == null) return null;
        String pic = firstPic;   // a pack may ship its own folder picture as vision_event_773600000.png
        for (String n : packNames) if (strip(n).equals("native/en/sd/area/vision_event_773600000.png")) pic = "vision_event_773600000.png";
        String root = new JSONObject().put("area_id", first).put("parent_id", VISION_TILE).put("tab", 0).put("always_visible", true).toString();
        String parent = JSONObject.quote(VISION_TILE) + ":" + new JSONObject().put("area_id", first).put("label", "Vision Events").put("filename", pic).put("children", kids).toString();
        byte[] out = insertTop(base, "roots", '[', Collections.singletonList(root));
        out = insertTop(out, "parents", '{', Collections.singletonList(parent));
        out = insertTop(out, "event_areas", '[', areas);
        return out;
    }
    /** Inserts entries right after the opening bracket of a TOP-LEVEL key's value (found structurally, strings respected), byte for byte otherwise. */
    /** u21: entries appended at the END of a top-level list (shops are numbered by position, so stock shops must keep theirs). */
    static byte[] appendTop(byte[] base, String key, List<String> entries) throws IOException {
        String s = new String(base, StandardCharsets.ISO_8859_1);
        int[] v = EventsTab.topLevelValue(s, key);
        if (v == null || s.charAt(v[0]) != '[') throw new IOException("no top-level \"" + key + "\" [ in the game file");
        int end = EventsTab.valueEnd(s, v[0]); if (end < 0) throw new IOException("unreadable \"" + key + "\" list");
        int close = end - 1, k = close - 1; while (k > v[0] && Character.isWhitespace(s.charAt(k))) k--;
        boolean empty = k == v[0];
        StringBuilder sb = new StringBuilder(); for (String e : entries) { if (sb.length() > 0 || !empty) sb.append(','); sb.append(e); }
        int at = k + 1;
        byte[] ins = sb.toString().getBytes(StandardCharsets.UTF_8), out = new byte[base.length + ins.length];
        System.arraycopy(base, 0, out, 0, at); System.arraycopy(ins, 0, out, at, ins.length); System.arraycopy(base, at, out, at + ins.length, base.length - at);
        return out;
    }
    static byte[] insertTop(byte[] base, String key, char open, List<String> entries) throws IOException {
        String s = new String(base, StandardCharsets.ISO_8859_1);
        int[] v = EventsTab.topLevelValue(s, key);
        if (v == null || s.charAt(v[0]) != open) throw new IOException("no top-level \"" + key + "\" " + open + " in the game file");
        int at = v[0] + 1, k = at; while (k < s.length() && Character.isWhitespace(s.charAt(k))) k++;
        boolean empty = s.charAt(k) == (open == '[' ? ']' : '}');
        StringBuilder sb = new StringBuilder(); for (int i = 0; i < entries.size(); i++) { if (i > 0) sb.append(','); sb.append(entries.get(i)); }
        if (!empty && !entries.isEmpty()) sb.append(',');
        byte[] ins = sb.toString().getBytes(StandardCharsets.UTF_8), out = new byte[base.length + ins.length];
        System.arraycopy(base, 0, out, 0, at); System.arraycopy(ins, 0, out, at, ins.length); System.arraycopy(base, at, out, at + ins.length, base.length - at);
        return out;
    }
    /** Inserts the entries right after the first  "key": {  (or [) of a JSON file, byte for byte, leaving every other byte as it was. Refuses a file that already holds boss ids. */
    static byte[] insertEntries(byte[] base, String key, char open, List<String> entries) throws IOException {
        String head = new String(base, 0, Math.min(base.length, 4096), StandardCharsets.ISO_8859_1);
        Matcher m = Pattern.compile("\"" + Pattern.quote(key) + "\"\\s*:\\s*\\" + open).matcher(head);
        if (!m.find()) throw new IOException("no \"" + key + "\" list near the top of the game file");
        int at = m.end();
        String all = new String(base, StandardCharsets.ISO_8859_1);   // one byte per char: the search cannot be fooled by UTF-8 text
        if (OUR_BOSS_KEY.matcher(all).find() || all.contains("\"area\": \"7736") || all.contains("\"area\":\"7736")) throw new IOException("the game file already holds boss entries (base is not the original)");
        all = null;
        int k = at; while (k < base.length && (base[k] == ' ' || base[k] == '\n' || base[k] == '\r' || base[k] == '\t')) k++;
        boolean empty = k < base.length && (base[k] == '}' || base[k] == ']');
        StringBuilder sb = new StringBuilder(); for (int i = 0; i < entries.size(); i++) { if (i > 0) sb.append(','); sb.append(entries.get(i)); }
        if (!empty && !entries.isEmpty()) sb.append(',');
        byte[] ins = sb.toString().getBytes(StandardCharsets.UTF_8), out = new byte[base.length + ins.length];
        System.arraycopy(base, 0, out, 0, at); System.arraycopy(ins, 0, out, at, ins.length); System.arraycopy(base, at, out, at + ins.length, base.length - at);
        return out;
    }
    /** game-assets.apk holds something of ours: a Vision banner picture, a Vision (777) NV card entry, or a boss event (7736) entry. */
    static boolean apkHasOurs(File apk) {
        try (ZipFile z = new ZipFile(apk)) {
            for (Enumeration<? extends ZipEntry> e = z.entries(); e.hasMoreElements(); ) { String n = e.nextElement().getName(); if (n.contains("banner_art/vision_banner_777") || n.equals("assets/rules/" + RAID_BONUS_FILE)) return true; }
            ZipEntry nv = z.getEntry("assets/rules/nv_vision_cards.json");
            if (nv != null) try (InputStream in = z.getInputStream(nv)) { JSONObject u = new JSONObject(new String(readAll(in), StandardCharsets.UTF_8)).optJSONObject("units"); if (u != null) for (Iterator<String> it = u.keys(); it.hasNext();) if (it.next().startsWith("777")) return true; }
            for (String n : new String[]{"assets/rules/raid_archive.json", "assets/rules/raid_summon_links.json", "assets/rules/raid_summon_offers.json", "assets/rules/content/permanent_shops.json"}) {   // u21 raids: stock files hold no 77xxxxxxx id
                ZipEntry en = z.getEntry(n); if (en == null) continue;
                try (InputStream in = z.getInputStream(en)) { if (Pattern.compile("\"77\\d{7}\"").matcher(new String(readAll(in), StandardCharsets.ISO_8859_1)).find()) return true; }
            }
            for (String n : new String[]{"assets/rules/event_archive.json", "assets/rules/event_encounters.json", "assets/rules/event_art.json"}) {
                ZipEntry en = z.getEntry(n); if (en == null) continue;
                try (InputStream in = z.getInputStream(en)) { String t = new String(readAll(in), StandardCharsets.ISO_8859_1); if (t.contains("7736") && (OUR_BOSS_KEY.matcher(t).find() || t.contains("\"area\": \"7736") || t.contains("\"area\":\"7736"))) return true; }
            }
            ZipEntry ix = z.getEntry("assets/rules/summon/index.json");
            if (ix != null) try (InputStream in = z.getInputStream(ix)) { if (new String(readAll(in), StandardCharsets.ISO_8859_1).contains("vision_banner_777")) return true; }
            return false;
        } catch (Exception e) { return false; }
    }
    static boolean bakIsCleanApk(File bak) { return bak.isFile() && !apkHasOurs(bak); }

    /** Boss enemy art (art/monster/monster_*_7735xxxxx.*) goes into the newest game monster1b_common CPK, the same overlay rules as the card art. */
    private void mergeMonsterArt() throws Exception {
        Map<String, byte[]> add = new TreeMap<>();
        for (String n : entryNames()) { String rel = strip(n); if (rel.startsWith("art/monster/") && !rel.endsWith("/")) add.put(rel.substring("art/monster/".length()), entry(rel)); }
        for (String n : add.keySet()) if (!BOSS_ART.matcher(n).find()) throw new IOException("enemy art file outside the boss ID range: " + n);
        File dir = sub("common_lang/sd/monster");
        File[] fs = dir.listFiles(); File target = null; int best = -1;
        Pattern p = Pattern.compile("^Ver(\\d+)_monster1b_common\\.cpk$");
        if (fs != null) for (File f : fs) { Matcher m = p.matcher(f.getName()); if (!m.find()) continue; int v = Integer.parseInt(m.group(1)); if (v > best) { best = v; target = f; } }
        if (target == null) throw new FileNotFoundException("no game monster1b art pack found in " + dir);
        touched.add(relative(target));
        if (fresh(target)) return;
        if (Cpk.holdsExactly(target, add, OUR_ART)) { claimIfOurs(target); mark(target); log.i("     " + target.getName() + ": enemy art already inside"); return; }
        File bak = new File(vdir, "backups/" + relative(target).replace('/', '_') + ".orig");
        File tmp = new File(target.getPath() + ".vision.tmp");
        String rel = relative(target); JSONObject written = writtenObj();
        String stamp = target.length() + ":" + target.lastModified();
        if (!bak.isFile() || (!ours(rel, stamp) && !(Cpk.cleanBackup(bak, OUR_ART) && Cpk.hasOurs(target, OUR_ART)))) { bak.getParentFile().mkdirs(); copy(target, bak); }   // receipt lost: keep a clean saved copy while the file still holds our art
        Cpk.merge(bak, add, OUR_ART, tmp);
        if (!Cpk.holdsExactly(tmp, add, OUR_ART)) { tmp.delete(); throw new IOException("the new enemy art pack did not read back correctly"); }
        swap(tmp, target, rel, tmp.length() + ":" + tmp.lastModified(), stamp, "could not swap in the new enemy art pack");
        written.put(rel, target.length() + ":" + target.lastModified()); mark(target); res.anyChange = true;
        log.i("     " + target.getName() + ": added " + add.size() + " enemy art files");
    }
    /** Event tiles: every real event's 640x240 tile is a loose file under files/en/sd/area (event_art.json runtime_file), checked before any download.
     *  Ours are listed in the receipt under "loose_event" so Remove can delete them. */
    static final Pattern LOOSE_EVENT = Pattern.compile("^native/en/sd/area/(vision_event_7736\\d{5}\\.png)$");
    private void installLooseEventTiles() throws Exception {
        Map<String, byte[]> want = new TreeMap<>();
        for (String n : entryNames()) {
            Matcher m = LOOSE_EVENT.matcher(strip(n)); if (!m.find()) continue;
            byte[] b = entry(strip(n));
            if (b.length < 24 || (b[0] & 0xff) != 0x89 || b[1] != 'P' || b[2] != 'N' || b[3] != 'G') throw new IOException("not a png: " + strip(n));
            want.put("en/sd/area/" + m.group(1), b);
        }
        JSONArray old = receipt.optJSONArray("loose_event"); JSONArray now = new JSONArray(); int wrote = 0, gone = 0;
        if (old == null) old = strayLoose("en/sd/area", "vision_event_7736");   // receipt lost: event tiles an earlier pack left are still ours
        { Set<String> ahead = new TreeSet<>(want.keySet()); if (old != null) for (int i = 0; i < old.length(); i++) ahead.add(old.getString(i));
          JSONArray pre = new JSONArray(); for (String k : ahead) pre.put(k);
          if (!ahead.isEmpty() && (old == null || !old.toString().equals(pre.toString()))) { receipt.put("loose_event", pre); saveReceipt(); } }
        if (old != null) for (int i = 0; i < old.length(); i++) { String rel = old.getString(i); if (!want.containsKey(rel)) { File f = new File(files, rel); if (f.isFile() && f.getName().startsWith("vision_event_7736") && f.delete()) gone++; } }
        for (Map.Entry<String, byte[]> e : want.entrySet()) {
            File f = new File(files, e.getKey());
            if (!(f.isFile() && f.length() == e.getValue().length && Arrays.equals(readFile(f), e.getValue()))) {
                f.getParentFile().mkdirs(); File tmp = new File(f.getPath() + ".vision.tmp");
                try (OutputStream o = new FileOutputStream(tmp)) { o.write(e.getValue()); }
                tick(); if (f.exists()) f.delete();
                if (!tmp.renameTo(f)) { tmp.delete(); throw new IOException("could not write " + e.getKey()); }
                if (!Arrays.equals(readFile(f), e.getValue())) throw new IOException("event tile did not read back: " + e.getKey());
                wrote++; res.anyChange = true;
            }
            now.put(e.getKey());
        }
        receipt.put("loose_event", now);
        if (want.isEmpty() && gone == 0) { log.i("     no event tiles in this pack"); return; }
        log.i("     event tiles: " + want.size() + " in place, " + wrote + " written, " + gone + " old removed");
    }
    /** Loose files under rel named prefix*.png that are ours (used when the receipt is gone and cannot say which loose pictures an earlier pack wrote). */
    private JSONArray strayLoose(String rel, String prefix) {
        JSONArray a = new JSONArray(); File[] l = new File(files, rel).listFiles(); if (l == null) return a;
        List<String> names = new ArrayList<>(); for (File f : l) if (f.isFile() && f.getName().startsWith(prefix) && f.getName().endsWith(".png")) names.add(f.getName());
        Collections.sort(names); for (String n : names) a.put(rel + "/" + n); return a;
    }
    static byte[] readFile(File f) throws IOException { try (InputStream in = new FileInputStream(f)) { return readAll(in); } }

    /** True only when every banner picture is in the zip AND in banner_art/index.json, and every banner is in the summon list and pinned in the first groups. */
    private static boolean bannerComplete(File apk, Map<String, byte[]> add, List<JSONObject> banners) {
        try (ZipFile z = new ZipFile(apk)) {
            String artDir = "assets/rules/assets/banner_art/";
            ZipEntry ie = z.getEntry(artDir + "index.json"); if (ie == null) return false;
            JSONArray ai; try (InputStream in = z.getInputStream(ie)) { ai = new JSONArray(new String(readAll(in), StandardCharsets.UTF_8)); }
            Set<String> listed = new HashSet<>(); for (int i = 0; i < ai.length(); i++) listed.add(ai.getString(i));
            for (String k : add.keySet()) if (k.startsWith(artDir) && !k.endsWith("/index.json")) { String n = k.substring(artDir.length()); if (!listed.contains(n) || z.getEntry(k) == null) return false; }
            ZipEntry se = z.getEntry("assets/rules/summon/index.json"); if (se == null) return false;
            JSONObject idx; try (InputStream in = z.getInputStream(se)) { idx = new JSONObject(new String(readAll(in), StandardCharsets.UTF_8)); }
            JSONArray all = idx.getJSONArray("banners");
            for (JSONObject b : banners) {
                JSONObject have = null; for (int i = 0; i < all.length(); i++) if (b.getString("id").equals(all.getJSONObject(i).optString("id"))) { have = all.getJSONObject(i); break; }
                if (have == null) return false;
                JSONObject art = have.optJSONObject("art"); if (art == null) return false;
                if (!listed.contains(art.optString("banner")) || !listed.contains(art.optString("detail_banner"))) return false;
                if (have.has("tab")) return false;
            }
            JSONArray groups = idx.getJSONArray("groups");
            for (int i = 0; i < groups.length(); i++) {
                JSONObject g = groups.getJSONObject(i); String gid = g.getString("id");
                if (!gid.equals("standard") && !gid.equals("season4")) continue;
                JSONArray ids = g.getJSONArray("ids");
                for (int j = 0; j < banners.size(); j++) if (ids.length() <= j || !banners.get(j).getString("id").equals(String.valueOf(ids.get(j)))) return false;
            }
            return true;
        } catch (Throwable t) { return false; }
    }
    private static void count(Map<String, Integer> m, String k) { if (k == null || k.isEmpty()) return; Integer c = m.get(k); m.put(k, c == null ? 1 : c + 1); }
    /** Keep the value if the game's own banners use it; otherwise the most common real value, otherwise the fallback. */
    private static String pick(String want, Map<String, Integer> real, String fallback) {
        if (want != null && real.containsKey(want)) return want;
        String best = null; int bc = 0; for (Map.Entry<String, Integer> en : real.entrySet()) if (en.getValue() > bc) { best = en.getKey(); bc = en.getValue(); }
        return best != null ? best : fallback;
    }

    private static boolean zipHasAll(File f, Map<String, byte[]> add) {
        try (ZipFile z = new ZipFile(f)) {
            for (Map.Entry<String, byte[]> e : add.entrySet()) {
                ZipEntry ze = z.getEntry(e.getKey()); if (ze == null || ze.getSize() != e.getValue().length) return false;
                CRC32 c = new CRC32(); c.update(e.getValue()); if (ze.getCrc() != c.getValue()) return false;
            }
            return true;
        } catch (Exception ex) { return false; }
    }

    /** The plain-English refusal when the pack's manifest asks for a newer loader ("min_loader" above LOADER_VERSION); null when the pack is fine (a missing min_loader is fine). */
    static String minLoaderProblem(JSONObject man) {
        if (!man.has("min_loader") || man.isNull("min_loader")) return null;
        int need;
        try { need = Integer.parseInt(String.valueOf(man.get("min_loader")).trim()); } catch (Exception e) { return null; }
        if (need <= LOADER_VERSION) return null;
        return "This Vision Pack needs a newer Exvius Eternal. Please install the latest APK first. Nothing was changed. (The pack needs Vision loader " + need + "; this app has " + LOADER_VERSION + ".)";
    }

    // ---------------------------------------------------------------------------------------------- pack inspection (for the install screen)
    /** Quick look inside a zip without installing it. Returns a plain-English summary, or throws with a plain-English reason. */
    public static String inspect(File zipFile) throws IOException {
        try (ZipFile z = new ZipFile(zipFile)) {
            String prefix = null;
            for (Enumeration<? extends ZipEntry> e = z.entries(); e.hasMoreElements(); ) {
                String n = e.nextElement().getName();
                if (n.equals("manifest.json")) { prefix = ""; break; }
                if (n.endsWith("/manifest.json") && n.indexOf('/') == n.lastIndexOf('/')) { prefix = n.substring(0, n.indexOf('/') + 1); break; }
            }
            if (prefix == null) throw new IOException("That zip is not a Vision pack (there is no manifest.json inside).");
            JSONObject man;
            try (InputStream in = z.getInputStream(z.getEntry(prefix + "manifest.json"))) { man = new JSONObject(new String(readAll(in), StandardCharsets.UTF_8)); } catch (Exception ex) { throw new IOException("The pack's manifest could not be read."); }
            if (!String.valueOf(man.optString("schema")).startsWith("vision-pack/")) throw new IOException("That zip is not a Vision pack.");
            String tooNew = minLoaderProblem(man);
            if (tooNew != null) throw new IOException(tooNew);   // refused on the install screen, before the pack replaces the installed one
            JSONArray ua = man.optJSONArray("units"); int units = ua == null ? 0 : ua.length();
            JSONArray ea = man.optJSONArray("events"); int evs = ea == null ? 0 : ea.length();
            return units + " unit" + (units == 1 ? "" : "s") + (man.optString("banner").length() > 0 ? " and a summon banner" : "") + (evs > 0 ? " and " + evs + " boss event" + (evs == 1 ? "" : "s") : "");
        } catch (java.util.zip.ZipException ze) { throw new IOException("That file is not a zip file."); }
    }

    /** Puts the game's own files back from the saved copies, if the game has not replaced them since. */
    static void dropHalfWritten(File dir, int depth) {
        File[] l = dir.listFiles(); if (l == null || depth > 12) return;
        for (File f : l) { if (f.isDirectory()) dropHalfWritten(f, depth + 1); else if (f.getName().endsWith(".vision.tmp")) f.delete(); }
    }
    public static String remove(File filesDir, Log log) {
        File vdir = new File(filesDir, "exvius/vision");
        int restored = 0, left = 0;
        // Keep a copy of the save first. If that fails, stop: nothing is removed.
        String backupProblem = SaveBackup.backupAllStrict(filesDir, "before-remove", log);
        if (backupProblem != null) return "The Vision pack was NOT removed, because " + backupProblem + ". Your game and save were not changed. Free some space on the phone and try again.";
        try {
            JSONObject receipt = readJson(new File(vdir, "receipt.json")); JSONObject written = receipt.optJSONObject("written");
            File bdir = new File(vdir, "backups");
            File[] baks = bdir.listFiles();
            if (written != null && baks != null) {
                for (Iterator<String> it = written.keys(); it.hasNext(); ) {
                    String rel = it.next(); File target = new File(filesDir, rel); File bak = new File(bdir, rel.replace('/', '_') + ".orig");
                    new File(target.getPath() + ".vision.tmp").delete(); new File(target.getPath() + ".part").delete();  // half-written copies from a run that was cut off
                    if (!bak.isFile() || !target.isFile()) continue;
                    String mark = written.optString(rel, ""), now = mark.indexOf(':') >= 0 ? target.length() + ":" + target.lastModified() : sha(target);
                    if (!isOurs(receipt, rel, now)) { log.i("left " + rel + " alone (the game has replaced it since)"); continue; }
                    copy(bak, target); restored++; log.i("restored " + rel);
                }
            }
            JSONArray loose = receipt.optJSONArray("loose");  // loose banner pictures are ours alone: delete them
            if (loose != null) for (int i = 0; i < loose.length(); i++) { File f = new File(filesDir, loose.getString(i)); new File(f.getPath() + ".vision.tmp").delete(); if (f.isFile() && f.getName().startsWith("vision_banner_777") && f.delete()) { restored++; log.i("removed " + loose.getString(i)); } }
            JSONArray looseEv = receipt.optJSONArray("loose_event");  // Boss maker event tiles are ours alone: delete them
            if (looseEv != null) for (int i = 0; i < looseEv.length(); i++) { File f = new File(filesDir, looseEv.getString(i)); new File(f.getPath() + ".vision.tmp").delete(); if (f.isFile() && f.getName().startsWith("vision_event_7736") && f.delete()) { restored++; log.i("removed " + looseEv.getString(i)); } }
            JSONArray created = receipt.optJSONArray("created");   // u22 hotfix: engine Overdrive table that the loader made because the phone had none
            if (created != null) for (int i = 0; i < created.length(); i++) { String rel = created.getString(i); File f = new File(filesDir, rel);
                if (!rel.equals("exvius/data/static/mst_decoded/F_OVER_DRIVE_MST.ndjson") || !f.isFile()) continue;
                String now = written != null && written.optString(rel, "").indexOf(':') >= 0 ? f.length() + ":" + f.lastModified() : sha(f);
                if (written != null && written.has(rel) && !isOurs(receipt, rel, now)) { log.i("left " + rel + " alone (the game has replaced it since)"); continue; }
                if (f.delete()) { restored++; log.i("removed " + rel + " (the loader had made it)"); } }
            packFile(filesDir).delete(); tick(); new File(vdir, "receipt.json").delete(); tick();
            // the saved originals are not needed any more (every file we changed is back, or the game replaced it): delete them
            File[] left2 = bdir.listFiles(); if (left2 != null) for (File f : left2) if (f.getName().endsWith(".orig") || f.getName().endsWith(".part")) f.delete();
            bdir.delete();
            dropHalfWritten(filesDir, 0);   // any ".vision.tmp" a cut-off run left behind (only the loader makes files with that name)
            // half-written copies inside exvius/vision that a cut-off run left (e.g. receipt.json.part after a kill while saving the receipt)
            File[] vl = vdir.listFiles(); if (vl != null) for (File f : vl) if (f.isFile() && f.getName().endsWith(".part")) f.delete();
        } catch (Killed k) { throw k; } catch (Throwable t) { log.i("remove problem: " + t); left++; }
        return left == 0 ? "Vision pack removed (" + restored + " game file" + (restored == 1 ? "" : "s") + " put back)." : "Could not finish removing the Vision pack. See the log.";
    }

    // ---------------------------------------------------------------------------------------------- helpers
    private String relative(File f) { return files.toPath().relativize(f.toPath()).toString().replace(File.separatorChar, '/'); }
    static File find(File dir, String regex) throws FileNotFoundException {
        File[] fs = dir.listFiles(); Pattern p = Pattern.compile(regex); File best = null; int bestVer = -1;
        if (fs != null) for (File f : fs) if (p.matcher(f.getName()).find()) { int v = verOf(f.getName()); if (best == null || v > bestVer) { best = f; bestVer = v; } }
        if (best != null) return best;
        throw new FileNotFoundException("game file " + regex + " not found in " + dir.getName());
    }
    /** The game keeps several VerN copies of a table after updates; the highest N is the live one. */
    static int verOf(String name) { Matcher m = Pattern.compile("^Ver(\\d+)_").matcher(name); return m.find() ? Integer.parseInt(m.group(1)) : -1; }
    static byte[] readAll(InputStream in) throws IOException {
        ByteArrayOutputStream b = new ByteArrayOutputStream(); byte[] buf = new byte[65536]; int n; while ((n = in.read(buf)) > 0) b.write(buf, 0, n); return b.toByteArray();
    }
    static void copy(File a, File b) throws IOException {
        File tmp = new File(b.getPath() + ".part");
        try (InputStream in = new FileInputStream(a); OutputStream o = new FileOutputStream(tmp)) { byte[] buf = new byte[1 << 16]; int n; while ((n = in.read(buf)) > 0) o.write(buf, 0, n); }
        tick(); moveOver(tmp, b); tick();
    }
    static JSONObject readJson(File f) { try { if (f.isFile()) try (InputStream in = new FileInputStream(f)) { return new JSONObject(new String(readAll(in), StandardCharsets.UTF_8)); } } catch (Exception ignored) {} return new JSONObject(); }
    static void writeJson(File f, JSONObject j) throws Exception {
        f.getParentFile().mkdirs(); File tmp = new File(f.getPath() + ".part");
        try (OutputStream o = new FileOutputStream(tmp)) { o.write(j.toString(1).getBytes(StandardCharsets.UTF_8)); }
        tick(); moveOver(tmp, f); tick();     // all or nothing: a kill can never leave half a receipt
    }
    static String sha(File f) throws Exception {
        MessageDigest d = MessageDigest.getInstance("SHA-256");
        try (InputStream in = new FileInputStream(f)) { byte[] b = new byte[1 << 16]; int n; while ((n = in.read(b)) > 0) d.update(b, 0, n); }
        return hex(d.digest());
    }
    static String hex(byte[] d) { StringBuilder s = new StringBuilder(); for (byte b : d) s.append(String.format("%02x", b & 255)); return s.toString(); }
}
