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
| US-HA-31 | 1. Default design renders exactly as before | test_default_is_google_design, test_both_designs_have_scoped_rules, test_live_criterion_1_default_matches_pre_refactor | ui/index.html (base structure + dark design scope) |
| US-HA-31 | 2. Light selection applies only the light design | test_both_designs_have_scoped_rules, test_component_visual_rules_are_scoped, test_live_criterion_2_light_applies_only_light | ui/index.html (light design scope) |
| US-HA-31 | 3. Identical data and controls in both designs | test_single_shared_implementation, test_controls_and_hooks_intact, test_live_criterion_3_controls_work_both_skins | ui/index.html (one shared script; skins are CSS only) |
| US-HA-31 | 4. Doorbell alert pops in the active design and returns | test_controls_and_hooks_intact, test_live_criterion_4_doorbell_both_skins | ui/index.html (doorbell view styled per design) |
| US-HA-31 | 5. Unknown skin name falls back to the default | test_skin_param_is_read_once, test_design_tokens_present | ui/index.html (skin resolution block) |
| US-HA-31 | 6. No component visual rule outside a skin scope | test_component_visual_rules_are_scoped | ui/index.html (base layer is structural only) |
| US-HA-29 | 1. Light surfaces, neutral page background | test_light_surface_colors | ui/index.html (light design scope) |
| US-HA-29 | 2. White cards, radii of at least 24px, soft shadows | test_large_rounded_corners, test_light_surface_colors | ui/index.html (light design scope) |
| US-HA-29 | 3. System sans type, sentence-case headings | test_apple_scope_covers_every_view (group-title rule in scope) | ui/index.html (light design scope) |
| US-HA-29 | 4. Warm amber marks a light that is on | test_warm_accent_for_on_lights | ui/index.html (.tile.on in light scope) |
| US-HA-29 | 5. Frosted chips, pills, and captions | test_apple_scope_covers_every_view | ui/index.html (ambient pills, camera caption pill) |
| US-HA-29 | 6. No vendor assets, fonts, or marks | test_no_vendor_assets | ui/index.html (original CSS values only) |
| US-HA-29 | 7. Renders unbroken on the old WebView | test_live_criterion_7_renders_unbroken_on_tablet | Live record (screenshots from the 2018 tablet) |
| US-HA-30 | 1. Cast session shows the light station view | test_cast_payload_views, test_live_criterion_1_cast_session_apple | ui/cast/cast-dashboard.json, ui/cast/apply_cast.py |
| US-HA-30 | 2. Cast session shows the dark station view | test_cast_payload_views, test_live_criterion_2_cast_session_google | ui/cast/cast-dashboard.json, ui/cast/apply_cast.py |
| US-HA-30 | 3. A tap on the physical display drives the page | test_live_criterion_3_tap_on_the_display (STAGED — needs a hand on the display) | House cast receiver + station page (same tap path as US-HA-31 criterion 3) |
| US-HA-30 | 4. Test display restored to its prior house view | test_live_criterion_4_display_restored | ui/cast/apply_cast.py (restore command) |
| US-HA-30 | 5. Route recorded; payload never touches the house dashboard | test_no_cast_payload_touches_house_dashboard, test_apply_script_uses_house_cast_route | ui/cast/ (station-clone dashboard only) |
| US-HA-32 | 1. Fresh install reports the default wake-name list | test_wake_names_setting_with_default_list | MainActivity (KEY_WAKE_NAMES / DEFAULT_WAKE_NAMES) |
| US-HA-32 | 2. Settings edit changes the reported list | test_settings_screen_edits_the_list | SettingsActivity wakeNamesField |
| US-HA-32 | 3. Provisioning extra sets the list | test_wake_names_can_be_provisioned | MainActivity launch extras |
| US-HA-32 | 4. List persists across restart | test_wake_names_setting_with_default_list (stored preference) | SharedPreferences KEY_WAKE_NAMES |
| US-HA-32 | 5. Both configured names reach the relay | test_app_reports_names_to_relay, test_relay_reads_names_from_the_request_not_a_constant | MainActivity postSegment (X-Wake-Names header); relay parse_names |
| US-HA-32 | 6. No wake name treated as a constant | test_no_hardcoded_detection_name | All sources (default value only) |
| US-HA-33 | 1. Listening state shows in the active skin | test_page_has_voice_overlay_in_both_skins, live record | ui/index.html voice overlay (both skin scopes) |
| US-HA-33 | 2. Utterance answered and spoken on the tablet | test_full_exchange_state_machine, test_page_polls_state_and_plays_reply, live record (assistant leg — see live record) | relay/voice_relay.py; ui/index.html pollVoice |
| US-HA-33 | 3. Exchange shown briefly, then ambient returns | test_page_polls_state_and_plays_reply, live record | relay expire(); ui/index.html overlay |
| US-HA-33 | 4. Unconfigured name does not wake | test_unconfigured_name_does_not_wake (US-HA-35 suite), live record | relay find_wake_name |
| US-HA-33 | 5. Failure shows honestly instead of hanging | test_failed_exchange_lands_in_error_state, live record | relay _finish_exchange error branch |
| US-HA-33 | 6. Exchange completes on both stations | test_live_exchanges_recorded (live record — PARTIAL: see live record for what is proven per station) | Both tablets, live |
| US-HA-33 | 7. Mic denied/unavailable: face works, voice reports unavailable | test_permission_denied_is_honest_not_fatal, test_microphone_permission_declared_and_requested | MainActivity startVoice / voiceState |
| US-HA-34 | 1. Example config is complete and generic | test_example_config_shape_and_genericness | relay/voice_config.example.json |
| US-HA-34 | 2. Anthropic wire format honored | test_anthropic_wire_format | relay call_assistant |
| US-HA-34 | 3. OpenAI-compatible wire format honored | test_openai_wire_format | relay call_assistant |
| US-HA-34 | 4. Persona change needs no code edit | test_persona_change_needs_no_code_edit | relay call_assistant (config-driven) |
| US-HA-34 | 5. No assistant details on the tablet | test_no_assistant_details_on_tablet_side | MainActivity, ui/index.html (source check) |
| US-HA-34 | 6. Unreachable backend is an honest failure | test_unreachable_backend_is_an_honest_error | relay call_assistant / AssistantError |
| US-HA-35 | 1. Idle audio checked on the relay only, never sent out | test_audio_path_writes_no_audio_to_disk, live record | relay accept_segment / _check_wake |
| US-HA-35 | 2. No-name audio discarded, no assistant call | test_window_is_rolling_and_bounded, test_unconfigured_name_does_not_wake | relay rolling window |
| US-HA-35 | 3. Each configured name wakes and is reported | test_first_configured_name_wakes, test_second_configured_name_wakes, live record | relay _check_wake |
| US-HA-35 | 4. Unconfigured name does not wake | test_unconfigured_name_does_not_wake, live record | relay find_wake_name |
| US-HA-35 | 5. Silence is never transcribed | test_energy_gate_silence_is_not_transcribed | relay energy gate |
| US-HA-35 | 6. Only exchange text retained; window cleared | test_window_cleared_after_exchange (regression for the Dec 18 live phantom-wake defect) | relay _finish_exchange / expire |
| US-HA-36 | 1. Manifest carries MAIN + LAUNCHER + HOME + DEFAULT (source and built APK) | test_manifest_main_activity_declares_home_category, test_built_apk_manifest_carries_home_category | AndroidManifest.xml (.MainActivity intent filter) |
| US-HA-36 | 2. StationKiosk set as home activity; HOME shows the face | test_live_criterion_2_home_activity_set_on_both_stations, live record | Operator step per station (commands + undo in docs/live-verification.md) — verdict PARTIAL: Fire OS pins its own launcher as resolved home on both tablets, so the outcome is carried by the guard (criterion 3) |
| US-HA-36 | 3. A cover past the 15s grace is self-healed within one 10s guard interval | test_guard_constants_interval_and_grace, test_guard_relaunches_main_activity_to_front, test_guard_tracks_own_lifecycle_state, test_guard_restarts_grace_clock_after_each_reassert, test_live_criterion_3_cover_is_self_healed | MainActivity guardLoop / guardCheck / reassertForeground + ForegroundState |
| US-HA-36 | 4. The app's own settings screen is exempt from the guard | test_settings_screen_marks_itself_resumed, test_guard_checks_settings_exemption, test_live_criterion_4_settings_screen_exempt | SettingsActivity onResume/onPause + MainActivity.guardCheck |
| US-HA-36 | 5. /status reports reassert_count and last_reassert_ms | test_status_json_reports_reassert_counters, test_live_criterion_5_status_reports_counters | MainActivity.statusJson |
| US-HA-36 | 6. The counters survive an app restart (persisted preferences) | test_reassert_counters_are_persisted_preferences, test_live_criterion_6_count_survives_restart | MainActivity KEY_REASSERT_COUNT / KEY_LAST_REASSERT_MS preferences |
| US-HA-36 | 7. Face up and uncovered: the guard does nothing | test_live_criterion_7_no_interference_when_face_up | MainActivity.guardCheck early returns |
