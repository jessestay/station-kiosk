package app.stationkiosk;

import android.app.Activity;
import android.content.BroadcastReceiver;
import android.content.Context;
import android.content.Intent;
import android.content.IntentFilter;
import android.content.SharedPreferences;
import android.net.ConnectivityManager;
import android.net.NetworkInfo;
import android.Manifest;
import android.content.pm.PackageManager;
import android.media.AudioFormat;
import android.media.AudioRecord;
import android.media.MediaRecorder;
import android.os.BatteryManager;
import android.os.Build;
import android.os.Bundle;
import android.os.Handler;
import android.os.Looper;
import android.os.PowerManager;
import android.view.View;
import android.view.WindowManager;
import android.webkit.WebChromeClient;
import android.webkit.WebResourceError;
import android.webkit.WebResourceRequest;
import android.webkit.WebSettings;
import android.webkit.WebView;
import android.webkit.WebViewClient;
import android.widget.Toast;

import java.io.BufferedReader;
import java.io.InputStreamReader;
import java.io.OutputStream;
import java.net.HttpURLConnection;
import java.net.URL;
import java.util.concurrent.atomic.AtomicBoolean;

/**
 * StationKiosk: one fullscreen WebView, nothing else on screen.
 *
 * - Loads a configurable start URL (default: the station dashboard).
 * - Keeps the screen on while powered.
 * - Reloads automatically with capped exponential backoff when a load
 *   fails, and immediately when connectivity returns.
 * - Reports battery level + charging state to the dashboard server,
 *   which relays it to the home-automation hub (no hub credential is
 *   ever stored on the tablet).
 * - Serves a tiny LAN HTTP control endpoint (reload / load URL / status)
 *   on port 18080 for station automations.
 * - Defends its own foreground (US-HA-36): eligible as the device's
 *   home app, and a lightweight guard loop brings the face back when
 *   another package covers it past a short grace period.
 */
public class MainActivity extends Activity {

    public static final String PREFS = "stationkiosk";
    public static final String KEY_URL = "start_url";
    public static final String KEY_STATION = "station";
    public static final String KEY_REPORT_BASE = "report_base";
    public static final String KEY_SKIN = "skin";
    public static final String KEY_WAKE_NAMES = "wake_names";
    public static final String KEY_REASSERT_COUNT = "reassert_count";
    public static final String KEY_LAST_REASSERT_MS = "last_reassert_ms";
    static final long GUARD_INTERVAL_MS = 10000;
    static final long GUARD_GRACE_MS = 15000;
    public static final String DEFAULT_WAKE_NAMES = "Jarvis,Computer";
    public static final String DEFAULT_URL = "http://dashboard-server.local:8099/?room=living";
    public static final String DEFAULT_STATION = "living";
    public static final String DEFAULT_REPORT_BASE = "http://dashboard-server.local:8099";
    public static final String DEFAULT_SKIN = "google";
    public static final int CONTROL_PORT = 18080;

    private WebView web;
    private Handler ui;
    private PowerManager.WakeLock wakeLock;
    private final AtomicBoolean pageOk = new AtomicBoolean(false);
    private volatile long backoffMs = 5000;
    private volatile boolean reloadPending = false;
    private ControlServer controlServer;

    private final Runnable reloadRunnable = new Runnable() {
        @Override public void run() {
            reloadPending = false;
            if (web != null) {
                web.reload();
            }
        }
    };

    private final BroadcastReceiver netReceiver = new BroadcastReceiver() {
        @Override public void onReceive(Context ctx, Intent intent) {
            if (isOnline() && !pageOk.get()) {
                backoffMs = 5000;
                scheduleReload(500);
            }
        }
    };

    private final Runnable batteryLoop = new Runnable() {
        @Override public void run() {
            reportBattery();
            ui.postDelayed(this, 60000);
        }
    };

    private final Runnable guardLoop = new Runnable() {
        @Override public void run() {
            guardCheck();
            ui.postDelayed(this, GUARD_INTERVAL_MS);
        }
    };

