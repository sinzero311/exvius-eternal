package io.github.sinzero311.ultimate;

import android.app.Activity;
import android.content.Context;
import android.content.Intent;
import android.graphics.*;
import android.graphics.drawable.GradientDrawable;
import android.graphics.drawable.LayerDrawable;
import android.os.Build;
import android.util.TypedValue;
import android.view.*;
import android.widget.*;

/**
 * The "Extras" button (top right, title screen only) and its settings sheet. Everything is drawn in the
 * game's own look: deep-blue panels, thin light-blue frames, gold headings and orange buttons.
 */
public final class Overlay {
    static final int NAVY_TOP = 0xFF24376A, NAVY_BOTTOM = 0xFF0C1630, FRAME = 0xFFB4C7F2, FRAME_INNER = 0xFF3D5A9E,
        GOLD = 0xFFF6C255, ORANGE_TOP = 0xFFFFB347, ORANGE_BOTTOM = 0xFFE0701A, TEXT = 0xFFFFFFFF, MUTED = 0xFFA9B9DC,
        CYAN = 0xFF54C8FF, TRACK = 0xFF081024, SCRIM = 0xCC050A18;
    static final String TAG = "ultimate-hud";

    private Overlay() {}

    /** Test hook only (the screenshot harness): pretend the game's top screen has this class name. Always null in the real game. */
    public static volatile String testScene = null;

    /** Closes the settings sheet if it is open (but never in the middle of "Saving, then restarting"). */
    static void closePanels(Activity a) {
        ViewGroup content = a.findViewById(android.R.id.content); if (content == null) return;
        for (int i = content.getChildCount() - 1; i >= 0; i--) { View v = content.getChildAt(i); if (v instanceof Panel && !((Panel) v).confirming) ((Panel) v).close(); }
    }

    static float dp(Context c, float v) { return TypedValue.applyDimension(TypedValue.COMPLEX_UNIT_DIP, v, c.getResources().getDisplayMetrics()); }
    static Typeface bold() { return Typeface.create("sans-serif-medium", Typeface.BOLD); }
    static Typeface medium() { return Typeface.create("sans-serif-medium", Typeface.NORMAL); }

    public static void attach(final Activity a) {
        final ViewGroup content = a.findViewById(android.R.id.content);
        if (content == null || content.findViewWithTag(TAG) != null) return;
        Hud hud = new Hud(a);
        hud.setTag(TAG);
        FrameLayout.LayoutParams lp = new FrameLayout.LayoutParams((int) dp(a, 78), (int) dp(a, 34), Gravity.TOP | Gravity.END);
        lp.topMargin = (int) dp(a, 30); lp.rightMargin = (int) dp(a, 10);
        content.addView(hud, lp);
    }

    /** Opens the settings sheet on top of the given content view. */
    public static void openPanel(Activity a) {
        ViewGroup content = a.findViewById(android.R.id.content);
        if (content == null) return;
        Panel p = new Panel(a);
        content.addView(p, new FrameLayout.LayoutParams(-1, -1));
        p.animateIn();
    }

