#!/usr/bin/env bash
# StationKiosk build: plain SDK tools, no Gradle.
# Needs: a JDK (JAVA_HOME) and an Android SDK with platform android-34
# and build-tools 34.0.0 (ANDROID_SDK_ROOT). Produces StationKiosk.apk.
set -euo pipefail
cd "$(dirname "$0")"

SDK="${ANDROID_SDK_ROOT:-$HOME/tools/android-sdk}"
BT="$SDK/build-tools/34.0.0"
AJAR="$SDK/platforms/android-34/android.jar"
export JAVA_HOME="${JAVA_HOME:-$HOME/tools/jdk17}"
export PATH="$JAVA_HOME/bin:$BT:$PATH"

OUT=build
rm -rf "$OUT"
mkdir -p "$OUT/classes" "$OUT/dex" "$OUT/gen"

if [ ! -f stationkiosk.keystore ]; then
  keytool -genkeypair -keystore stationkiosk.keystore -alias stationkiosk \
    -keyalg RSA -keysize 2048 -validity 10000 \
    -storepass stationkiosk -keypass stationkiosk \
    -dname "CN=Station Kiosk"
fi

echo "== aapt2 compile/link =="
aapt2 compile --dir res -o "$OUT/res.zip"
aapt2 link -o "$OUT/app-unsigned.apk" -I "$AJAR" \
  --manifest AndroidManifest.xml "$OUT/res.zip" \
  --java "$OUT/gen" \
  --min-sdk-version 22 --target-sdk-version 28 \
  --version-code 1 --version-name 1.0

echo "== javac =="
find src "$OUT/gen" -name "*.java" > "$OUT/sources.txt"
javac -source 8 -target 8 -bootclasspath "$AJAR" -d "$OUT/classes" @"$OUT/sources.txt"

echo "== d8 =="
d8 --min-api 22 --lib "$AJAR" --output "$OUT/dex" $(find "$OUT/classes" -name "*.class")

echo "== package/sign =="
cp "$OUT/app-unsigned.apk" "$OUT/app-with-dex.apk"
# The dex must sit at the archive root as classes.dex — an entry like
# dex/classes.dex is invisible to the installer (INSTALL_FAILED_DEXOPT
# on Android 5.x, found in the US-HA-25 live run).
(cd "$OUT/dex" && zip -q ../app-with-dex.apk classes.dex)
zipalign -f 4 "$OUT/app-with-dex.apk" "$OUT/app-aligned.apk"
apksigner sign --ks stationkiosk.keystore \
  --ks-pass pass:stationkiosk --key-pass pass:stationkiosk \
  --out StationKiosk.apk "$OUT/app-aligned.apk"
apksigner verify StationKiosk.apk
ls -la StationKiosk.apk
echo "BUILD OK"