    @Override
    protected void onCreate(Bundle savedInstanceState) {
        super.onCreate(savedInstanceState);

        SharedPreferences p = getSharedPreferences(PREFS, MODE_PRIVATE);
        // Provisioning hook: `am start -e url <u> -e station <s> -e report_base <b>`
        Intent launch = getIntent();
        if (launch != null) {
            SharedPreferences.Editor e = p.edit();
            boolean changed = false;
            if (launch.hasExtra("url")) { e.putString(KEY_URL, launch.getStringExtra("url")); changed = true; }
            if (launch.hasExtra("station")) { e.putString(KEY_STATION, launch.getStringExtra("station")); changed = true; }
            if (launch.hasExtra("report_base")) { e.putString(KEY_REPORT_BASE, launch.getStringExtra("report_base")); changed = true; }
            if (launch.hasExtra("skin")) { e.putString(KEY_SKIN, launch.getStringExtra("skin")); changed = true; }
            if (launch.hasExtra("wake_names")) { e.putString(KEY_WAKE_NAMES, launch.getStringExtra("wake_names")); changed = true; }
            if (changed) e.apply();
        }

        getWindow().addFlags(WindowManager.LayoutParams.FLAG_KEEP_SCREEN_ON
                | WindowManager.LayoutParams.FLAG_DISMISS_KEYGUARD
                | WindowManager.LayoutParams.FLAG_SHOW_WHEN_LOCKED
                | WindowManager.LayoutParams.FLAG_TURN_SCREEN_ON);
        enterImmersive();

        ui = new Handler(Looper.getMainLooper());

        web = new WebView(this);
        WebSettings s = web.getSettings();
        s.setJavaScriptEnabled(true);
        s.setDomStorageEnabled(true);
        s.setMediaPlaybackRequiresUserGesture(false);
        s.setCacheMode(WebSettings.LOAD_DEFAULT);
        web.setWebChromeClient(new WebChromeClient());
        web.setWebViewClient(new WebViewClient() {
            @Override public void onPageFinished(WebView view, String url) {
                pageOk.set(true);
                backoffMs = 5000;
            }
            @Override public void onReceivedError(WebView view, WebResourceRequest request,
                                                  WebResourceError error) {
                if (request == null || request.isForMainFrame()) {
                    pageFailed();
                }
            }
            @SuppressWarnings("deprecation")
            @Override public void onReceivedError(WebView view, int errorCode,
                                                  String description, String failingUrl) {
                if (Build.VERSION.SDK_INT < 23) {
                    pageFailed();
                }
            }
        });
        setContentView(web);
        web.loadUrl(effectiveUrl());

        PowerManager pm = (PowerManager) getSystemService(POWER_SERVICE);
        if (pm != null) {
            wakeLock = pm.newWakeLock(PowerManager.SCREEN_BRIGHT_WAKE_LOCK
                    | PowerManager.ACQUIRE_CAUSES_WAKEUP, "StationKiosk:main");
            wakeLock.setReferenceCounted(false);
        }

        IntentFilter f = new IntentFilter(ConnectivityManager.CONNECTIVITY_ACTION);
        registerReceiver(netReceiver, f);

        controlServer = new ControlServer(this);
        controlServer.start();

        startVoice();

        ui.post(batteryLoop);
        ui.postDelayed(guardLoop, GUARD_INTERVAL_MS);
    }

    @Override
    protected void onResume() {
        super.onResume();
        ForegroundState.mainResumed = true;
        ForegroundState.mainPausedAtMs = 0;
        enterImmersive();
        if (wakeLock != null && !wakeLock.isHeld()) {
            wakeLock.acquire();
        }
        if (web != null) web.onResume();
    }

    @Override
    protected void onPause() {
        ForegroundState.mainResumed = false;
        ForegroundState.mainPausedAtMs = System.currentTimeMillis();
        if (web != null) web.onPause();
        super.onPause();
    }

    @Override
    protected void onDestroy() {
        voiceRunning = false;
        if (ui != null) ui.removeCallbacks(guardLoop);
        try { unregisterReceiver(netReceiver); } catch (Exception ignored) { }
        if (controlServer != null) controlServer.stop();
        if (wakeLock != null && wakeLock.isHeld()) wakeLock.release();
        if (web != null) web.destroy();
        super.onDestroy();
    }

    @Override
    public void onWindowFocusChanged(boolean hasFocus) {
        super.onWindowFocusChanged(hasFocus);
        if (hasFocus) enterImmersive();
    }

    @Override
    public void onBackPressed() {
        // Kiosk: back does nothing.
    }