    // ---------------------------------------------------------------- the little button
    static final class Hud extends View {
        private final Paint fill = new Paint(Paint.ANTI_ALIAS_FLAG), line = new Paint(Paint.ANTI_ALIAS_FLAG),
            text = new Paint(Paint.ANTI_ALIAS_FLAG), bolt = new Paint(Paint.ANTI_ALIAS_FLAG);
        private final Path boltPath = new Path();
        private boolean down;
        private final android.os.Handler handler = new android.os.Handler(android.os.Looper.getMainLooper());
        private final long born = System.currentTimeMillis();
        private volatile boolean running, busy; private Boolean lastShown;
        private static android.os.Handler bgHandler;
        private static synchronized android.os.Handler bg() {
            if (bgHandler == null) { android.os.HandlerThread t = new android.os.HandlerThread("ultimate-scene"); t.start(); bgHandler = new android.os.Handler(t.getLooper()); }
            return bgHandler;
        }
        private final Runnable poll = new Runnable() { @Override public void run() {
            if (!running) return;
            if (BattleDetector.setupFailed()) { apply(null); running = false; return; }   // cannot read this phone: keep Extras showing, stop trying
            if (!busy) {
                busy = true; final Context ctx = getContext();
                bg().post(new Runnable() { @Override public void run() {   // the memory and /proc reads happen here, never on the screen thread
                    String sc;
                    if (testScene != null) sc = testScene.equals("UNREADABLE") ? null : testScene; else sc = BattleDetector.sceneName(ctx);
                    final String result = sc;
                    handler.post(new Runnable() { @Override public void run() { busy = false; if (running) apply(result); } });
                } });
            }
            handler.postDelayed(this, 400);
        } };
        private void startPolling() { if (!running) { running = true; handler.removeCallbacks(poll); handler.post(poll); } }
        private void stopPolling() { running = false; handler.removeCallbacks(poll); }
        /** The button shows on the title screen only. After a good read that says "not the title screen" it is hidden and an open sheet is closed.
         *  If the game's screen cannot be read on this phone, it stays visible (and the app stops trying); nothing is ever closed because of a failed read. */
        private long failingSince;   // when the current run of failed reads began (0 = the last read worked)
        private void apply(String sc) {
            long now = System.currentTimeMillis();
            if (sc == null) { if (failingSince == 0) failingSince = now; } else failingSince = 0;
            boolean show = ExtrasRule.show(sc, lastShown, failingSince == 0 ? 0 : now - failingSince);
            if (sc != null) lastShown = Boolean.valueOf(show);   // only a good read changes what we remember
            if (show) { if (getVisibility() != View.VISIBLE) setVisibility(View.VISIBLE); }
            else { if (getVisibility() != View.GONE) setVisibility(View.GONE); }
            if (ExtrasRule.closeSheet(sc)) closePanels((Activity) getContext());   // never because a read failed
        }
        @Override protected void onAttachedToWindow() { super.onAttachedToWindow(); if (getWindowVisibility() == View.VISIBLE) startPolling(); }
        @Override protected void onDetachedFromWindow() { stopPolling(); super.onDetachedFromWindow(); }
        /** The game in the background: no polling at all. */
        @Override protected void onWindowVisibilityChanged(int v) { super.onWindowVisibilityChanged(v); if (v == View.VISIBLE) startPolling(); else stopPolling(); }
        Hud(Context c) {
            super(c);
            text.setTypeface(bold()); text.setTextSize(dp(c, 14)); text.setTextAlign(Paint.Align.LEFT);
            line.setStyle(Paint.Style.STROKE); line.setStrokeWidth(dp(c, 1.5f));
            setClickable(true);
        }
        @Override protected void onDraw(Canvas cv) {
            float w = getWidth(), h = getHeight(), r = h / 2f, s = dp(getContext(), 1);
            float speed = 1f;
            boolean fast = false;
            fill.setShader(new LinearGradient(0, 0, 0, h, down ? 0xFF16264D : NAVY_TOP, NAVY_BOTTOM, Shader.TileMode.CLAMP));
            RectF box = new RectF(s, s, w - s, h - s);
            cv.drawRoundRect(box, r, r, fill);
            line.setColor(fast ? GOLD : FRAME); line.setStrokeWidth(dp(getContext(), 1.5f));
            cv.drawRoundRect(box, r, r, line);
            RectF in = new RectF(box); in.inset(dp(getContext(), 3), dp(getContext(), 3));
            line.setColor(FRAME_INNER); line.setStrokeWidth(s);
            cv.drawRoundRect(in, r, r, line);
            // lightning bolt
            float bx = dp(getContext(), 15), by = h / 2f, bs = dp(getContext(), 8);
            boltPath.reset();
            boltPath.moveTo(bx + bs * 0.25f, by - bs * 1.1f);
            boltPath.lineTo(bx - bs * 0.55f, by + bs * 0.15f);
            boltPath.lineTo(bx - bs * 0.05f, by + bs * 0.15f);
            boltPath.lineTo(bx - bs * 0.30f, by + bs * 1.1f);
            boltPath.lineTo(bx + bs * 0.6f, by - bs * 0.2f);
            boltPath.lineTo(bx + bs * 0.1f, by - bs * 0.2f);
            boltPath.close();
            bolt.setShader(new LinearGradient(0, by - bs, 0, by + bs, 0xFFFFE08A, fast ? ORANGE_BOTTOM : 0xFFE9A92E, Shader.TileMode.CLAMP));
            cv.drawPath(boltPath, bolt);
            String label = "Extras";
            text.setColor(fast ? GOLD : TEXT);
            text.setShadowLayer(dp(getContext(), 2), 0, dp(getContext(), 1), 0xFF000000);
            cv.drawText(label, dp(getContext(), 28), h / 2f + dp(getContext(), 5), text);
        }
        @Override public boolean onTouchEvent(MotionEvent e) {
            switch (e.getActionMasked()) {
                case MotionEvent.ACTION_DOWN: down = true; invalidate(); return true;
                case MotionEvent.ACTION_CANCEL: down = false; invalidate(); return true;
                case MotionEvent.ACTION_UP:
                    down = false; invalidate();
                    if (e.getX() >= 0 && e.getX() <= getWidth() && e.getY() >= 0 && e.getY() <= getHeight()) {
                        performClick(); openPanel((Activity) getContext());
                    }
                    return true;
            }
            return true;
        }
    }

