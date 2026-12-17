package io.github.sinzero311.ultimate;

import android.content.Context;
import android.os.Handler;
import android.os.HandlerThread;
import android.util.Log;
import java.io.BufferedReader;
import java.io.File;
import java.io.FileReader;
import java.lang.reflect.Field;

/**
 * Changes the game's clock speed (1x to 5x). It nudges the game engine's own "time scale" number,
 * the same number Elvlin's speed test build changes. If anything about the game library looks
 * different from what we expect, it does nothing instead of risking a crash.
 */
public final class SpeedEngine {
    private static final String TAG = "ExviusEternal";
    // Layout of the shipped game library (v0.2.11, libgame.so 65,700,200 bytes).
    private static final long LIB_SIZE = 65_700_200L;
    private static final long DIRECTOR_SLOT = 0x3efd320L, LIB_IMAGE_END = 0x3f0d9d8L;
    private static final long SCHEDULER_OFFSET = 0xa0L, TIMESCALE_OFFSET = 0x24L;

    private static SpeedEngine instance;
    private final Context ctx;
    private final Settings settings;
    private Object unsafe;
    private java.lang.reflect.Method getLong, getFloat, putFloat;
    private long base;
    private float lastWritten = Float.NaN;
    private volatile String status = "Starting";
    private final Handler handler;

    public static synchronized SpeedEngine start(Context c) {
        if (instance == null) instance = new SpeedEngine(c.getApplicationContext());
        return instance;
    }
    public static SpeedEngine get() { return instance; }

    private SpeedEngine(Context c) {
        ctx = c; settings = Settings.get(c);
        HandlerThread t = new HandlerThread("ultimate-speed"); t.start();
        handler = new Handler(t.getLooper());
        handler.post(new Runnable() { @Override public void run() {
            long delay = 1000;
            try { tick(); delay = Float.isNaN(lastWritten) ? 500 : 750; } catch (Throwable e) { status = "Off (" + e.getClass().getSimpleName() + ")"; delay = 5000; }
            handler.postDelayed(this, delay);
        }});
    }

    public boolean available() { return unsafe != null && base != 0; }
    public String status() { return status; }

    private void tick() throws Exception {
        if (unsafe == null && !setup()) return;
        float want = settings.speed();
        long dir = (Long) getLong.invoke(unsafe, base + DIRECTOR_SLOT);
        if (!plausible(dir)) { status = "Waiting for the game"; return; }
        long sched = (Long) getLong.invoke(unsafe, dir + SCHEDULER_OFFSET);
        if (!plausible(sched)) { status = "Waiting for the game"; return; }
        long addr = sched + TIMESCALE_OFFSET;
        float now = (Float) getFloat.invoke(unsafe, addr);
        if (!(now > 0.01f && now < 200f)) { status = "Off (unexpected game layout)"; return; }
        // If the game changed the number itself (its own speed button), treat that as the new normal.
        float normal = (!Float.isNaN(lastWritten) && Math.abs(now - lastWritten) < 1e-4f) ? normalSpeed : now;
        normalSpeed = normal;
        float target = normal * want;
        if (Math.abs(target - now) > 1e-4f) putFloat.invoke(unsafe, addr, target);
        lastWritten = target;
        status = want == 1f ? "Normal speed" : String.format(java.util.Locale.US, "%.1fx", want);
    }
    private float normalSpeed = 1f;

    /** The game's own objects start with a pointer into its code, which must fall inside libgame.so. */
    private boolean plausible(long p) throws Exception {
        if (p < 0x10000L || (p & 7) != 0 || p >= (1L << 48)) return false;
        long vptr = (Long) getLong.invoke(unsafe, p);
        return vptr >= base && vptr < base + LIB_IMAGE_END;
    }

    private boolean setup() throws Exception {
        File lib = new File(ctx.getApplicationInfo().nativeLibraryDir, "libgame.so");
        if (!lib.isFile()) { status = "Off (game not loaded yet)"; return false; }
        if (lib.length() != LIB_SIZE) { status = "Off (different game version)"; return false; }
        base = findBase();
        if (base == 0) { status = "Waiting for the game"; return false; }
        Field f = Class.forName("sun.misc.Unsafe").getDeclaredField("theUnsafe");
        f.setAccessible(true);
        unsafe = f.get(null);
        Class<?> u = unsafe.getClass();
        getLong = u.getMethod("getLong", long.class);
        getFloat = u.getMethod("getFloat", long.class);
        putFloat = u.getMethod("putFloat", long.class, float.class);
        Log.i(TAG, "Speed control ready");
        return true;
    }

    private long findBase() throws Exception {
        try (BufferedReader r = new BufferedReader(new FileReader("/proc/self/maps"))) {
            String line;
            while ((line = r.readLine()) != null) {
                if (!line.endsWith("libgame.so")) continue;
                String[] parts = line.split("\\s+");
                if (parts.length > 2 && parts[2].equals("00000000"))
                    return Long.parseUnsignedLong(parts[0].substring(0, parts[0].indexOf('-')), 16);
            }
        }
        return 0;
    }
}
