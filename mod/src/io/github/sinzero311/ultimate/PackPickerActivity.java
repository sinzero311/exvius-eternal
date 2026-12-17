package io.github.sinzero311.ultimate;

import android.app.Activity;
import android.content.Intent;
import android.net.Uri;
import android.os.Bundle;
import android.os.Handler;
import android.os.Looper;
import android.view.View;
import android.widget.*;
import io.github.sinzero311.ultimate.vision.VisionLoader;
import java.io.InputStream;
import java.util.List;

/**
 * "Install a Vision pack": pick the .zip from the phone (it opens in Downloads), check it, switch it on, then offer to close the game.
 * Nothing here can stop the game from starting: errors just show a message card.
 */
public final class PackPickerActivity extends Activity {
    private static final int PICK = 71;
    private LinearLayout card;
    private final Handler ui = new Handler(Looper.getMainLooper());

    @Override protected void onCreate(Bundle b) {
        super.onCreate(b);
        try { card = Ui.cardScreen(this); } catch (Throwable t) { finish(); return; }
        Uri incoming = getIntent() == null ? null : getIntent().getData();   // also works from "Open with" on a .zip
        if (incoming != null) { installFrom(incoming); } else home();
    }

    private void home() {
        card.removeAllViews();
        Ui.header(this, card, "VISION CREATION STATION", "Install a pack");
        PackInstaller.Status s = PackInstaller.status(this);
        card.addView(Ui.body(this, "A pack is the .zip file the creator makes for you. Follow these steps:", Overlay.MUTED));
        card.addView(Ui.gap(this, 6));
        card.addView(Ui.step(this, 1, "Make your units in the creator on your PC and save the pack. Copy the .zip to this phone's Download folder."));
        card.addView(Ui.step(this, 2, "Tap the orange button below."));
        card.addView(Ui.step(this, 3, "Tap the .zip file. The phone opens in Download for you."));
        card.addView(Ui.step(this, 4, "Close the game and open it again. Your units are in."));
        card.addView(Ui.gap(this, 14));
        LinearLayout stat = new LinearLayout(this); stat.setOrientation(LinearLayout.VERTICAL);
        stat.setBackground(Ui.roundBg(this, 0x55081024, 0x663D5A9E, 12, 1)); int p = (int) Ui.dp(this, 12); stat.setPadding(p, p, p, p);
        stat.addView(Ui.label(this, "RIGHT NOW", 11, Overlay.CYAN, Overlay.bold()));
        stat.addView(Ui.gap(this, 4));
        stat.addView(Ui.label(this, s.title, 15, Overlay.TEXT, Overlay.bold()));
        stat.addView(Ui.gap(this, 2));
        stat.addView(Ui.body(this, s.detail, Overlay.MUTED));
        card.addView(stat);
        card.addView(Ui.gap(this, 16));
        TextView pick = Ui.button(this, s.installed ? "Choose a different pack" : "Choose the pack file", true);
        pick.setOnClickListener(new View.OnClickListener() { @Override public void onClick(View v) { openPicker(); } });
        card.addView(pick, Ui.row(this, 48));
        if (s.installed) {
            card.addView(Ui.gap(this, 8));
            TextView log = Ui.button(this, "See what happened", false);
            log.setOnClickListener(new View.OnClickListener() { @Override public void onClick(View v) { showLog(); } });
            card.addView(log, Ui.row(this, 44));
            card.addView(Ui.gap(this, 8));
            TextView rm = Ui.button(this, "Remove the pack", false);
            rm.setOnClickListener(new View.OnClickListener() { @Override public void onClick(View v) { confirmRemove(); } });
            card.addView(rm, Ui.row(this, 44));
        }
        card.addView(Ui.gap(this, 8));
        TextView back = Ui.button(this, "Back to the game", false);
        back.setOnClickListener(new View.OnClickListener() { @Override public void onClick(View v) { finish(); } });
        card.addView(back, Ui.row(this, 44));
    }

    private void openPicker() {
        try {
            Intent i = new Intent(Intent.ACTION_OPEN_DOCUMENT);
            i.addCategory(Intent.CATEGORY_OPENABLE);
            i.setType("*/*");
            i.putExtra(Intent.EXTRA_MIME_TYPES, new String[]{"application/zip", "application/x-zip-compressed", "application/octet-stream"});
            try { i.putExtra("android.provider.extra.INITIAL_URI", Uri.parse("content://com.android.externalstorage.documents/document/primary%3ADownload")); } catch (Throwable ignored) {}
            startActivityForResult(i, PICK);
        } catch (Throwable t) { message("Could not open the file picker", "Your phone has no file picker app that works here. Try again, or copy the .zip into your Download folder first."); }
    }

