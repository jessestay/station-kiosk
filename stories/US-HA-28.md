# US-HA-28 — Kiosk app skin setting

**Story:** As a homeowner, I want a skin setting in the kiosk app that picks which dashboard design a station shows, so that I can change a station's design from the app instead of editing its start URL by hand.

**Difficulty:** 2 (Fibonacci) — One stored preference, one picker in the settings screen, and one rule for applying it to the start URL; the care point is that the URL a contributor typed is never the thing being edited — the skin is its own setting.

## Context

The dashboard page supports design skins selected by a `skin` query parameter (the default design is `google`; an `apple` design is next). Without this story, switching a station's design means hand-editing the station's start URL. With it, the skin is a first-class setting: a picker in the app's settings screen, a value that can also be pushed at provisioning time (launch extra `skin`), and a single place in the code that applies the setting to the start URL when the page is loaded. The start URL field stays exactly what the operator typed; the app computes the effective URL at load time.

## Acceptance criteria

1. Given a fresh install with no skin ever chosen, when the kiosk loads the dashboard, then the loaded URL carries `skin=google`.
2. Given the skin setting is changed to `apple` in the settings screen and saved, when the kiosk next loads the page, then the loaded URL carries `skin=apple` and every other part of the start URL is unchanged.
3. Given a start URL that already contains a `skin` parameter, when the kiosk loads the page, then the loaded URL contains exactly one `skin` parameter and its value is the skin setting's value.
4. Given a skin was chosen and saved, when the app is restarted, then the same skin is still applied to the loaded URL.

## Tests

- Tests: tests/test_us_ha_28_skin_setting.py — source evidence for the default, the picker, and the single-parameter rule, plus a live-verification check against the tablet run's recorded status responses.

## Tracking

- GitHub: stories/US-HA-28.md in this repository (jessestay/station-kiosk)
- Tests: tests/test_us_ha_28_skin_setting.py
- Vikunja: task 2903
- Captain's Log: card 2904
