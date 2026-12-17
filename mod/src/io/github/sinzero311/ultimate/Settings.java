package io.github.sinzero311.ultimate;

import android.content.Context;
import android.content.SharedPreferences;

/** The three Exvius Eternal options, saved on the phone. */
public final class Settings {
    public static final float SPEED_MIN = 1f, SPEED_MAX = 5f, SPEED_STEP = 0.5f;
    private final SharedPreferences prefs;
    private static Settings instance;

    private Settings(Context c) { prefs = c.getApplicationContext().getSharedPreferences("exvius_ultimate", 0); }

    public static synchronized Settings get(Context c) {
        if (instance == null) instance = new Settings(c);
        return instance;
    }

    public float speed() {
        float v = prefs.getFloat("speed", 1f);
        return v < SPEED_MIN ? SPEED_MIN : (v > SPEED_MAX ? SPEED_MAX : v);
    }
    public void setSpeed(float v) {
        v = Math.round(v / SPEED_STEP) * SPEED_STEP;
        prefs.edit().putFloat("speed", Math.max(SPEED_MIN, Math.min(SPEED_MAX, v))).apply();
    }
    public boolean infinite() { return prefs.getBoolean("infinite", false); }
    public void setInfinite(boolean on) { prefs.edit().putBoolean("infinite", on).apply(); }
    public boolean whale() { return prefs.getBoolean("whale", false); }
    public void setWhale(boolean on) { prefs.edit().putBoolean("whale", on).apply(); }
}
