package io.github.sinzero311.ultimate.vision;

import java.io.*;
import java.nio.ByteBuffer;
import java.nio.ByteOrder;
import java.nio.charset.StandardCharsets;
import java.util.*;
import java.util.regex.Pattern;

/**
 * Minimal CRI CPK reader/writer, a Java port of Vision Forge's tools/cpk_read.py + cpk_write.py merge_into().
 * Existing members keep their raw bytes, sizes and CRI IDs; our members get the next IDs.
 * Output is byte-for-byte what the Python tool writes (checked by the test in mod/test).
 */
final class Cpk {
    private Cpk() {}

    static final int ZERO = 0x10, CONST = 0x30, ROW = 0x50;
    static final int[] SIZES = {1, 1, 2, 2, 4, 4, 8, 8, 4, 8, 4, 8};

    static final class Member { String name; long size, extract, offset, id; }

    static final class Col {
        final String name; final int st, typ; final Object cnst;
        Col(String n, int st, int typ, Object c) { name = n; this.st = st; this.typ = typ; cnst = c; }
    }

    // ------------------------------------------------------------------ @UTF tables
    static byte[] unmask(byte[] b) {
        byte[] out = new byte[b.length]; long m = 0x655f;
        for (int i = 0; i < b.length; i++) { out[i] = (byte) (b[i] ^ (int) (m & 0xff)); m = (m * 0x4115L) & 0xffffffffL; }
        return out;
    }

    static List<Map<String, Object>> utfTable(byte[] b) throws IOException {
        if (!(b[0] == '@' && b[1] == 'U' && b[2] == 'T' && b[3] == 'F')) {
            b = unmask(b);
            if (!(b[0] == '@' && b[1] == 'U' && b[2] == 'T' && b[3] == 'F')) throw new IOException("not a @UTF table");
        }
        ByteBuffer bb = ByteBuffer.wrap(b).order(ByteOrder.BIG_ENDIAN);
        long size = bb.getInt(4) & 0xffffffffL;
        final ByteBuffer t = ByteBuffer.wrap(b, 8, (int) size).slice().order(ByteOrder.BIG_ENDIAN);
        final int rowsOff = t.getShort(2) & 0xffff;
        final int strOff = t.getInt(4), dataOff = t.getInt(8);
        final int ncol = t.getShort(16) & 0xffff, rowlen = t.getShort(18) & 0xffff, nrows = t.getInt(20);
        final byte[] tb = new byte[(int) size]; t.position(0); t.get(tb);
        class R {
            String cstr(int o) { int s = strOff + o, e = s; while (tb[e] != 0) e++; return new String(tb, s, e - s, StandardCharsets.UTF_8); }
            Object val(int typ, int pos, int[] len) {
                ByteBuffer x = ByteBuffer.wrap(tb).order(ByteOrder.BIG_ENDIAN);
                switch (typ) {
                    case 0: len[0] = 1; return (long) (tb[pos] & 0xff);
                    case 1: len[0] = 1; return (long) tb[pos];
                    case 2: len[0] = 2; return (long) (x.getShort(pos) & 0xffff);
                    case 3: len[0] = 2; return (long) x.getShort(pos);
                    case 4: len[0] = 4; return x.getInt(pos) & 0xffffffffL;
                    case 5: len[0] = 4; return (long) x.getInt(pos);
                    case 6: case 7: len[0] = 8; return x.getLong(pos);
                    case 8: len[0] = 4; return (long) x.getFloat(pos);
                    case 9: len[0] = 8; return (long) x.getDouble(pos);
                    case 10: len[0] = 4; return cstr(x.getInt(pos));
                    case 11: { len[0] = 8; int o = x.getInt(pos), l = x.getInt(pos + 4); return Arrays.copyOfRange(tb, dataOff + o, dataOff + o + l); }
                }
                throw new IllegalStateException("type " + typ);
            }
        }
        R r = new R(); int[] len = new int[1];
        int pos = 24; List<Col> cols = new ArrayList<>();
        for (int i = 0; i < ncol; i++) {
            int fl = tb[pos] & 0xff; pos++;
            String nm = r.cstr(ByteBuffer.wrap(tb).order(ByteOrder.BIG_ENDIAN).getInt(pos)); pos += 4;
            int st = fl & 0xF0, typ = fl & 0x0F; Object c = null;
            if (st == CONST) { c = r.val(typ, pos, len); pos += len[0]; }
            cols.add(new Col(nm, st, typ, c));
        }
        List<Map<String, Object>> rows = new ArrayList<>();
        for (int k = 0; k < nrows; k++) {
            int p = rowsOff + k * rowlen; Map<String, Object> row = new LinkedHashMap<>();
            for (Col c : cols) {
                if (c.st == ROW) { row.put(c.name, r.val(c.typ, p, len)); p += len[0]; }
                else if (c.st == CONST) row.put(c.name, c.cnst);
                else row.put(c.name, null);
            }
            rows.add(row);
        }
        return rows;
    }

