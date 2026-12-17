package io.github.sinzero311.ultimate.vision;

import java.io.*;
import java.nio.charset.StandardCharsets;
import java.security.MessageDigest;
import java.text.SimpleDateFormat;
import java.util.*;
import java.util.regex.Matcher;
import java.util.regex.Pattern;

/**
 * Rolling save backups: before Exvius Eternal changes a save (money top-up, removing the Vision pack) it keeps a copy.
 * The newest KEEP copies per save slot are kept (an identical copy is not saved twice, so the automatic start-up top-up cannot push good copies out).
 * Copies live in exvius/state/ultimate-backups/.
 */
public final class SaveBackup {
    public static final int KEEP = 5;
    private SaveBackup() {}

    public static File stateDir(File filesDir) { return new File(filesDir, "exvius/state"); }
    public static File backupDir(File filesDir) { return new File(stateDir(filesDir), "ultimate-backups"); }

    /** Every save file that exists: the first slot's campaign.json and slots/NNN/campaign.json. */
    public static List<File> saves(File filesDir) {
        List<File> out = new ArrayList<>();
        File st = stateDir(filesDir);
        File one = new File(st, "campaign.json"); if (one.isFile()) out.add(one);
        File[] slots = new File(st, "slots").listFiles();
        if (slots != null) { Arrays.sort(slots); for (File s : slots) { File c = new File(s, "campaign.json"); if (c.isFile()) out.add(c); } }
        return out;
    }

    private static String slotName(File filesDir, File save) {
        File st = stateDir(filesDir);
        return save.getParentFile().equals(st) ? "slot1" : "slot-" + save.getParentFile().getName();
    }

    /** Copies one save into the backup folder (unless it is identical to the newest copy) and prunes to the newest KEEP. Returns the copy, or null when nothing new was needed. */
    public static File backup(File filesDir, File save, String reason) throws IOException {
        File dir = backupDir(filesDir); dir.mkdirs();
        String slot = slotName(filesDir, save);
        File[] have = dir.listFiles(new FilenameFilter() { public boolean accept(File d, String n) { return n.endsWith(".json"); } });
        List<File> mine = new ArrayList<>();
        if (have != null) for (File f : have) if (f.getName().startsWith(slot + "_")) mine.add(f);
        sortOldestFirst(mine, slot);   // the key after the slot name is a millisecond time stamp, so name order = age order
        File newestCopy = mine.isEmpty() ? null : mine.get(mine.size() - 1);
        // identical to the NEWEST copy that exists: nothing new to keep
        if (newestCopy != null && newestCopy.length() == save.length() && sha(newestCopy).equals(sha(save))) return null;
        String why = reason.replaceAll("[^A-Za-z0-9-]", "");
        // a copy always gets a key newer than every existing copy, even 7 copies inside one millisecond or a clock that went backwards
        String newestKey = newestCopy == null ? "" : keyOf(newestCopy.getName(), slot);
        String key = slot + "_" + new SimpleDateFormat("yyyyMMdd-HHmmss-SSS", Locale.US).format(new Date());
        // same millisecond, or the phone's clock went backwards (summer-time change, manual change): continue from the newest copy's name instead
        // (a longer name with the same start sorts after it), so a one-hour clock change costs nothing
        if (!newestKey.isEmpty() && key.compareTo(newestKey) <= 0) key = nextKey(newestKey);
        File dst = new File(dir, key + "_" + why + ".json");
        File tmp = new File(dst.getPath() + ".part");
        try (InputStream in = new FileInputStream(save); FileOutputStream o = new FileOutputStream(tmp)) { byte[] b = new byte[1 << 16]; int r; while ((r = in.read(b)) > 0) o.write(b, 0, r); o.getFD().sync(); }
        if (!tmp.renameTo(dst)) { tmp.delete(); throw new IOException("could not save a backup copy"); }
        mine.add(dst); sortOldestFirst(mine, slot);
        while (mine.size() > KEEP) mine.remove(0).delete();
        return dst;
    }

    private static final Pattern KEY = Pattern.compile("^(.+_\\d{8}-\\d{6}-\\d{3})(?:-(\\d{3}))?$");
    /** The key right after the given one: "base" -> "base-001" -> "base-002" ... (the counter is replaced, never appended again). After -999 the time moves on 1 ms. */
    static String nextKey(String newest) {
        Matcher m = KEY.matcher(newest);
        if (!m.matches()) return newest + "-001";
        String base = m.group(1); int n = m.group(2) == null ? 0 : Integer.parseInt(m.group(2));
        if (n < 999) return base + "-" + String.format(Locale.US, "%03d", n + 1);
        try {
            int us = base.indexOf('_'); SimpleDateFormat f = new SimpleDateFormat("yyyyMMdd-HHmmss-SSS", Locale.US);
            Date d = f.parse(base.substring(us + 1)); return base.substring(0, us + 1) + f.format(new Date(d.getTime() + 1));
        } catch (Exception e) { return base + "-999-001"; }
    }

