# US-HA-36 — Foreground defense: the station face brings itself back

**Story:** As a homeowner, I want StationKiosk to defend its own foreground — eligible as the tablet's home app, and able to bring the station face back on its own when another app covers it — so that a stray system or account activity can never leave a station showing the wrong screen until someone notices and fixes it by hand.

**Difficulty:** 5 (Fibonacci) — The code is small (a manifest category, a lifecycle-tracked guard loop, two stored counters), but the care points are real: the guard must never fight the operator's own settings screen or a permission prompt, must not spin in a tight loop against a cover it cannot displace, must survive on two very different Fire OS versions (API 22 and API 28), and the home-activity setting has to be applied and proven on both tablets with a recorded way back.

## Context

StationKiosk replaced the incumbent kiosk app, which held the foreground with a launcher replacement. StationKiosk never reproduced that defense (recorded as a known gap in the US-HA-25 live run). Two live failures followed:

- Dec 18, 2026: the living-room app exited to the Fire launcher and stayed there until a watch run relaunched it remotely.
- Dec 18–19, 2026: on the bedroom tablet (douglas), an Amazon sign-in activity (`com.amazon.imp`, AuthPortalUIActivity) covered the face four times in one night. Each cover lasted until a remote dismissal; each restarted the station's 24-hour parity proof clock. Phase 1 of the fix tried to disable the Amazon identity package from the ADB shell and Fire OS refused (SecurityException — the shell user may not disable it), so the app itself must defend the face.

The defense is two layers:

1. **Launcher eligibility.** MainActivity declares the `HOME` category (alongside the `MAIN`/`LAUNCHER`/`DEFAULT` it already carries), so the system can choose StationKiosk as the device's home app; on each station the home activity is then set to StationKiosk, so the HOME control and launcher exits land on the station face instead of the Fire launcher.
2. **Foreground guard.** A lightweight in-app watchdog: a Handler loop every 10 seconds (no busy polling, no extra threads) reads the app's own activity-lifecycle state. If MainActivity has been paused (covered) for longer than a 15-second grace period and StationKiosk's own settings screen is not the resumed activity, the guard relaunches MainActivity to the front (`FLAG_ACTIVITY_NEW_TASK | FLAG_ACTIVITY_REORDER_TO_FRONT`), counts the re-assert, and stores the count and the time of the most recent re-assert in the app's preferences. After each re-assert the grace clock restarts, so a cover that cannot be displaced is retried at most once per grace period, never in a spin.

Why hand-rolled and not a library: the guard is a few dozen lines of lifecycle bookkeeping against the framework only. The APK is deliberately dependency-free (the build compiles against `android.jar` alone), and no open-source kiosk library fits a zero-dependency, API 22–28, framework-only app; pulling one in would change the build's whole shape to save very little code. Knowing whether *another package* is in front would need the usage-stats permission (a manual grant on every tablet, and unreliable on Fire OS); the app's own lifecycle state answers the only question the guard actually asks — "is my face the resumed activity right now?" — with no permission at all.

Known limits, stated plainly: the guard lives in the app's process, so if the system kills the process outright the guard stops with it (the boot receiver and the home-activity setting still apply; the incumbent app had the same limit without device-owner rights). A system permission prompt also pauses MainActivity; the grace period covers a normal prompt, and a re-assert that lands during the one-time microphone permission request can dismiss it — the face is unaffected and voice simply reports unavailable until the permission is granted, the same honest state US-HA-33 already defines.

## Acceptance criteria

1. Given StationKiosk is built from this source, when the built APK's manifest is inspected, then MainActivity's intent filter carries MAIN, LAUNCHER, HOME, and DEFAULT, so the system can offer it as a home app.
2. Given StationKiosk is installed on a station tablet and set as its home activity, when the HOME control is pressed, then StationKiosk's station face is what shows (verified on both stations, with the previous home activity recorded so the setting can be undone).
3. Given the station face is up and another package's activity takes the foreground, when the face has been covered for longer than the 15-second grace period, then within one further guard interval (10 seconds) StationKiosk brings MainActivity back to the front on its own — no remote command and no physical touch.
4. Given the operator has StationKiosk's own settings screen open, when the guard runs its check, then it leaves the settings screen alone: no relaunch happens while the settings screen is the resumed activity.
5. Given the guard has restored the face at least once, when GET /status is requested on the control port, then the JSON reports the re-assert count and the epoch-millisecond time of the most recent re-assert (`reassert_count`, `last_reassert_ms`).
6. Given the guard has restored the face and the app is afterwards restarted, when GET /status is requested, then the reported re-assert count is still the accumulated count — it is stored in the app's preferences, not held only in memory.
7. Given the station face is in the foreground and nothing covers it, when the guard runs, then it takes no action: the re-assert count does not grow, and the displayed page, the battery reporting loop, and voice capture are undisturbed.

## Tests

- Tests: tests/test_us_ha_36_foreground_defense.py — static evidence for the manifest category, the guard loop's interval and grace constants, the settings-screen exemption, the persisted counters and their place in the status JSON, plus live-verification checks against the tablet runs recorded in docs/live-verification.md (home-activity set + HOME-press proof on both stations, the status fields read back, count persistence across an app restart, and the douglas cover observation).

## Tracking

- GitHub: stories/US-HA-36.md in this repository (jessestay/station-kiosk)
- Tests: tests/test_us_ha_36_foreground_defense.py
- Vikunja: task 2952 (project 32)
- Captain's Log: card 2953 (project 45, In Progress)
