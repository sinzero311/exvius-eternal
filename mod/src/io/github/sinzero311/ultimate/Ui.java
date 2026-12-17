package io.github.sinzero311.ultimate;

import android.app.Activity;
import android.content.Context;
import android.graphics.Typeface;
import android.graphics.drawable.GradientDrawable;
import android.view.Gravity;
import android.view.View;
import android.widget.*;

/** Small building blocks in the game's look, shared by the Vision screens (same colours and shapes as the Game Settings sheet). */
final class Ui {
    private Ui() {}

    static float dp(Context c, float v) { return Overlay.dp(c, v); }

    static TextView label(Context c, String t, float sp, int color, Typeface tf) {
        TextView v = new TextView(c); v.setText(t); v.setTextSize(sp); v.setTextColor(color); v.setTypeface(tf); v.setIncludeFontPadding(false); return v;
    }
    static View gap(Context c, int dpv) { View v = new View(c); v.setLayoutParams(new LinearLayout.LayoutParams(1, (int) dp(c, dpv))); return v; }
    static GradientDrawable roundBg(Context c, int fill, int stroke, float radiusDp, float strokeDp) {
        GradientDrawable g = new GradientDrawable(); g.setColor(fill); g.setCornerRadius(dp(c, radiusDp)); g.setStroke((int) dp(c, strokeDp), stroke); return g;
    }
    static TextView button(Context c, String t, boolean primary) {
        TextView b = new TextView(c);
        b.setText(t); b.setGravity(Gravity.CENTER); b.setTypeface(Overlay.bold()); b.setTextSize(16);
        b.setTextColor(primary ? 0xFF2A1400 : Overlay.TEXT);
        GradientDrawable g = new GradientDrawable(GradientDrawable.Orientation.TOP_BOTTOM,
            primary ? new int[]{Overlay.ORANGE_TOP, Overlay.ORANGE_BOTTOM} : new int[]{0xFF35508F, 0xFF1C2D5C});
        g.setCornerRadius(dp(c, 12)); g.setStroke((int) dp(c, 1.5f), primary ? 0xFFFFE2A8 : Overlay.FRAME);
        b.setBackground(g);
        b.setPadding((int) dp(c, 10), 0, (int) dp(c, 10), 0);
        return b;
    }
    static LinearLayout.LayoutParams row(Context c, int heightDp) { return new LinearLayout.LayoutParams(-1, (int) dp(c, heightDp)); }

    /** A full-screen dim backdrop with the game-style card in the middle. Returns the card to fill. */
    static LinearLayout cardScreen(Activity a) {
        FrameLayout root = new FrameLayout(a);
        root.setBackgroundColor(0xFF050A18); root.setFitsSystemWindows(true);
        try { a.getWindow().setStatusBarColor(0xFF050A18); a.getWindow().setNavigationBarColor(0xFF050A18); } catch (Throwable ignored) {}
        ScrollView sv = new ScrollView(a); sv.setVerticalScrollBarEnabled(false);
        FrameLayout.LayoutParams sl = new FrameLayout.LayoutParams(-1, -2, Gravity.CENTER);
        int m = (int) dp(a, 18); sl.leftMargin = m; sl.rightMargin = m; sl.topMargin = (int) dp(a, 28); sl.bottomMargin = (int) dp(a, 28);
        root.addView(sv, sl);
        LinearLayout card = new LinearLayout(a); card.setOrientation(LinearLayout.VERTICAL);
        card.setBackground(Overlay.Panel.cardBackground(a));
        int pad = (int) dp(a, 18); card.setPadding(pad, pad, pad, pad);
        sv.addView(card, new ScrollView.LayoutParams(-1, -2));
        a.setContentView(root);
        return card;
    }

    static void header(Activity a, LinearLayout card, String small, String big) {
        TextView sub = label(a, small, 11, Overlay.GOLD, Overlay.bold()); sub.setLetterSpacing(0.25f); card.addView(sub);
        card.addView(gap(a, 3));
        TextView title = label(a, big, 22, Overlay.TEXT, Overlay.bold()); title.setShadowLayer(dp(a, 3), 0, dp(a, 1), 0xFF000000); card.addView(title);
        card.addView(gap(a, 10));
        card.addView(new Overlay.Divider(a), new LinearLayout.LayoutParams(-1, (int) dp(a, 2)));
        card.addView(gap(a, 14));
    }
    static TextView body(Activity a, String text, int color) {
        TextView t = label(a, text, 14, color, Overlay.medium()); t.setLineSpacing(0, 1.2f); return t;
    }
    /** A numbered step: gold circle + text. */
    static View step(Activity a, int n, String text) {
        LinearLayout r = new LinearLayout(a); r.setOrientation(LinearLayout.HORIZONTAL); r.setGravity(Gravity.CENTER_VERTICAL);
        TextView num = label(a, String.valueOf(n), 14, 0xFF2A1400, Overlay.bold()); num.setGravity(Gravity.CENTER);
        num.setBackground(roundBg(a, Overlay.GOLD, 0xFFFFE2A8, 14, 1));
        r.addView(num, new LinearLayout.LayoutParams((int) dp(a, 28), (int) dp(a, 28)));
        TextView t = body(a, text, Overlay.TEXT); LinearLayout.LayoutParams tl = new LinearLayout.LayoutParams(0, -2, 1f); tl.leftMargin = (int) dp(a, 12);
        r.addView(t, tl);
        r.setPadding(0, (int) dp(a, 5), 0, (int) dp(a, 5));
        return r;
    }
}
