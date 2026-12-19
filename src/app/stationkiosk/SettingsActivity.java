package app.stationkiosk;

import android.app.Activity;
import android.content.SharedPreferences;
import android.os.Bundle;
import android.view.View;
import android.widget.ArrayAdapter;
import android.widget.Button;
import android.widget.EditText;
import android.widget.LinearLayout;
import android.widget.ScrollView;
import android.widget.Spinner;
import android.widget.TextView;

/**
 * Minimal settings screen: start URL, station name, report base URL.
 * Reachable from the app launcher; the kiosk itself never shows it.
 */
public class SettingsActivity extends Activity {

    private EditText urlField;
    private EditText stationField;
    private EditText baseField;
    private EditText wakeNamesField;
    private Spinner skinSpinner;

    public static final String[] SKINS = {"google", "apple"};

    @Override
    protected void onCreate(Bundle savedInstanceState) {
        super.onCreate(savedInstanceState);

        SharedPreferences p = getSharedPreferences(MainActivity.PREFS, MODE_PRIVATE);

        LinearLayout root = new LinearLayout(this);
        root.setOrientation(LinearLayout.VERTICAL);
        int pad = (int) (16 * getResources().getDisplayMetrics().density);
        root.setPadding(pad, pad, pad, pad);

        root.addView(label("Start URL"));
        urlField = field(p.getString(MainActivity.KEY_URL, MainActivity.DEFAULT_URL));
        root.addView(urlField);

        root.addView(label("Station name (used in status reports)"));
        stationField = field(p.getString(MainActivity.KEY_STATION, MainActivity.DEFAULT_STATION));
        root.addView(stationField);

        root.addView(label("Dashboard server base URL (status reports go to its /api)"));
        baseField = field(p.getString(MainActivity.KEY_REPORT_BASE, MainActivity.DEFAULT_REPORT_BASE));
        root.addView(baseField);

        root.addView(label("Wake names for the voice interface (comma-separated list)"));
        wakeNamesField = field(p.getString(MainActivity.KEY_WAKE_NAMES,
                MainActivity.DEFAULT_WAKE_NAMES));
        root.addView(wakeNamesField);

        root.addView(label("Skin (the dashboard design this station shows)"));
        skinSpinner = new Spinner(this);
        ArrayAdapter<String> adapter = new ArrayAdapter<String>(
                this, android.R.layout.simple_spinner_item, SKINS);
        adapter.setDropDownViewResource(android.R.layout.simple_spinner_dropdown_item);
        skinSpinner.setAdapter(adapter);
        String savedSkin = p.getString(MainActivity.KEY_SKIN, MainActivity.DEFAULT_SKIN);
        for (int i = 0; i < SKINS.length; i++) {
            if (SKINS[i].equals(savedSkin)) {
                skinSpinner.setSelection(i);
                break;
            }
        }
        root.addView(skinSpinner);

        Button save = new Button(this);
        save.setText("Save and open kiosk");
        save.setOnClickListener(new View.OnClickListener() {
            @Override public void onClick(View v) {
                SharedPreferences.Editor e =
                        getSharedPreferences(MainActivity.PREFS, MODE_PRIVATE).edit();
                e.putString(MainActivity.KEY_URL, urlField.getText().toString().trim());
                e.putString(MainActivity.KEY_STATION, stationField.getText().toString().trim());
                e.putString(MainActivity.KEY_REPORT_BASE, baseField.getText().toString().trim());
                e.putString(MainActivity.KEY_WAKE_NAMES,
                        wakeNamesField.getText().toString().trim());
                e.putString(MainActivity.KEY_SKIN,
                        String.valueOf(skinSpinner.getSelectedItem()));
                e.apply();
                finish();
            }
        });
        root.addView(save);

        ScrollView scroll = new ScrollView(this);
        scroll.addView(root);
        setContentView(scroll);
    }

    @Override
    protected void onResume() {
        super.onResume();
        // The foreground guard (US-HA-36) stands down while the app's
        // own settings screen is the resumed activity.
        ForegroundState.settingsResumed = true;
    }

    @Override
    protected void onPause() {
        ForegroundState.settingsResumed = false;
        super.onPause();
    }

    private TextView label(String text) {
        TextView t = new TextView(this);
        t.setText(text);
        return t;
    }

    private EditText field(String value) {
        EditText e = new EditText(this);
        e.setText(value);
        e.setSingleLine(true);
        return e;
    }
}
