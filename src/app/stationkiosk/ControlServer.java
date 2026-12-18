package app.stationkiosk;

import java.io.BufferedReader;
import java.io.InputStreamReader;
import java.io.OutputStream;
import java.net.ServerSocket;
import java.net.Socket;
import java.net.URLDecoder;

/**
 * Tiny LAN HTTP control endpoint for station automations.
 *
 *   GET /reload          -> reload the displayed page
 *   GET /load?url=<u>    -> set the start URL and load it
 *   GET /status          -> JSON: station, url, page_ok
 *   GET /                -> same as /status
 *
 * Binds all interfaces on MainActivity.CONTROL_PORT; the home LAN is
 * the trust boundary (same posture as the dashboard server it fronts).
 */
public class ControlServer implements Runnable {

    private final MainActivity activity;
    private volatile boolean running = false;
    private ServerSocket socket;
    private Thread thread;

    public ControlServer(MainActivity activity) {
        this.activity = activity;
    }

    public void start() {
        running = true;
        thread = new Thread(this, "control-server");
        thread.setDaemon(true);
        thread.start();
    }

    public void stop() {
        running = false;
        try {
            if (socket != null) socket.close();
        } catch (Exception ignored) { }
    }

    @Override
    public void run() {
        try {
            socket = new ServerSocket(MainActivity.CONTROL_PORT);
            while (running) {
                final Socket client = socket.accept();
                new Thread(new Runnable() {
                    @Override public void run() { handle(client); }
                }, "control-client").start();
            }
        } catch (Exception e) {
            // Port busy or socket closed; automations fall back to the
            // app's own self-reload, so this is not fatal.
        }
    }

    private void handle(Socket client) {
        try {
            BufferedReader in = new BufferedReader(
                    new InputStreamReader(client.getInputStream(), "UTF-8"));
            String line = in.readLine();
            if (line == null) { client.close(); return; }
            String[] parts = line.split(" ");
            String target = parts.length >= 2 ? parts[1] : "/";
            // Drain headers.
            String h;
            while ((h = in.readLine()) != null && h.length() > 0) { /* skip */ }

            String body;
            String ctype = "application/json";
            if (target.startsWith("/reload")) {
                activity.remoteReload();
                body = "{\"ok\":true,\"action\":\"reload\"}";
            } else if (target.startsWith("/load")) {
                String url = queryParam(target, "url");
                if (url != null) {
                    activity.remoteLoad(URLDecoder.decode(url, "UTF-8"));
                    body = "{\"ok\":true,\"action\":\"load\"}";
                } else {
                    body = "{\"ok\":false,\"error\":\"missing url param\"}";
                }
            } else {
                body = activity.statusJson();
            }
            byte[] bytes = body.getBytes("UTF-8");
            OutputStream out = client.getOutputStream();
            String head = "HTTP/1.1 200 OK\r\nContent-Type: " + ctype
                    + "\r\nContent-Length: " + bytes.length
                    + "\r\nConnection: close\r\n\r\n";
            out.write(head.getBytes("UTF-8"));
            out.write(bytes);
            out.flush();
            client.close();
        } catch (Exception e) {
            try { client.close(); } catch (Exception ignored) { }
        }
    }

    private String queryParam(String target, String name) {
        int q = target.indexOf('?');
        if (q < 0) return null;
        String[] pairs = target.substring(q + 1).split("&");
        for (String pair : pairs) {
            int eq = pair.indexOf('=');
            if (eq > 0 && pair.substring(0, eq).equals(name)) {
                return pair.substring(eq + 1);
            }
        }
        return null;
    }
}
