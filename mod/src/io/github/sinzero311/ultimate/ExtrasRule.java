package io.github.sinzero311.ultimate;

/** The two small decisions behind the "Extras" button and "Apply now". No Android in here, so they are unit-tested on the PC. */
final class ExtrasRule {
    private ExtrasRule() {}
    static final String TITLE_SCENE = "10TitleScene";
    static final int BLOCK = 0, OK = 1, ASK = 2;

    /** Should the Extras button be showing?
     *  scene: the game's top screen class name, "" = no screen yet, null = could not be read.
     *  previous: what the last SUCCESSFUL read decided (null = there has been none yet).
     *  An unreadable answer never hides the button for the first time (it shows, as in u5), and never flips what a good read decided. */
    static final long FAILED_SHOW_MS = 3000;
    static boolean show(String scene, Boolean previous) { return show(scene, previous, 0); }
    /** failedForMs: how long the reads have been failing in a row (0 when the last read worked). After about 3 s of failures the button
     *  shows again, even if an earlier good read said "not the title screen". */
    static boolean show(String scene, Boolean previous, long failedForMs) {
        // u18: Extras is for the title screen only. A failed read or an empty screen (between two screens) keeps what the last good read
        // decided; it no longer brings the button back after 3 s (that showed Extras on the Vortex and other screens whose read fails).
        // Before any good read (app start) it shows, so a phone the app cannot read still has Extras on the title screen.
        if (scene == null || scene.length() == 0) return previous == null || previous.booleanValue();
        return scene.equals(TITLE_SCENE);
    }

    /** Should an open settings sheet be closed? Only after a successful read that says "not the title screen". */
    static boolean closeSheet(String scene) { return scene != null && !(scene.length() == 0 || scene.equals(TITLE_SCENE)); }

    /** What "Apply now" does. battle: 1 = a battle is running, 0 = clearly no battle, -1 = could not tell.
     *  A battle blocks it. "Could not tell" asks the player to confirm they are on the title screen (Extras only shows there). */
    static int apply(int battle) { return battle == 1 ? BLOCK : battle == 0 ? OK : ASK; }
}
