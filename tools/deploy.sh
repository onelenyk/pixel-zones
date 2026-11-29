#!/usr/bin/env bash
set -euo pipefail

ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
cd "$ROOT"

export ANDROID_HOME="${ANDROID_HOME:-$HOME/Library/Android/sdk}"
export JAVA_HOME="${JAVA_HOME:-/Users/lenyk/Applications/Android Studio.app/Contents/jbr/Contents/Home}"
GRADLE_BIN="$(echo "$HOME"/.gradle/wrapper/dists/gradle-9.2.1-bin/*/gradle-9.2.1/bin/gradle)"
ADB="$ANDROID_HOME/platform-tools/adb"
AVD="${AVD:-PixelWatch4}"
SERIAL="${SERIAL:-emulator-5554}"
PERIOD="${1:-auto}"
VALIDATOR="$ROOT/tools/wff-validator.jar"
OUT="$ROOT/tools/out"

mkdir -p "$OUT"

if [ ! -f "$VALIDATOR" ]; then
  echo "==> fetch wff-validator.jar"
  curl -sL -o "$VALIDATOR" \
    https://github.com/google/watchface/releases/download/release/wff-validator.jar
fi

echo "==> generate watchface.xml ($PERIOD)"
python3 tools/gen_watchface.py "$PERIOD" app/src/main/res/raw/watchface.xml

echo "==> validate (WFF v2)"
"$JAVA_HOME/bin/java" -jar "$VALIDATOR" 2 --stop-on-fail \
  app/src/main/res/raw/watchface.xml 2>&1 | grep -E "^(SEVERE|INFO)"

echo "==> build"
"$GRADLE_BIN" assembleAutoDebug --no-daemon --console=plain -q

if ! "$ADB" devices | grep -q "^${SERIAL}[[:space:]]*device"; then
  echo "==> $SERIAL not connected, booting $AVD"
  nohup "$ANDROID_HOME/emulator/emulator" -avd "$AVD" -no-snapshot -no-boot-anim \
    > /tmp/emu.log 2>&1 &
  "$ADB" wait-for-device
  until [ "$("$ADB" -s "$SERIAL" shell getprop sys.boot_completed 2>/dev/null | tr -d '\r')" = "1" ]; do
    sleep 2
  done
fi

echo "==> install"
"$ADB" -s "$SERIAL" install -r app/build/outputs/apk/auto/debug/app-auto-debug.apk | tail -1

echo "==> render"
"$ADB" -s "$SERIAL" shell input keyevent KEYCODE_WAKEUP
for attempt in 1 2 3 4 5 6 7 8; do
  "$ADB" -s "$SERIAL" shell am force-stop com.google.android.deskclock 2>/dev/null || true
  "$ADB" -s "$SERIAL" exec-out screencap -p > "$OUT/render-$PERIOD.png" 2>/dev/null
  if python3 tools/check_watchface.py "$OUT/render-$PERIOD.png"; then
    break
  fi
  "$ADB" -s "$SERIAL" shell input keyevent KEYCODE_BACK
  sleep 1
  "$ADB" -s "$SERIAL" shell input swipe 1 226 440 226 80
  sleep 2
done

echo "==> done: $OUT/render-$PERIOD.png"
