package io.github.sinzero311.ultimate;

/** Extras show/hide and Apply-now rules (pure logic, no phone needed). */
public class T5 {
  static boolean ok = true;
  static void check(boolean c, String m) { System.out.println((c ? "OK   " : "FAIL ") + m); ok &= c; }
  public static void main(String[] a) {
    String T = "10TitleScene";
    // a good read
    check(ExtrasRule.show(T, null), "title screen: Extras shown");
    check(ExtrasRule.show("", null), "no screen yet (start-up): Extras shown");
    check(!ExtrasRule.show("10HomeScene", Boolean.TRUE), "another screen (good read): Extras hidden");
    check(!ExtrasRule.show("11BattleScene", null), "battle screen (good read): Extras hidden");
    check(ExtrasRule.show(T, Boolean.FALSE), "back on the title screen: Extras shown again");
    // an unreadable read (null)
    check(ExtrasRule.show(null, null), "unreadable and no good read yet: Extras stays VISIBLE (u5 behaviour)");
    check(ExtrasRule.show(null, Boolean.TRUE), "unreadable after a good 'title' read: stays visible");
    check(!ExtrasRule.show(null, Boolean.FALSE), "unreadable after a good 'not title' read: stays hidden, no flicker in play");
    check(!ExtrasRule.closeSheet(null), "unreadable never closes an open sheet");
    check(!ExtrasRule.closeSheet(T) && !ExtrasRule.closeSheet(""), "title / no screen never closes the sheet");
    check(ExtrasRule.closeSheet("10HomeScene"), "a good 'not title' read closes the sheet");
    // many unreadable reads in a row never hide a visible button
    Boolean prev = null; boolean vis = true;
    for (int i = 0; i < 1000; i++) { vis = ExtrasRule.show(null, prev); if (!vis) break; }
    check(vis, "1000 unreadable reads in a row: still visible");
    // reads failing for about 3 seconds in a row bring Extras back, even after a good "not title" read
    check(!ExtrasRule.show(null, Boolean.FALSE, 0), "just failed: still hidden (no flicker)");
    check(!ExtrasRule.show(null, Boolean.FALSE, 2900), "failing for 2.9 s: still hidden");
    check(ExtrasRule.show(null, Boolean.FALSE, 3000), "failing for 3 s after a 'not title' read: Extras shows again");
    check(ExtrasRule.show(null, Boolean.FALSE, 60000), "failing for a minute: Extras shows");
    check(!ExtrasRule.show("10HomeScene", Boolean.FALSE, 0), "a good 'not title' read hides it again (failure counter reset)");
    check(!ExtrasRule.closeSheet(null), "and a failed read still never closes the sheet");
    // Apply now
    check(ExtrasRule.apply(1) == ExtrasRule.BLOCK, "battle running: Apply now blocked");
    check(ExtrasRule.apply(0) == ExtrasRule.OK, "clearly no battle: goes on");
    check(ExtrasRule.apply(-1) == ExtrasRule.ASK, "could not tell: asks 'are you on the title screen?' (one extra confirm), not blocked");
    System.exit(ok ? 0 : 1);
  }
}