    static byte[] utfBuild(String name, List<Col> cols, List<Map<String, Object>> rows, boolean mask) {
        final ByteArrayOutputStream strings = new ByteArrayOutputStream();
        final Map<String, Integer> spos = new HashMap<>();
        final ByteArrayOutputStream data = new ByteArrayOutputStream();
        try {
            strings.write("<NULL>\0".getBytes(StandardCharsets.UTF_8)); spos.put("<NULL>", 0);
        } catch (IOException e) { throw new IllegalStateException(e); }
        class B {
            int s(String v) {
                Integer p = spos.get(v);
                if (p == null) { p = strings.size(); spos.put(v, p); byte[] bb = v.getBytes(StandardCharsets.UTF_8); strings.write(bb, 0, bb.length); strings.write(0); }
                return p;
            }
            byte[] enc(int typ, Object v) {
                ByteBuffer x = ByteBuffer.allocate(8).order(ByteOrder.BIG_ENDIAN);
                switch (typ) {
                    case 0: case 1: return new byte[]{(byte) ((Long) v).longValue()};
                    case 2: case 3: x.putShort((short) ((Long) v).longValue()); return Arrays.copyOf(x.array(), 2);
                    case 4: case 5: x.putInt((int) ((Long) v).longValue()); return Arrays.copyOf(x.array(), 4);
                    case 6: case 7: x.putLong(((Long) v).longValue()); return x.array();
                    case 10: x.putInt(s((String) v)); return Arrays.copyOf(x.array(), 4);
                    case 11: { byte[] d = (byte[]) v; x.putInt(data.size()); x.putInt(d.length); data.write(d, 0, d.length); return x.array(); }
                }
                throw new IllegalStateException("type " + typ);
            }
        }
        B b = new B();
        b.s(name);
        ByteArrayOutputStream schema = new ByteArrayOutputStream();
        try {
            for (Col c : cols) {
                schema.write(c.st | c.typ);
                schema.write(ByteBuffer.allocate(4).order(ByteOrder.BIG_ENDIAN).putInt(b.s(c.name)).array());
                if (c.st == CONST) schema.write(b.enc(c.typ, c.cnst));
            }
            int rowlen = 0; for (Col c : cols) if (c.st == ROW) rowlen += SIZES[c.typ];
            ByteArrayOutputStream body = new ByteArrayOutputStream();
            for (Map<String, Object> r : rows) for (Col c : cols) if (c.st == ROW) body.write(b.enc(c.typ, r.get(c.name)));
            int rowsOff = 24 + schema.size();
            int strOff = rowsOff + body.size();
            while ((strOff + strings.size()) % 8 != 0) strings.write(0);
            int dataOff = strOff + strings.size();
            ByteBuffer h = ByteBuffer.allocate(24).order(ByteOrder.BIG_ENDIAN);
            h.putShort((short) 0).putShort((short) rowsOff).putInt(strOff).putInt(dataOff).putInt(spos.get(name))
             .putShort((short) cols.size()).putShort((short) rowlen).putInt(rows.size());
            ByteArrayOutputStream t = new ByteArrayOutputStream();
            t.write(h.array()); t.write(schema.toByteArray()); t.write(body.toByteArray()); t.write(strings.toByteArray()); t.write(data.toByteArray());
            while (t.size() % 8 != 0) t.write(0);
            ByteArrayOutputStream out = new ByteArrayOutputStream();
            out.write(new byte[]{'@', 'U', 'T', 'F'}); out.write(ByteBuffer.allocate(4).order(ByteOrder.BIG_ENDIAN).putInt(t.size()).array()); out.write(t.toByteArray());
            return mask ? unmask(out.toByteArray()) : out.toByteArray();
        } catch (IOException e) { throw new IllegalStateException(e); }
    }