    /** "slot1_20261215-135701-123" out of "slot1_20261215-135701-123_before-topup.json". */
    private static String keyOf(String name, String slot) { int i = name.indexOf('_', slot.length() + 1); return i < 0 ? name : name.substring(0, i); }
    private static void sortOldestFirst(List<File> l, final String slot) {
        Collections.sort(l, new Comparator<File>() { public int compare(File a, File b) { return keyOf(a.getName(), slot).compareTo(keyOf(b.getName(), slot)); } });
    }

    /** Like backupAll, but reports a problem: returns null when every save has a copy now, or a plain-words reason when one could not be copied. */
    public static String backupAllStrict(File filesDir, String reason, VisionLoader.Log log) {
        for (File s : saves(filesDir)) {
            try { File b = backup(filesDir, s, reason); if (log != null && b != null) log.i("saved a backup copy of your save: " + b.getName()); }
            catch (Throwable t) { if (log != null) log.i("save backup FAILED: " + t); return "a copy of your save could not be made"; }
        }
        return null;
    }

    /** Backs up every save. Never throws; returns how many new copies were made. */
    public static int backupAll(File filesDir, String reason, VisionLoader.Log log) {
        int n = 0;
        for (File s : saves(filesDir)) {
            try { if (backup(filesDir, s, reason) != null) n++; } catch (Throwable t) { if (log != null) log.i("save backup problem: " + t); }
        }
        if (log != null && n > 0) log.i("saved " + n + " backup cop" + (n == 1 ? "y" : "ies") + " of your save");
        return n;
    }

    /** The ids of the units the installed pack adds (rows of F_UNIT_MST in the pack). */
    public static Set<String> packUnitIds(File pack) {
        Set<String> ids = new TreeSet<>();
        try (java.util.zip.ZipFile z = new java.util.zip.ZipFile(pack)) {
            for (Enumeration<? extends java.util.zip.ZipEntry> e = z.entries(); e.hasMoreElements(); ) {
                java.util.zip.ZipEntry ze = e.nextElement(); String n = ze.getName();
                if (!(n.endsWith("tables/engine/F_UNIT_MST.ndjson") || n.endsWith("tables/engine/F_UNIT_MST.rows.json"))) continue;
                try (BufferedReader r = new BufferedReader(new InputStreamReader(z.getInputStream(ze), StandardCharsets.UTF_8))) {
                    String line; while ((line = r.readLine()) != null) { java.util.regex.Matcher m = VisionLoader.ROW_ID.matcher(line.trim()); if (m.find()) ids.add(m.group(1)); }
                }
            }
        } catch (Throwable ignored) {}
        return ids;
    }

    /** The ids of the items the installed pack adds (776xxxxxx rows of the item, equipment, materia and Vision Card tables: awakening items, TM, STM, gear, cards). */
    public static Set<String> packItemIds(File pack) {
        Set<String> ids = new TreeSet<>();
        try (java.util.zip.ZipFile z = new java.util.zip.ZipFile(pack)) {
            for (Enumeration<? extends java.util.zip.ZipEntry> e = z.entries(); e.hasMoreElements(); ) {
                java.util.zip.ZipEntry ze = e.nextElement(); String n = ze.getName();
                if (!n.matches(".*tables/(client|engine)/F_(ITEM|EQUIP_ITEM|MATERIA|VISION_CARD)_MST\\.(ndjson|rows\\.json)$")) continue;
                try (BufferedReader r = new BufferedReader(new InputStreamReader(z.getInputStream(ze), StandardCharsets.UTF_8))) {
                    String line; while ((line = r.readLine()) != null) { java.util.regex.Matcher m = VisionLoader.ROW_ID.matcher(line.trim()); if (m.find() && m.group(1).startsWith("776")) ids.add(m.group(1)); }
                }
            }
        } catch (Throwable ignored) {}
        return ids;
    }

    /** How many of the given unit ids appear in any save. 0 means no save owns a pack unit. */
    public static int unitsOwned(File filesDir, Set<String> ids) { return ownedIds(filesDir, ids).size(); }

