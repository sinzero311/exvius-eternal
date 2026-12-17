// Vision Maker for Android (sinzero311, personal use). Shows the maker page from the APK at https://vm.local/ and lets the page's
// JavaScript (android-boot.js + the shared core) do the work. This side only reads APK files, picks a newer Vision Pack, and saves
// "Vision Pack.zip" into the phone's Download folder, renaming an older one instead of deleting it.
package io.github.sinzero311.visionmaker;

import android.app.Activity;
import android.content.ContentResolver;
import android.content.ContentValues;
import android.content.Intent;
import android.database.Cursor;
import android.net.Uri;
import android.os.Build;
import android.os.Bundle;
import android.os.Environment;
import android.provider.MediaStore;
import android.util.Base64;
import android.util.Log;
import android.view.View;
import android.view.WindowManager;
import android.webkit.JavascriptInterface;
import android.webkit.ValueCallback;
import android.webkit.WebChromeClient;
import android.webkit.WebResourceRequest;
import android.webkit.WebResourceResponse;
import android.webkit.WebSettings;
import android.webkit.WebView;
import android.webkit.WebViewClient;
import android.widget.Toast;

import org.json.JSONObject;

import java.io.ByteArrayInputStream;
import java.io.File;
import java.io.FileOutputStream;
import java.io.InputStream;
import java.io.OutputStream;
import java.util.HashMap;
import java.util.Map;

public class MainActivity extends Activity {
    static final String TAG = "VisionMaker", HOST = "vm.local";
    static final int REQ_PAGE_FILE = 41, REQ_BASE_FILE = 42;
    WebView web;
    ValueCallback<Uri[]> pageFiles;
    volatile boolean pickedReady = false;
    Uri lastSaved = null;

    @Override protected void onCreate(Bundle b) {
        super.onCreate(b);
        getWindow().addFlags(WindowManager.LayoutParams.FLAG_KEEP_SCREEN_ON);
        if ((getApplicationInfo().flags & android.content.pm.ApplicationInfo.FLAG_DEBUGGABLE) != 0) WebView.setWebContentsDebuggingEnabled(true);   // only in a debuggable test build
        web = new WebView(this);
        WebSettings s = web.getSettings();
        s.setJavaScriptEnabled(true); s.setDomStorageEnabled(true); s.setDatabaseEnabled(true);
        s.setAllowFileAccess(false); s.setAllowContentAccess(true); s.setMediaPlaybackRequiresUserGesture(false);
        s.setSupportZoom(false); s.setBuiltInZoomControls(false); s.setTextZoom(100);
        web.setBackgroundColor(0xFF050A18);
        web.setLayerType(View.LAYER_TYPE_SOFTWARE, null);   // software drawing: the emulator has no working GPU path
        web.addJavascriptInterface(new Bridge(), "VMNative");
        web.setWebViewClient(new WebViewClient() {
            @Override public WebResourceResponse shouldInterceptRequest(WebView v, WebResourceRequest r) { return serve(r.getUrl()); }
            @Override public boolean shouldOverrideUrlLoading(WebView v, WebResourceRequest r) { return !HOST.equals(r.getUrl().getHost()); }
        });
        web.setWebChromeClient(new WebChromeClient() {
            @Override public boolean onShowFileChooser(WebView v, ValueCallback<Uri[]> cb, FileChooserParams p) {
                if (pageFiles != null) pageFiles.onReceiveValue(null);
                pageFiles = cb;
                Intent i = new Intent(Intent.ACTION_OPEN_DOCUMENT).addCategory(Intent.CATEGORY_OPENABLE).setType("*/*");
                String[] acc = p.getAcceptTypes();
                if (acc != null && acc.length == 1 && acc[0].startsWith("image/")) i.setType("image/*");
                i.putExtra(Intent.EXTRA_ALLOW_MULTIPLE, p.getMode() == FileChooserParams.MODE_OPEN_MULTIPLE);
                try { startActivityForResult(i, REQ_PAGE_FILE); } catch (Exception e) { pageFiles = null; cb.onReceiveValue(null); return false; }
                return true;
            }
            @Override public boolean onConsoleMessage(android.webkit.ConsoleMessage m) { Log.i(TAG, "console " + m.message() + " (" + m.sourceId() + ":" + m.lineNumber() + ")"); return true; }
        });
        setContentView(web);
        String tu = null; try { tu = new java.io.BufferedReader(new java.io.FileReader(new java.io.File(getFilesDir(), "vm_test_url"))).readLine(); } catch (Exception e) {}
        web.loadUrl(tu != null ? tu : "https://" + HOST + "/index.html");   // vm_test_url: emulator tests only
    }

    static String mime(String p) {
        String e = p.substring(p.lastIndexOf('.') + 1).toLowerCase();
        switch (e) {
            case "html": return "text/html"; case "js": case "mjs": return "text/javascript"; case "css": return "text/css";
            case "json": return "application/json"; case "png": return "image/png"; case "jpg": return "image/jpeg"; case "otf": return "font/otf";
            case "ogg": return "audio/ogg"; case "csv": return "text/csv"; case "svg": return "image/svg+xml"; case "zip": case "gz": return "application/octet-stream";
            default: return "application/octet-stream";
        }
    }

