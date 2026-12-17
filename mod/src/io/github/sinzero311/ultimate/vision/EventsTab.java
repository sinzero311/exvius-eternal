package io.github.sinzero311.ultimate.vision;

import java.io.File;
import org.json.JSONObject;

/**
 * u18: the Vortex filter (the "Permanent / All Events / Season N" drop-down) is the save's top-level "event_archive" value.
 * u17 forced it to "permanent" at every start, and the game's Permanent filter leaves Story Events empty. u18 undoes that ONCE per save:
 * a missing, non-text or "permanent" value becomes "all" (All Events shows every tile, with the Vision Events tile first).
 * After that the save is marked done (exvius/vision/events_tab.json) and whatever filter the owner picks is kept. Only the top-level key is
 * edited, in place (no second key is ever added), and nothing else in the save changes. Never throws.
 */
public final class EventsTab {
    private EventsTab() {}
    static final String TARGET = "all";

    static File marker(File filesDir) { return new File(filesDir, "exvius/vision/events_tab.json"); }

    public static int run(File filesDir, VisionLoader.Log log) {
        int changed = 0;
        try {
            File mf = marker(filesDir); JSONObject done = VisionLoader.readJson(mf); JSONObject d = done.optJSONObject("done"); if (d == null) { d = new JSONObject(); done.put("done", d); }
            boolean dirty = false;
            for (File save : SaveBackup.saves(filesDir)) {
                String key = keyOf(filesDir, save); if (d.optBoolean(key)) continue;
                try {
                    String s = SaveGuard.read(save), t = fix(s);
                    if (t == null) continue;   // not a readable JSON object: leave it (and try again next start)
                    if (!t.equals(s)) { SaveGuard.atomic(save, t); changed++; }
                    d.put(key, true); dirty = true;
                } catch (Throwable e) { say(log, "Events filter: skipped " + key + ": " + e); }
            }
            if (dirty) VisionLoader.writeJson(mf, done);
            if (changed > 0) say(log, "Events filter: Vortex set to All Events once in " + changed + " save(s) (u17 had left it on Permanent)");
        } catch (Throwable e) { say(log, "Events filter skipped: " + e); }
        return changed;
    }

    static String keyOf(File filesDir, File save) {
        File st = SaveBackup.stateDir(filesDir);
        return save.getParentFile().equals(st) ? "slot1" : "slot-" + save.getParentFile().getName();
    }

    /** The save text with the top-level "event_archive" fixed; the same text when it is already a real filter; null when not a JSON object. */
    static String fix(String s) {
        try { new JSONObject(s); } catch (Throwable t) { return null; }
        int[] v = topLevelValue(s, "event_archive");
        if (v == null) {
            int open = s.indexOf('{');
            int k = open + 1; while (k < s.length() && Character.isWhitespace(s.charAt(k))) k++;
            boolean empty = k < s.length() && s.charAt(k) == '}';
            return s.substring(0, open + 1) + "\n \"event_archive\": \"" + TARGET + "\"" + (empty ? "\n" : ",") + s.substring(open + 1);
        }
        String val = s.substring(v[0], v[1]);
        boolean text = val.startsWith("\"");
        if (text && !val.equals("\"permanent\"") && !val.equals("\"\"")) return s;   // a real choice: keep it
        return s.substring(0, v[0]) + "\"" + TARGET + "\"" + s.substring(v[1]);
    }

    /** [start, end) of the value of a key of the TOP-LEVEL object (depth 1), or null. Strings and escapes are respected. */
    static int[] topLevelValue(String s, String key) {
        int depth = 0, n = s.length();
        for (int i = 0; i < n; i++) {
            char c = s.charAt(i);
            if (c == '"') {
                int end = stringEnd(s, i); if (end < 0) return null;
                if (depth == 1) {
                    int k = end + 1; while (k < n && Character.isWhitespace(s.charAt(k))) k++;
                    if (k < n && s.charAt(k) == ':') {
                        boolean match = s.substring(i + 1, end).equals(key);
                        int vs = k + 1; while (vs < n && Character.isWhitespace(s.charAt(vs))) vs++;
                        int ve = valueEnd(s, vs); if (ve < 0) return null;
                        if (match) return new int[]{vs, ve};
                        i = ve - 1; continue;
                    }
                }
                i = end; continue;
            }
            if (c == '{' || c == '[') depth++; else if (c == '}' || c == ']') depth--;
        }
        return null;
    }
    static int stringEnd(String s, int q) { for (int i = q + 1; i < s.length(); i++) { char c = s.charAt(i); if (c == '\\') i++; else if (c == '"') return i; } return -1; }
    static int valueEnd(String s, int vs) {
        if (vs >= s.length()) return -1;
        char c = s.charAt(vs);
        if (c == '"') { int e = stringEnd(s, vs); return e < 0 ? -1 : e + 1; }
        if (c == '{' || c == '[') {
            int depth = 0;
            for (int i = vs; i < s.length(); i++) { char d = s.charAt(i);
                if (d == '"') { i = stringEnd(s, i); if (i < 0) return -1; continue; }
                if (d == '{' || d == '[') depth++; else if (d == '}' || d == ']') { depth--; if (depth == 0) return i + 1; } }
            return -1;
        }
        int i = vs; while (i < s.length() && ",}] \t\r\n".indexOf(s.charAt(i)) < 0) i++; return i;
    }

    private static void say(VisionLoader.Log log, String l) { if (log != null) try { log.i(l); } catch (Throwable ignored) {} }
}
