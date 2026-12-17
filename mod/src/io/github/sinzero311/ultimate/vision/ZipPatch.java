package io.github.sinzero311.ultimate.vision;

import java.io.*;
import java.nio.ByteBuffer;
import java.nio.ByteOrder;
import java.nio.channels.FileChannel;
import java.nio.charset.StandardCharsets;
import java.util.*;
import java.util.zip.CRC32;
import java.util.zip.Deflater;

/**
 * Adds or replaces whole files inside a big zip (the game's game-assets.apk) without re-compressing anything else.
 * Everything before the zip's table of contents is copied as is, new files are appended, and a fresh table of contents is written.
 */
final class ZipPatch {
    private ZipPatch() {}

    static void rewrite(File src, File dst, Map<String, byte[]> add) throws IOException {
        try (RandomAccessFile in = new RandomAccessFile(src, "r")) {
            long len = in.length();
            int tail = (int) Math.min(len, 65557);
            byte[] t = new byte[tail]; in.seek(len - tail); in.readFully(t);
            int e = -1;
            for (int i = tail - 22; i >= 0; i--) if (t[i] == 0x50 && t[i + 1] == 0x4b && t[i + 2] == 5 && t[i + 3] == 6) { e = i; break; }
            if (e < 0) throw new IOException("not a zip file");
            ByteBuffer eb = ByteBuffer.wrap(t, e, tail - e).order(ByteOrder.LITTLE_ENDIAN);
            int total = eb.getShort(e + 10) & 0xffff; long cdSize = eb.getInt(e + 12) & 0xffffffffL, cdOff = eb.getInt(e + 16) & 0xffffffffL;
            if (cdOff == 0xffffffffL || total == 0xffff) throw new IOException("zip64 archives are not supported");
            byte[] cd = new byte[(int) cdSize]; in.seek(cdOff); in.readFully(cd);
            ByteBuffer cb = ByteBuffer.wrap(cd).order(ByteOrder.LITTLE_ENDIAN);
            List<byte[]> keep = new ArrayList<>(); int p = 0;
            for (int i = 0; i < total; i++) {
                if (cb.getInt(p) != 0x02014b50) throw new IOException("bad zip directory");
                int n = cb.getShort(p + 28) & 0xffff, m = cb.getShort(p + 30) & 0xffff, k = cb.getShort(p + 32) & 0xffff;
                String name = new String(cd, p + 46, n, StandardCharsets.UTF_8);
                byte[] rec = Arrays.copyOfRange(cd, p, p + 46 + n + m + k);
                if (!add.containsKey(name)) keep.add(rec);
                p += 46 + n + m + k;
            }
            try (FileOutputStream fo = new FileOutputStream(dst); FileChannel out = fo.getChannel(); FileChannel inc = in.getChannel()) {
                long pos = 0;
                while (pos < cdOff) { long c = inc.transferTo(pos, cdOff - pos, out); if (c <= 0) throw new IOException("copy stopped early"); pos += c; }
                long at = cdOff;
                List<byte[]> fresh = new ArrayList<>();
                for (Map.Entry<String, byte[]> en : new TreeMap<>(add).entrySet()) {
                    byte[] name = en.getKey().getBytes(StandardCharsets.UTF_8), data = en.getValue();
                    CRC32 crc = new CRC32(); crc.update(data);
                    byte[] comp = data; int method = 0;
                    if (data.length > 256 && !en.getKey().endsWith(".png") && !en.getKey().endsWith(".jpg")) {
                        Deflater d = new Deflater(6, true); d.setInput(data); d.finish();
                        ByteArrayOutputStream bo = new ByteArrayOutputStream(); byte[] buf = new byte[65536];
                        while (!d.finished()) { int c = d.deflate(buf); bo.write(buf, 0, c); }
                        d.end(); if (bo.size() < data.length) { comp = bo.toByteArray(); method = 8; }
                    }
                    ByteBuffer lh = ByteBuffer.allocate(30 + name.length).order(ByteOrder.LITTLE_ENDIAN);
                    lh.putInt(0x04034b50).putShort((short) 20).putShort((short) 0x0800).putShort((short) method).putShort((short) 0).putShort((short) 0x21)
                      .putInt((int) crc.getValue()).putInt(comp.length).putInt(data.length).putShort((short) name.length).putShort((short) 0).put(name);
                    out.write(ByteBuffer.wrap(lh.array())); out.write(ByteBuffer.wrap(comp));
                    ByteBuffer ch = ByteBuffer.allocate(46 + name.length).order(ByteOrder.LITTLE_ENDIAN);
                    ch.putInt(0x02014b50).putShort((short) 20).putShort((short) 20).putShort((short) 0x0800).putShort((short) method).putShort((short) 0).putShort((short) 0x21)
                      .putInt((int) crc.getValue()).putInt(comp.length).putInt(data.length).putShort((short) name.length).putShort((short) 0).putShort((short) 0)
                      .putShort((short) 0).putShort((short) 0).putInt(0).putInt((int) at).put(name);
                    fresh.add(ch.array());
                    at += lh.capacity() + comp.length;
                }
                long cdStart = at; long newCdSize = 0;
                for (byte[] r : keep) { out.write(ByteBuffer.wrap(r)); newCdSize += r.length; }
                for (byte[] r : fresh) { out.write(ByteBuffer.wrap(r)); newCdSize += r.length; }
                int count = keep.size() + fresh.size();
                if (count >= 0xffff || cdStart + newCdSize >= 0xffffffffL) throw new IOException("zip would need zip64");
                ByteBuffer ee = ByteBuffer.allocate(22).order(ByteOrder.LITTLE_ENDIAN);
                ee.putInt(0x06054b50).putShort((short) 0).putShort((short) 0).putShort((short) count).putShort((short) count)
                  .putInt((int) newCdSize).putInt((int) cdStart).putShort((short) 0);
                out.write(ByteBuffer.wrap(ee.array()));
                fo.getFD().sync();
            }
        }
    }
}