    WebResourceResponse serve(Uri u) {
        if (!HOST.equals(u.getHost())) return null;
        String p = u.getPath() == null ? "/" : u.getPath();
        if (p.equals("/") || p.isEmpty()) p = "/index.html";
        if (p.contains("..")) return notFound();
        if (p.equals("/picked.zip")) {   // the newer Vision Pack the user picked (kept in the app cache)
            File f = new File(getCacheDir(), "picked.zip");
            if (!f.exists()) return notFound();
            try { return new WebResourceResponse("application/zip", null, new java.io.FileInputStream(f)); } catch (Exception e) { return notFound(); }
        }
        String asset;
        if (p.startsWith("/art/item/")) {   // same mapping as the Windows app
            String[] k = p.split("/");
            if (k.length == 5) asset = "web/art/items/" + k[3] + "_" + k[4]; else return notFound();
        } else if (p.startsWith("/core/") || p.startsWith("/data/") || p.startsWith("/base/")) asset = p.substring(1);
        else asset = "web" + p;
        try {
            InputStream in = getAssets().open(asset);
            Map<String, String> h = new HashMap<>(); h.put("Cache-Control", "no-store");
            String m = mime(asset);
            return new WebResourceResponse(m, m.startsWith("text/") || m.endsWith("json") || m.endsWith("javascript") ? "utf-8" : null, 200, "OK", h, in);
        } catch (Exception e) { return notFound(); }
    }
    WebResourceResponse notFound() { return new WebResourceResponse("text/plain", "utf-8", 404, "Not Found", null, new ByteArrayInputStream(new byte[0])); }

    @Override protected void onActivityResult(int req, int res, Intent data) {
        if (req == REQ_PAGE_FILE) {
            Uri[] out = null;
            if (res == RESULT_OK && data != null) {
                if (data.getClipData() != null) { int n = data.getClipData().getItemCount(); out = new Uri[n]; for (int i = 0; i < n; i++) out[i] = data.getClipData().getItemAt(i).getUri(); }
                else if (data.getData() != null) out = new Uri[]{ data.getData() };
            }
            if (pageFiles != null) { pageFiles.onReceiveValue(out); pageFiles = null; }
            return;
        }
        if (req == REQ_BASE_FILE) {
            File f = new File(getCacheDir(), "picked.zip");
            boolean ok = false;
            if (res == RESULT_OK && data != null && data.getData() != null) {
                try (InputStream in = getContentResolver().openInputStream(data.getData()); OutputStream os = new FileOutputStream(f)) {
                    byte[] buf = new byte[65536]; int n; while ((n = in.read(buf)) > 0) os.write(buf, 0, n); ok = true;
                } catch (Exception e) { Log.e(TAG, "pick read failed", e); }
            }
            if (!ok) f.delete();
            pickedReady = true;
            web.evaluateJavascript("window.VMPickDone && window.VMPickDone()", null);
            return;
        }
        super.onActivityResult(req, res, data);
    }
    static String unquote(String v) { try { return new org.json.JSONTokener(v).nextValue().toString(); } catch (Exception e) { return v; } }

    @Override public void onBackPressed() { web.evaluateJavascript("document.querySelector('[data-act=back]') ? (document.querySelector('[data-act=back]').click(), 'ok') : 'none'", v -> { if (v != null && v.contains("none")) MainActivity.super.onBackPressed(); }); }

    class Bridge {
        @JavascriptInterface public void log(String s) { Log.i(TAG, s); }
        @JavascriptInterface public void pickBase() {
            pickedReady = false;
            runOnUiThread(() -> {
                Intent i = new Intent(Intent.ACTION_OPEN_DOCUMENT).addCategory(Intent.CATEGORY_OPENABLE).setType("*/*");
                try { startActivityForResult(i, REQ_BASE_FILE); } catch (Exception e) { pickedReady = true; web.evaluateJavascript("window.VMPickDone && window.VMPickDone()", null); }
            });
        }
        @JavascriptInterface public boolean pickedReady() { return pickedReady; }
        @JavascriptInterface public boolean pickedExists() { return new File(getCacheDir(), "picked.zip").exists(); }
        @JavascriptInterface public String savePack() {
            try { JSONObject o = saveToDownload(); return o.toString(); }
            catch (Exception e) { Log.e(TAG, "save failed", e); try { return new JSONObject().put("ok", false).put("error", String.valueOf(e.getMessage())).toString(); } catch (Exception x) { return "{\"ok\":false}"; } }
        }
        @JavascriptInterface public void showSaved() {
            runOnUiThread(() -> Toast.makeText(MainActivity.this, "Saved in the Download folder: Vision Pack.zip", Toast.LENGTH_LONG).show());
        }
    }

