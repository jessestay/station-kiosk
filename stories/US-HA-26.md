# US-HA-26 — Kiosk app reports station battery to the home hub

**Story:** As a homeowner, I want the kiosk app to report each station tablet's battery level and charging state to my home hub, so that charge-cycling automations keep working after the third-party kiosk app (which reported battery through its own integration) is replaced.

**Difficulty:** 3 (Fibonacci) — A periodic background post from the app plus a state read-back on the hub; the one design point that matters is that no hub credential may live on the tablet.

## Context

The outgoing kiosk app exposed the tablet's battery to the home hub through the vendor's own API, and the hub's charge-cycling automation reads that battery state. The replacement app must provide the same signal. The dashboard server the stations already talk to holds the hub credential on the server side and proxies the hub's REST API; the app therefore posts station state to that server's proxy path, and the hub sees ordinary sensor states. Reporting interval is one minute. Entity naming follows the pattern sensor.<station>_station_battery, binary_sensor.<station>_station_plugged_in, sensor.<station>_station_charging, where <station> is the app's configured station name.

## Acceptance criteria

1. Given the app is running on a station tablet, when the hub's state list is read, then a battery sensor for that station exists and shows the tablet's current charge percentage, no older than two reporting intervals.
2. Given the tablet is plugged into power, when the hub's state list is read, then the station's plugged-in binary sensor reads on; given it is unplugged, then it reads off.
3. Given the app is inspected on the tablet, when its stored configuration is read, then it contains only the start URL, the station name, the dashboard-server base URL, and the skin choice — no hub credential of any kind.
4. Given the dashboard server or the network was down for a period, when it comes back, then the app resumes reporting on its normal one-minute loop with no restart and no user action.

## Tests

- Tests: tests/test_us_ha_26_battery_reporting.py — source evidence for the reporting loop and the no-credential design, plus live-verification checks against the hub state read-back recorded during the tablet test.

## Tracking

- GitHub: stories/US-HA-26.md in this repository (jessestay/station-kiosk)
- Tests: tests/test_us_ha_26_battery_reporting.py
- Vikunja: task 2899
- Captain's Log: card 2900
