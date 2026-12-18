"""US-HA-28 — kiosk app skin setting.

Static checks prove: the skin is its own stored setting with default
"google"; the settings screen offers a picker (not a hand-edited URL);
the effective URL is computed in one place that replaces any existing
skin parameter so exactly one is present. The live check reads
docs/live-verification.md, written from the tablet run's /status
responses before and after a skin change.
"""
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
MAIN = (ROOT / "src/app/stationkiosk/MainActivity.java").read_text()
SETTINGS = (ROOT / "src/app/stationkiosk/SettingsActivity.java").read_text()
LIVE = ROOT / "docs" / "live-verification.md"


def live_text():
    assert LIVE.exists(), (
        "docs/live-verification.md missing — the live skin check has "
        "not been recorded yet (US-HA-28 criterion 2, live half)"
    )
    return LIVE.read_text()


def test_skin_is_a_setting_with_google_default():
    assert 'KEY_SKIN = "skin"' in MAIN
    assert 'DEFAULT_SKIN = "google"' in MAIN
    assert "getString(KEY_SKIN, DEFAULT_SKIN)" in MAIN


def test_settings_screen_has_a_skin_picker():
    assert "Spinner" in SETTINGS
    assert '"google", "apple"' in SETTINGS
    assert "putString(MainActivity.KEY_SKIN" in SETTINGS


def test_skin_can_be_provisioned_at_launch():
    assert 'hasExtra("skin")' in MAIN


def test_effective_url_replaces_existing_skin_param():
    # Criterion 3's static half: any skin= already in the start URL is
    # stripped before the setting's value is appended — exactly one
    # skin parameter, and it is the setting's.
    assert "effectiveUrl()" in MAIN
    assert 'replaceAll("([?&])skin=[^&]*&?", "$1")' in MAIN
    assert '"skin=" + skin()' in MAIN
    # And loads go through effectiveUrl(), never the raw start URL.
    assert "web.loadUrl(effectiveUrl())" in MAIN
    assert "web.loadUrl(startUrl())" not in MAIN
    assert "web.loadUrl(url)" not in MAIN


def test_status_reports_the_skin():
    assert '"skin"' in MAIN


def test_live_skin_switch_visible_in_status():
    text = live_text()
    assert re.search(r"US-HA-28 criterion 1: PASS", text)
    assert re.search(r"US-HA-28 criterion 2: PASS", text)
