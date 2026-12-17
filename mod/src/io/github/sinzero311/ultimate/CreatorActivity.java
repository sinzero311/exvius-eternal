package io.github.sinzero311.ultimate;

import android.app.Activity;
import android.content.Context;
import android.content.SharedPreferences;
import android.graphics.Bitmap;
import android.os.Bundle;
import android.os.Handler;
import android.os.Looper;
import android.view.Gravity;
import android.view.View;
import android.view.inputmethod.EditorInfo;
import android.webkit.*;
import android.widget.*;
import io.github.sinzero311.ultimate.vision.VisionLoader;
import java.io.InputStream;
import java.net.HttpURLConnection;
import java.net.URL;

/**
 * Opens the Vision Creation Station creator (the web page that runs on the owner's PC) inside the game's own look.
 * A pack the creator offers for download is installed straight away.
 */
public final class CreatorActivity extends Activity {
    static final String DEFAULT_ADDRESS = "http://127.0.0.1:8777";
    private final Handler ui = new Handler(Looper.getMainLooper());
    private FrameLayout root;
    private WebView web;
    private LinearLayout bar;
    private TextView titleView;

    private SharedPreferences prefs() { return getSharedPreferences("exvius_ultimate", MODE_PRIVATE); }

    @Override protected void onCreate(Bundle b) {
        super.onCreate(b);
        String saved = prefs().getString("creator_address", "");
        if (saved.length() == 0) setup(true); else open(saved);
    }

    // ------------------------------------------------------------------ address screen
    private void setup(boolean first) {
        final LinearLayout card = Ui.cardScreen(this);
        Ui.header(this, card, "VISION CREATION STATION", "Open the creator");
        card.addView(Ui.body(this, "The creator is a page that runs on your PC. Your phone needs to know where to find it.", Overlay.MUTED));
        card.addView(Ui.gap(this, 10));
        card.addView(Ui.label(this, "EASIEST WAY (USB CABLE)", 12, Overlay.CYAN, Overlay.bold()));
        card.addView(Ui.gap(this, 4));
        card.addView(Ui.body(this, "Plug the phone into your PC, start the creator on the PC, then on the PC run:  adb reverse tcp:8777 tcp:8777\nThen use the address that is already filled in below.", Overlay.TEXT));
        card.addView(Ui.gap(this, 10));
        card.addView(Ui.label(this, "WI-FI WAY", 12, Overlay.CYAN, Overlay.bold()));
        card.addView(Ui.gap(this, 4));
        card.addView(Ui.body(this, "If the creator on your PC is set to share on your home Wi-Fi, type your PC's address, like  http://192.168.1.20:8777", Overlay.TEXT));
        card.addView(Ui.gap(this, 10));
        card.addView(Ui.body(this, "No cable and no Wi-Fi sharing? Make the pack on your PC, copy the .zip to this phone, and use \"Install a pack\" instead.", Overlay.MUTED));
        card.addView(Ui.gap(this, 14));
        final EditText et = new EditText(this);
        String saved = prefs().getString("creator_address", ""); et.setText(saved.length() == 0 ? DEFAULT_ADDRESS : saved);
        et.setTextColor(Overlay.TEXT); et.setHintTextColor(Overlay.MUTED); et.setTextSize(15); et.setSingleLine(true);
        et.setImeOptions(EditorInfo.IME_ACTION_GO);
        et.setBackground(Ui.roundBg(this, 0xFF081024, Overlay.FRAME_INNER, 10, 1.5f));
        int p = (int) Ui.dp(this, 12); et.setPadding(p, p, p, p);
        card.addView(et, Ui.row(this, 50));
        card.addView(Ui.gap(this, 14));
        TextView go = Ui.button(this, "Open the creator", true);
        go.setOnClickListener(new View.OnClickListener() { @Override public void onClick(View v) {
            String a = et.getText().toString().trim();
            if (a.length() == 0) return;
            if (!a.startsWith("http://") && !a.startsWith("https://")) a = "http://" + a;
            prefs().edit().putString("creator_address", a).apply();
            open(a);
        }});
        card.addView(go, Ui.row(this, 48));
        card.addView(Ui.gap(this, 8));
        TextView back = Ui.button(this, "Back to the game", false);
        back.setOnClickListener(new View.OnClickListener() { @Override public void onClick(View v) { finish(); } });
        card.addView(back, Ui.row(this, 44));
    }

