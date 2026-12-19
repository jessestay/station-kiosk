"""US-HA-34 — configurable assistant backend.

Request building for both wire formats is exercised against the
relay's own call_assistant with a stubbed urlopen, so no network and
no real credential are involved. The example config must stay generic.
"""
import importlib.util
import io
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
RELAY_PATH = ROOT / "relay" / "voice_relay.py"
EXAMPLE = ROOT / "relay" / "voice_config.example.json"

spec = importlib.util.spec_from_file_location("voice_relay", RELAY_PATH)
vr = importlib.util.module_from_spec(spec)
spec.loader.exec_module(vr)

MAIN = (ROOT / "src/app/stationkiosk/MainActivity.java").read_text()
UI = (ROOT / "ui/index.html").read_text()


class FakeResp:
    def __init__(self, payload):
        self.payload = payload

    def __enter__(self):
        return self

    def __exit__(self, *a):
        return False

    def read(self):
        return json.dumps(self.payload).encode()


def run_call(cfg, payload):
    captured = {}

    def fake_urlopen(req, timeout=0):
        captured["url"] = req.full_url
        captured["headers"] = dict(req.header_items())
        captured["body"] = json.loads(req.data.decode())
        return FakeResp(payload)

    orig = vr.urllib.request.urlopen
    vr.urllib.request.urlopen = fake_urlopen
    try:
        reply = vr.call_assistant(cfg, "what time is it")
    finally:
        vr.urllib.request.urlopen = orig
    return reply, captured


def base_cfg(fmt):
    return {"assistant": {"format": fmt, "base_url": "http://assistant.local:9000",
                          "model": "model-x", "persona": "Persona One.",
                          "api_key": "test-key"}}


def test_example_config_shape_and_genericness():
    cfg = json.loads(EXAMPLE.read_text())
    a = cfg["assistant"]
    for field in ("format", "base_url", "model", "persona", "api_key"):
        assert field in a, field
    text = EXAMPLE.read_text()
    assert "staynalive" not in text
    assert "192.168" not in text
    assert a["api_key"] == ""


def test_anthropic_wire_format():
    reply, cap = run_call(base_cfg("anthropic"),
                          {"content": [{"type": "text", "text": "It is noon."}]})
    assert reply == "It is noon."
    assert cap["url"] == "http://assistant.local:9000/v1/messages"
    assert cap["body"]["model"] == "model-x"
    assert cap["body"]["system"] == "Persona One."
    assert cap["body"]["messages"][0]["content"] == "what time is it"
    assert cap["headers"].get("X-api-key") == "test-key"


def test_openai_wire_format():
    reply, cap = run_call(base_cfg("openai"),
                          {"choices": [{"message": {"content": "It is noon."}}]})
    assert reply == "It is noon."
    assert cap["url"] == "http://assistant.local:9000/v1/chat/completions"
    assert cap["body"]["model"] == "model-x"
    assert cap["body"]["messages"][0] == {"role": "system", "content": "Persona One."}
    assert cap["body"]["messages"][1]["content"] == "what time is it"


def test_persona_change_needs_no_code_edit():
    cfg = base_cfg("openai")
    _r, cap1 = run_call(cfg, {"choices": [{"message": {"content": "a"}}]})
    cfg["assistant"]["persona"] = "Persona Two."
    _r, cap2 = run_call(cfg, {"choices": [{"message": {"content": "a"}}]})
    assert cap1["body"]["messages"][0]["content"] == "Persona One."
    assert cap2["body"]["messages"][0]["content"] == "Persona Two."


def test_unreachable_backend_is_an_honest_error():
    def boom(req, timeout=0):
        raise OSError("connection refused")

    orig = vr.urllib.request.urlopen
    vr.urllib.request.urlopen = boom
    try:
        try:
            vr.call_assistant(base_cfg("openai"), "hello")
            raised = None
        except vr.AssistantError as e:
            raised = e
    finally:
        vr.urllib.request.urlopen = orig
    assert raised is not None
    assert "unreachable" in str(raised)


def test_no_assistant_details_on_tablet_side():
    for src in (MAIN, UI):
        assert "chat/completions" not in src
        assert "/v1/messages" not in src
        assert "api_key" not in src
        assert "anthropic" not in src.lower()
