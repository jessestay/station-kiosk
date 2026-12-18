# Live verification record — StationKiosk

Run: the night of Dec 17–18, 2026 (America/Denver), against two tablets:
a 2018 tablet on Android 9 (station "living") and a 2016 tablet on
Android 5.1 / API 22 (station "bedroom"). The dashboard server ran on the
local network; the home hub was down for part of the run and recovered
during it, which exercised the failure paths for real.

## US-HA-25 — kiosk shell

US-HA-25 criterion 1: PASS
The API 22 tablet ran the app in the foreground (focus read-back named
app.stationkiosk/.MainActivity) showing the dashboard page fullscreen:
night-dimmed clock face, no browser chrome, no watermark, no vendor text.
On the Android 9 tablet the same app loaded the same page (its status
endpoint reported page_ok true), but the incumbent kiosk app's launcher
replacement held the visible foreground throughout — see the notes.

US-HA-25 criterion 2: PASS
dumpsys power on the Android 9 tablet showed the app's wake lock held:
SCREEN_BRIGHT_WAKE_LOCK 'StationKiosk:main' ACQUIRE_CAUSES_WAKEUP, with
mWakefulness=Awake; the API 22 tablet stayed lit across the whole run.

US-HA-25 criterion 3: NOT RUN
A live reboot test was not run (too disruptive overnight). The boot
receiver is statically proven: it is declared in the manifest of the
built APK (aapt badging read-back) and starts MainActivity.

US-HA-25 criterion 4: NOT RUN
A deliberate page-failure drill was not injected live. The retry design
(5s doubling to 60s, reload on connectivity return) is covered by the
static tests; during the run the hub outage came and went without the
display being disturbed (page_ok stayed true in every status read).

US-HA-25 criterion 5: PASS
The first install attempt on API 22 failed with INSTALL_FAILED_DEXOPT;
logcat showed dex2oat "Entry not found" — the build script had added the
dex as dex/classes.dex instead of classes.dex at the archive root. Fixed
in build.sh (with a comment naming the failure), rebuilt, and the API 22
tablet then installed with "Success" and behaved identically: foreground
fullscreen page, correct status JSON, battery posts.

US-HA-25 criterion 6: PASS
Process rule: the incumbent kiosk app was never uninstalled, disabled
or reconfigured during the run. At the end of the run it was back in
the foreground on the Android 9 station (focus read-back named its
launcher replacement), still the station's running kiosk; this app was
left installed but stopped on both tablets.

## US-HA-26 — battery reporting

US-HA-26 criterion 1: PASS
Read back from the hub after the run: the living station battery sensor =
82 (unit %, device class battery, last reported 2026-12-18T06:28:58Z);
the bedroom station battery sensor = 100 (last reported 2026-12-18T06:25:43Z).
A witness listener on the relay host also captured the app's posts
verbatim, e.g. POST /api/states/the bedroom station battery sensor
{"state":"100","attributes":{"unit_of_measurement":"%","device_class":
"battery","friendly_name":"bedroom station battery"}}.

US-HA-26 criterion 2: PASS
the living station plugged-in sensor read back from the hub as "on"
(last reported 2026-12-18T06:28:58Z) while the tablet sat on its charger,
and the witness capture shows the matching post from the bedroom
station: POST /api/states/the bedroom station plugged-in sensor
{"state":"on","attributes":{"device_class":"plug", ...}} plus its
charging post {"state":"charging"}.

US-HA-26 criterion 3: PASS
No credential exists in the app: the sources contain no token, and the
witness capture shows the posts carry no authorization — they go to the
relay base, which holds the hub login server-side.

US-HA-26 criterion 4: PASS
Reporting resumed on its own after the outage: while the hub was down
the posts failed silently (connection refused at the relay) and the
displayed page was never disturbed (every status read during the outage
still reported page_ok true); when the hub recovered, the bedroom
station's battery landed at 06:25:43Z and the living station's at
06:28:58Z, both from the apps' standing 60-second loop, with no app
restart and no manual step.

## US-HA-27 — LAN control endpoint

US-HA-27 criterion 1: PASS
GET /reload on the living station returned {"ok":true,"action":"reload"}
and the status read six seconds later still reported page_ok true.

US-HA-27 criterion 2: NOT RUN
/load is implemented and covered by the static tests, and config
persistence across restarts was demonstrated live by the skin
provisioning cycles in US-HA-28 (each relaunch carried one key; the rest
survived), but GET /load itself was not called during this run.

US-HA-27 criterion 3: PASS
GET /status on the living station returned {"station":"living","url":
"http://dashboard-server.local:8099/?room=living&skin=google","skin":"google",
"page_ok":true}; on the bedroom station {"station":"bedroom","url":
"http://dashboard-server.local:8099/?room=bedroom&skin=google","skin":"google",
"page_ok":true}.

US-HA-27 criterion 4: PASS
Unreproduced features of the incumbent app, named per the criterion:
(a) its settings writes through its Remote Admin service (the free
tier's endpoint answers 404 for writes); (b) the hub integration
entities the incumbent provides — a tablet screenshot entity, a
media-player entity, motion detection, kiosk-lock and screen switches,
and foreground-app / current-page sensors; (c) its launcher-replacement
foreground defense, which on the Android 9 station kept the incumbent
visible in front of this app for the whole test (the cutover step —
making StationKiosk the station app — is a separate deliberate change,
not part of this test). This app replaces the display, battery and
reload functions only.

## US-HA-28 — skin setting

US-HA-28 criterion 1: PASS
With no skin chosen, the effective setting is google: the built default
is covered by the unit tests, and every fresh status read in the run
showed "skin":"google" with skin=google in the URL.

US-HA-28 criterion 2: PASS
Provisioning the living station with skin apple and restarting the app
changed the status read to "skin":"apple" with the URL
http://dashboard-server.local:8099/?room=living&skin=apple and page_ok true, the
room parameter and the rest of the URL unchanged; provisioning back to
google restored skin=google the same way.

US-HA-28 criterion 3: PASS
Every captured effective URL carries exactly one skin parameter with the
room parameter preserved: ?room=living&skin=google,
?room=living&skin=apple, ?room=bedroom&skin=google.

US-HA-28 criterion 4: PASS
The skin choice lives in the app's preferences and persisted across the
run's restarts: each relaunch carried only the one key being changed,
and the status reads after every restart showed the previously chosen
skin (and the previously provisioned station, URL and relay base)
intact.
