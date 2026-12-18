# US-HA-25 — Own watermark-free kiosk app for the tablet stations

**Story:** As a homeowner running wall-tablet dashboard stations, I want my own open-source fullscreen kiosk app instead of a free third-party kiosk browser, so that the stations show the dashboard with no license watermark and no per-device fee.

**Difficulty:** 5 (Fibonacci) — One small WebView app, but it must span Android API 22–28, start itself, heal itself, and be proven live on a real tablet without disturbing the working setup it may one day replace.

## Context

The stations currently run a free third-party kiosk browser whose unpaid tier draws a "please get a license" watermark over the dashboard. The paid tier was declined; the owner asked for our own version with no watermark, published as open source (this repository, MIT). Design follows the pattern shared by the maintained open-source kiosk apps evaluated for this build (a single fullscreen WebView activity, a boot receiver, a settings screen, a tiny local control endpoint); the code here is original, because every maintained base either required a newer Android than the oldest station tablet (API 22) or was a large codebase out of proportion to the four features the stations actually use.

Station facts a contributor needs: two station tablets exist — a 2018 tablet on Android 9 (API 28) and a 2016 tablet on Android 5.1 (API 22). The app must install and run on both, so it uses only framework APIs available since API 22 and no support libraries. The dashboard page itself is served by a small local server on the home LAN; the app is only the shell around it.

## Acceptance criteria

1. Given the app is installed on the Android 9 station tablet, when it launches, then the dashboard page fills the whole screen with no browser chrome and no watermark visible anywhere.
2. Given the app is in the foreground and the tablet is powered, when the system's normal screen timeout passes, then the screen is still on showing the dashboard.
3. Given the tablet reboots, when boot completes, then the app starts itself and loads the station page with no touch required.
4. Given the page fails to load or the network drops, when the backoff timer fires or connectivity returns, then the app reloads the page automatically, with the wait between attempts doubling from 5 seconds up to a 60-second cap.
5. Given the same APK file, when it is installed on the Android 5.1 (API 22) tablet, then it installs and runs with the same fullscreen behavior as on the newer tablet.
6. Given the existing third-party kiosk app is the working fallback, when the new app is being tested, then the fallback stays installed and in charge of the station until criteria 1–5 have each passed live; any failure leaves the fallback untouched.

## Tests

- Tests: tests/test_us_ha_25_kiosk_shell.py — manifest/source/APK evidence checks that run anywhere, plus live-verification checks against the recorded tablet evidence (screenshots and the live record filed with the story's build notes). Criteria that can only be proven on hardware say so in the test file and name their evidence.

## Tracking

- GitHub: stories/US-HA-25.md in this repository (jessestay/station-kiosk)
- Tests: tests/test_us_ha_25_kiosk_shell.py
- Vikunja: task 2897
- Captain's Log: card 2898
