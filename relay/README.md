# Computer — the Spokbot voice interface (relay)

Computer is the voice interface of the Spokbot crew — one of Spokbot's
many interfaces — shipping inside StationKiosk. This folder is the
relay half: it runs on the same host as the station dashboard server,
receives microphone segments from the kiosk tablets, and does the
listening, transcribing, answering, and speaking.

## What runs where

| Piece | Where | Notes |
|---|---|---|
| Microphone capture | Tablet (kiosk app, native) | ~1 s PCM segments (16 kHz mono) posted to the dashboard server's `/voice/audio`, which proxies here. |
| Wake detection | This relay | Energy gate, then the configured name list is matched against transcripts of a rolling in-memory window. No wake name = the audio is discarded. Nothing is written to disk; nothing leaves the house while idle. |
| Speech to text | This relay | faster-whisper (open source), model from config (`stt.model`). Audio is transcribed from memory, never from a file. |
| Assistant | Your endpoint | Config only: `assistant.format` (`openai` or `anthropic`), `base_url`, `model`, `persona`, `api_key`. The tablet never sees any of it. |
| Speech synthesis | This relay's host | `tts.command` template with `{text_file}` / `{out_file}` placeholders. On Windows, the bundled `tts_sapi.ps1` (built-in SAPI voice) is the default when no command is set. |

## Configuration

Copy `voice_config.example.json` to `voice_config.json` beside
`voice_relay.py` and edit it. The wake names themselves are NOT in
this file: they are a kiosk setting on each station (a comma-separated
list, US-HA-32) and arrive with every audio segment.

## Run

```
python voice_relay.py        # listens on the configured port (8100)
```

The dashboard server must proxy `/voice/*` to this relay (the
reference dashboard server does). Station pages poll
`/voice/state?station=<name>`, play `/voice/tts?id=<n>`, and
announcements can be pushed with `POST /voice/speak`.

## Stories

US-HA-32 (wake names as configuration), US-HA-33 (the conversation
loop), US-HA-34 (configurable assistant backend), US-HA-35 (in-house
detection and privacy) in `../stories/`, with tests in `../tests/`.

## Libraries

- faster-whisper (MIT) — speech to text, on CTranslate2.
- Python standard library for everything else (HTTP server, WAV,
  subprocess TTS).
- Wake-word engines with fixed vocabularies (e.g. openWakeWord) were
  evaluated and not used for v1: their pretrained models cover only a
  few fixed names, which cannot honor an arbitrary configured name
  list. See US-HA-35.