    // ---------------------------------------------------------------- the settings sheet
    static final class Panel extends FrameLayout {
        private final Activity act;
        private final Settings st;
        private final LinearLayout card;
        private final ScrollView scroll;
        private boolean confirming;
        private TextView visTitle, visDetail;

        Panel(Activity a) {
            super(a);
            act = a; st = Settings.get(a);
            setBackgroundColor(SCRIM);
            setClickable(true);
            setOnClickListener(new OnClickListener() { @Override public void onClick(View v) { close(); } });
            scroll = new ScrollView(a);
            scroll.setVerticalScrollBarEnabled(false);
            scroll.setFillViewport(false);
            FrameLayout.LayoutParams sl = new FrameLayout.LayoutParams(-1, -2, Gravity.CENTER);
            int m = (int) dp(a, 18);
            sl.leftMargin = m; sl.rightMargin = m; sl.topMargin = (int) dp(a, 24); sl.bottomMargin = (int) dp(a, 24);
            addView(scroll, sl);
            card = new LinearLayout(a);
            card.setOrientation(LinearLayout.VERTICAL);
            card.setBackground(cardBackground(a));
            int pad = (int) dp(a, 18);
            card.setPadding(pad, pad, pad, pad);
            card.setClickable(true);   // taps on the card must not close the sheet
            scroll.addView(card, new ScrollView.LayoutParams(-1, -2));
            build();
        }

        void animateIn() {
            setAlpha(0f); card.setScaleX(0.94f); card.setScaleY(0.94f);
            animate().alpha(1f).setDuration(160).start();
            card.animate().scaleX(1f).scaleY(1f).setDuration(200).start();
        }
        void close() {
            animate().alpha(0f).setDuration(120).withEndAction(new Runnable() { @Override public void run() {
                ViewGroup p = (ViewGroup) getParent(); if (p != null) p.removeView(Panel.this);
                Hud h = (Hud) act.findViewById(android.R.id.content).findViewWithTag(TAG); if (h != null) h.invalidate();
            }}).start();
        }

        static Drawable_ cardBackground(Context c) { return new Drawable_(c); }

        private TextView label(String t, float sp, int color, Typeface tf) {
            TextView v = new TextView(act);
            v.setText(t); v.setTextSize(sp); v.setTextColor(color); v.setTypeface(tf);
            v.setIncludeFontPadding(false);
            return v;
        }
        private View gap(int dpv) { View v = new View(act); v.setLayoutParams(new LinearLayout.LayoutParams(1, (int) dp(act, dpv))); return v; }

