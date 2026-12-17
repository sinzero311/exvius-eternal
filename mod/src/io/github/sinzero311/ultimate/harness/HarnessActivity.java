package io.github.sinzero311.ultimate.harness;

import android.app.Activity;
import android.graphics.*;
import android.os.Bundle;
import android.view.*;
import android.widget.FrameLayout;
import io.github.sinzero311.ultimate.*;

/** Test-only screen that stands in for the game so the overlay can be photographed on a PC emulator. Not shipped. */
public class HarnessActivity extends Activity {
    @Override protected void onCreate(Bundle b) {
        super.onCreate(b);
        View bg = new View(this) {
            Paint p = new Paint();
            @Override protected void onDraw(Canvas c) {
                p.setShader(new LinearGradient(0, 0, 0, getHeight(), 0xFF3A6EA5, 0xFF16203A, Shader.TileMode.CLAMP));
                c.drawRect(0, 0, getWidth(), getHeight(), p);
                p.setShader(null); p.setColor(0x22FFFFFF);
                for (int i = 0; i < 6; i++) c.drawRoundRect(40, 300 + i * 190, getWidth() - 40, 440 + i * 190, 24, 24, p);
            }
        };
        setContentView(bg);
    }
    @Override protected void onResume() {
        super.onResume();
        Overlay.testScene = getIntent().getStringExtra("scene");   // screenshot test only
        Overlay.attach(this);
        final String mode = getIntent().getStringExtra("mode");
        if ("selftest".equals(mode)) new Thread(new Runnable() { public void run() {
            try {
                java.lang.reflect.Field f = Class.forName("sun.misc.Unsafe").getDeclaredField("theUnsafe"); f.setAccessible(true);
                Object u = f.get(null); Class<?> c = u.getClass();
                long a = (Long) c.getMethod("allocateMemory", long.class).invoke(u, 64L);
                c.getMethod("putLong", long.class, long.class).invoke(u, a, 0x1234L);
                c.getMethod("putFloat", long.class, float.class).invoke(u, a + 8, 2.5f);
                long l = (Long) c.getMethod("getLong", long.class).invoke(u, a);
                float fl = (Float) c.getMethod("getFloat", long.class).invoke(u, a + 8);
                android.util.Log.i("UltSelfTest", "unsafe long=" + Long.toHexString(l) + " float=" + fl);
                String r = CurrencyPatch.apply(HarnessActivity.this, getIntent().getBooleanExtra("whale", false));
                android.util.Log.i("UltSelfTest", "patch result=" + r);
            } catch (Throwable t) { android.util.Log.e("UltSelfTest", "fail " + t, t); }
        }}).start();
        if ("panel".equals(mode)) getWindow().getDecorView().postDelayed(new Runnable() { public void run() { Overlay.openPanel(HarnessActivity.this); } }, 300);
    }
}