    @Override protected void onActivityResult(int req, int res, Intent data) {
        super.onActivityResult(req, res, data);
        if (req == PICK && res == RESULT_OK && data != null && data.getData() != null) installFrom(data.getData());
    }

    private void installFrom(final Uri uri) {
        card.removeAllViews();
        Ui.header(this, card, "VISION CREATION STATION", "Installing\u2026");
        card.addView(Ui.body(this, "Checking the pack and getting it ready. This can take up to a minute the first time. Please keep this screen open.", Overlay.MUTED));
        new Thread(new Runnable() { @Override public void run() {
            PackInstaller.Staged st = null; String err = null;
            try {
                InputStream in = getContentResolver().openInputStream(uri);
                if (in == null) throw new java.io.IOException("Could not open that file.");
                try { st = PackInstaller.stage(PackPickerActivity.this, in); } finally { in.close(); }
            } catch (Throwable t) { err = t.getMessage() == null ? t.getClass().getSimpleName() : t.getMessage(); }
            final PackInstaller.Staged s2 = st; final String e = err;
            ui.post(new Runnable() { @Override public void run() {
                if (isFinishing()) return;
                if (e != null) { done(null, e, null); return; }
                if (s2.loses()) {   // the save owns things of the pack that is installed now and the new one does not have them: ask first
                    showReplaceWarning(PackPickerActivity.this, card, s2,
                        new Runnable() { @Override public void run() { PackInstaller.discard(PackPickerActivity.this); home(); } },
                        new Runnable() { @Override public void run() { commitAndApply(s2); } });
                } else commitAndApply(s2);
            }});
        }}, "vision-install").start();
    }

    private void commitAndApply(final PackInstaller.Staged st) {
        card.removeAllViews();
        Ui.header(this, card, "VISION CREATION STATION", "Installing\u2026");
        card.addView(Ui.body(this, "Saving a copy of your save, then switching the pack on. Please keep this screen open.", Overlay.MUTED));
        new Thread(new Runnable() { @Override public void run() {
            String what = null, err = null; VisionLoader.Result r = null;
            try {
                what = PackInstaller.commit(PackPickerActivity.this, st);
                r = PackInstaller.apply(PackPickerActivity.this);
            } catch (Throwable t) { err = t.getMessage() == null ? t.getClass().getSimpleName() : t.getMessage(); }
            final String w = what, e = err; final VisionLoader.Result rr = r;
            ui.post(new Runnable() { @Override public void run() { if (!isFinishing()) done(w, e, rr); } });
        }}, "vision-commit").start();
    }

    static String idsNote(List<String> a, List<String> b) {
        List<String> all = new java.util.ArrayList<>(a); all.addAll(b);
        StringBuilder sb = new StringBuilder("ids "); for (int i = 0; i < all.size() && i < 6; i++) { if (i > 0) sb.append(", "); sb.append(all.get(i)); }
        if (all.size() > 6) sb.append(" and ").append(all.size() - 6).append(" more"); return sb.toString();
    }
    /** The same owned-content warning "Remove the pack" gives, shown before another pack replaces the installed one (also used by the creator screen). */
    static void showReplaceWarning(final android.app.Activity ctx, final LinearLayout card, PackInstaller.Staged st, final Runnable keep, final Runnable replace) {
        card.removeAllViews();
        Ui.header(ctx, card, "WARNING", "Switch to a different pack");
        if (st.lostUnits + st.lostItems == 0) {   // u15: only things from an OLDER pack (not the installed one)
            int n = st.strayUnits.size() + st.strayItems.size();
            card.addView(Ui.body(ctx, "Your save owns " + (st.strayUnits.size() > 0 ? st.strayUnits.size() + " Vision unit" + (st.strayUnits.size() == 1 ? "" : "s") : "") + (st.strayUnits.size() > 0 && st.strayItems.size() > 0 ? " and " : "")
                + (st.strayItems.size() > 0 ? st.strayItems.size() + " Vision item" + (st.strayItems.size() == 1 ? "" : "s") : "") + " from an older pack (" + idsNote(st.strayUnits, st.strayItems) + "). The new pack does not have "
                + (n == 1 ? "it" : "them") + ".\n\nIf you switch, the game cannot show " + (n == 1 ? "it" : "them") + ". The app keeps " + (n == 1 ? "it" : "them") + " aside, unchanged, so the game still starts. " + (n == 1 ? "It comes" : "They come") + " back if you ever install a pack that has " + (n == 1 ? "it" : "them") + " again.\n\nA copy of your save is made first (the last 5 copies are kept).", Overlay.GOLD));
        } else
        card.addView(Ui.body(ctx, "Your save already owns " + (st.lostUnits > 0 ? st.lostUnits + " of the installed pack's units" + namesNote(st.lostUnitNames) : "") + (st.lostUnits > 0 && st.lostItems > 0 ? " and " : "")
            + (st.lostItems > 0 ? st.lostItems + " of its items" + namesNote(st.lostItemNames) : "") + ", and the new pack does not have " + (st.lostUnits > 0 && st.lostItems > 0 ? "them" : "it") + ". If you switch, the game will no longer know what "
            + (st.lostUnits > 0 && st.lostItems > 0 ? "those units and items are" : st.lostUnits > 0 ? "those units are" : "those items are") + ". The game cannot show them without that pack.\n\nThe safe choice is to KEEP the pack you have.\n\nIf you switch anyway, a copy of your save is made first (the last 5 copies are kept), and anything the new pack does not have is kept aside, unchanged, so the game still starts. It comes back if you install a pack that has it again.", Overlay.GOLD));
        card.addView(Ui.gap(ctx, 18));
        TextView k = Ui.button(ctx, "Keep my current pack", true);
        k.setOnClickListener(new View.OnClickListener() { @Override public void onClick(View v) { keep.run(); } });
        card.addView(k, Ui.row(ctx, 48)); card.addView(Ui.gap(ctx, 8));
        TextView go = Ui.button(ctx, "Switch anyway", false);
        go.setOnClickListener(new View.OnClickListener() { @Override public void onClick(View v) { replace.run(); } });
        card.addView(go, Ui.row(ctx, 44));
    }