        private void build() {
            card.removeAllViews();
            confirming = false;
            // header
            LinearLayout head = new LinearLayout(act); head.setOrientation(LinearLayout.HORIZONTAL); head.setGravity(Gravity.CENTER_VERTICAL);
            LinearLayout titles = new LinearLayout(act); titles.setOrientation(LinearLayout.VERTICAL);
            TextView sub = label("ULTIMATE", 11, GOLD, bold()); sub.setLetterSpacing(0.25f);
            titles.addView(sub);
            titles.addView(gap(3));
            TextView title = label("Game Settings", 22, TEXT, bold());
            title.setShadowLayer(dp(act, 3), 0, dp(act, 1), 0xFF000000);
            titles.addView(title);
            head.addView(titles, new LinearLayout.LayoutParams(0, -2, 1f));
            TextView x = new TextView(act); x.setText("\u2715"); x.setTextColor(MUTED); x.setTextSize(18); x.setGravity(Gravity.CENTER);
            x.setBackground(roundBg(0x33FFFFFF, 0x55B4C7F2, 18, 1));
            x.setOnClickListener(new OnClickListener() { @Override public void onClick(View v) { close(); } });
            head.addView(x, new LinearLayout.LayoutParams((int) dp(act, 36), (int) dp(act, 36)));
            card.addView(head);
            card.addView(gap(10));
            card.addView(new Divider(act), new LinearLayout.LayoutParams(-1, (int) dp(act, 2)));
            card.addView(gap(14));

            // battle speed (the game's own fast-forward button; this build lets it reach 5x)
            card.addView(label("BATTLE SPEED", 12, CYAN, bold()));
            card.addView(gap(8));
            LinearLayout sbox = new LinearLayout(act); sbox.setOrientation(LinearLayout.VERTICAL);
            sbox.setBackground(roundBg(0x55081024, 0x663D5A9E, 12, 1));
            int sp = (int) dp(act, 12); sbox.setPadding(sp, sp, sp, sp);
            TextView st1 = label("Fast-forward now goes to 5x", 15, TEXT, bold());
            TextView st2 = label("In a battle, tap the fast-forward arrows button. Each tap switches the speed:\n1 arrow = normal (1x)\n2 arrows = 3x\n3 arrows = 5x\nTap again to go back to normal. A small message shows the speed. No restart needed.", 12, MUTED, medium());
            st2.setLineSpacing(0, 1.15f);
            sbox.addView(st1); sbox.addView(gap(3)); sbox.addView(st2);
            card.addView(sbox);
            card.addView(gap(18));

            card.addView(label("MONEY", 12, CYAN, bold()));
            card.addView(gap(8));
            card.addView(toggle("Infinite Lapis & Gil", "Fills your Lapis and Gil to the top every time the game opens.", st.infinite(),
                new Toggle.Listener() { @Override public void onChange(boolean on) { st.setInfinite(on); } }));
            card.addView(gap(10));
            card.addView(toggle("Full Whale Mode", "Maxes Lapis, Gil, Friend Points, energy, Red Star Quartz and Log Quartz, puts every unit at max level with full pots, and gives you the strongest Vision Cards. Takes effect when the game restarts. Turning it off takes nothing away. Story progress is never skipped or unlocked.", st.whale(),
                new Toggle.Listener() { @Override public void onChange(boolean on) { st.setWhale(on); if (on) confirmApply(); } }));
            card.addView(gap(16));
            TextView apply = button("Apply now (restarts the game)", true);
            apply.setOnClickListener(new OnClickListener() { @Override public void onClick(View v) { confirmApply(); } });
            card.addView(apply, new LinearLayout.LayoutParams(-1, (int) dp(act, 48)));
            card.addView(gap(20));
            card.addView(new Divider(act), new LinearLayout.LayoutParams(-1, (int) dp(act, 2)));
            card.addView(gap(14));

            // Vision Creation Station
            card.addView(label("VISION CREATION STATION", 12, CYAN, bold()));
            card.addView(gap(8));
            LinearLayout vbox = new LinearLayout(act); vbox.setOrientation(LinearLayout.VERTICAL);
            vbox.setBackground(roundBg(0x55081024, 0x663D5A9E, 12, 1));
            int vp = (int) dp(act, 12); vbox.setPadding(vp, vp, vp, vp);
            visTitle = label("", 15, TEXT, bold());
            visDetail = label("", 12, MUTED, medium()); visDetail.setLineSpacing(0, 1.12f);
            vbox.addView(visTitle); vbox.addView(gap(3)); vbox.addView(visDetail);
            card.addView(vbox);
            refreshVision();
            card.addView(gap(10));
            LinearLayout vrow = new LinearLayout(act); vrow.setOrientation(LinearLayout.HORIZONTAL);
            TextView create = button("Open the creator", true); create.setTextSize(14);
            create.setOnClickListener(new OnClickListener() { @Override public void onClick(View v) { launch(CreatorActivity.class); } });
            LinearLayout.LayoutParams cl = new LinearLayout.LayoutParams(0, (int) dp(act, 46), 1f); cl.rightMargin = (int) dp(act, 5);
            vrow.addView(create, cl);
            TextView inst = button("Install a pack", false); inst.setTextSize(14);
            inst.setOnClickListener(new OnClickListener() { @Override public void onClick(View v) { launch(PackPickerActivity.class); } });
            LinearLayout.LayoutParams il = new LinearLayout.LayoutParams(0, (int) dp(act, 46), 1f); il.leftMargin = (int) dp(act, 5);
            vrow.addView(inst, il);
            card.addView(vrow);
            card.addView(gap(16));
            TextView done = button("Done", false);
            done.setOnClickListener(new OnClickListener() { @Override public void onClick(View v) { close(); } });
            card.addView(done, new LinearLayout.LayoutParams(-1, (int) dp(act, 44)));
        }