    private void enterImmersive() {
        View decor = getWindow().getDecorView();
        int flags = View.SYSTEM_UI_FLAG_LAYOUT_STABLE
                | View.SYSTEM_UI_FLAG_LAYOUT_HIDE_NAVIGATION
                | View.SYSTEM_UI_FLAG_LAYOUT_FULLSCREEN
                | View.SYSTEM_UI_FLAG_HIDE_NAVIGATION
                | View.SYSTEM_UI_FLAG_FULLSCREEN;
        if (Build.VERSION.SDK_INT >= 19) {
            flags |= View.SYSTEM_UI_FLAG_IMMERSIVE_STICKY;
        }
        decor.setSystemUiVisibility(flags);
    }

    public String startUrl() {
        return getSharedPreferences(PREFS, MODE_PRIVATE)
                .getString(KEY_URL, DEFAULT_URL);
    }

    public String station() {
        return getSharedPreferences(PREFS, MODE_PRIVATE)
                .getString(KEY_STATION, DEFAULT_STATION);
    }

    public String reportBase() {
        return getSharedPreferences(PREFS, MODE_PRIVATE)
                .getString(KEY_REPORT_BASE, DEFAULT_REPORT_BASE);
    }

    public String skin() {
        return getSharedPreferences(PREFS, MODE_PRIVATE)
                .getString(KEY_SKIN, DEFAULT_SKIN);
    }

    /** The Computer voice interface's wake names, as configured: a
     *  comma-separated list in one preference. Names are data - the
     *  relay detects exactly this list (US-HA-32). */
    public String wakeNames() {
        return getSharedPreferences(PREFS, MODE_PRIVATE)
                .getString(KEY_WAKE_NAMES, DEFAULT_WAKE_NAMES);
    }

    // --- Computer voice interface (US-HA-33) -------------------------
    // The microphone is captured natively (the old WebView cannot be
    // trusted with mic access) and streamed in ~1-second PCM segments
    // to the house relay, which does wake detection, transcription,
    // the assistant call, and synthesis. No assistant credential or
    // endpoint exists on the tablet - segments go only to reportBase,
    // the same relay that already proxies the hub API.
    private volatile String voiceState = "starting";
    private volatile boolean voiceRunning = false;
    private Thread voiceThread;

    private void startVoice() {
        if (Build.VERSION.SDK_INT >= 23
                && checkSelfPermission(Manifest.permission.RECORD_AUDIO)
                        != PackageManager.PERMISSION_GRANTED) {
            voiceState = "unavailable";
            requestPermissions(new String[]{Manifest.permission.RECORD_AUDIO}, 41);
            return;
        }
        startVoiceCapture();
    }

    @Override
    public void onRequestPermissionsResult(int requestCode, String[] permissions,
                                           int[] grantResults) {
        super.onRequestPermissionsResult(requestCode, permissions, grantResults);
        if (requestCode == 41) {
            if (grantResults.length > 0
                    && grantResults[0] == PackageManager.PERMISSION_GRANTED) {
                startVoiceCapture();
            } else {
                // Denied: the station face keeps working; voice simply
                // reports itself unavailable (US-HA-33 criterion 7).
                voiceState = "unavailable";
            }
        }
    }

    private void startVoiceCapture() {
        if (voiceRunning) return;
        voiceRunning = true;
        voiceState = "listening";
        voiceThread = new Thread(new Runnable() {
            @Override public void run() {
                int rate = 16000;
                int minBuf = AudioRecord.getMinBufferSize(rate,
                        AudioFormat.CHANNEL_IN_MONO,
                        AudioFormat.ENCODING_PCM_16BIT);
                int segBytes = rate * 2; // 1 second of PCM16 mono
                int bufSize = Math.max(minBuf, segBytes);
                AudioRecord rec = null;
                try {
                    rec = new AudioRecord(MediaRecorder.AudioSource.MIC, rate,
                            AudioFormat.CHANNEL_IN_MONO,
                            AudioFormat.ENCODING_PCM_16BIT, bufSize);
                    if (rec.getState() != AudioRecord.STATE_INITIALIZED) {
                        voiceState = "unavailable";
                        return;
                    }
                    rec.startRecording();
                    byte[] buf = new byte[segBytes];
                    while (voiceRunning) {
                        int filled = 0;
                        while (filled < segBytes) {
                            int n = rec.read(buf, filled, segBytes - filled);
                            if (n <= 0) break;
                            filled += n;
                        }
                        if (filled > 0) {
                            postSegment(buf, filled);
                        }
                    }
                } catch (Exception e) {
                    voiceState = "unavailable";
                } finally {
                    if (rec != null) {
                        try { rec.stop(); } catch (Exception ignored) { }
                        rec.release();
                    }
                }
            }
        }, "voice-capture");
        voiceThread.start();
    }

