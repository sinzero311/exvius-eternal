package io.github.sinzero311.ultimate;

import android.content.Context;
import android.util.Log;
import java.io.File;
import java.io.FileInputStream;
import java.io.FileOutputStream;
import java.io.ByteArrayOutputStream;
import java.nio.charset.StandardCharsets;
import java.util.regex.Matcher;
import java.util.regex.Pattern;

/**
 * Tops up Lapis / Gil (and, in Full Whale mode, Friend Points and Energy) in the active save.
 * Only the money numbers are touched. Story progress is never read or changed.
 */
public final class CurrencyPatch {
    static final long LAPIS = 9_999_999L, GIL = 999_999_999L, FRIEND_POINTS = 999_999L, ENERGY = 999L;
    private CurrencyPatch() {}

    /** Returns a short plain-English result, or null when nothing needed doing. */
    public static String apply(Context c, boolean whale) {
        try {
            File file = activeCampaign(c);
            if (file == null || !file.isFile()) return "No save found yet. Start the game once, then try again.";
            if (new String(read(file), StandardCharsets.ISO_8859_1).indexOf("\"currencies\"") < 0) return "This save has no money section, so nothing was changed.";
            final boolean w = whale;
            // u22 (9163): made on the save as read and again on the newest save if the game saved meanwhile; backup first, atomic rename (SaveWrite)
            boolean wrote = io.github.sinzero311.ultimate.vision.SaveWrite.commit(c.getFilesDir(), file, "before-topup", StandardCharsets.ISO_8859_1, new io.github.sinzero311.ultimate.vision.SaveWrite.Edit() {   // ISO-8859-1: lossless round trip
                @Override public String edit(String text) { return patched(text, w); } });
            return wrote ? "Topped up." : null;
        } catch (Exception e) {
            Log.w("ExviusEternal", "Top-up skipped: " + e);
            return "Could not update the save (" + e.getClass().getSimpleName() + "). Your save was not changed.";
        }
    }

    /** The save text with the money raised (only numbers below the target change); the same text when nothing is below; null without a money section. */
    static String patched(String text, boolean whale) {
        int at = text.indexOf("\"currencies\"");
        if (at < 0) return null;
        int end = text.indexOf('}', at);
        String block = text.substring(at, end);
        String fixed = raise(block, "lapis_free", LAPIS);
        fixed = raise(fixed, "gil", GIL);
        if (whale) fixed = raise(fixed, "friend_point", FRIEND_POINTS);
        String out = text.substring(0, at) + fixed + text.substring(end);
        if (whale) out = raiseEnergy(out);
        return out;
    }
    /** For the start gate: true when a top-up would change the save. */
    static boolean needed(File save, boolean whale) {
        try { String t = new String(read(save), StandardCharsets.ISO_8859_1), o = patched(t, whale); return o != null && !o.equals(t); } catch (Throwable e) { return false; }
    }
    /** Like setNumber, but never lowers a value that is already higher. */
    private static String raise(String block, String key, long value) {
        Matcher m = Pattern.compile("(\"" + key + "\"\\s*:\\s*)(-?\\d+)").matcher(block);
        if (!m.find()) return block;
        try { if (Long.parseLong(m.group(2)) >= value) return block; } catch (NumberFormatException ignored) {}
        return block.substring(0, m.start()) + m.group(1) + value + block.substring(m.end());
    }

    private static String setNumber(String block, String key, long value) {
        Matcher m = Pattern.compile("(\"" + key + "\"\\s*:\\s*)-?\\d+").matcher(block);
        return m.find() ? m.replaceFirst(Matcher.quoteReplacement(m.group(1) + value)) : block;
    }

    /** Raises "nrg" inside the "rank" section only if it is lower than ENERGY. */
    private static String raiseEnergy(String text) {
        int rank = text.indexOf("\"rank\"");
        if (rank < 0) return text;
        int end = text.indexOf('}', rank);
        String block = text.substring(rank, end);
        Matcher m = Pattern.compile("(\"nrg\"\\s*:\\s*)(\\d+)").matcher(block);
        if (!m.find() || Long.parseLong(m.group(2)) >= ENERGY) return text;
        String fixed = block.substring(0, m.start()) + m.group(1) + ENERGY + block.substring(m.end());
        return text.substring(0, rank) + fixed + text.substring(end);
    }

    static File activeCampaign(Context c) throws Exception {
        File state = new File(c.getFilesDir(), "exvius/state");
        File index = new File(state, "slots/index.json");
        int active = 1;
        if (index.isFile()) {
            Matcher m = Pattern.compile("\"active\"\\s*:\\s*(\\d+)").matcher(new String(read(index), StandardCharsets.UTF_8));
            if (m.find()) active = Integer.parseInt(m.group(1));
        }
        return active == 1 ? new File(state, "campaign.json")
                           : new File(state, String.format(java.util.Locale.ROOT, "slots/%03d/campaign.json", active));
    }

    private static byte[] read(File f) throws java.io.IOException {
        try (FileInputStream in = new FileInputStream(f); ByteArrayOutputStream b = new ByteArrayOutputStream()) {
            byte[] buf = new byte[65536]; int n;
            while ((n = in.read(buf)) > 0) b.write(buf, 0, n);
            return b.toByteArray();
        }
    }
    private static void copy(File a, File b) throws java.io.IOException {
        try (FileInputStream in = new FileInputStream(a); FileOutputStream o = new FileOutputStream(b)) {
            byte[] buf = new byte[65536]; int n;
            while ((n = in.read(buf)) > 0) o.write(buf, 0, n);
        }
    }
}