    // ------------------------------------------------------------------ the creator itself
    @SuppressWarnings("SetJavaScriptEnabled")
    private void open(final String address) {
        root = new FrameLayout(this); root.setBackgroundColor(0xFF050A18); root.setFitsSystemWindows(true);
        try { getWindow().setStatusBarColor(Overlay.NAVY_TOP); getWindow().setNavigationBarColor(0xFF050A18); } catch (Throwable ignored) {}
        LinearLayout col = new LinearLayout(this); col.setOrientation(LinearLayout.VERTICAL);
        bar = new LinearLayout(this); bar.setOrientation(LinearLayout.HORIZONTAL); bar.setGravity(Gravity.CENTER_VERTICAL);
        bar.setBackground(new android.graphics.drawable.GradientDrawable(android.graphics.drawable.GradientDrawable.Orientation.TOP_BOTTOM, new int[]{Overlay.NAVY_TOP, Overlay.NAVY_BOTTOM}));
        int pad = (int) Ui.dp(this, 10); bar.setPadding(pad, pad, pad, pad);
        TextView back = Ui.button(this, "\u2039 Game", false); back.setTextSize(14);
        back.setOnClickListener(new View.OnClickListener() { @Override public void onClick(View v) { finish(); } });
        bar.addView(back, new LinearLayout.LayoutParams((int) Ui.dp(this, 84), (int) Ui.dp(this, 38)));
        LinearLayout mid = new LinearLayout(this); mid.setOrientation(LinearLayout.VERTICAL); mid.setGravity(Gravity.CENTER);
        TextView sub = Ui.label(this, "VISION CREATION STATION", 10, Overlay.GOLD, Overlay.bold()); sub.setLetterSpacing(0.2f); mid.addView(sub);
        titleView = Ui.label(this, "Connecting\u2026", 14, Overlay.TEXT, Overlay.bold()); mid.addView(titleView);
        bar.addView(mid, new LinearLayout.LayoutParams(0, -2, 1f));
        TextView addr = Ui.button(this, "Address", false); addr.setTextSize(13);
        addr.setOnClickListener(new View.OnClickListener() { @Override public void onClick(View v) { if (web != null) web.destroy(); setup(false); } });
        bar.addView(addr, new LinearLayout.LayoutParams((int) Ui.dp(this, 84), (int) Ui.dp(this, 38)));
        col.addView(bar, new LinearLayout.LayoutParams(-1, -2));
        View line = new View(this); line.setBackgroundColor(Overlay.FRAME_INNER); col.addView(line, new LinearLayout.LayoutParams(-1, (int) Ui.dp(this, 1.5f)));
        web = new WebView(this);
        web.setBackgroundColor(0xFF050A18);
        WebSettings ws = web.getSettings();
        ws.setJavaScriptEnabled(true); ws.setDomStorageEnabled(true); ws.setLoadWithOverviewMode(true); ws.setUseWideViewPort(true);
        ws.setAllowFileAccess(false); ws.setAllowContentAccess(false);
        web.setWebViewClient(new WebViewClient() {
            @Override public void onPageStarted(WebView v, String u, Bitmap f) { titleView.setText("Loading\u2026"); }
            @Override public void onPageFinished(WebView v, String u) { String t = v.getTitle(); titleView.setText(t == null || t.length() == 0 ? "Creator" : t); }
            @Override public void onReceivedError(WebView v, WebResourceRequest r, WebResourceError e) {
                if (r.isForMainFrame()) { showProblem(address); }
            }
            @Override public boolean shouldOverrideUrlLoading(WebView v, WebResourceRequest r) { return false; }
        });
        web.setDownloadListener(new DownloadListener() {
            @Override public void onDownloadStart(String url, String ua, String disp, String mime, long len) { downloadPack(url); }
        });
        col.addView(web, new LinearLayout.LayoutParams(-1, 0, 1f));
        root.addView(col, new FrameLayout.LayoutParams(-1, -1));
        setContentView(root);
        web.loadUrl(address);
    }

    private void showProblem(final String address) {
        runOnUiThread(new Runnable() { @Override public void run() {
            if (web != null) { web.stopLoading(); web.destroy(); web = null; }
            final LinearLayout card = Ui.cardScreen(CreatorActivity.this);
            Ui.header(CreatorActivity.this, card, "HEADS UP", "Can't reach the creator");
            card.addView(Ui.body(CreatorActivity.this, "Tried: " + address + "\n\n1. Is the creator running on your PC?\n2. On a USB cable? Run  adb reverse tcp:8777 tcp:8777  on the PC.\n3. On Wi-Fi? The creator must be set to share on your home network, and the address must be your PC's.\n\nYour game is not affected.", Overlay.TEXT));
            card.addView(Ui.gap(CreatorActivity.this, 16));
            TextView retry = Ui.button(CreatorActivity.this, "Try again", true);
            retry.setOnClickListener(new View.OnClickListener() { @Override public void onClick(View v) { open(address); } });
            card.addView(retry, Ui.row(CreatorActivity.this, 48));
            card.addView(Ui.gap(CreatorActivity.this, 8));
            TextView change = Ui.button(CreatorActivity.this, "Change the address", false);
            change.setOnClickListener(new View.OnClickListener() { @Override public void onClick(View v) { setup(false); } });
            card.addView(change, Ui.row(CreatorActivity.this, 44));
            card.addView(Ui.gap(CreatorActivity.this, 8));
            TextView back = Ui.button(CreatorActivity.this, "Back to the game", false);
            back.setOnClickListener(new View.OnClickListener() { @Override public void onClick(View v) { finish(); } });
            card.addView(back, Ui.row(CreatorActivity.this, 44));
        }});
    }

