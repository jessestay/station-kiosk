# US-HA-35 — In-house wake detection and microphone privacy

**Story:** As a station owner, I want wake-name detection to run inside my house, on my own hardware, with no audio leaving the house while the station is idle, so that a voice station in my living room and bedroom is not a pipe to somebody else's cloud.

**Difficulty:** 5 (Fibonacci) — A rolling in-memory audio window on the relay, energy gating so idle silence is never transcribed, name matching against the configured list on locally produced transcripts, and a hard discard rule for audio that contains no wake name.

## Context

The kiosk app streams microphone segments to the house relay so the relay can hear a wake name (US-HA-33). That makes the relay the privacy boundary, and this story holds it: detection runs on the relay, in the house, using the house speech-to-text engine. Audio that contains no configured wake name is discarded as soon as its window passes — it is never written to disk, never sent anywhere, and never transcribed beyond the short rolling window the detector needs. Only after a wake name fires does an utterance leave the relay, and then only as text, to the one assistant endpoint the owner configured (US-HA-34). Two detector strategies were considered: a fixed-vocabulary wake-word engine (openWakeWord) ships pretrained models only for a handful of fixed names, which cannot honor an arbitrary installer-chosen name list (US-HA-32); v1 therefore detects names by matching the configured list against transcripts of short, energy-gated windows produced by the local speech-to-text engine. A fixed-name engine may later accelerate names it covers, behind the same configuration.

## Acceptance criteria

1. Given the station is idle, when audio arrives at the relay, then non-silent windows are checked for configured wake names on the relay itself, and no audio or transcript leaves the relay or is written to disk.
2. Given a window contains no configured wake name, when the window passes, then its audio is discarded (the relay keeps only the rolling window in memory) and no assistant call is made.
3. Given two wake names are configured, when a window's transcript contains the first name, then the interface wakes and reports that name as the one that fired; and when a later window contains the second name, then the interface wakes the same way.
4. Given a name that is not in the configured list, when its window is evaluated, then the interface does not wake.
5. Given silence or near-silence at the microphone, when segments arrive, then the energy gate skips transcription entirely (idle listening costs no speech-to-text work and produces no transcripts).
6. Given an utterance has been answered, when the exchange completes, then the relay retains only the exchange's text (heard words and reply) for the page to display — the utterance audio is not kept.

## Tests

- Tests: tests/test_us_ha_35_wake_privacy.py — the name matcher (each configured name fires, an unconfigured name does not, matching is case-insensitive and word-bounded), the energy gate, the rolling-window discard, the no-disk-writes source check for the audio path, and the relay state record showing which configured name fired.

## Tracking

- GitHub: stories/US-HA-35.md in this repository (jessestay/station-kiosk)
- Tests: tests/test_us_ha_35_wake_privacy.py
- Vikunja: task 2950 (project 32)
- Captain's Log: card 2951 (project 45, In Progress) — https://bridge.staynalive.com/board
