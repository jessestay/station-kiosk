# US-HA-27 — Kiosk app LAN remote control endpoint

**Story:** As a homeowner, I want the kiosk app to answer a tiny HTTP control endpoint on the home LAN, so that automations and an operator can reload a station's page or point it at a different dashboard URL without walking to the tablet.

**Difficulty:** 3 (Fibonacci) — A small socket server in the app and three routes; the care points are answering on a background thread without blocking the page, and persisting a new start URL so it survives a restart.

## Context

The outgoing kiosk app offered a remote-admin HTTP API that station automations used, among other things, to reload the displayed page. The replacement keeps exactly the slice the stations use: reload the page, load (and keep) a new start URL, and report status. The endpoint listens on port 18080 on the tablet. It carries no authentication: the home LAN is the trust boundary, the same posture as the dashboard server the stations already depend on, and this is stated plainly so nobody deploys it beyond a trusted LAN.

## Acceptance criteria

1. Given the app is running, when an operator on the LAN requests GET /reload on the tablet's port 18080, then the displayed page reloads.
2. Given the app is running, when an operator requests GET /load?url=<u>, then the app loads <u>, saves it as the start URL, and after the app is restarted it still opens <u>.
3. Given the app is running, when an operator requests GET /status, then the reply is JSON naming the station, the current start URL, and whether the page loaded successfully.
4. Given a station automation depends on a remote-admin feature of the old app beyond these three routes, when the replacement is evaluated, then that dependency is named in the build report as not reproduced, rather than silently dropped.

## Tests

- Tests: tests/test_us_ha_27_remote_control.py — source evidence for the three routes, plus live-verification checks against the endpoint responses recorded during the tablet test.

## Tracking

- GitHub: stories/US-HA-27.md in this repository (jessestay/station-kiosk)
- Tests: tests/test_us_ha_27_remote_control.py
- Vikunja: task 2901
- Captain's Log: card 2902
