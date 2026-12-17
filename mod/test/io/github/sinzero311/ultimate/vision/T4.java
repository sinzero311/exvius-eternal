package io.github.sinzero311.ultimate.vision;
import java.io.*;
import java.nio.charset.StandardCharsets;
import java.util.*;

/** Save backups and "does the save own pack units". usage: T4 <fake files dir> <pack.zip> */
public class T4 {
  static boolean ok = true;
  static void check(boolean c, String m) { System.out.println((c ? "OK   " : "FAIL ") + m); ok &= c; }
  static void put(File f, String s) throws Exception { f.getParentFile().mkdirs(); try (FileOutputStream o = new FileOutputStream(f)) { o.write(s.getBytes(StandardCharsets.UTF_8)); } }
  public static void main(String[] a) throws Exception {
    File files = new File(a[0]); File pack = new File(a[1]);
    File save = new File(files, "exvius/state/campaign.json");
    // rolling: 8 different saves written back to back (same second) -> only the newest 5 copies stay
    for (int i = 1; i <= 8; i++) { put(save, "{\"currencies\":{\"gil\":" + i + "}}"); File b = SaveBackup.backup(files, save, "test"); check(b != null, "copy " + i + " made"); }   // all inside about one second, on purpose
    File[] kept = SaveBackup.backupDir(files).listFiles(new FilenameFilter() { public boolean accept(File d, String n) { return n.endsWith(".json"); } });
    check(kept != null && kept.length == 5, "exactly 5 copies kept (" + (kept == null ? 0 : kept.length) + ")");
    boolean hasNewest = false, hasOldest = false;
    for (File f : kept) { String t = new String(java.nio.file.Files.readAllBytes(f.toPath()), StandardCharsets.UTF_8); if (t.contains(":8}")) hasNewest = true; if (t.contains(":1}") || t.contains(":2}") || t.contains(":3}")) hasOldest = true; }
    check(hasNewest && !hasOldest, "the newest copy is kept and the 3 oldest were dropped");
    check(SaveBackup.backup(files, save, "test") == null, "an identical save is not copied twice");
    // the phone's clock goes backwards by an hour or more: a new copy must still be the newest, and fast (no stepping forward 1 ms at a time)
    File bdir0 = SaveBackup.backupDir(files); File[] cur = bdir0.listFiles(new FilenameFilter() { public boolean accept(File d, String n) { return n.endsWith(".json") && n.startsWith("slot1_"); } });
    Arrays.sort(cur); File newestNow = cur[cur.length - 1];
    File future = new File(bdir0, "slot1_20990101-000000-000_test.json"); check(newestNow.renameTo(future), "(test setup) newest copy renamed to a time far in the future (clock went back)");
    long t0 = System.currentTimeMillis();
    for (int i = 1; i <= 7; i++) { put(save, "{\"currencies\":{\"gil\":" + (1000 + i) + "}}"); check(SaveBackup.backup(files, save, "test") != null, "backup " + i + " after the clock went back is saved"); }
    long took = System.currentTimeMillis() - t0;
    check(took < 1500, "7 backups after a clock change took " + took + " ms (no freeze)");
    File[] after = bdir0.listFiles(new FilenameFilter() { public boolean accept(File d, String n) { return n.endsWith(".json") && n.startsWith("slot1_"); } });
    Arrays.sort(after, new Comparator<File>() { public int compare(File x, File y) { String p = x.getName(), q = y.getName(); return p.substring(0, p.indexOf('_', 6)).compareTo(q.substring(0, q.indexOf('_', 6))); } });   // by age key, as the app does
    check(after.length == 5, "still exactly 5 copies kept (" + after.length + ")");
    String last = new String(java.nio.file.Files.readAllBytes(after[after.length - 1].toPath()), StandardCharsets.UTF_8);
    check(last.contains(":1007}"), "the newest copy (gil 1007) sorts last and is kept");
    boolean futureKept = false; for (File f : after) if (f.getName().equals(future.getName())) futureKept = true;
    check(!futureKept, "the old far-future copy was dropped once newer ones arrived");
    check(SaveBackup.backup(files, save, "test") == null, "an identical save is still skipped after the clock change");
    // many backups while the newest copy is dated in the future: names must stay short (counter -001, -002 ... replaced, never appended again)
    File[] cur2 = bdir0.listFiles(new FilenameFilter() { public boolean accept(File d, String n) { return n.endsWith(".json") && n.startsWith("slot1_"); } });
    int longest = 0; long t1 = System.currentTimeMillis(); boolean allMade = true;
    File future2 = new File(bdir0, "slot1_20990101-000000-000_test.json");
    File newestBefore = null; for (File f : cur2) if (newestBefore == null || f.getName().compareTo(newestBefore.getName()) > 0) newestBefore = f;
    if (newestBefore != null && !newestBefore.getName().startsWith("slot1_2099")) newestBefore.renameTo(future2);
    for (int i = 1; i <= 1010; i++) {
      put(save, "{\"currencies\":{\"gil\":" + (5000 + i) + "}}");
      File b = SaveBackup.backup(files, save, "test"); if (b == null) allMade = false; else longest = Math.max(longest, b.getName().length());
    }
    check(allMade, "1010 backups after a future-dated copy all succeeded (past the -999 counter too)");
    check(longest <= 60, "the longest backup name is " + longest + " characters (it does not keep growing)");
    File[] after2 = bdir0.listFiles(new FilenameFilter() { public boolean accept(File d, String n) { return n.endsWith(".json") && n.startsWith("slot1_"); } });
    Arrays.sort(after2, new Comparator<File>() { public int compare(File x, File y) { String p = x.getName(), q = y.getName(); return p.substring(0, p.indexOf('_', 6)).compareTo(q.substring(0, q.indexOf('_', 6))); } });
    check(after2.length == 5, "still exactly 5 copies (" + after2.length + ")");
    check(new String(java.nio.file.Files.readAllBytes(after2[4].toPath()), StandardCharsets.UTF_8).contains(":6010}"), "the newest copy (gil 6010) sorts last");
    check(java.util.Arrays.asList(SaveBackup.nextKey("slot1_20990101-000000-000"), SaveBackup.nextKey("slot1_20990101-000000-000-001"), SaveBackup.nextKey("slot1_20990101-000000-000-009")).equals(java.util.Arrays.asList("slot1_20990101-000000-000-001", "slot1_20990101-000000-000-002", "slot1_20990101-000000-000-010")), "the counter counts 001, 002, ... 010 (it is replaced, not added to)");
    check(SaveBackup.nextKey("slot1_20990101-000000-000-999").equals("slot1_20990101-000000-001"), "after -999 the time moves on one millisecond");
    // second slot is backed up too
    put(new File(files, "exvius/state/slots/002/campaign.json"), "{\"slot\":2}");
    check(SaveBackup.backupAll(files, "test", null) == 1, "slot 2 gets its own copy (slot 1 unchanged)");
    // pack units
    Set<String> ids = SaveBackup.packUnitIds(pack);
    check(ids.size() >= 1 && ids.iterator().next().startsWith("77"), "the pack's unit ids are found: " + ids);
    check(SaveBackup.unitsOwned(files, ids) == 0, "a save without pack units reports 0 owned");
    String first = ids.iterator().next();
    put(save, "{\"units\":[{\"unit_id\":" + first + ",\"lv\":1}],\"currencies\":{\"gil\":9}}");
    check(SaveBackup.unitsOwned(files, ids) == 1, "a save that owns " + first + " reports 1 owned");
    put(save, "{\"x\":1" + first + "9}");
    check(SaveBackup.unitsOwned(files, ids) == 0, "a longer number that merely contains the id is not counted");
    // items (776xxxxxx: TM, STM, prism) count too
    Set<String> items = SaveBackup.packItemIds(pack);
    check(items.size() >= 1, "the pack's item ids are found: " + items);
    put(save, "{\"currencies\":{\"gil\":3}}");
    check(SaveBackup.unitsOwned(files, items) == 0, "a save with no pack items reports 0 items owned");
    if (!items.isEmpty()) { String it = items.iterator().next(); put(save, "{\"equipment\":[{\"id\":" + it + "}]}"); check(SaveBackup.unitsOwned(files, items) == 1, "a save that owns item " + it + " reports 1 item owned"); }
    // names for the Remove warning come from the pack, nothing is hard-coded
    java.util.Map<String, String> inames = SaveBackup.packItemNames(pack);
    check(!inames.isEmpty() && inames.keySet().iterator().next().startsWith("776"), "item names are read from the pack: " + inames);
    for (String nm : inames.values()) check(nm.length() > 1 && !nm.contains("\\"), "a clean name: " + nm);
    if (!inames.isEmpty()) { String it2 = inames.keySet().iterator().next(); put(save, "{\"equipment\":[{\"id\":" + it2 + "},{\"id\":9999}]}"); Set<String> got = SaveBackup.ownedIds(files, items); check(got.size() == 1 && got.contains(it2), "ownedIds lists exactly the owned item: " + got); }
    // installing a pack makes a rolling copy of the save first
    put(save, "{\"currencies\":{\"gil\":777}}");
    check(SaveBackup.backupAllStrict(files, "before-pack-install", null) == null, "a pack install makes a copy of the save first");
    boolean haveInstallCopy = false; File[] bk = SaveBackup.backupDir(files).listFiles(); if (bk != null) for (File f : bk) if (f.getName().contains("before-pack-install")) haveInstallCopy = true;
    check(haveInstallCopy, "and that copy is in the rolling backup folder");
    // a failed backup must stop Remove, and say so in plain words
    File bdir = SaveBackup.backupDir(files), moved = new File(bdir.getPath() + ".moved");
    check(bdir.renameTo(moved), "(test setup) backup folder moved away");
    try (FileOutputStream o = new FileOutputStream(bdir)) { o.write(1); }   // a plain file where the folder should be: backups cannot be written
    put(save, "{\"currencies\":{\"gil\":5151}}");
    String msg = VisionLoader.remove(files, new VisionLoader.Log() { public void i(String l) {} });
    check(msg.startsWith("The Vision pack was NOT removed") && msg.contains("copy of your save could not be made"), "a failed save backup stops Remove with a plain message: " + msg);
    check(!msg.contains("removed (") , "and it does not claim anything was removed or copied");
    check(!msg.contains("/") && !msg.contains("exvius"), "and the message has no file path in it");
    bdir.delete(); check(moved.renameTo(bdir), "(test setup) backup folder put back");
    // remove() keeps a copy of the save first
    put(save, "{\"units\":[{\"unit_id\":" + first + "}],\"currencies\":{\"gil\":4242}}");
    VisionLoader.remove(files, new VisionLoader.Log() { public void i(String l) {} });
    boolean found = false; File[] now = SaveBackup.backupDir(files).listFiles();
    if (now != null) for (File f : now) if (f.getName().contains("before-remove")) found = true;
    check(found, "Remove the pack saved a copy of the save first");
    System.exit(ok ? 0 : 1);
  }
}
