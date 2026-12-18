# Requirements traceability — Station Kiosk

Every story maps to its acceptance criteria, the automated tests written
from those criteria, and the code that implements them. Live-only
criteria name their evidence in docs/live-verification.md.

| Story | Criterion | Test(s) | Implementation |
|---|---|---|---|
| US-HA-25 | 1. Fullscreen, no chrome, no watermark | test_fullscreen_no_chrome_flags, test_no_watermark_or_license_machinery, test_live_criterion_1_fullscreen_no_watermark | MainActivity (immersive flags, fullscreen theme) |
| US-HA-25 | 2. Screen stays on while powered | test_screen_stays_on, test_live_criterion_2_screen_stays_on | MainActivity (FLAG_KEEP_SCREEN_ON + wake lock) |
| US-HA-25 | 3. Starts itself after reboot | test_boot_autostart_declared, test_live_criterion_3_boot_autostart | BootReceiver, manifest receiver entry |
| US-HA-25 | 4. Self-reload with capped backoff | test_self_reload_with_capped_backoff | MainActivity (WebViewClient error handling, connectivity receiver) |
| US-HA-25 | 5. One APK for API 22 and API 28 | test_manifest_min_sdk_22_target_28, test_apk_builds_and_is_signed, test_live_criterion_5_installs_on_api22 | AndroidManifest uses-sdk; framework-only code |
| US-HA-25 | 6. Fallback app untouched until tests pass | Process rule — verified in the build report (the incumbent app was never uninstalled or reconfigured during the live run) | — |
| US-HA-26 | 1. Battery state current on the hub | test_reports_three_station_states, test_reporting_loop_is_one_minute, test_live_criterion_1_battery_state_current_on_hub | MainActivity battery loop |
| US-HA-26 | 2. Plugged-in state matches reality | test_reports_three_station_states, test_live_criterion_2_plugged_in_matches_reality | MainActivity battery loop (EXTRA_PLUGGED) |
| US-HA-26 | 3. No hub credential on the tablet | test_no_hub_credential_on_tablet, test_posts_through_dashboard_server_proxy | MainActivity settings keys (start_url, station, report_base, skin — never a credential) |
| US-HA-26 | 4. Reporting resumes after an outage | test_live_criterion_4_reporting_resumes_after_outage | MainActivity battery loop (best-effort, retries every minute) |
| US-HA-27 | 1. GET /reload reloads the page | test_three_routes_exist, test_reload_reaches_the_webview, test_live_criterion_1_reload_works | ControlServer, MainActivity.remoteReload |
| US-HA-27 | 2. GET /load sets and persists a new start URL | test_load_persists_start_url, test_live_criterion_2_load_and_persist_works | ControlServer, MainActivity.remoteLoad |
| US-HA-27 | 3. GET /status returns station/url/page_ok JSON | test_status_json_shape, test_live_criterion_3_status_json | MainActivity.statusJson |
| US-HA-27 | 4. Unreproduced remote-admin features are named | Build-report section (the incumbent's full remote-admin surface — settings writes, screenshot entities, media player, motion detection — is not reproduced; only the three routes are) | — |
| US-HA-28 | 1. Default skin is google | test_skin_is_a_setting_with_google_default, test_live_skin_switch_visible_in_status | MainActivity (KEY_SKIN / DEFAULT_SKIN) |
| US-HA-28 | 2. Picker changes the skin; rest of URL unchanged | test_settings_screen_has_a_skin_picker, test_live_skin_switch_visible_in_status | SettingsActivity skin spinner; MainActivity.effectiveUrl |
| US-HA-28 | 3. Exactly one skin parameter, the setting's value | test_effective_url_replaces_existing_skin_param | MainActivity.effectiveUrl |
| US-HA-28 | 4. Skin persists across restart | test_skin_is_a_setting_with_google_default (stored preference), live record | SharedPreferences KEY_SKIN |