    private void postSegment(byte[] buf, int len) {
        HttpURLConnection c = null;
        try {
            String url = reportBase() + "/voice/audio?station="
                    + java.net.URLEncoder.encode(station(), "UTF-8");
            c = (HttpURLConnection) new URL(url).openConnection();
            c.setRequestMethod("POST");
            c.setConnectTimeout(5000);
            c.setReadTimeout(5000);
            c.setDoOutput(true);
            c.setRequestProperty("Content-Type", "application/octet-stream");
            c.setRequestProperty("X-Wake-Names", wakeNames());
            OutputStream os = c.getOutputStream();
            os.write(buf, 0, len);
            os.close();
            int code = c.getResponseCode();
            BufferedReader br = new BufferedReader(new InputStreamReader(
                    code >= 400 ? c.getErrorStream() : c.getInputStream()));
            while (br.readLine() != null) { /* drain */ }
            br.close();
        } catch (Exception ignored) {
            // Relay unreachable: drop the segment, keep capturing.
        } finally {
            if (c != null) c.disconnect();
        }
    }

    /**
     * The URL actually loaded: the configured start URL with the skin
     * setting applied as its skin parameter. Any skin parameter already
     * in the start URL is replaced, so exactly one is present.
     */
    public String effectiveUrl() {
        String u = startUrl();
        u = u.replaceAll("([?&])skin=[^&]*&?", "$1");
        u = u.replaceAll("[?&]$", "");
        String sep = u.contains("?") ? "&" : "?";
        return u + sep + "skin=" + skin();
    }

    /** Called from the control server (background thread). */
    public void remoteReload() {
        ui.post(new Runnable() {
            @Override public void run() {
                if (web != null) {
                    pageOk.set(false);
                    web.reload();
                }
            }
        });
    }

    /** Called from the control server (background thread). */
    public void remoteLoad(final String url) {
        if (url == null || url.length() == 0) return;
        getSharedPreferences(PREFS, MODE_PRIVATE).edit().putString(KEY_URL, url).apply();
        ui.post(new Runnable() {
            @Override public void run() {
                if (web != null) web.loadUrl(effectiveUrl());
            }
        });
    }

    public String statusJson() {
        return "{\"station\":\"" + station() + "\",\"url\":\"" + effectiveUrl()
                + "\",\"skin\":\"" + skin()
                + "\",\"wake_names\":\"" + wakeNames()
                + "\",\"voice\":\"" + voiceState
                + "\",\"page_ok\":" + pageOk.get()
                + ",\"reassert_count\":" + reassertCount()
                + ",\"last_reassert_ms\":" + lastReassertMs() + "}";
    }

    // --- Foreground guard (US-HA-36) -------------------------------
    // The face defends itself: if another package's activity covers
    // MainActivity for longer than the grace period, the guard brings
    // MainActivity back to the front. The only inputs are this app's
    // own lifecycle state (ForegroundState) -- no usage-stats
    // permission, no polling of other packages. The app's own
    // settings screen is exempt: while it is the resumed activity the
    // guard stands down, so the operator is never fought.

    private void guardCheck() {
        if (ForegroundState.mainResumed || ForegroundState.settingsResumed) return;
        long pausedAt = ForegroundState.mainPausedAtMs;
        if (pausedAt == 0) return;
        if (System.currentTimeMillis() - pausedAt < GUARD_GRACE_MS) return;
        reassertForeground();
    }

    private void reassertForeground() {
        long now = System.currentTimeMillis();
        // Restart the grace clock first: a cover that cannot be
        // displaced is retried at most once per grace period, never
        // in a spin.
        ForegroundState.mainPausedAtMs = now;
        SharedPreferences p = getSharedPreferences(PREFS, MODE_PRIVATE);
        int count = p.getInt(KEY_REASSERT_COUNT, 0) + 1;
        p.edit().putInt(KEY_REASSERT_COUNT, count)
                .putLong(KEY_LAST_REASSERT_MS, now).apply();
        Intent i = new Intent(this, MainActivity.class);
        i.addFlags(Intent.FLAG_ACTIVITY_NEW_TASK
                | Intent.FLAG_ACTIVITY_REORDER_TO_FRONT);
        startActivity(i);
    }