    static Col col(String n, int st, int typ) { return new Col(n, st, typ, null); }
    static List<Col> headerCols() {
        return Arrays.asList(
            col("UpdateDateTime", ROW, 6), col("FileSize", ZERO, 6), col("ContentOffset", ROW, 6), col("ContentSize", ROW, 6),
            col("TocOffset", ROW, 6), col("TocSize", ROW, 6), col("TocCrc", ZERO, 4), col("HtocOffset", ZERO, 6), col("HtocSize", ZERO, 6),
            col("EtocOffset", ZERO, 6), col("EtocSize", ZERO, 6), col("ItocOffset", ZERO, 6), col("ItocSize", ZERO, 6), col("ItocCrc", ZERO, 4),
            col("GtocOffset", ZERO, 6), col("GtocSize", ZERO, 6), col("GtocCrc", ZERO, 4), col("HgtocOffset", ZERO, 6), col("HgtocSize", ZERO, 6),
            col("EnabledPackedSize", ROW, 6), col("EnabledDataSize", ROW, 6), col("TotalDataSize", ZERO, 6), col("Tocs", ZERO, 4),
            col("Files", ROW, 4), col("Groups", ROW, 4), col("Attrs", ROW, 4), col("TotalFiles", ZERO, 4), col("Directories", ZERO, 4),
            col("Updates", ZERO, 4), col("Version", ROW, 2), col("Revision", ROW, 2), col("Align", ROW, 2), col("Sorted", ROW, 2),
            col("EnableFileName", ROW, 2), col("EID", ZERO, 2), col("CpkMode", ROW, 4), col("Tvers", ROW, 10), col("Comment", ZERO, 10),
            col("Codec", ROW, 4), col("DpkItoc", ROW, 4), col("EnableTocCrc", ROW, 2), col("EnableFileCrc", ROW, 2), col("CrcMode", ROW, 4),
            col("CrcTable", ROW, 11));
    }
    static List<Col> tocCols() {
        return Arrays.asList(new Col("DirName", CONST, 10, ""), col("FileName", ROW, 10), col("FileSize", ROW, 4), col("ExtractSize", ROW, 4),
            col("FileOffset", ROW, 6), col("ID", ROW, 4), new Col("UserString", CONST, 10, "<NULL>"));
    }

    // ------------------------------------------------------------------ reading
    static final class Archive {
        final File file; final List<Member> members = new ArrayList<>(); long base;
        Archive(File f) throws IOException {
            file = f;
            try (RandomAccessFile r = new RandomAccessFile(f, "r")) {
                byte[] head = new byte[16]; r.readFully(head);
                if (!(head[0] == 'C' && head[1] == 'P' && head[2] == 'K' && head[3] == ' ')) throw new IOException("not a CPK");
                long hs = ByteBuffer.wrap(head, 8, 8).order(ByteOrder.LITTLE_ENDIAN).getLong();
                if (hs <= 0 || hs > 1 << 20) throw new IOException("bad CPK header");
                byte[] ht = new byte[(int) hs]; r.readFully(ht);
                Map<String, Object> h = utfTable(ht).get(0);
                long toc = (Long) h.get("TocOffset");
                Object co = h.get("ContentOffset");
                base = Math.min(toc, co == null ? toc : (Long) co);
                r.seek(toc); byte[] th = new byte[16]; r.readFully(th);
                long ts = ByteBuffer.wrap(th, 8, 8).order(ByteOrder.LITTLE_ENDIAN).getLong();
                if (ts <= 0 || ts > 64 << 20) throw new IOException("bad CPK table of contents");
                byte[] tt = new byte[(int) ts]; r.readFully(tt);
                for (Map<String, Object> row : utfTable(tt)) {
                    String dir = (String) row.get("DirName");
                    if (dir != null && dir.length() > 0) throw new IOException("CPK uses folders (not supported)");
                    Member m = new Member(); m.name = (String) row.get("FileName"); m.size = (Long) row.get("FileSize");
                    m.extract = (Long) row.get("ExtractSize"); m.offset = (Long) row.get("FileOffset"); m.id = (Long) row.get("ID");
                    members.add(m);
                }
            }
        }
        Set<String> names() { Set<String> s = new HashSet<>(); for (Member m : members) s.add(m.name); return s; }
    }

