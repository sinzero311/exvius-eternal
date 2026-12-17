package io.github.sinzero311.ultimate.vision;
import java.io.*;
public class T3 { public static void main(String[] a) throws Exception {
  VisionLoader.Log log = new VisionLoader.Log(){ public void i(String l){ if (!l.startsWith("     ")) System.out.println(l);} };
  if (a[1].equals("inspect")) { System.out.println(VisionLoader.inspect(new File(a[0]))); return; }
  if (a[1].equals("remove")) { System.out.println(VisionLoader.remove(new File(a[0]), log)); return; }
}}