    private void done(String what, String err, VisionLoader.Result r) {
        if (err != null) { message("That did not work", err + "\n\nNothing in your game was changed."); return; }
        card.removeAllViews();
        PackInstaller.Status s = PackInstaller.status(this);
        Ui.header(this, card, "ALL SET", s.clean || (r != null && !r.packFound) ? "Pack installed" : "Pack installed (partly)");
        card.addView(Ui.body(this, "Added to your game: " + what + ".", Overlay.TEXT));
        card.addView(Ui.gap(this, 8));
        String more;
        if (r != null && r.packFound && r.failed == 0) more = "Everything was set up.";
        else if (r != null && r.packFound) more = r.failed + " part" + (r.failed == 1 ? " was" : "s were") + " skipped to keep your game safe. The game still runs normally.";
        else more = "The game's own data is not downloaded yet, so the pack will switch on after that finishes.";
        card.addView(Ui.body(this, more, Overlay.MUTED));
        card.addView(Ui.gap(this, 8));
        card.addView(Ui.body(this, "Close the game completely and open it again to see your units. Your save is not touched.", Overlay.MUTED));
        card.addView(Ui.gap(this, 18));
        TextView close = Ui.button(this, "Close the game now", true);
        close.setOnClickListener(new View.OnClickListener() { @Override public void onClick(View v) { finishAffinity(); android.os.Process.killProcess(android.os.Process.myPid()); } });
        card.addView(close, Ui.row(this, 48));
        card.addView(Ui.gap(this, 8));
        TextView later = Ui.button(this, "Not yet", false);
        later.setOnClickListener(new View.OnClickListener() { @Override public void onClick(View v) { finish(); } });
        card.addView(later, Ui.row(this, 44));
        if (r != null && r.failed > 0) {
            card.addView(Ui.gap(this, 8));
            TextView log = Ui.button(this, "See what happened", false);
            log.setOnClickListener(new View.OnClickListener() { @Override public void onClick(View v) { showLog(); } });
            card.addView(log, Ui.row(this, 44));
        }
    }

    private void showLog() {
        card.removeAllViews();
        Ui.header(this, card, "DETAILS", "What happened");
        StringBuilder sb = new StringBuilder(); List<String> lines = PackInstaller.logTail(this, 60);
        for (String l : lines) sb.append(l.trim()).append('\n');
        TextView t = Ui.label(this, sb.length() == 0 ? "Nothing yet." : sb.toString(), 11, Overlay.MUTED, android.graphics.Typeface.MONOSPACE);
        t.setLineSpacing(0, 1.1f); t.setTextIsSelectable(true);
        card.addView(t);
        card.addView(Ui.gap(this, 14));
        TextView ok = Ui.button(this, "Back", false);
        ok.setOnClickListener(new View.OnClickListener() { @Override public void onClick(View v) { home(); } });
        card.addView(ok, Ui.row(this, 44));
    }

