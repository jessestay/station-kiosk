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
- **Foreground defense**: the app is eligible as the device's home
  app (HOME category), and a lightweight guard checks every 10
  seconds whether the station face is still the foreground activity.
  If another app has covered it for more than 15 seconds, the app
  brings its face back on its own (the app's own settings screen is
  exempt). Each recovery is counted; the count and the time of the
  most recent one ride in the /status JSON as `reassert_count` and
  `last_reassert_ms`, and survive restarts. (On Fire OS the system
  still pins Amazon's own launcher as the resolved home app — the
  guard is what carries the defense there. See
  docs/live-verification.md, US-HA-36.)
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
  `am start -e url <u> -e station <s> -e report_base <b> -e skin <name> -e wake_names <list>`.

## Computer — the Spokbot voice interface

StationKiosk also carries **Computer**, the voice interface of the
Spokbot crew (one of Spokbot's many interfaces): say one of the
station's wake names and the station holds a spoken conversation —
it listens, transcribes in-house, asks the assistant you configured,
and speaks the reply, with the exchange shown on the dashboard page.

- **Wake names are a setting**: a comma-separated list in the
  settings screen (shipped default `Jarvis,Computer`); any of them
  wakes the station, and changing them needs no rebuild.
- **The assistant is a setting too**: the relay's config file names
  the endpoint, wire format (OpenAI-compatible or Anthropic), model,
  and persona. No credential ever lives on a tablet.
- **Privacy shape**: the tablet streams microphone segments only to
  your own relay on your LAN; wake detection and transcription run
  there, audio with no wake name is discarded from a rolling
  in-memory window, and only the transcribed words of an actual
  request leave the relay — to the one endpoint you configured.

The relay, its configuration, and the design notes live in
[`relay/`](relay/README.md); the stories are US-HA-32…35 in
[`stories/`](stories/).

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

## The dashboard page (`ui/`)

The repo also carries a small, self-contained dashboard page (plain
HTML/CSS/JS, no build step, no dependencies) designed to be shown by
the kiosk app: an ambient clock face, a home view with grouped device
tiles, snapshot cameras, a full-screen doorbell alert, and a media
view, all driven by a local hub's REST state feed through a tiny
same-origin proxy (`ui/` includes the page; the proxy is a small
Python server that holds the hub token server-side).

### Skins

The page's design is a swappable layer over the same data and
controls, chosen with the page URL's `skin` parameter:

- `google` (the default) — a dark design: near-black surfaces, slate
  tiles, uppercase group headings.
- `apple` — a light rounded design: light neutral surfaces, white
  cards with large radii and soft shadows, system sans type,
  sentence-case headings, a warm amber accent for devices that are on.

Generic aliases `dark` and `light` select the same two designs; an
unknown name falls back to the default. Both designs are original CSS
written for this project — no vendor assets, icons, fonts, or logos.
Structurally, the page keeps one shared layout/behavior layer and
scopes every visual rule under the active design, so a new skin is a
new block of scoped CSS and nothing else changes.

### Casting the page to hub displays (`ui/cast/`)

Where the home hub can cast dashboards to wall displays through its
own cast receiver, the page can ride that route: a dedicated hub
dashboard whose panel views each embed the page (room and skin in the
URL) in a full-screen webpage card. Casting one of those views shows
the skinned page on the display through the receiver's normal,
touch-capable surface. `ui/cast/` holds the dashboard payload and a
small driver script (create the dashboard, save its config, cast a
view, restore the previous one). Generic cast senders that push an
arbitrary page at a display do not carry the receiver's touch
handling, which is why this route goes through the hub.
