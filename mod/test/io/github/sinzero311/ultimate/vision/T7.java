package io.github.sinzero311.ultimate.vision;
import java.io.*;
/** Kill simulation driver (one step per process, so the shell script can snapshot the phone folder between steps).
 *  count <files>      : run the loader once, print how many file operations ("ticks") it did
 *  kill <files> <k>   : run the loader and die (as if the game was killed) at the k-th file operation
 *  run <files>        : run the loader normally (the next game start)
 *  remove <files>     : Remove the pack
 *  removekill <files> <k> : Remove, dying at the k-th file operation
 *  removecount <files>: Remove, print how many file operations it did */
public class T7 { public static void main(String[] a) throws Exception {
  VisionLoader.Log log = new VisionLoader.Log(){ public void i(String l){ if (System.getenv("T7_VERBOSE") != null) System.out.println(l);} };
  File files = new File(a[1]); String cmd = a[0];
  try {
    if (cmd.equals("count")) { VisionLoader.killAt = Integer.MAX_VALUE; VisionLoader.Result r = VisionLoader.run(files, log); System.out.println("TICKS " + VisionLoader.ticks + " " + r.steps + " steps " + r.failed + " skipped"); }
    else if (cmd.equals("kill")) { VisionLoader.killAt = Integer.parseInt(a[2]); VisionLoader.Result r = VisionLoader.run(files, log); System.out.println("COMPLETED (no kill reached) " + r.steps + " steps " + r.failed + " skipped"); }
    else if (cmd.equals("run")) { VisionLoader.Result r = VisionLoader.run(files, log); System.out.println("RESULT " + r.steps + " steps " + r.failed + " skipped changed=" + r.anyChange + " " + r.notes); }
    else if (cmd.equals("remove")) System.out.println(VisionLoader.remove(files, log));
    else if (cmd.equals("removecount")) { VisionLoader.killAt = Integer.MAX_VALUE; System.out.println(VisionLoader.remove(files, log)); System.out.println("TICKS " + VisionLoader.ticks); }
    else if (cmd.equals("removekill")) { VisionLoader.killAt = Integer.parseInt(a[2]); System.out.println(VisionLoader.remove(files, log)); System.out.println("COMPLETED"); }
  } catch (VisionLoader.Killed k) { System.out.println("KILLED at tick " + VisionLoader.ticks); }
}}
