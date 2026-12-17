package io.github.sinzero311.ultimate.vision;
import java.io.*;
public class T2 { public static void main(String[] a) throws Exception {
  VisionLoader.Log log = new VisionLoader.Log(){ public void i(String l){ System.out.println(l);} };
  VisionLoader.Result r = VisionLoader.run(new File(a[0]), log);
  System.out.println("RESULT: " + r.summary() + " changed=" + r.anyChange + " steps=" + r.steps + " failed=" + r.failed + " " + r.notes);
}}