    // ------------------------------------------------------------------ merging
    /** Is every wanted name already inside the CPK with the same size? (cheap check: reads only the table of contents) */
    static boolean alreadyHas(File cpk, Map<String, byte[]> add) {
        try {
            Archive a = new Archive(cpk); Map<String, Member> by = new HashMap<>();
            for (Member m : a.members) by.put(m.name, m);
            for (Map.Entry<String, byte[]> e : add.entrySet()) { Member m = by.get(e.getKey()); if (m == null || m.size != e.getValue().length) return false; }
            return true;
        } catch (Exception e) { return false; }
    }

    /** Does the CPK hold exactly the pack's files: every wanted name with the same bytes, and NO other file in our reserved range
     *  (an older or bigger pack's art must be taken out on a switch, so "already inside" alone is not enough). */
    static boolean holdsExactly(File cpk, Map<String, byte[]> add, Pattern ours) {
        try {
            Archive a = new Archive(cpk); Map<String, Member> by = new HashMap<>();
            for (Member m : a.members) { by.put(m.name, m); if (ours != null && ours.matcher(m.name).find() && !add.containsKey(m.name)) return false; }
            try (RandomAccessFile r = new RandomAccessFile(cpk, "r")) {
                for (Map.Entry<String, byte[]> e : add.entrySet()) {
                    Member m = by.get(e.getKey()); if (m == null || m.size != e.getValue().length) return false;
                    byte[] b = new byte[(int) m.size]; r.seek(a.base + m.offset); r.readFully(b);
                    if (!Arrays.equals(b, e.getValue())) return false;
                }
            }
            return true;
        } catch (Exception e) { return false; }
    }

    /** Does the CPK hold any file of ours (a name in our reserved range)? Used when the receipt is gone: such a file is not the game's original. */
    static boolean hasOurs(File cpk, Pattern ours) {
        try { for (Member m : new Archive(cpk).members) if (ours.matcher(m.name).find()) return true; return false; }
        catch (Exception e) { return false; }
    }
    /** The saved copy is a CPK of ours' range check: true when it holds none of our files. */
    static boolean cleanBackup(File bak, Pattern ours) { return bak.isFile() && !hasOurs(bak, ours); }