        private void launch(Class<?> k) {
            try { act.startActivity(new Intent(act, k)); } catch (Throwable t) { showMessage("Could not open that screen. Your game is fine."); }
        }
        private void refreshVision() {
            try {
                PackInstaller.Status s = PackInstaller.status(act);
                if (visTitle != null) { visTitle.setText(s.title); visTitle.setTextColor(s.installed ? (s.clean ? 0xFF8CE99A : GOLD) : TEXT); }
                if (visDetail != null) visDetail.setText(s.detail);
            } catch (Throwable ignored) {}
        }
        @Override public void onWindowFocusChanged(boolean hasFocus) { super.onWindowFocusChanged(hasFocus); if (hasFocus) refreshVision(); }

        private View toggle(String title, String desc, boolean on, Toggle.Listener l) {
            LinearLayout box = new LinearLayout(act); box.setOrientation(LinearLayout.HORIZONTAL); box.setGravity(Gravity.CENTER_VERTICAL);
            box.setBackground(roundBg(0x55081024, 0x663D5A9E, 12, 1));
            int p = (int) dp(act, 12); box.setPadding(p, p, p, p);
            LinearLayout texts = new LinearLayout(act); texts.setOrientation(LinearLayout.VERTICAL);
            texts.addView(label(title, 15, TEXT, bold()));
            texts.addView(gap(3));
            TextView d = label(desc, 12, MUTED, medium()); d.setLineSpacing(0, 1.12f); texts.addView(d);
            box.addView(texts, new LinearLayout.LayoutParams(0, -2, 1f));
            Toggle t = new Toggle(act, on, l);
            LinearLayout.LayoutParams tl = new LinearLayout.LayoutParams((int) dp(act, 54), (int) dp(act, 30)); tl.leftMargin = (int) dp(act, 12);
            box.addView(t, tl);
            box.setOnClickListener(new OnClickListener() { @Override public void onClick(View v) { }});
            return box;
        }

        private TextView button(String t, boolean primary) {
            TextView b = new TextView(act);
            b.setText(t); b.setGravity(Gravity.CENTER); b.setTypeface(bold()); b.setTextSize(16);
            b.setTextColor(primary ? 0xFF2A1400 : TEXT);
            GradientDrawable g = new GradientDrawable(GradientDrawable.Orientation.TOP_BOTTOM,
                primary ? new int[]{ORANGE_TOP, ORANGE_BOTTOM} : new int[]{0xFF35508F, 0xFF1C2D5C});
            g.setCornerRadius(dp(act, 12)); g.setStroke((int) dp(act, 1.5f), primary ? 0xFFFFE2A8 : FRAME);
            b.setBackground(g);
            return b;
        }

        private void confirmApply() {
            int rule = ExtrasRule.apply(BattleDetector.inBattle(act));
            if (rule == ExtrasRule.BLOCK) { showMessage("Finish or leave the battle first, then tap Apply now again. Restarting in a battle loses the battle and the energy it used."); return; }
            if (rule == ExtrasRule.ASK) { askTitle(); return; }
            showRestartConfirm();
        }

        /** The app could not check for a battle. Extras only shows on the title screen, so ask once. */
        private void askTitle() {
            card.removeAllViews(); confirming = true;
            card.addView(label("ONE QUICK CHECK", 11, GOLD, bold()));
            card.addView(gap(4));
            card.addView(label("Are you on the title screen?", 22, TEXT, bold()));
            card.addView(gap(10));
            card.addView(new Divider(act), new LinearLayout.LayoutParams(-1, (int) dp(act, 2)));
            card.addView(gap(12));
            TextView body = label("The game could not tell the app whether a battle is running. Restarting in a battle loses the battle and the energy it used.\n\nOnly go on if you are on the game's title screen (the picture with the game's logo) right now.", 14, MUTED, medium());
            body.setLineSpacing(0, 1.18f); card.addView(body);
            card.addView(gap(18));
            TextView yes = button("Yes, I am on the title screen", true);
            yes.setOnClickListener(new OnClickListener() { @Override public void onClick(View v) { showRestartConfirm(); } });
            card.addView(yes, new LinearLayout.LayoutParams(-1, (int) dp(act, 48)));
            card.addView(gap(8));
            TextView back = button("Go back", false);
            back.setOnClickListener(new OnClickListener() { @Override public void onClick(View v) { build(); } });
            card.addView(back, new LinearLayout.LayoutParams(-1, (int) dp(act, 44)));
        }

