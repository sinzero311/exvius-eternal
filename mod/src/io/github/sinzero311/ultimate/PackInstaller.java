package io.github.sinzero311.ultimate;

import android.content.Context;
import io.github.sinzero311.ultimate.vision.VisionLoader;
import java.io.*;
import java.nio.charset.StandardCharsets;
import java.text.SimpleDateFormat;
import java.util.*;

/** Everything the Vision pack screens need: put a pack in place, run the loader, and describe the current state in plain English. */
final class PackInstaller {
    private PackInstaller() {}

    static final class Status { boolean installed; boolean clean; String title, detail; }

    static File dir(Context c) { return new File(c.getFilesDir(), "exvius/vision"); }
    static File pack(Context c) { return VisionLoader.packFile(c.getFilesDir()); }
    static File logFile(Context c) { return new File(dir(c), "log.txt"); }

    /** Appends to exvius/vision/log.txt (kept small) and to logcat. */
    static VisionLoader.Log log(final Context c) {
        return new VisionLoader.Log() {
            @Override public void i(String line) {
                android.util.Log.i("ExviusVision", line);
                try {
                    File f = logFile(c); f.getParentFile().mkdirs();
                    if (f.length() > 120000) { // keep the newest half
                        byte[] b = new byte[(int) f.length()]; try (FileInputStream in = new FileInputStream(f)) { int o = 0, n; while (o < b.length && (n = in.read(b, o, b.length - o)) > 0) o += n; }
                        try (FileOutputStream out = new FileOutputStream(f)) { out.write(b, b.length / 2, b.length - b.length / 2); }
                    }
                    try (FileOutputStream out = new FileOutputStream(f, true)) { out.write((line + "\n").getBytes(StandardCharsets.UTF_8)); }
                } catch (Throwable ignored) {}
            }
        };
    }

    /** A pack copied next to the installed one and checked, not switched on yet. lost* = what the player's save owns of the CURRENT pack that this new pack does not have. */
    static final class Staged {
        String what; int lostUnits, lostItems; List<String> lostUnitNames = new ArrayList<>(), lostItemNames = new ArrayList<>();
        /** u15: Vision units/items the save owns from ANY earlier pack (not only the installed one) that the new pack does not define. */
        List<String> strayUnits = new ArrayList<>(), strayItems = new ArrayList<>();
        boolean loses() { return lostUnits + lostItems + strayUnits.size() + strayItems.size() > 0; }
    }
    static File incoming(Context c) { return new File(dir(c), "incoming.zip"); }

    /** Step 1 of putting a pack in: copy it next to the installed one and check it. Nothing is replaced yet; call commit() or discard(). Throws a plain-English message when it is not a pack. */
    static Staged stage(Context c, InputStream in) throws IOException {
        File d = dir(c); d.mkdirs();
        File tmp = incoming(c);
        try (OutputStream out = new FileOutputStream(tmp)) {
            byte[] buf = new byte[1 << 16]; int n; long total = 0;
            while ((n = in.read(buf)) > 0) { out.write(buf, 0, n); total += n; if (total > 400L * 1024 * 1024) throw new IOException("That file is far too big to be a Vision pack."); }
        } catch (IOException e) { tmp.delete(); throw e; }
        Staged s = new Staged();
        try { s.what = VisionLoader.inspect(tmp); } catch (IOException e) { tmp.delete(); throw e; }
        try {
            File old = pack(c);
            if (old.isFile()) {   // what the save owns of the current pack that the new one does not carry (an upgrade of the same pack loses nothing)
                io.github.sinzero311.ultimate.vision.SaveBackup.Owned o = io.github.sinzero311.ultimate.vision.SaveBackup.ownedExcept(c.getFilesDir(), old, tmp);
                s.lostUnits = o.units; s.lostItems = o.items; s.lostUnitNames = o.unitNames; s.lostItemNames = o.itemNames;
            }
        } catch (Throwable ignored) {}
        try {   // u15: any Vision id in the save that the incoming pack does not define, wherever it came from (e.g. a pack installed two packs ago)
            Set<String> owned = io.github.sinzero311.ultimate.vision.SaveGuard.orphans(c.getFilesDir(), Collections.<String>emptySet());
            owned.removeAll(io.github.sinzero311.ultimate.vision.SaveBackup.packUnitIds(tmp)); owned.removeAll(io.github.sinzero311.ultimate.vision.SaveBackup.packItemIds(tmp));
            File old = pack(c);
            if (old.isFile()) { owned.removeAll(io.github.sinzero311.ultimate.vision.SaveBackup.packUnitIds(old)); owned.removeAll(io.github.sinzero311.ultimate.vision.SaveBackup.packItemIds(old)); }   // already counted above
            for (String id : owned) { if (id.length() != 9) continue; if (id.startsWith("777")) s.strayUnits.add(id); else s.strayItems.add(id); }   // 7-digit banner counters are kept aside quietly, not "owned things"
        } catch (Throwable ignored) {}
        return s;
    }

