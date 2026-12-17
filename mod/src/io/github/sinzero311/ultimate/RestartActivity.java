package io.github.sinzero311.ultimate;

import android.app.Activity;
import android.content.Intent;
import android.os.Bundle;
import android.os.Process;

/**
 * Restarts the whole game with one tap. It runs in its own small process so it can wait for the game's process to end, then open the game again.
 * (The same idea as the well-known "process phoenix" trick.) Nothing is shown on screen.
 */
public final class RestartActivity extends Activity {
    private static final String NEXT = "next", PID = "pid";

    /**
     * Call from the game screen. First waits (up to about 8 seconds) until the save files have not changed for 1.5 seconds, so the game's own save write
     * is finished, then starts the helper and ends this process. Never throws.
     */
    public static void restart(final Activity a) {
        final java.io.File state = new java.io.File(a.getFilesDir(), "exvius/state");
        new Thread(new Runnable() { @Override public void run() {
            long start = System.currentTimeMillis();
            while (System.currentTimeMillis() - start < 8000) {
                if (System.currentTimeMillis() - newestChange(state) >= 1500) break;
                try { Thread.sleep(250); } catch (InterruptedException e) { break; }
            }
            a.runOnUiThread(new Runnable() { @Override public void run() { restartNow(a); } });
        }}, "ultimate-restart-wait").start();
    }

    /** The most recent modification time of any file under the folder (0 if none). */
    private static long newestChange(java.io.File dir) {
        long best = 0; java.io.File[] fs = dir.listFiles(); if (fs == null) return 0;
        for (java.io.File f : fs) { if (f.getName().equals("ultimate-backups")) continue; long t = f.isDirectory() ? newestChange(f) : f.lastModified(); if (t > best) best = t; }
        return best;
    }

    private static void restartNow(Activity a) {
        try {
            Intent launch = a.getPackageManager().getLaunchIntentForPackage(a.getPackageName());
            if (launch == null) { a.finishAndRemoveTask(); Process.killProcess(Process.myPid()); return; }
            launch.addFlags(Intent.FLAG_ACTIVITY_NEW_TASK | Intent.FLAG_ACTIVITY_CLEAR_TASK);
            Intent helper = new Intent(a, RestartActivity.class);
            helper.addFlags(Intent.FLAG_ACTIVITY_NEW_TASK | Intent.FLAG_ACTIVITY_NO_ANIMATION);
            helper.putExtra(NEXT, launch); helper.putExtra(PID, Process.myPid());
            a.startActivity(helper);
        } catch (Throwable t) {
            android.util.Log.w("ExviusEternal", "Restart helper failed: " + t);
            try { a.finishAndRemoveTask(); } catch (Throwable ignored) {}
        }
        Runtime.getRuntime().exit(0);
    }

    @Override protected void onCreate(Bundle b) {
        super.onCreate(b);
        try {
            Intent in = getIntent();
            int pid = in.getIntExtra(PID, -1);
            if (pid > 0) Process.killProcess(pid);
            Intent next = in.getParcelableExtra(NEXT);
            if (next != null) startActivity(next);
        } catch (Throwable t) { android.util.Log.w("ExviusEternal", "Restart failed: " + t); }
        finish();
        Runtime.getRuntime().exit(0);
    }
}