        private void showRestartConfirm() {
            card.removeAllViews(); confirming = true;
            card.addView(label("RESTART NEEDED", 11, GOLD, bold()));
            card.addView(gap(4));
            card.addView(label("Restart to apply", 22, TEXT, bold()));
            card.addView(gap(10));
            card.addView(new Divider(act), new LinearLayout.LayoutParams(-1, (int) dp(act, 2)));
            card.addView(gap(12));
            TextView body = label("Your money can only be filled while the game is closed, so the game has to restart. Tap the button below and it fills your money, closes, and opens itself again in a few seconds. Do not tap anything while it restarts.\n\nDo this from a menu, not in the middle of a battle: a battle that is not finished is lost.\n\nYour save is backed up first (the last 5 copies are kept). Nothing else in your save is touched.", 14, MUTED, medium());
            body.setLineSpacing(0, 1.18f);
            card.addView(body);
            card.addView(gap(18));
            TextView go = button("Fill it up and restart", true);
            go.setOnClickListener(new OnClickListener() { @Override public void onClick(View v) {
                String r = null;
                if (st.infinite() || st.whale()) r = CurrencyPatch.apply(act, st.whale());
                if (st.whale()) try { Whale.Result wr = Whale.apply(act.getFilesDir(), CurrencyPatch.activeCampaign(act)); if (wr.changed && r == null) r = "Topped up."; } catch (Throwable ignored) {}
                else r = "Turn on Infinite Lapis & Gil or Full Whale Mode first.";
                if (r == null || r.equals("Topped up.")) {
                    card.removeAllViews(); confirming = true;
                    card.addView(label("PLEASE WAIT", 11, GOLD, bold())); card.addView(gap(6));
                    card.addView(label("Saving, then restarting\u2026", 22, TEXT, bold())); card.addView(gap(10));
                    TextView w = label("The game will close and open again by itself in a few seconds. Do not tap anything.", 14, MUTED, medium()); w.setLineSpacing(0, 1.18f); card.addView(w);
                    RestartActivity.restart(act);
                }
                else showMessage(r);
            }});
            card.addView(go, new LinearLayout.LayoutParams(-1, (int) dp(act, 48)));
            card.addView(gap(8));
            TextView back = button("Go back", false);
            back.setOnClickListener(new OnClickListener() { @Override public void onClick(View v) { build(); } });
            card.addView(back, new LinearLayout.LayoutParams(-1, (int) dp(act, 44)));
        }

        private void showMessage(String msg) {
            card.removeAllViews();
            card.addView(label("HEADS UP", 11, GOLD, bold()));
            card.addView(gap(8));
            TextView body = label(msg, 15, TEXT, medium()); body.setLineSpacing(0, 1.18f); card.addView(body);
            card.addView(gap(18));
            TextView ok = button("OK", false);
            ok.setOnClickListener(new OnClickListener() { @Override public void onClick(View v) { build(); } });
            card.addView(ok, new LinearLayout.LayoutParams(-1, (int) dp(act, 44)));
        }

        private GradientDrawable roundBg(int fill, int stroke, float radiusDp, float strokeDp) {
            GradientDrawable g = new GradientDrawable(); g.setColor(fill); g.setCornerRadius(dp(act, radiusDp));
            g.setStroke((int) dp(act, strokeDp), stroke); return g;
        }
        static String fmt(float v) { return (v == (int) v ? String.valueOf((int) v) : String.valueOf(v)) + "x"; }
    }