    /** " (the pack's TM and STM item names)": names read from the installed pack. Nothing if the pack has no names. */
    static String namesNote(List<String> names) {
        if (names == null || names.isEmpty()) return "";
        StringBuilder sb = new StringBuilder(" (");
        int shown = Math.min(names.size(), 4);
        for (int i = 0; i < shown; i++) sb.append(i == 0 ? "" : i == shown - 1 && names.size() == shown ? " and " : ", ").append(names.get(i));
        if (names.size() > shown) sb.append(" and ").append(names.size() - shown).append(" more");
        return sb.append(")").toString();
    }

    private void confirmRemove() {
        card.removeAllViews();
        Ui.header(this, card, "VISION CREATION STATION", "Checking your save\u2026");
        card.addView(Ui.body(this, "Looking for units and items from the pack in your save. One moment.", Overlay.MUTED));
        new Thread(new Runnable() { @Override public void run() {
            final io.github.sinzero311.ultimate.vision.SaveBackup.Owned o = PackInstaller.owned(PackPickerActivity.this);     // one pass over the save, off the screen thread
            ui.post(new Runnable() { @Override public void run() { if (!isFinishing()) confirmRemove2(o); } });
        }}, "vision-owned").start();
    }

    private void confirmRemove2(io.github.sinzero311.ultimate.vision.SaveBackup.Owned o) {
        final int owned = o.total();
        card.removeAllViews();
        Ui.header(this, card, owned > 0 ? "WARNING" : "ARE YOU SURE?", "Remove the pack");
        if (owned > 0) {
            card.addView(Ui.body(this, "Your save already owns " + (o.units > 0 ? o.units + " of this pack's units" + namesNote(o.unitNames) : "") + (o.units > 0 && o.items > 0 ? " and " : "") + (o.items > 0 ? o.items + " of its items" + namesNote(o.itemNames) : "") + ". If the pack is removed, the game will no longer know what " + (o.units > 0 && o.items > 0 ? "those units and items are" : o.units > 0 ? "those units are" : "those items are") + ". The game cannot show them without that pack.\n\nThe safe choice is to KEEP the pack.\n\nIf you remove it anyway, a copy of your save is made first (the last 5 copies are kept), and the app keeps those units and items aside, unchanged, so the game still starts. They come back if you install the pack again.", Overlay.GOLD));
        } else {
            card.addView(Ui.body(this, "This puts the game's own files back the way they were and deletes the pack from this phone. A copy of your save is made first. Your units and progress are not changed.", Overlay.MUTED));
        }
        card.addView(Ui.gap(this, 18));
        TextView keep = Ui.button(this, "Keep it", owned > 0);
        keep.setOnClickListener(new View.OnClickListener() { @Override public void onClick(View v) { home(); } });
        TextView go = Ui.button(this, owned > 0 ? "Remove it anyway" : "Remove it", owned == 0);
        go.setOnClickListener(new View.OnClickListener() { @Override public void onClick(View v) {
            final String[] out = new String[1];
            card.removeAllViews(); Ui.header(PackPickerActivity.this, card, "WORKING", "Removing\u2026");
            new Thread(new Runnable() { @Override public void run() {
                try { out[0] = PackInstaller.remove(PackPickerActivity.this); } catch (Throwable t) { out[0] = "Could not remove the pack: " + t.getMessage(); }
                ui.post(new Runnable() { @Override public void run() { message("Done", out[0].startsWith("Vision pack removed") ? out[0] + "\n\nA copy of your save was made first. Close the game and open it again so it reloads its own data." : out[0]); } });
            }}, "vision-remove").start();
        }});
        if (owned > 0) { card.addView(keep, Ui.row(this, 48)); card.addView(Ui.gap(this, 8)); card.addView(go, Ui.row(this, 44)); }
        else { card.addView(go, Ui.row(this, 48)); card.addView(Ui.gap(this, 8)); card.addView(keep, Ui.row(this, 44)); }
    }

    private void message(String title, String text) {
        card.removeAllViews();
        Ui.header(this, card, "HEADS UP", title);
        card.addView(Ui.body(this, text, Overlay.TEXT));
        card.addView(Ui.gap(this, 18));
        TextView ok = Ui.button(this, "OK", false);
        ok.setOnClickListener(new View.OnClickListener() { @Override public void onClick(View v) { home(); } });
        card.addView(ok, Ui.row(this, 44));
    }
}
