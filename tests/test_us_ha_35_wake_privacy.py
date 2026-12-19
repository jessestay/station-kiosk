"""US-HA-35 — in-house wake detection and microphone privacy.

The matcher, energy gate, and rolling-window behavior are pure relay
logic, tested here against relay/voice_relay.py with a fake speech
engine — no microphone, no model download. The live half (a real
window transcribed on the relay) is recorded in
docs/live-verification.md.
"""
import importlib.util
import struct
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
RELAY_PATH = ROOT / "relay" / "voice_relay.py"

spec = importlib.util.spec_from_file_location("voice_relay", RELAY_PATH)
vr = importlib.util.module_from_spec(spec)
spec.loader.exec_module(vr)


def pcm_for_amplitude(amp, seconds=1.0):
    n = int(vr.SAMPLE_RATE * seconds)
    return struct.pack("<%dh" % n, *([amp] * n))


class FakeSTT:
    def __init__(self, text):
        self.text = text
        self.calls = 0

    def transcribe(self, pcm):
        self.calls += 1
        return self.text


def make_relay(stt_text):
    cfg = vr.load_config(str(ROOT / "relay" / "voice_config.example.json"))
    cfg["wake"]["energy_threshold"] = 500
    return vr.Relay(cfg, stt=FakeSTT(stt_text),
                    assistant_fn=lambda c, t: "ok",
                    tts_fn=lambda c, t, p: Path(p).write_bytes(b"RIFF"))


def test_energy_gate_silence_is_not_transcribed():
    relay = make_relay("Jarvis")
    st = relay.station("living")
    relay.accept_segment("living", ["Jarvis", "Computer"],
                         pcm_for_amplitude(10))
    assert relay.stt.calls == 0, "silence must never reach the speech engine"
    assert st.mode == "idle"


def test_first_configured_name_wakes():
    relay = make_relay("Jarvis, what time is it")
    st = relay.station("living")
    relay.accept_segment("living", ["Jarvis", "Computer"],
                         pcm_for_amplitude(5000))
    assert st.mode == "listening"
    assert st.wake_name == "Jarvis"


def test_second_configured_name_wakes():
    relay = make_relay("Computer, lights please")
    st = relay.station("living")
    relay.accept_segment("living", ["Jarvis", "Computer"],
                         pcm_for_amplitude(5000))
    assert st.mode == "listening"
    assert st.wake_name == "Computer"


def test_unconfigured_name_does_not_wake():
    relay = make_relay("Alexa, what time is it")
    st = relay.station("living")
    relay.accept_segment("living", ["Jarvis", "Computer"],
                         pcm_for_amplitude(5000))
    assert st.mode == "idle"
    assert st.wake_name is None


def test_matcher_is_word_bounded_and_case_insensitive():
    assert vr.find_wake_name("hey jarvis, hi", ["Jarvis"]) == "Jarvis"
    assert vr.find_wake_name("JARVIS!", ["Jarvis"]) == "Jarvis"
    assert vr.find_wake_name("jarvison the butler", ["Jarvis"]) is None
    assert vr.find_wake_name("the computer says", ["Jarvis"]) is None
    assert vr.find_wake_name("", ["Jarvis"]) is None


def test_window_is_rolling_and_bounded():
    relay = make_relay("nothing here")
    st = relay.station("living")
    seg = pcm_for_amplitude(5000)
    for _ in range(6):
        relay.accept_segment("living", ["Jarvis"], seg)
    max_bytes = int(relay.cfg["wake"]["window_seconds"]
                    * vr.SAMPLE_RATE * 2)
    assert len(st.window) <= max_bytes


def test_audio_path_writes_no_audio_to_disk():
    src = RELAY_PATH.read_text()
    # The only file writes in the relay are the synthesized reply WAV
    # (a temp file, deleted after read) and the TTS text scratch file.
    # The microphone path must not open files at all.
    accept = src[src.index("def accept_segment"):src.index("def _check_wake")]
    assert "open(" not in accept
    assert "tempfile" not in accept
    # Transcription takes an in-memory array, not a file path.
    assert "np.array(samples" in src or "np.array" in src


def test_parse_names_list():
    assert vr.parse_names("Jarvis,Computer") == ["Jarvis", "Computer"]
    assert vr.parse_names(" Jarvis , Computer ,") == ["Jarvis", "Computer"]
    assert vr.parse_names("") == []
    assert vr.parse_names(None) == []