    /** The card's frame: navy gradient, bright outer line, thin inner line, soft top shine. */
    static final class Drawable_ extends android.graphics.drawable.Drawable {
        private final Paint p = new Paint(Paint.ANTI_ALIAS_FLAG); private final float r, s;
        Drawable_(Context c) { r = dp(c, 16); s = dp(c, 1); }
        @Override public void draw(Canvas cv) {
            Rect b = getBounds(); RectF o = new RectF(b.left + s * 2, b.top + s * 2, b.right - s * 2, b.bottom - s * 2);
            p.setShader(new LinearGradient(0, b.top, 0, b.bottom, NAVY_TOP, NAVY_BOTTOM, Shader.TileMode.CLAMP)); p.setStyle(Paint.Style.FILL);
            cv.drawRoundRect(o, r, r, p);
            p.setShader(new LinearGradient(0, b.top, 0, b.top + 140, 0x33FFFFFF, 0x00FFFFFF, Shader.TileMode.CLAMP));
            cv.drawRoundRect(o, r, r, p);
            p.setShader(null); p.setStyle(Paint.Style.STROKE);
            p.setColor(FRAME); p.setStrokeWidth(s * 2); cv.drawRoundRect(o, r, r, p);
            RectF in = new RectF(o); in.inset(s * 5, s * 5);
            p.setColor(FRAME_INNER); p.setStrokeWidth(s); cv.drawRoundRect(in, r - s * 4, r - s * 4, p);
        }
        @Override public void setAlpha(int a) {} @Override public void setColorFilter(ColorFilter c) {}
        @Override public int getOpacity() { return PixelFormat.TRANSLUCENT; }
    }

    /** A gold line that fades out at both ends. */
    static final class Divider extends View {
        private final Paint p = new Paint();
        Divider(Context c) { super(c); }
        @Override protected void onDraw(Canvas cv) {
            p.setShader(new LinearGradient(0, 0, getWidth(), 0, new int[]{0x00F6C255, 0xFFF6C255, 0x00F6C255}, new float[]{0f, 0.5f, 1f}, Shader.TileMode.CLAMP));
            cv.drawRect(0, getHeight() / 2f - 1, getWidth(), getHeight() / 2f + 1, p);
        }
    }

    // ---------------------------------------------------------------- pill switch
    static final class Toggle extends View {
        interface Listener { void onChange(boolean on); }
        private boolean on; private final Listener l; private final Paint p = new Paint(Paint.ANTI_ALIAS_FLAG);
        private float pos;
        Toggle(Context c, boolean on, Listener l) { super(c); this.on = on; this.l = l; pos = on ? 1f : 0f; setClickable(true);
            setOnClickListener(new OnClickListener() { @Override public void onClick(View v) { flip(); } }); }
        void flip() {
            on = !on; Toggle.this.l.onChange(on);
            final float from = pos, to = on ? 1f : 0f;
            android.animation.ValueAnimator a = android.animation.ValueAnimator.ofFloat(from, to); a.setDuration(140);
            a.addUpdateListener(new android.animation.ValueAnimator.AnimatorUpdateListener() { @Override public void onAnimationUpdate(android.animation.ValueAnimator v) { pos = (Float) v.getAnimatedValue(); invalidate(); } });
            a.start();
        }
        @Override protected void onDraw(Canvas cv) {
            float w = getWidth(), h = getHeight(), r = h / 2f, s = dp(getContext(), 1);
            RectF t = new RectF(s, s, w - s, h - s);
            int offTop = 0xFF2A3350, offBottom = 0xFF171D33;
            p.setStyle(Paint.Style.FILL);
            p.setShader(new LinearGradient(0, 0, 0, h, blend(offTop, 0xFF3FB2F0, pos), blend(offBottom, 0xFF1C74C4, pos), Shader.TileMode.CLAMP));
            cv.drawRoundRect(t, r, r, p); p.setShader(null);
            p.setStyle(Paint.Style.STROKE); p.setStrokeWidth(s * 1.5f); p.setColor(blend(0xFF55628A, 0xFFBFE8FF, pos)); cv.drawRoundRect(t, r, r, p);
            float kr = r - dp(getContext(), 4), cx = r + pos * (w - 2 * r), cy = h / 2f;
            p.setStyle(Paint.Style.FILL); p.setShader(new RadialGradient(cx - kr * 0.3f, cy - kr * 0.4f, kr * 1.6f, 0xFFFFFFFF, blend(0xFF9AA6C4, 0xFFBFE0F8, pos), Shader.TileMode.CLAMP));
            p.setShadowLayer(dp(getContext(), 2), 0, dp(getContext(), 1), 0x99000000);
            cv.drawCircle(cx, cy, kr, p); p.setShader(null); p.clearShadowLayer();
        }
        { setLayerType(LAYER_TYPE_SOFTWARE, null); }
    }
    static int blend(int a, int b, float t) {
        int r = (int) (Color.red(a) + (Color.red(b) - Color.red(a)) * t), g = (int) (Color.green(a) + (Color.green(b) - Color.green(a)) * t),
            bl = (int) (Color.blue(a) + (Color.blue(b) - Color.blue(a)) * t);
        return Color.rgb(r, g, bl);
    }

