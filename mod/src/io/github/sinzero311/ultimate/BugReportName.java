package io.github.sinzero311.ultimate;

import java.text.SimpleDateFormat;
import java.util.Date;
import java.util.Locale;

/** u16: the file name Save Log ZIP suggests, e.g. "Exvius Eternal bug report 2026-12-16 090512.zip" (phone local time; u17 added the seconds).
 *  Called from the patched com.exvius.local.BugReportActivity.save() (classes8). Never throws. */
public final class BugReportName {
    private BugReportName() {}
    public static String name() {
        try { return "Exvius Eternal bug report " + new SimpleDateFormat("yyyy-MM-dd HHmmss", Locale.US).format(new Date()) + ".zip"; }
        catch (Throwable t) { return "Exvius Eternal bug report " + System.currentTimeMillis() + ".zip"; }
    }
}