    public int reassertCount() {
        return getSharedPreferences(PREFS, MODE_PRIVATE)
                .getInt(KEY_REASSERT_COUNT, 0);
    }

    public long lastReassertMs() {
        return getSharedPreferences(PREFS, MODE_PRIVATE)
                .getLong(KEY_LAST_REASSERT_MS, 0);
    }

    private void pageFailed() {
        pageOk.set(false);
        scheduleReload(backoffMs);
        backoffMs = Math.min(backoffMs * 2, 60000);
    }

    private void scheduleReload(long delay) {
        if (reloadPending) return;
        reloadPending = true;
        ui.postDelayed(reloadRunnable, delay);
    }

    private boolean isOnline() {
        try {
            ConnectivityManager cm = (ConnectivityManager) getSystemService(CONNECTIVITY_SERVICE);
            if (cm == null) return false;
            NetworkInfo ni = cm.getActiveNetworkInfo();
            return ni != null && ni.isConnected();
        } catch (Exception e) {
            return false;
        }
    }

    private void reportBattery() {
        new Thread(new Runnable() {
            @Override public void run() {
                try {
                    Intent bi = registerReceiver(null,
                            new IntentFilter(Intent.ACTION_BATTERY_CHANGED));
                    if (bi == null) return;
                    int level = bi.getIntExtra(BatteryManager.EXTRA_LEVEL, -1);
                    int scale = bi.getIntExtra(BatteryManager.EXTRA_SCALE, 100);
                    int status = bi.getIntExtra(BatteryManager.EXTRA_STATUS, -1);
                    int plugged = bi.getIntExtra(BatteryManager.EXTRA_PLUGGED, 0);
                    if (level < 0) return;
                    int pct = Math.round(level * 100f / scale);
                    boolean charging = status == BatteryManager.BATTERY_STATUS_CHARGING
                            || status == BatteryManager.BATTERY_STATUS_FULL;
                    boolean isPlugged = plugged != 0;
                    String st = station();
                    String base = reportBase();
                    postState(base, "sensor." + st + "_station_battery",
                            String.valueOf(pct),
                            "{\"unit_of_measurement\":\"%\",\"device_class\":\"battery\","
                                    + "\"friendly_name\":\"" + st + " station battery\"}");
                    postState(base, "binary_sensor." + st + "_station_plugged_in",
                            isPlugged ? "on" : "off",
                            "{\"device_class\":\"plug\",\"friendly_name\":\"" + st
                                    + " station plugged in\"}");
                    postState(base, "sensor." + st + "_station_charging",
                            charging ? "charging" : "not_charging",
                            "{\"friendly_name\":\"" + st + " station charging\"}");
                } catch (Exception ignored) {
                    // Best effort; next loop tries again in a minute.
                }
            }
        }, "battery-report").start();
    }

    private void postState(String base, String entity, String state, String attrsJson) throws Exception {
        String body = "{\"state\":\"" + state + "\",\"attributes\":" + attrsJson + "}";
        URL u = new URL(base + "/api/states/" + entity);
        HttpURLConnection c = (HttpURLConnection) u.openConnection();
        c.setRequestMethod("POST");
        c.setConnectTimeout(8000);
        c.setReadTimeout(8000);
        c.setDoOutput(true);
        c.setRequestProperty("Content-Type", "application/json");
        OutputStream os = c.getOutputStream();
        os.write(body.getBytes("UTF-8"));
        os.close();
        int code = c.getResponseCode();
        BufferedReader br = new BufferedReader(new InputStreamReader(
                code >= 400 ? c.getErrorStream() : c.getInputStream()));
        while (br.readLine() != null) { /* drain */ }
        br.close();
        c.disconnect();
    }

    void toast(final String msg) {
        ui.post(new Runnable() {
            @Override public void run() {
                Toast.makeText(MainActivity.this, msg, Toast.LENGTH_SHORT).show();
            }
        });
    }
}
