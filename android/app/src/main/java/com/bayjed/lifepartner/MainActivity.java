package com.bayjed.lifepartner;

import android.app.Activity;
import android.os.Bundle;
import android.os.Handler;
import android.os.Looper;
import android.webkit.WebView;
import android.webkit.WebViewClient;
import android.widget.TextView;
import com.chaquo.python.Python;
import com.chaquo.python.android.AndroidPlatform;
import java.io.*;
import java.util.concurrent.*;

public class MainActivity extends Activity {
    private WebView web;
    private final ExecutorService worker = Executors.newSingleThreadExecutor();

    @Override
    protected void onCreate(Bundle state) {
        super.onCreate(state);

        web = new WebView(this);
        web.setWebViewClient(new WebViewClient());
        web.getSettings().setJavaScriptEnabled(true);
        web.getSettings().setDomStorageEnabled(true);
        setContentView(web);

        worker.execute(() -> {
            try {
                File folder = new File(getFilesDir(), "lifepartner");
                copyFolder("site", folder);

                if (!Python.isStarted()) {
                    Python.start(new AndroidPlatform(getApplicationContext()));
                }

                Python.getInstance()
                    .getModule("main")
                    .callAttr("start_server", folder.getAbsolutePath());

                new Handler(Looper.getMainLooper()).postDelayed(
                    () -> web.loadUrl("http://127.0.0.1:8000"), 1500
                );
            } catch (Exception e) {
                new Handler(Looper.getMainLooper()).post(() -> {
                    TextView message = new TextView(this);
                    message.setText("Life Partner Error: " + e.getMessage());
                    setContentView(message);
                });
            }
        });
    }

    private void copyFolder(String source, File target) throws Exception {
        if (!target.exists()) target.mkdirs();
        String[] names = getAssets().list(source);

        if (names == null || names.length == 0) {
            if (target.exists()) return;
            try (InputStream in = getAssets().open(source);
                 OutputStream out = new FileOutputStream(target)) {
                byte[] buffer = new byte[8192];
                int count;
                while ((count = in.read(buffer)) != -1) out.write(buffer, 0, count);
            }
            return;
        }

        for (String name : names) {
            File child = new File(target, name);
            if (child.exists()) continue;
            copyFolder(source + "/" + name, child);
        }
    }

    @Override
    protected void onDestroy() {
        if (web != null) web.destroy();
        worker.shutdown();
        super.onDestroy();
    }
}
