#!/usr/bin/env bash
set -euo pipefail

ROOT="$(cd "$(dirname "$0")/.." && pwd)"
BASE="$HOME/workspace/toolchains"
export JAVA_HOME="${JAVA_HOME:-$BASE/jdk17}"
export ANDROID_HOME="${ANDROID_HOME:-$BASE/android-sdk}"
export PATH="$JAVA_HOME/bin:$ANDROID_HOME/platform-tools:$PATH"

BUILD_TOOLS="$ANDROID_HOME/build-tools/35.0.0"
PLATFORM="$ANDROID_HOME/platforms/android-35/android.jar"
NDK="$ANDROID_HOME/ndk/27.2.12479018"
CLANG="$NDK/toolchains/llvm/prebuilt/linux-x86_64/bin/aarch64-linux-android26-clang++"
OUT="$ROOT/build"
mkdir -p "$OUT/classes" "$OUT/dex" "$OUT/lib/arm64-v8a"

# Native arm64 bridge (+ guest loader; Unicorn static lib when available)
UNICORN_LIB="${UNICORN_LIB:-$ROOT/third_party/unicorn-build/libunicorn.a}"
EXTRA_LIBS=()
if [ -f "$UNICORN_LIB" ]; then EXTRA_LIBS+=("$UNICORN_LIB"); fi
"$CLANG" -O2 -fPIC -shared -std=c++17 -static-libstdc++ \
  -Wl,-z,max-page-size=16384 \
  "$ROOT/android/app/src/main/cpp/bridge.cpp" \
  "$ROOT/android/app/src/main/cpp/guest.cpp" \
  -o "$OUT/lib/arm64-v8a/libzenonia2bridge.so" \
  "${EXTRA_LIBS[@]}" -lGLESv1_CM -llog -landroid -lm

# Java -> dex
find "$ROOT/android/app/src/main/java" -name '*.java' > "$OUT/sources.txt"
javac -source 8 -target 8 -bootclasspath "$PLATFORM" -d "$OUT/classes" @"$OUT/sources.txt"
"$BUILD_TOOLS/d8" --lib "$PLATFORM" --output "$OUT/dex" $(find "$OUT/classes" -name '*.class')

# Package unsigned, add dex + native lib, align, sign with debug key
rm -f "$OUT/zenonia2-unsigned.apk" "$OUT/zenonia2-aligned.apk" "$OUT/zenonia2-pocof6-debug.apk"
ASSET_ARGS=()
if [ -d "$OUT/assets" ]; then ASSET_ARGS+=(-A "$OUT/assets"); fi
RES_ARGS=()
if [ -d "$ROOT/android/app/src/main/res" ]; then
  "$BUILD_TOOLS/aapt2" compile --dir "$ROOT/android/app/src/main/res" -o "$OUT/res.zip"
  RES_ARGS+=("$OUT/res.zip")
fi
"$BUILD_TOOLS/aapt2" link \
  -o "$OUT/zenonia2-unsigned.apk" \
  "${RES_ARGS[@]}" \
  -I "$PLATFORM" \
  "${ASSET_ARGS[@]}" \
  --manifest "$ROOT/android/app/src/main/AndroidManifest.xml" \
  --min-sdk-version 26 --target-sdk-version 35 \
  --version-code "${VERSION_CODE:-3}" --version-name "${VERSION_NAME:-0.3-prototipo}"

cd "$OUT"
zip -q -j zenonia2-unsigned.apk dex/classes.dex
zip -q zenonia2-unsigned.apk lib/arm64-v8a/libzenonia2bridge.so

"$BUILD_TOOLS/zipalign" -f -p 4 zenonia2-unsigned.apk zenonia2-aligned.apk

if [ ! -f "$OUT/debug.keystore" ]; then
  keytool -genkeypair -v -keystore "$OUT/debug.keystore" -storepass android -keypass android \
    -alias androiddebugkey -keyalg RSA -keysize 2048 -validity 10000 \
    -dname "CN=Android Debug,O=Android,C=BR" >/dev/null
fi

"$BUILD_TOOLS/apksigner" sign \
  --ks "$OUT/debug.keystore" --ks-pass pass:android --key-pass pass:android \
  --out "$OUT/zenonia2-pocof6-debug.apk" "$OUT/zenonia2-aligned.apk"

"$BUILD_TOOLS/apksigner" verify --verbose "$OUT/zenonia2-pocof6-debug.apk"
"$BUILD_TOOLS/aapt2" dump badging "$OUT/zenonia2-pocof6-debug.apk" | head -20
unzip -l "$OUT/zenonia2-pocof6-debug.apk"
sha256sum "$OUT/zenonia2-pocof6-debug.apk"
echo "APK_OK $OUT/zenonia2-pocof6-debug.apk"
