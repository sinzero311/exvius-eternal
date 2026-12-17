package io.github.sinzero311.ultimate;

import android.app.Activity;
import android.app.Application;
import android.content.ContentProvider;
import android.content.ContentValues;
import android.database.Cursor;
import android.net.Uri;
import android.os.Bundle;

/** Starts Exvius Eternal's extras when the app starts, before the game loads its save. */
public final class UltimateProvider extends ContentProvider {
    // u22 hotfix (title-screen "isn't responding"): everything heavy runs on this one background thread, never on the screen thread.
    private static final java.util.concurrent.ExecutorService STARTUP = java.util.concurrent.Executors.newSingleThreadExecutor(new java.util.concurrent.ThreadFactory() {
        @Override public Thread newThread(Runnable r) { Thread t = new Thread(r, "eternal-startup"); t.setPriority(Thread.MAX_PRIORITY); return t; }
    });
    private static volatile android.content.Context app;

    @Override public boolean onCreate() {
        try {
            final android.content.Context c = getContext().getApplicationContext();
            app = c;
            try { Whale.appVersion = String.valueOf(c.getPackageManager().getPackageInfo(c.getPackageName(), 0).versionCode); } catch (Throwable ignored) {}
            // Top up money, raid bonus, Whale and the Vision pack before the game reads its save: started now, in the background.
            STARTUP.execute(new Runnable() { @Override public void run() { startup(c); } });
            ((Application) c).registerActivityLifecycleCallbacks(new Application.ActivityLifecycleCallbacks() {
                // The game screen no longer waits here: the startup work runs in the background (see startup).
                @Override public void onActivityResumed(Activity a) {
                    if (a.getClass().getName().endsWith(".FFBEWW.Lapis")) Overlay.attach(a);
                }
                @Override public void onActivityCreated(Activity a, Bundle b) {}
                @Override public void onActivityStarted(Activity a) {}
                @Override public void onActivityPaused(Activity a) {}
                @Override public void onActivityStopped(Activity a) {}
                @Override public void onActivitySaveInstanceState(Activity a, Bundle b) {}
                @Override public void onActivityDestroyed(Activity a) {}
            });
        } catch (Throwable t) { android.util.Log.w("ExviusEternal", "Extras unavailable: " + t); }
        return true;
    }

    /** The startup work, in the old order: money, raid bonus, Whale, Vision pack, Events filter, save guard. Never throws. */
    static void startup(android.content.Context c) {
        long t0 = android.os.SystemClock.uptimeMillis();
        try {
            Settings s = Settings.get(c);
            if (s.infinite() || s.whale()) CurrencyPatch.apply(c, s.whale());
            try { android.util.Log.i("ExviusEternal", String.valueOf(RaidBonus.apply(c.getFilesDir(), CurrencyPatch.activeCampaign(c)))); } catch (Throwable t) { android.util.Log.w("ExviusEternal", "Raid bonus skipped: " + t); }
            if (s.whale()) try { android.util.Log.i("ExviusEternal", String.valueOf(Whale.apply(c.getFilesDir(), CurrencyPatch.activeCampaign(c)))); } catch (Throwable t) { android.util.Log.w("ExviusEternal", "Whale skipped: " + t); }
            applyVision(c);
        } catch (Throwable t) { android.util.Log.w("ExviusEternal", "Startup work skipped: " + t); }
        android.util.Log.i("ExviusEternal", "Startup work done in " + (android.os.SystemClock.uptimeMillis() - t0) + " ms (background)");
    }
    /** Never throws. Runs one at a time, and does nothing when the pack is already in place. */
    static synchronized void applyVision(android.content.Context c) {
        try { if (PackInstaller.pack(c).isFile()) PackInstaller.apply(c, true); } catch (Throwable t) { android.util.Log.w("ExviusEternal", "Vision pack skipped: " + t); }
        // u15: with or without a pack, a save that owns Vision things no installed pack defines would be refused by the game ("encountered a bug").
        // Those entries are kept aside (and put back when a pack that has them returns) before the game reads the save.
        // u17: EVENTS opens on the Permanent tab, where the Vision events are listed first.
        try { io.github.sinzero311.ultimate.vision.EventsTab.run(c.getFilesDir(), PackInstaller.log(c)); } catch (Throwable t) { android.util.Log.w("ExviusEternal", "Events tab skipped: " + t); }
        try { io.github.sinzero311.ultimate.vision.SaveGuard.run(c.getFilesDir(), PackInstaller.log(c)); } catch (Throwable t) { android.util.Log.w("ExviusEternal", "Save guard skipped: " + t); }
    }

    @Override public Cursor query(Uri u, String[] p, String s, String[] a, String o) { return null; }
    @Override public String getType(Uri u) { return null; }
    @Override public Uri insert(Uri u, ContentValues v) { return null; }
    @Override public int delete(Uri u, String s, String[] a) { return 0; }
    @Override public int update(Uri u, ContentValues v, String s, String[] a) { return 0; }
}
