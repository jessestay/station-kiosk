# Station Kiosk

A tiny, free, open-source fullscreen kiosk browser for Android tablets.
It turns a spare tablet into a dedicated dashboard station: one web
page, full screen, always on, nothing else — and no watermark, no
license nag, no account, no ads.

Built for wall- and desk-mounted tablets that display a web dashboard
served from a local server (for example a smart-home dashboard), and
deliberately boring: a single WebView activity written against plain
framework Android APIs, so it runs on old hardware — Android 5.1
(API 22) and up, including 2016-era tablets.

## Features

- **Fullscreen WebView** with a configurable start URL — no browser
  chrome, no watermark, ever.
- **Stays awake** while the tablet is powered.
- **Starts on boot** and shows the dashboard with no touch required.
- **Self-healing**: if the page fails to load or the network drops,
  it reloads automatically with a capped backoff (5s doubling to 60s),
  and reloads as soon as connectivity returns.
- **Battery reporting** (optional): once a minute the app posts the
  tablet's battery level, plugged-in state, and charging state to the
  dashboard server's REST state endpoint, so automations can watch
  the station's battery. The app stores no credentials — only the
  server base URL; the server holds any tokens on its side.
- **LAN control endpoint** on port 18080 for automations:
  - `GET /reload` — reload the displayed page
  - `GET /load?url=<u>` — load a new page and keep it as the start URL
  - `GET /status` — JSON with the station name, current URL, and
    whether the page loaded
  The endpoint has no authentication; run it only on a trusted LAN.
- **Skin setting**: the dashboard design is a setting of its own (a
  picker in the settings screen, default `google`), applied as the
  page URL's `skin` parameter — no hand-editing URLs to change a
  station's design.
- **Settings screen** (separate launcher icon) for the start URL,
  station name, server base URL, and skin. Configuration can also be
  pushed at launch:
  `am start -e url <u> -e station <s> -e report_base <b> -e skin <name>`.

## Build

Needs a JDK and an Android SDK with platform android-34 and
build-tools 34.0.0. No Gradle, no dependency downloads — the build is
a short shell script driving the standard SDK tools
(aapt2 / javac / d8 / apksigner):

```sh
./build.sh   # produces StationKiosk.apk (debug-signed with a local key)
```

## Install

```sh
adb install -r StationKiosk.apk
adb shell am start -n app.stationkiosk/.MainActivity \
  -e url "http://<your-server>:<port>/?room=living" \
  -e station living \
  -e report_base "http://<your-server>:<port>"
```

Then set it as the tablet's launcher or just leave it running; it
restarts itself after a reboot.

## License

MIT — see [LICENSE](LICENSE). Contributions follow the story-driven
standard in [CONTRIBUTING.md](CONTRIBUTING.md).
