package io.github.sinzero311.ultimate;

import android.content.Context;
import java.io.BufferedReader;
import java.io.File;
import java.io.FileReader;
import java.lang.reflect.Field;
import java.lang.reflect.Method;
import java.util.HashMap;

/**
 * Reads two things out of the running game, read-only: whether a battle is running, and which screen (scene) is on top.
 * It only touches addresses inside libgame.so that always exist, plus the top scene object after checking that the phone really has
 * that memory mapped. If anything looks different it answers "unknown", and the callers treat unknown as "stay on the safe side".
 */
final class BattleDetector {
    private BattleDetector() {}
    static final int NO = 0, YES = 1, UNKNOWN = -1;
    static final String TITLE_SCENE = "10TitleScene";   // the game's own class name of its title screen (C++ RTTI name)
    private static final long LIB_SIZE = 65_700_200L, DIRECTOR_SLOT = 0x3efd320L, LIB_IMAGE_END = 0x3f0d9d8L,
        BATTLE_SCENE = 0x4710000L + 0x1d8L, BATTLE_MANAGER = 0x4710000L + 0x1b8L, RUNNING_SCENE = 0x160L,
        DATA_START = 0x3621ea0L, CODE_END = 0x361ff58L;
    private static long baseCache; private static Object unsafe; private static Method getLong, getByte;
    private static volatile boolean failed;   // the read setup failed once: do not try again in this launch
    /** True when the game's memory cannot be read on this phone (set once, never retried). */
    static boolean setupFailed() { return failed; }
    private static long lastGoodScene; private static final HashMap<Long, String> NAMES = new HashMap<>();

    private static boolean ready(Context c) throws Exception {
        if (unsafe != null && baseCache != 0) return true;
        if (failed) return false;
        try {
            File lib = new File(c.getApplicationInfo().nativeLibraryDir, "libgame.so");
            if (!lib.isFile() || lib.length() != LIB_SIZE) { failed = true; return false; }
            long base = findBase(); if (base == 0) { failed = true; return false; }
            Field f = Class.forName("sun.misc.Unsafe").getDeclaredField("theUnsafe"); f.setAccessible(true);
            Object u = f.get(null); getLong = u.getClass().getMethod("getLong", long.class); getByte = u.getClass().getMethod("getByte", long.class);
            unsafe = u; baseCache = base; return true;
        } catch (Throwable t) { failed = true; return false; }
    }
    private static long rd(long addr) throws Exception { return (Long) getLong.invoke(unsafe, addr); }

    /** YES = a battle is running, NO = no battle, UNKNOWN = could not tell (treat like YES). */
    static int inBattle(Context c) {
        try {
            if (!ready(c)) return UNKNOWN;
            long base = baseCache;
            long scene = rd(base + BATTLE_SCENE), mgr = rd(base + BATTLE_MANAGER);
            if (scene == 0 || mgr == 0) return NO;
            long dir = rd(base + DIRECTOR_SLOT);
            if (dir < 0x10000L || (dir & 7) != 0 || dir >= (1L << 48)) return UNKNOWN;
            long vptr = rd(dir);
            if (vptr < base || vptr >= base + LIB_IMAGE_END) return UNKNOWN;
            long running = rd(dir + RUNNING_SCENE);
            return running == scene ? YES : NO;
        } catch (Throwable t) { return UNKNOWN; }
    }

    /** The class name of the screen on top ("10TitleScene" is the title screen), "" when there is none yet, or null when it cannot be read. */
    static synchronized String sceneName(Context c) {
        try {
            if (!ready(c)) return null;
            long base = baseCache;
            long dir = rd(base + DIRECTOR_SLOT);
            if (dir < 0x10000L || (dir & 7) != 0 || dir >= (1L << 48)) return null;
            long dv = rd(dir); if (dv < base || dv >= base + LIB_IMAGE_END) return null;
            long running = rd(dir + RUNNING_SCENE);
            if (running == 0) return "";
            if (running < 0x10000L || (running & 7) != 0 || running >= (1L << 48)) return null;
            if (running != lastGoodScene && !mapped(running, 16)) return null;     // never read memory the phone has not mapped
            long vptr = rd(running);
            if (vptr < base + DATA_START || vptr >= base + LIB_IMAGE_END) { lastGoodScene = 0; return null; }
            lastGoodScene = running;
            String known = NAMES.get(vptr); if (known != null) return known;
            long ti = rd(vptr - 8); if (ti < base + DATA_START || ti >= base + LIB_IMAGE_END) return null;
            long np = rd(ti + 8); if (np < base || np >= base + CODE_END) return null;
            StringBuilder sb = new StringBuilder();
            for (int i = 0; i < 48; i++) { int b = ((Byte) getByte.invoke(unsafe, np + i)) & 0xff; if (b == 0) break; if (b < 0x20 || b > 0x7e) return null; sb.append((char) b); }
            if (sb.length() == 0 || sb.length() >= 48) return null;
            NAMES.put(vptr, sb.toString()); return sb.toString();
        } catch (Throwable t) { return null; }
    }

    /** True when [addr, addr+len) is inside a readable mapping of this process right now. */
    private static boolean mapped(long addr, long len) {
        try (BufferedReader r = new BufferedReader(new FileReader("/proc/self/maps"))) {
            String line;
            while ((line = r.readLine()) != null) {
                int dash = line.indexOf('-'), sp = line.indexOf(' '); if (dash < 0 || sp < 0) continue;
                long s = Long.parseUnsignedLong(line.substring(0, dash), 16), e = Long.parseUnsignedLong(line.substring(dash + 1, sp), 16);
                if (addr >= s && addr + len <= e) return line.charAt(sp + 1) == 'r';
            }
        } catch (Throwable ignored) {}
        return false;
    }

    private static long findBase() throws Exception {
        try (BufferedReader r = new BufferedReader(new FileReader("/proc/self/maps"))) {
            String line;
            while ((line = r.readLine()) != null) {
                if (!line.endsWith("libgame.so")) continue;
                String[] parts = line.split("\\s+");
                if (parts.length > 2 && parts[2].equals("00000000")) return Long.parseUnsignedLong(parts[0].substring(0, parts[0].indexOf('-')), 16);
            }
        }
        return 0;
    }
}