    /**
     * Writes base CPK + add (names matching dropOld are left out first, so re-applying a newer pack never clashes).
     * Existing members keep raw bytes, sizes and IDs.
     */
    static void merge(File baseCpk, Map<String, byte[]> add, Pattern dropOld, File out) throws IOException {
        Archive a = new Archive(baseCpk);
        final List<String> names = new ArrayList<>();
        final Map<String, Long> ids = new HashMap<>(), extract = new HashMap<>(), sizes = new HashMap<>(), src = new HashMap<>();
        long maxId = -1;
        for (Member m : a.members) {
            if (dropOld != null && dropOld.matcher(m.name).find()) continue;
            if (add.containsKey(m.name)) continue;
            names.add(m.name); ids.put(m.name, m.id); extract.put(m.name, m.extract); sizes.put(m.name, m.size); src.put(m.name, a.base + m.offset);
            maxId = Math.max(maxId, m.id);
        }
        long nid = maxId + 1;
        List<String> fresh = new ArrayList<>(add.keySet()); Collections.sort(fresh);
        for (String n : fresh) { names.add(n); ids.put(n, nid++); extract.put(n, (long) add.get(n).length); sizes.put(n, (long) add.get(n).length); }
        final int alignTo = 8; final long tocOff = 0x800;
        List<Map<String, Object>> probeRows = tocRows(names, sizes, extract, null, ids, tocOff);
        byte[] probe = tocPacket(probeRows);
        long contentOff = alignUp(tocOff + probe.length, 0x800);
        List<String> dataOrder = new ArrayList<>(names);
        Collections.sort(dataOrder, new Comparator<String>() { public int compare(String x, String y) { return Long.compare(ids.get(x), ids.get(y)); } });
        final Map<String, Long> at = new HashMap<>(); long pos = contentOff;
        for (String n : dataOrder) { at.put(n, pos - tocOff); pos = alignUp(pos + sizes.get(n), alignTo); }
        byte[] toc = tocPacket(tocRows(names, sizes, extract, at, ids, tocOff));
        if (toc.length != probe.length) throw new IOException("internal: table of contents size changed");
        long packed = 0, full = 0; for (String n : names) { packed += sizes.get(n); full += extract.get(n); }
        Map<String, Object> hr = new LinkedHashMap<>();
        hr.put("UpdateDateTime", 0L); hr.put("ContentOffset", contentOff); hr.put("ContentSize", pos - contentOff); hr.put("TocOffset", tocOff);
        hr.put("TocSize", (long) toc.length); hr.put("EnabledPackedSize", 2 * full); hr.put("EnabledDataSize", packed + full);
        hr.put("Files", (long) names.size()); hr.put("Groups", 0L); hr.put("Attrs", 0L); hr.put("Version", 7L); hr.put("Revision", 14L);
        hr.put("Align", (long) alignTo); hr.put("Sorted", 0L); hr.put("EnableFileName", 1L); hr.put("CpkMode", 1L);
        hr.put("Tvers", "CPKMC2.49.30, DLL3.24.00"); hr.put("Codec", 0L); hr.put("DpkItoc", 0L); hr.put("EnableTocCrc", 0L);
        hr.put("EnableFileCrc", 0L); hr.put("CrcMode", 0L); hr.put("CrcTable", new byte[0]);
        byte[] h = utfBuild("CpkHeader", headerCols(), Collections.singletonList(hr), true);
        try (RandomAccessFile in = new RandomAccessFile(baseCpk, "r"); OutputStream os = new BufferedOutputStream(new FileOutputStream(out), 1 << 20)) {
            long written = 0;
            byte[] pk = new byte[16]; pk[0] = 'C'; pk[1] = 'P'; pk[2] = 'K'; pk[3] = ' ';
            ByteBuffer.wrap(pk, 8, 8).order(ByteOrder.LITTLE_ENDIAN).putLong(h.length);
            os.write(pk); os.write(h); written += 16 + h.length;
            if (written > tocOff - 6) throw new IOException("CPK header too large");
            written += pad(os, tocOff - 6 - written); os.write("(c)CRI".getBytes(StandardCharsets.US_ASCII)); written += 6;
            os.write(toc); written += toc.length;
            written += pad(os, contentOff - written);
            byte[] buf = new byte[1 << 16];
            for (int k = 0; k < dataOrder.size(); k++) {
                String n = dataOrder.get(k);
                if (written != tocOff + at.get(n)) throw new IOException("internal: layout mismatch");
                if (add.containsKey(n)) { os.write(add.get(n)); }
                else {
                    in.seek(src.get(n)); long left = sizes.get(n);
                    while (left > 0) { int c = in.read(buf, 0, (int) Math.min(buf.length, left)); if (c < 0) throw new EOFException("CPK member cut short"); os.write(buf, 0, c); left -= c; }
                }
                written += sizes.get(n);
                if (k < dataOrder.size() - 1) written += pad(os, alignUp(written, alignTo) - written);
            }
        }
    }

    private static long pad(OutputStream os, long n) throws IOException { for (long i = 0; i < n; i++) os.write(0); return Math.max(0, n); }
    static long alignUp(long n, long a) { return (n + a - 1) / a * a; }

    private static List<Map<String, Object>> tocRows(List<String> names, Map<String, Long> sizes, Map<String, Long> extract, Map<String, Long> at, Map<String, Long> ids, long tocOff) {
        List<Map<String, Object>> rows = new ArrayList<>();
        for (String n : names) {
            Map<String, Object> r = new LinkedHashMap<>();
            r.put("FileName", n); r.put("FileSize", sizes.get(n)); r.put("ExtractSize", extract.get(n));
            r.put("FileOffset", at == null ? 0L : at.get(n)); r.put("ID", ids.get(n));
            rows.add(r);
        }
        return rows;
    }
    private static byte[] tocPacket(List<Map<String, Object>> rows) {
        byte[] t = utfBuild("CpkTocInfo", tocCols(), rows, true);
        ByteBuffer b = ByteBuffer.allocate(16 + t.length).order(ByteOrder.LITTLE_ENDIAN);
        b.put(new byte[]{'T', 'O', 'C', ' '}).putInt(0).putLong(t.length).put(t);
        return b.array();
    }
}