    /** Step 2: copy of the save first (rolling last 5), then the staged pack replaces the installed one. */
    static String commit(Context c, Staged s) throws IOException {
        File tmp = incoming(c);
        if (!tmp.isFile()) throw new IOException("The pack file is gone. Please choose it again.");
        // keep a copy of the save first (the rolling last 5); if that is not possible, stop before anything is replaced
        String backupProblem = io.github.sinzero311.ultimate.vision.SaveBackup.backupAllStrict(c.getFilesDir(), "before-pack-install", log(c));
        if (backupProblem != null) { tmp.delete(); throw new IOException("The pack was NOT installed, because " + backupProblem + ". Your game and save were not changed. Free some space on the phone and try again."); }
        File dst = pack(c);
        if (!tmp.renameTo(dst)) { if (dst.exists()) dst.delete(); if (!tmp.renameTo(dst)) { tmp.delete(); throw new IOException("Could not save the pack on this phone. Is the storage full?"); } }
        VisionLoader.Log l = log(c);
        l.i("=== pack installed " + new SimpleDateFormat("yyyy-MM-dd HH:mm:ss", Locale.US).format(new Date()) + " (" + s.what + ")");
        return s.what;
    }
    /** The player chose to keep the current pack: throw the staged one away. Nothing else was touched. */
    static void discard(Context c) { incoming(c).delete(); }

    /** Runs the loader now (call from a background thread). Quiet runs (game start) only write to the log when something changed or went wrong. */
    static VisionLoader.Result apply(Context c, boolean quiet) {
        final VisionLoader.Log real = log(c);
        final List<String> buf = new ArrayList<>();
        VisionLoader.Result r = VisionLoader.run(c.getFilesDir(), new VisionLoader.Log() { @Override public void i(String line) { buf.add(line); } });
        if (!quiet || r.anyChange || r.failed > 0) {
            real.i("--- applying " + new SimpleDateFormat("yyyy-MM-dd HH:mm:ss", Locale.US).format(new Date()));
            for (String l : buf) real.i(l);
        }
        return r;
    }
    static VisionLoader.Result apply(Context c) { return apply(c, false); }

    /** What the player's save owns of the installed pack, from ONE pass over the save (units, items incl. Vision Cards, and their names read from the pack). */
    static io.github.sinzero311.ultimate.vision.SaveBackup.Owned owned(Context c) {
        try { return io.github.sinzero311.ultimate.vision.SaveBackup.ownedExcept(c.getFilesDir(), pack(c), null); }
        catch (Throwable t) { return new io.github.sinzero311.ultimate.vision.SaveBackup.Owned(); }
    }

    static String remove(Context c) { return VisionLoader.remove(c.getFilesDir(), log(c)); }

    static List<String> logTail(Context c, int n) {
        LinkedList<String> out = new LinkedList<>();
        try (BufferedReader r = new BufferedReader(new InputStreamReader(new FileInputStream(logFile(c)), StandardCharsets.UTF_8))) {
            String s; while ((s = r.readLine()) != null) { out.add(s); if (out.size() > n) out.removeFirst(); }
        } catch (Throwable ignored) {}
        return out;
    }

    static Status status(Context c) {
        Status s = new Status();
        File p = pack(c);
        if (!p.isFile()) { s.title = "No pack installed"; s.detail = "Make a unit in the creator, then install its pack here."; return s; }
        s.installed = true;
        String what; try { what = VisionLoader.inspect(p); } catch (IOException e) { s.title = "The saved pack looks broken"; s.detail = "Remove it and install it again."; return s; }
        String last = null; for (String l : logTail(c, 400)) if (l.startsWith("Done:") || l.startsWith("The game's data is not installed") || l.startsWith("SKIP loader")) last = l;
        if (last == null) { s.title = "Pack installed: " + what; s.detail = "It switches on the next time the game opens."; return s; }
        if (last.startsWith("The game's data")) { s.title = "Pack installed: " + what; s.detail = "Waiting for the game's own data to finish downloading."; return s; }
        if (last.startsWith("SKIP loader")) { s.title = "Pack could not be used"; s.detail = "The game will run normally. Details are in the log."; return s; }
        java.util.regex.Matcher m = java.util.regex.Pattern.compile("(\\d+) skipped").matcher(last);
        int skipped = m.find() ? Integer.parseInt(m.group(1)) : 0;
        s.clean = skipped == 0;
        s.title = "Pack active: " + what;
        s.detail = skipped == 0 ? "Everything was added. Open the game's unit list to find your units." : skipped + " part" + (skipped == 1 ? " was" : "s were") + " skipped to stay safe. The game still runs normally.";
        return s;
    }
}
