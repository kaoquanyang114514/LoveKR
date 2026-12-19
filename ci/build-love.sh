#!/usr/bin/env bash
# Build the KRFL iOS player from official LÖVE 11.5 iOS sources + prebuilt
# Apple libraries. Runs on a macOS GitHub Actions runner.
#
# Env:
#   LOVE_VERSION       LÖVE release tag (default 11.5)
#   BUNDLE_ID          app bundle identifier
#   APP_NAME           product name (app folder name)
#   MARKETING_VERSION  CFBundleShortVersionString
#   GAME_LOVE          path to the game.love to bundle (default: game/test-game.love)
set -euo pipefail

LOVE_VERSION="${LOVE_VERSION:-11.5}"
BUNDLE_ID="${BUNDLE_ID:-com.fluid.krfl}"
APP_NAME="${APP_NAME:-KRFL}"
MARKETING_VERSION="${MARKETING_VERSION:-8.0.5}"
GAME_LOVE="${GAME_LOVE:-game/test-game.love}"

ROOT="$(cd "$(dirname "$0")/.." && pwd)"
WORK="$ROOT/build/love-work"
mkdir -p "$WORK"
cd "$WORK"

echo "== 1. download LÖVE ${LOVE_VERSION} iOS source + apple libraries =="
dl() {
  # dl <url> <out>
  local url="$1" out="$2" i
  for i in 1 2 3 4 5; do
    if curl -fSL --retry 3 --connect-timeout 30 -o "$out" "$url"; then return 0; fi
    echo "retry $i for $url"; sleep 5
  done
  return 1
}

if [ ! -d love-src ]; then
  dl "https://github.com/love2d/love/releases/download/${LOVE_VERSION}/love-${LOVE_VERSION}-ios-source.zip" love-ios-source.zip
  ditto -x -k love-ios-source.zip love-src-extracted
  # archive may contain a top folder or be the tree itself
  if [ -d love-src-extracted/platform/xcode ]; then
    mv love-src-extracted love-src
  else
    mv love-src-extracted/* love-src
  fi
fi
ls love-src/platform/xcode

if [ ! -d apple-libs ]; then
  dl "https://github.com/love2d/love/releases/download/${LOVE_VERSION}/love-${LOVE_VERSION}-apple-libraries.zip" love-apple-libraries.zip
  ditto -x -k love-apple-libraries.zip apple-libs
fi
find apple-libs -maxdepth 3 -name "*.xcframework" -o -maxdepth 3 -name "*.framework" | head -20

echo "== 2. place xcframeworks into platform/xcode/ios/libraries =="
LIBDIR="love-src/platform/xcode/ios/libraries"
mkdir -p "$LIBDIR"
found=0
while IFS= read -r fw; do
  name="$(basename "$fw")"
  if [ ! -e "$LIBDIR/$name" ]; then
    ditto "$fw" "$LIBDIR/$name"
  fi
  found=$((found+1))
done < <(find apple-libs -type d -name "*.xcframework" -maxdepth 4)
echo "placed $found xcframeworks"
test "$found" -ge 5 || { echo "FATAL: too few frameworks found"; exit 1; }
ls "$LIBDIR"

echo "== 3. patch project (bundle id, orientation, plist) =="
python3 "$ROOT/ci/patch-love.py" "$WORK/love-src" "$BUNDLE_ID" "$APP_NAME" "$MARKETING_VERSION"

echo "== 4. app icon =="
ICON_DIR="love-src/platform/xcode/Images.xcassets/iOS AppIcon.appiconset"
python3 "$ROOT/ci/make_icon.py" "$WORK/newicons"
cp "$WORK"/newicons/*.png "$ICON_DIR/"

echo "== 5. xcodebuild love-ios (unsigned) =="
cd love-src/platform/xcode
xcodebuild \
  -project love.xcodeproj \
  -target love-ios \
  -configuration Release \
  -sdk iphoneos \
  -derivedDataPath "$WORK/derived" \
  IPHONEOS_DEPLOYMENT_TARGET=13.0 \
  PRODUCT_NAME="$APP_NAME" \
  PRODUCT_BUNDLE_IDENTIFIER="$BUNDLE_ID" \
  MARKETING_VERSION="$MARKETING_VERSION" \
  CODE_SIGNING_ALLOWED=NO CODE_SIGNING_REQUIRED=NO CODE_SIGN_IDENTITY="" \
  build 2>&1 | tail -80

APP="$WORK/derived/Build/Products/Release-iphoneos/$APP_NAME.app"
test -d "$APP" || { echo "FATAL: app not found at $APP"; ls "$WORK/derived/Build/Products/Release-iphoneos" || true; exit 1; }

echo "== 6. bundle game.love into app Resources =="
test -f "$ROOT/$GAME_LOVE" || { echo "FATAL: $ROOT/$GAME_LOVE missing"; exit 1; }
cp "$ROOT/$GAME_LOVE" "$APP/game.love"
ls -la "$APP" | head -30

echo "== 7. verify dynamic frameworks embedded =="
BIN="$APP/$APP_NAME"
otool -L "$BIN" || true
# if third-party dynamic frameworks are referenced, embed their arm64 slices
mkdir -p "$APP/Frameworks"
for fwname in SDL2 Lua OpenAL-Soft freetype theora ogg vorbis mpg123 modplug libmodplug love; do
  if otool -L "$BIN" | grep -q "@rpath/${fwname}.framework"; then
    src_fw="$(find "$WORK/love-src/platform/xcode/ios/libraries" -maxdepth 2 -name "${fwname}.framework" | head -1)"
    if [ -z "$src_fw" ]; then
      # xcframework: extract the ios-arm64 slice
      xcf="$(find "$WORK/love-src/platform/xcode/ios/libraries" -maxdepth 2 -name "${fwname}.xcframework" | head -1)"
      [ -n "$xcf" ] || continue
      slice="$(find "$xcf" -maxdepth 2 -type d -name "ios-arm64" | head -1)"
      [ -n "$slice" ] || continue
      src_fw="$(find "$slice" -maxdepth 1 -type d -name "${fwname}.framework" | head -1)"
    fi
    if [ -n "$src_fw" ] && [ ! -e "$APP/Frameworks/${fwname}.framework" ]; then
      ditto "$src_fw" "$APP/Frameworks/${fwname}.framework"
      echo "embedded $fwname"
    fi
  fi
done

echo "== 8. package IPA =="
IPA_DIR="$ROOT/dist"
mkdir -p "$IPA_DIR/Payload"
rm -rf "$IPA_DIR/Payload"/*
ditto "$APP" "$IPA_DIR/Payload/$APP_NAME.app"
cd "$IPA_DIR"
zip -qry "$APP_NAME-unsigned.ipa" Payload
rm -rf Payload
cd "$ROOT"
ls -la "$IPA_DIR/$APP_NAME-unsigned.ipa"
echo "IPA_READY $IPA_DIR/$APP_NAME-unsigned.ipa"