    // ---------------------------------------------------------------- speed slider
    static final class SpeedSlider extends View {
        interface Listener { void onChange(float v, boolean done); }
        private float value; private final Listener l; private final Paint p = new Paint(Paint.ANTI_ALIAS_FLAG);
        SpeedSlider(Context c, float v, Listener l) { super(c); value = v; this.l = l; setLayerType(LAYER_TYPE_SOFTWARE, null); p.setTextAlign(Paint.Align.CENTER); }
        private float left() { return dp(getContext(), 16); }
        private float right() { return getWidth() - dp(getContext(), 16); }
        private float xFor(float v) { return left() + (v - Settings.SPEED_MIN) / (Settings.SPEED_MAX - Settings.SPEED_MIN) * (right() - left()); }
        @Override protected void onDraw(Canvas cv) {
            Context c = getContext(); float cy = dp(c, 22), th = dp(c, 12), s = dp(c, 1);
            RectF track = new RectF(left(), cy - th / 2, right(), cy + th / 2);
            p.setStyle(Paint.Style.FILL); p.setShader(null); p.setColor(TRACK); cv.drawRoundRect(track, th / 2, th / 2, p);
            p.setStyle(Paint.Style.STROKE); p.setStrokeWidth(s * 1.5f); p.setColor(0xFF4A66A8); cv.drawRoundRect(track, th / 2, th / 2, p);
            float x = xFor(value);
            RectF fillR = new RectF(left() + s, cy - th / 2 + s, Math.max(left() + th, x), cy + th / 2 - s);
            p.setStyle(Paint.Style.FILL);
            p.setShader(new LinearGradient(left(), 0, right(), 0, new int[]{0xFF3FB2F0, 0xFFF6C255, 0xFFE0701A}, null, Shader.TileMode.CLAMP));
            cv.drawRoundRect(fillR, th / 2, th / 2, p); p.setShader(null);
            for (int i = 1; i <= 5; i++) {
                float tx = xFor(i);
                p.setStyle(Paint.Style.FILL); p.setColor(i <= value + 0.01f ? 0xFFFFFFFF : 0xFF6F82B5);
                cv.drawRect(tx - s, cy + th / 2 + dp(c, 3), tx + s, cy + th / 2 + dp(c, 9), p);
                p.setTypeface(bold()); p.setTextSize(dp(c, 13)); p.setColor(Math.abs(i - value) < 0.01f ? GOLD : MUTED);
                cv.drawText(i + "x", tx, cy + th / 2 + dp(c, 26), p);
            }
            // thumb
            float kr = dp(c, 13);
            p.setShadowLayer(dp(c, 5), 0, dp(c, 2), 0xCC000000);
            p.setStyle(Paint.Style.FILL); p.setShader(new RadialGradient(x - kr * 0.3f, cy - kr * 0.4f, kr * 1.5f, 0xFFFFFFFF, 0xFFB7CBF0, Shader.TileMode.CLAMP));
            cv.drawCircle(x, cy, kr, p); p.setShader(null); p.clearShadowLayer();
            p.setStyle(Paint.Style.STROKE); p.setStrokeWidth(dp(c, 2.5f)); p.setColor(GOLD); cv.drawCircle(x, cy, kr, p);
            p.setStyle(Paint.Style.FILL); p.setColor(GOLD); cv.drawCircle(x, cy, dp(c, 4), p);
        }
        @Override public boolean onTouchEvent(MotionEvent e) {
            getParent().requestDisallowInterceptTouchEvent(true);
            float f = (e.getX() - left()) / (right() - left()); f = Math.max(0f, Math.min(1f, f));
            float v = Settings.SPEED_MIN + f * (Settings.SPEED_MAX - Settings.SPEED_MIN);
            v = Math.round(v / Settings.SPEED_STEP) * Settings.SPEED_STEP;
            if (v != value) { value = v; l.onChange(v, false); invalidate(); }
            return true;
        }
    }
}
