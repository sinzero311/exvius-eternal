package io.github.sinzero311.ultimate.vision;
import java.io.*; import java.util.*; import java.util.regex.Pattern;
public class T1 { public static void main(String[] a) throws Exception {
  File dir = new File(a[1]); Map<String,byte[]> add = new TreeMap<>();
  for (File f : dir.listFiles()) if (f.isFile()) add.put(f.getName(), java.nio.file.Files.readAllBytes(f.toPath()));
  Cpk.merge(new File(a[0]), add, Pattern.compile("_77\\d{7}\\.(?:png|csv)$"), new File(a[2]));
  System.out.println("merged " + add.size() + " alreadyHas=" + Cpk.alreadyHas(new File(a[2]), add));
  // second pass: merge again from the result (drop old, add again) must be identical
  Cpk.merge(new File(a[2]), add, Pattern.compile("_77\\d{7}\\.(?:png|csv)$"), new File(a[2]+".2"));
  System.out.println("again identical to first: " + java.util.Arrays.equals(java.nio.file.Files.readAllBytes(new File(a[2]).toPath()), java.nio.file.Files.readAllBytes(new File(a[2]+".2").toPath())));
}}