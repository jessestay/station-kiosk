# US-HA-32 — Configurable wake names for the Computer voice interface

**Story:** As a station owner, I want the Computer voice interface's wake names to be a setting — a list of names I can change — so that my stations answer to the names I choose instead of names the software picked for me.

**Difficulty:** 3 (Fibonacci) — One stored preference following the existing settings pattern, one field on the settings screen, one provisioning extra; the care point is that the names are data everywhere — no code path, detector, or prompt may bake in a specific name.

## Context

Computer (US-HA-33) is the voice interface of the Spokbot crew, shipping inside StationKiosk. It wakes when it hears one of its names. Those names belong to the installer, and there can be several at once: one household's stations answer to both "Jarvis" and "Computer"; another deployment's answer to different names entirely. So the wake names are a first-class setting, in the same family as the start URL, station name, report base, and skin: a field on the settings screen (a comma-separated list), a value pushable at provisioning time (launch extra `wake_names`, comma-separated), and a single preference the app reports to the relay with every audio segment, so detection uses exactly the names the owner set. The shipped default list is "Jarvis,Computer"; it is only a default, and changing it needs no rebuild and no code edit. The config shape is a plain list of name strings in v1; a name entry may later grow its own persona/assistant mapping without changing this story's storage (the list is parsed into entries, and detection reports which name fired). Detection strategy is the relay's business (US-HA-35); this story owns the names as configuration.

## Acceptance criteria

1. Given a fresh install where no wake names were ever chosen, when the kiosk reports its configuration to the relay, then the reported wake-name list is the shipped default list ("Jarvis", "Computer").
2. Given the wake names are changed in the settings screen (a comma-separated list) and saved, when the kiosk next reports its configuration, then the reported list is the new value and every other setting is unchanged.
3. Given the app is launched with the provisioning extra `wake_names`, when the kiosk starts, then the stored wake-name list is the extra's value.
4. Given wake names were saved, when the app is restarted, then the same list is still stored and reported.
5. Given two names are configured, when either name is heard by the relay, then the interface wakes (the relay-side half of this criterion is tested in US-HA-35; this story's tests prove the app reports both names).
6. Given the source of the app and the relay, when a contributor searches for a wake name treated as a constant (a hard-coded detection name or a name baked into a prompt), then the only occurrences are the shipped default value and the example configuration — detection and conversation code read the names from configuration.

## Tests

- Tests: tests/test_us_ha_32_wake_name.py — the preference key and default list, the settings field, the provisioning extra, the configuration report carrying the list, the list parsing (split/trim/drop empties), and the no-hard-coded-name source check.

## Tracking

- GitHub: stories/US-HA-32.md in this repository (jessestay/station-kiosk)
- Tests: tests/test_us_ha_32_wake_name.py
- Vikunja: task 2944 (project 32)
- Captain's Log: card 2945 (project 45, In Progress) — https://bridge.staynalive.com/board
