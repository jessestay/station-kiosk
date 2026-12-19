"""US-HA-32 — configurable wake names (a list) for Computer.

Static checks prove: the names are one stored preference holding a
comma-separated list with the shipped default "Jarvis,Computer"; the
settings screen edits the list; provisioning can push it; the app
reports the list to the relay with its audio segments and in its
status; and no code path treats a specific name as a constant outside
the default value.
"""
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
MAIN = (ROOT / "src/app/stationkiosk/MainActivity.java").read_text()
SETTINGS = (ROOT / "src/app/stationkiosk/SettingsActivity.java").read_text()
RELAY = (ROOT / "relay" / "voice_relay.py").read_text()


def test_wake_names_setting_with_default_list():
    assert 'KEY_WAKE_NAMES = "wake_names"' in MAIN
    assert 'DEFAULT_WAKE_NAMES = "Jarvis,Computer"' in MAIN
    assert "getString(KEY_WAKE_NAMES, DEFAULT_WAKE_NAMES)" in MAIN


def test_settings_screen_edits_the_list():
    assert "wakeNamesField" in SETTINGS
    assert "putString(MainActivity.KEY_WAKE_NAMES" in SETTINGS


def test_wake_names_can_be_provisioned():
    assert 'hasExtra("wake_names")' in MAIN
    assert 'putString(KEY_WAKE_NAMES, launch.getStringExtra("wake_names"))' in MAIN


def test_app_reports_names_to_relay():
    # Every audio segment carries the configured list so the relay
    # detects exactly the names the owner set.
    assert "X-Wake-Names" in MAIN
    assert "wakeNames()" in MAIN
    # And the status JSON reports them for verification.
    assert '"wake_names"' in MAIN


def test_relay_reads_names_from_the_request_not_a_constant():
    assert "X-Wake-Names" in RELAY
    assert "parse_names" in RELAY


def test_no_hardcoded_detection_name():
    # Outside the shipped default in MainActivity and the example
    # config, neither the app nor the relay may treat a wake name as
    # a constant (no name baked into detection or prompts).
    for src_name, src in (("MainActivity", MAIN), ("Settings", SETTINGS),
                          ("relay", RELAY)):
        for line in src.splitlines():
            if '"Jarvis"' in line or "'Jarvis'" in line:
                assert "DEFAULT_WAKE_NAMES" in line, (src_name, line)
            if re.search(r'"Computer"', line):
                assert "DEFAULT_WAKE_NAMES" in line, (src_name, line)
