# US-HA-33 — Computer: the voice conversation loop

**Story:** As a station user, I want to say one of the station's wake names, ask a question out loud, and hear the assistant answer out loud, so that the station works by voice the way the ship's computer does — hands-free, from across the room.

**Difficulty:** 8 (Fibonacci) — A native microphone capture path on two old Fire tablets, a streaming hand-off to the house relay, the relay's wake/transcribe/answer/synthesize pipeline, and a listening/reply overlay in the clone page that must render identically in both skins on a 2018 WebView.

## Context

Computer is the voice interface of the Spokbot crew — one of Spokbot's many interfaces — shipping inside StationKiosk. The tablets are slow and their WebViews cannot be trusted with microphone access, so the work is split honestly: the kiosk app captures microphone audio natively and streams it in short segments to the house relay (the dashboard server the tablets already talk to); the relay detects a configured wake name (US-HA-35), transcribes the utterance with the house speech-to-text engine, sends the transcript to the configured assistant (US-HA-34), synthesizes the reply with the configured speech engine, and serves the audio back; the clone page shows the listening state and the exchange, and plays the reply, then returns to the ambient face. Wake names are configuration (US-HA-32), never constants. The assistant is configuration (US-HA-34), never a hard-coded vendor.

## Acceptance criteria

1. Given the station is idle on its ambient face, when a configured wake name is heard, then within about two seconds the page shows a visible listening state in the active skin (both skins, same page).
2. Given the listening state, when the user speaks one utterance and stops, then the relay transcribes it, the configured assistant answers it, and the tablet plays the spoken reply aloud.
3. Given a completed exchange, when the reply has played, then the page briefly shows the words that were heard and the reply that was given, and then returns to the ambient face on its own.
4. Given an unconfigured name is spoken, when the relay evaluates it, then the station does not wake and no assistant call is made.
5. Given the assistant or speech engine fails mid-exchange, when the relay reports the outcome, then the page shows an honest failure state (and speaks it where synthesis still works) instead of hanging in the listening state or inventing a reply.
6. Given the voice feature is enabled on both stations, when the same exchange is run on each, then it completes on both the living-room station and the bedroom station.
7. Given the microphone permission is denied or unavailable on a tablet, when the kiosk starts, then the station face still works normally and the voice state reports itself unavailable rather than crashing or pretending to listen.

## Tests

- Tests: tests/test_us_ha_33_voice_loop.py — the app's microphone capture and segment streaming (source checks: permission declared, capture loop, segment POST to the relay path, permission-denied path), the page overlay (listening/reply/failure states present in both skin scopes, state polling, reply audio playback), the relay's conversation state machine (wake → capture → answer → reply → idle, failure branch), and the live record in docs/live-verification.md for the on-tablet exchanges.

## Tracking

- GitHub: stories/US-HA-33.md in this repository (jessestay/station-kiosk)
- Tests: tests/test_us_ha_33_voice_loop.py
- Vikunja: task 2946 (project 32)
- Captain's Log: card 2947 (project 45, In Progress) — https://bridge.staynalive.com/board