    /** Which of the given ids appear in any save (whole numbers only). */
    public static Set<String> ownedIds(File filesDir, Set<String> ids) {
        if (ids == null || ids.isEmpty()) return new TreeSet<>();
        Set<String> found = new TreeSet<>();
        for (File s : saves(filesDir)) {
            try {
                byte[] b = new byte[(int) s.length()];
                try (InputStream in = new FileInputStream(s)) { int o = 0, r; while (o < b.length && (r = in.read(b, o, b.length - o)) > 0) o += r; }
                String text = new String(b, StandardCharsets.ISO_8859_1);
                for (String id : ids) if (!found.contains(id) && Pattern.compile("(?<![0-9])" + id + "(?![0-9])").matcher(text).find()) found.add(id);
            } catch (Throwable ignored) {}
        }
        return found;
    }

    /** item id (776xxxxxx) -> English name, read from the pack's own name text files (items, equipment, materia, Vision Cards). Empty if the pack has none. */
    public static Map<String, String> packItemNames(File pack) { return packNames(pack, "(ITEM|ITEM_EQUIP|MATERIA|VISION_CARD)", "776"); }
    /** unit id (777xxxxxx) -> English name, from the pack's unit name text file. */
    public static Map<String, String> packUnitNames(File pack) { return packNames(pack, "UNITS", "777"); }

    private static Map<String, String> packNames(File pack, String fileKinds, String idPrefix) {
        Map<String, String> names = new TreeMap<>();
        Pattern key = Pattern.compile("\"key\"\\s*:\\s*\"MST_[A-Z_]*NAME_(" + idPrefix + "\\d{6})\"\\s*,\\s*\"v\"\\s*:\\s*\\[\\s*\"((?:[^\"\\\\]|\\\\.)*)\"");
        try (java.util.zip.ZipFile z = new java.util.zip.ZipFile(pack)) {
            for (Enumeration<? extends java.util.zip.ZipEntry> e = z.entries(); e.hasMoreElements(); ) {
                java.util.zip.ZipEntry ze = e.nextElement();
                if (!ze.getName().matches(".*text/F_TEXT_" + fileKinds + "_NAME\\.ndjson$")) continue;
                try (BufferedReader r = new BufferedReader(new InputStreamReader(z.getInputStream(ze), StandardCharsets.UTF_8))) {
                    String line; while ((line = r.readLine()) != null) {
                        Matcher m = key.matcher(line);
                        if (m.find()) { String n = m.group(2).replace("\\\"", "\"").replace("\\\\", "\\"); if (n.length() > 0) names.put(m.group(1), n); }
                    }
                }
            }
        } catch (Throwable ignored) {}
        return names;
    }

    /** What the player's save owns of a pack: unit and item counts (items = 776xxxxxx: TM, STM, gear, materia, awakening items, Vision Cards) and their names read from that pack. */
    public static final class Owned { public int units, items; public final List<String> unitNames = new ArrayList<>(), itemNames = new ArrayList<>(); public int total() { return units + items; } }

    /** What the save owns of oldPack that newPack does NOT carry (newPack == null: everything, as for Remove). One pass over the save. A new version of the same pack loses nothing. */
    public static Owned ownedExcept(File filesDir, File oldPack, File newPack) {
        Owned o = new Owned();
        try {
            Set<String> u = packUnitIds(oldPack), it = packItemIds(oldPack);
            if (newPack != null) { u.removeAll(packUnitIds(newPack)); it.removeAll(packItemIds(newPack)); }
            Set<String> all = new TreeSet<>(u); all.addAll(it);
            Set<String> found = ownedIds(filesDir, all);
            if (found.isEmpty()) return o;
            Map<String, String> un = packUnitNames(oldPack), in2 = packItemNames(oldPack);
            for (String id : found) {
                if (u.contains(id)) { o.units++; String n = un.get(id); if (n != null && !o.unitNames.contains(n)) o.unitNames.add(n); }
                else { o.items++; String n = in2.get(id); if (n != null && !o.itemNames.contains(n)) o.itemNames.add(n); }
            }
        } catch (Throwable ignored) {}
        return o;
    }

    private static String sha(File f) throws IOException {
        try {
            MessageDigest d = MessageDigest.getInstance("SHA-256");
            try (InputStream in = new FileInputStream(f)) { byte[] b = new byte[1 << 16]; int n; while ((n = in.read(b)) > 0) d.update(b, 0, n); }
            StringBuilder sb = new StringBuilder(); for (byte x : d.digest()) sb.append(String.format("%02x", x)); return sb.toString();
        } catch (java.security.NoSuchAlgorithmException e) { throw new IOException(e); }
    }
}
