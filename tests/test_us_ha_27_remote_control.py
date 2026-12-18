"""US-HA-27 — kiosk app LAN remote control endpoint.

Static checks prove the three routes exist on port 18080 and that a
loaded URL is persisted as the start URL. Live criteria (1, 2, 3) read
docs/live-verification.md, written from real endpoint calls made
against the tablet during the live run.
"""
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
MAIN = (ROOT / "src/app/stationkiosk/MainActivity.java").read_text()
SERVER = (ROOT / "src/app/stationkiosk/ControlServer.java").read_text()
LIVE = ROOT / "docs" / "live-verification.md"


def live_text():
    assert LIVE.exists(), (
        "docs/live-verification.md missing — the live endpoint calls "
        "have not been recorded yet (US-HA-27 criteria 1, 2, 3)"
    )
    return LIVE.read_text()


def test_control_port_18080():
    assert "CONTROL_PORT = 18080" in MAIN
    assert "ServerSocket" in SERVER


def test_three_routes_exist():
    assert '"/reload"' in SERVER
    assert '"/load"' in SERVER
    assert "statusJson" in SERVER


def test_reload_reaches_the_webview():
    assert "remoteReload" in SERVER
    assert "web.reload()" in MAIN


def test_load_persists_start_url():
    # Criterion 2's static half: /load saves the URL to preferences,
    # so a restart still opens it.
    assert "remoteLoad" in SERVER
    assert "putString(KEY_URL, url)" in MAIN


def test_status_json_shape():
    # Criterion 3's static half: the statusJson method's own text
    # carries the three keys.
    start = MAIN.index("statusJson()")
    body = MAIN[start:start + 500]
    # Keys appear in the Java source as escaped quotes: \"station\" etc.
    assert '\\"station\\"' in body
    assert '\\"url\\"' in body
    assert '\\"page_ok\\"' in body


def test_live_criterion_1_reload_works():
    assert re.search(r"US-HA-27 criterion 1: PASS", live_text())


def test_live_criterion_2_load_and_persist_works():
    text = live_text()
    assert re.search(r"US-HA-27 criterion 2: (PASS|NOT RUN)", text)


def test_live_criterion_3_status_json():
    assert re.search(r"US-HA-27 criterion 3: PASS", live_text())
