package app.stationkiosk;

/**
 * Foreground bookkeeping for the foreground guard (US-HA-36).
 *
 * The guard's only question is "is the station face the resumed
 * activity right now?" -- and the app's own lifecycle answers it, so
 * no usage-stats permission and no polling of other packages is
 * needed. MainActivity and SettingsActivity keep these fields
 * current from their onResume/onPause; the guard loop in
 * MainActivity reads them.
 *
 * mainPausedAtMs is the wall-clock time MainActivity last paused
 * (0 while it is resumed). The guard compares it against its grace
 * period, and the re-assert path rewrites it so a cover that cannot
 * be displaced is retried at most once per grace period.
 */
final class ForegroundState {

    static volatile boolean mainResumed = false;
    static volatile boolean settingsResumed = false;
    static volatile long mainPausedAtMs = 0;

    private ForegroundState() { }
}
