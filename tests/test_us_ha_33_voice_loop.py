"""US-HA-33 — Computer voice conversation loop.

Static checks cover the tablet side (microphone permission, native
capture, segment streaming, honest unavailable state) and the page
side (listening / reply / failure overlay in both skins, state
polling, reply playback). The relay state machine is exercised with
a fake speech engine and a fake assistant. The live on-tablet
exchanges are recorded in docs/live-verification.md.
"""
import importlib.util
import re
import struct
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
MAIN = (ROOT / "src/app/stationkiosk/MainActivity.java").read_text()
MANIFEST = (ROOT / "AndroidManifest.xml").read_text()
UI = (ROOT / "ui/index.html").read_text()
LIVE = ROOT / "docs" / "live-verification.md"

spec = importlib.util.spec_from_file_location(
    "voice_relay", ROOT / "relay" / "voice_relay.py")
vr = importlib.util.module_from_spec(spec)
spec.loader.exec_module(vr)


def pcm(amp, seconds=1.0):
    n = int(vr.SAMPLE_RATE * seconds)
    return struct.pack("<%dh" % n, *([amp] * n))


def test_microphone_permission_declared_and_requested():
    assert "android.permission.RECORD_AUDIO" in MANIFEST
    assert "requestPermissions" in MAIN
    assert "RECORD_AUDIO" in MAIN


def test_native_capture_streams_segments_to_relay():
    assert "AudioRecord" in MAIN
    assert "16000" in MAIN
    assert "/voice/audio" in MAIN
    assert "station=" in MAIN


def test_permission_denied_is_honest_not_fatal():
    # The voice state reports unavailable; the kiosk face keeps working.
    assert '"unavailable"' in MAIN
    assert "voiceState" in MAIN


class FakeSTT:
    def __init__(self):
        self.texts = ["Jarvis what time is it", "what time is it"]
        self.calls = 0

    def transcribe(self, pcm_bytes):
        self.calls += 1
        return self.texts[min(self.calls - 1, len(self.texts) - 1)]


def test_full_exchange_state_machine():
    cfg = vr.load_config(str(ROOT / "relay" / "voice_config.example.json"))
    cfg["wake"]["energy_threshold"] = 500
    seen = {}

    def fake_assistant(c, text):
        seen["utterance"] = text
        return "It is seven in the evening."

    def fake_tts(c, text, path):
        Path(path).write_bytes(b"RIFFfake")
        seen["spoken"] = text

    relay = vr.Relay(cfg, stt=FakeSTT(), assistant_fn=fake_assistant,
                     tts_fn=fake_tts)
    relay.accept_segment("living", ["Jarvis", "Computer"], pcm(5000))
    st = relay.station("living")
    assert st.mode == "listening"
    relay.accept_segment("living", ["Jarvis", "Computer"], pcm(5000))
    relay.accept_segment("living", ["Jarvis", "Computer"], pcm(10))
    relay.accept_segment("living", ["Jarvis", "Computer"], pcm(10))
    assert st.mode == "reply", st.public()
    assert seen["utterance"] == "what time is it"
    assert st.heard == "what time is it"
    assert st.reply == "It is seven in the evening."
    assert st.audio_id is not None
    assert relay.audio_store[st.audio_id] == b"RIFFfake"


def test_window_cleared_after_exchange():
    # Regression (found live Dec 18, 2026): the rolling window kept
    # audio from before a finished exchange; a later, unrelated loud
    # segment then re-matched the stale wake name in that window and
    # fired a phantom exchange. After an exchange the window must be
    # empty, so only fresh audio can wake the station.
    cfg = vr.load_config(str(ROOT / "relay" / "voice_config.example.json"))
    cfg["wake"]["energy_threshold"] = 500

    class SeqSTT:
        def __init__(self):
            self.texts = ["Computer tell me a story", "tell me a story"]
            self.calls = 0

        def transcribe(self, pcm_bytes):
            self.calls += 1
            return self.texts[min(self.calls - 1, len(self.texts) - 1)]

    relay = vr.Relay(cfg, stt=SeqSTT(),
                     assistant_fn=lambda c, t: "Once upon a time.",
                     tts_fn=lambda c, t, p: Path(p).write_bytes(b"RIFF"))
    relay.accept_segment("living", ["Jarvis", "Computer"], pcm(5000))
    relay.accept_segment("living", ["Jarvis", "Computer"], pcm(5000))
    relay.accept_segment("living", ["Jarvis", "Computer"], pcm(10))
    relay.accept_segment("living", ["Jarvis", "Computer"], pcm(10))
    st = relay.station("living")
    assert st.mode == "reply"
    assert len(st.window) == 0, "window must be cleared after an exchange"
    relay.expire(st)  # not yet expired (fresh) — window stays clear
    assert len(st.window) == 0


def test_failed_exchange_lands_in_error_state():
    cfg = vr.load_config(str(ROOT / "relay" / "voice_config.example.json"))
    cfg["wake"]["energy_threshold"] = 500

    def bad_assistant(c, text):
        raise vr.AssistantError("assistant endpoint unreachable: test")

    relay = vr.Relay(cfg, stt=FakeSTT(), assistant_fn=bad_assistant,
                     tts_fn=lambda c, t, p: Path(p).write_bytes(b"RIFF"))
    relay.accept_segment("living", ["Jarvis"], pcm(5000))
    relay.accept_segment("living", ["Jarvis"], pcm(5000))
    relay.accept_segment("living", ["Jarvis"], pcm(10))
    relay.accept_segment("living", ["Jarvis"], pcm(10))
    st = relay.station("living")
    assert st.mode == "error"
    assert "unreachable" in st.error


def test_page_has_voice_overlay_in_both_skins():
    assert 'id="voiceOverlay"' in UI
    assert 'id="voiceHeard"' in UI
    assert 'id="voiceReply"' in UI
    # Styled under both design scopes, like every other component.
    assert re.search(r'body\[data-skin="google"\][^{]*#voiceOverlay', UI)
    assert re.search(r'body\[data-skin="apple"\][^{]*#voiceOverlay', UI)


def test_page_polls_state_and_plays_reply():
    assert "/voice/state" in UI
    assert "/voice/tts?id=" in UI
    assert "voiceAudio" in UI


def test_live_exchanges_recorded():
    # The live record must carry an explicit verdict for criterion 6.
    # A PARTIAL verdict is a recorded, honest outcome (the story then
    # stays open); a missing line means the live run was never done.
    assert LIVE.exists()
    text = LIVE.read_text()
    assert re.search(r"US-HA-33 criterion 6: (PASS|PARTIAL)", text)