    // ------------------------------------------------------------------ a pack was offered for download: install it
    private void downloadPack(final String url) {
        titleView.setText("Installing your pack\u2026");
        final Context app = getApplicationContext();
        new Thread(new Runnable() { @Override public void run() {
            PackInstaller.Staged st = null; String err = null;
            try {
                HttpURLConnection c = (HttpURLConnection) new URL(url).openConnection();
                c.setConnectTimeout(8000); c.setReadTimeout(60000);
                if (c.getResponseCode() != 200) throw new java.io.IOException("The creator said no (code " + c.getResponseCode() + ").");
                InputStream in = c.getInputStream();
                try { st = PackInstaller.stage(app, in); } finally { in.close(); }
            } catch (Throwable t) { err = t.getMessage() == null ? t.getClass().getSimpleName() : t.getMessage(); }
            final PackInstaller.Staged s2 = st; final String e = err;
            ui.post(new Runnable() { @Override public void run() {
                if (isFinishing()) return;
                if (e != null) { installed(null, e, null); return; }
                if (s2.loses()) {   // the save owns things of the pack that is installed now and this one does not have them: ask first
                    if (web != null) web.onPause();
                    final LinearLayout card = Ui.cardScreen(CreatorActivity.this);
                    PackPickerActivity.showReplaceWarning(CreatorActivity.this, card, s2,
                        new Runnable() { @Override public void run() { PackInstaller.discard(app); open(prefs().getString("creator_address", DEFAULT_ADDRESS)); } },
                        new Runnable() { @Override public void run() { commitPack(app, s2); } });
                } else commitPack(app, s2);
            }});
        }}, "vision-download").start();
    }

    private void commitPack(final Context app, final PackInstaller.Staged st) {
        titleView.setText("Installing your pack\u2026");
        new Thread(new Runnable() { @Override public void run() {
            String what = null, err = null; VisionLoader.Result r = null;
            try { what = PackInstaller.commit(app, st); r = PackInstaller.apply(app); }
            catch (Throwable t) { err = t.getMessage() == null ? t.getClass().getSimpleName() : t.getMessage(); }
            final String w = what, e = err; final VisionLoader.Result rr = r;
            ui.post(new Runnable() { @Override public void run() { if (!isFinishing()) installed(w, e, rr); } });
        }}, "vision-commit").start();
    }

    private void installed(String what, String err, VisionLoader.Result r) {
        if (web != null) { web.onPause(); }
        final LinearLayout card = Ui.cardScreen(this);
        if (err != null) {
            Ui.header(this, card, "HEADS UP", "That did not work");
            card.addView(Ui.body(this, err + "\n\nNothing in your game was changed.", Overlay.TEXT));
        } else {
            Ui.header(this, card, "ALL SET", "Pack installed");
            String more = r != null && r.packFound && r.failed == 0 ? "Everything was set up." : r != null && r.packFound ? r.failed + " part(s) were skipped to keep your game safe. The game still runs normally." : "It will switch on after the game's own data finishes downloading.";
            card.addView(Ui.body(this, "Added to your game: " + what + ".\n" + more + "\n\nClose the game completely and open it again to see your units. Your save is not touched.", Overlay.TEXT));
            card.addView(Ui.gap(this, 18));
            TextView close = Ui.button(this, "Close the game now", true);
            close.setOnClickListener(new View.OnClickListener() { @Override public void onClick(View v) { finishAffinity(); android.os.Process.killProcess(android.os.Process.myPid()); } });
            card.addView(close, Ui.row(this, 48));
        }
        card.addView(Ui.gap(this, 8));
        TextView again = Ui.button(this, "Back to the creator", false);
        again.setOnClickListener(new View.OnClickListener() { @Override public void onClick(View v) { open(prefs().getString("creator_address", DEFAULT_ADDRESS)); } });
        card.addView(again, Ui.row(this, 44));
        card.addView(Ui.gap(this, 8));
        TextView back = Ui.button(this, "Back to the game", false);
        back.setOnClickListener(new View.OnClickListener() { @Override public void onClick(View v) { finish(); } });
        card.addView(back, Ui.row(this, 44));
    }

    @Override public void onBackPressed() { if (web != null && web.canGoBack()) web.goBack(); else finish(); }
    @Override protected void onDestroy() { if (web != null) { web.destroy(); web = null; } super.onDestroy(); }
}
