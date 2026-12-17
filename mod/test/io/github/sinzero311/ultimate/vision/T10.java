package io.github.sinzero311.ultimate.vision;

import java.io.File;

/** u15 save guard on a fake phone: java T10 <files dir> [orphans]  */
public class T10 {
    public static void main(String[] a) throws Exception {
        File f = new File(a[0]);
        if (a.length > 1 && a[1].equals("orphans")) { System.out.println("ORPHANS " + SaveGuard.orphans(f, SaveGuard.knownVisionIds(f))); return; }
        SaveGuard.Report r = SaveGuard.run(f, new VisionLoader.Log() { public void i(String l) { System.out.println(l); } });
        System.out.println("GUARD moved=" + r.moved + " restored=" + r.restored + " saves=" + r.saves);
    }
}