    // read the finished pack from the page in pieces
    byte[] readKey(String key) throws Exception {
        long size = Long.parseLong(js("window.VMFile.size('" + key + "')"));
        if (size < 0) throw new Exception("no pack");
        java.io.ByteArrayOutputStream bo = new java.io.ByteArrayOutputStream((int) size);
        int step = 3 * 1024 * 1024;
        for (long off = 0; off < size; off += step) {
            String b64 = js("window.VMFile.chunk('" + key + "'," + off + "," + step + ")");
            byte[] part = Base64.decode(b64, Base64.DEFAULT); bo.write(part);
        }
        return bo.toByteArray();
    }
    String js(String code) throws Exception {
        final Object[] r = new Object[1];
        final java.util.concurrent.CountDownLatch l = new java.util.concurrent.CountDownLatch(1);
        runOnUiThread(() -> web.evaluateJavascript(code, v -> { r[0] = v; l.countDown(); }));
        l.await();
        String v = String.valueOf(r[0]);
        if (v.startsWith("\"")) v = unquote(v);
        return v;
    }

    static String stamp() { java.text.SimpleDateFormat f = new java.text.SimpleDateFormat("yyyy-MM-dd HH-mm-ss", java.util.Locale.US); return f.format(new java.util.Date()); }

    JSONObject saveToDownload() throws Exception {
        if (Build.VERSION.SDK_INT < 29 && checkSelfPermission(android.Manifest.permission.WRITE_EXTERNAL_STORAGE) != android.content.pm.PackageManager.PERMISSION_GRANTED) {
            runOnUiThread(() -> requestPermissions(new String[]{ android.Manifest.permission.WRITE_EXTERNAL_STORAGE }, 43));
            for (int i = 0; i < 120 && checkSelfPermission(android.Manifest.permission.WRITE_EXTERNAL_STORAGE) != android.content.pm.PackageManager.PERMISSION_GRANTED; i++) Thread.sleep(500);
            if (checkSelfPermission(android.Manifest.permission.WRITE_EXTERNAL_STORAGE) != android.content.pm.PackageManager.PERMISSION_GRANTED) throw new Exception("Vision Maker needs permission to save into the Download folder.");
        }
        byte[] zip = readKey("lastSaved");
        JSONObject o = new JSONObject(); String renamed = null;
        if (Build.VERSION.SDK_INT >= 29) {
            ContentResolver cr = getContentResolver();
            Uri coll = MediaStore.Downloads.getContentUri(MediaStore.VOLUME_EXTERNAL_PRIMARY);
            // older Vision Pack.zip -> renamed "Vision Pack (before <time>).zip", never deleted
            try (Cursor c = cr.query(coll, new String[]{ MediaStore.Downloads._ID, MediaStore.Downloads.DISPLAY_NAME },
                    MediaStore.Downloads.DISPLAY_NAME + "=? AND " + MediaStore.Downloads.RELATIVE_PATH + " LIKE 'Download%'", new String[]{ "Vision Pack.zip" }, null)) {
                while (c != null && c.moveToNext()) {
                    Uri old = Uri.withAppendedPath(coll, String.valueOf(c.getLong(0)));
                    String nn = "Vision Pack (before " + stamp() + ").zip";
                    ContentValues cv = new ContentValues(); cv.put(MediaStore.Downloads.DISPLAY_NAME, nn);
                    cr.update(old, cv, null, null); renamed = nn;
                }
            }
            ContentValues cv = new ContentValues();
            cv.put(MediaStore.Downloads.DISPLAY_NAME, "Vision Pack.zip"); cv.put(MediaStore.Downloads.MIME_TYPE, "application/zip");
            cv.put(MediaStore.Downloads.RELATIVE_PATH, Environment.DIRECTORY_DOWNLOADS); cv.put(MediaStore.Downloads.IS_PENDING, 1);
            Uri nu = cr.insert(coll, cv);
            if (nu == null) throw new Exception("The Download folder could not be written.");
            try (OutputStream os = cr.openOutputStream(nu)) { os.write(zip); }
            ContentValues done = new ContentValues(); done.put(MediaStore.Downloads.IS_PENDING, 0); cr.update(nu, done, null, null);
            lastSaved = nu;
        } else {
            File dir = Environment.getExternalStoragePublicDirectory(Environment.DIRECTORY_DOWNLOADS); dir.mkdirs();
            File dst = new File(dir, "Vision Pack.zip");
            if (dst.exists()) { File nn = new File(dir, "Vision Pack (before " + stamp() + ").zip"); if (!dst.renameTo(nn)) throw new Exception("The older Vision Pack.zip could not be renamed."); renamed = nn.getName(); }
            try (OutputStream os = new FileOutputStream(dst)) { os.write(zip); }
            lastSaved = Uri.fromFile(dst);
        }
        o.put("ok", true); o.put("path", "Download/Vision Pack.zip"); o.put("folder", "Download"); if (renamed != null) o.put("renamed", renamed);
        Log.i(TAG, "saved Download/Vision Pack.zip " + zip.length + " bytes" + (renamed != null ? ", older renamed to " + renamed : ""));
        return o;
    }
}
