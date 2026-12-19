# US-HA-34 — Configurable assistant backend for the voice interface

**Story:** As a station owner, I want the voice interface to talk to the assistant endpoint I specify — its address, its model, and its persona — so that my stations answer through my AI, not through a vendor the software chose for me.

**Difficulty:** 5 (Fibonacci) — A relay-side configuration file, two wire formats to speak (Anthropic Messages and OpenAI-compatible chat completions, which also covers local model servers), and a persona string; the care points are that the API key exists only in the relay's server-side config, never on a tablet and never in this repository, and that the shipped example configuration is generic placeholder data an installer replaces.

## Context

The voice interface is the voice face of the Spokbot crew: the crew's assistant is whatever the installer runs. The relay (the dashboard server the tablets already talk to) is the only component that speaks to the assistant, so the assistant's address, model, persona, wire format, and credential all live in one relay-side configuration file (`voice_config.json` beside the relay, created from the shipped `voice_config.example.json`). A tablet never holds an assistant credential and never calls the assistant directly — the same posture the relay already keeps for the home hub's credential. Changing the configuration changes which assistant answers, with no code change and no app update. The shipped example configuration names a placeholder endpoint and model; a real install replaces them (one household's install points at its own Muse; another's at a local model server on the same two wire formats).

## Acceptance criteria

1. Given the shipped example configuration, when a contributor reads it, then it contains an endpoint address, a model name, a persona, and a wire-format choice as editable fields, with placeholder values and no real credential, address, or household detail.
2. Given a relay configured with the Anthropic wire format, when an utterance transcript is sent to the assistant, then the request goes to the configured base URL's messages endpoint with the configured model and persona, and the reply text is what the endpoint returns.
3. Given a relay configured with the OpenAI-compatible wire format, when an utterance transcript is sent to the assistant, then the request goes to the configured base URL's chat-completions endpoint with the configured model and persona, and the reply text is what the endpoint returns.
4. Given the configuration's persona is changed and the relay restarted, when the next utterance is answered, then the request carries the new persona — no code was edited.
5. Given the tablet app and the dashboard page, when their source is searched for an assistant endpoint, model, or credential, then none is present: tablets send speech only to the relay, and the relay alone holds the assistant configuration.
6. Given the assistant endpoint is unreachable or returns an error, when an utterance is answered, then the relay reports an honest failure state for the station (the interface shows and speaks the failure) instead of inventing a reply.

## Tests

- Tests: tests/test_us_ha_34_backend_config.py — example-config shape and genericness, request building for both wire formats against local stub endpoints, persona-change behavior, the no-assistant-details-on-the-tablet source check, and the failure-state behavior.

## Tracking

- GitHub: stories/US-HA-34.md in this repository (jessestay/station-kiosk)
- Tests: tests/test_us_ha_34_backend_config.py
- Vikunja: task 2948 (project 32)
- Captain's Log: card 2949 (project 45, In Progress) — https://bridge.staynalive.com/board
