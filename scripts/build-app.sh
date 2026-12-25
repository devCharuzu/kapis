#!/bin/bash
# Builds dist/Kapis.app for Intel and Apple silicon Macs, on macOS 14 and later.
#
#   scripts/build-app.sh                 signed for this Mac only
#   SIGN_IDENTITY="Developer ID Application: …" scripts/build-app.sh
set -euo pipefail
cd "$(dirname "$0")/.."

VERSION="${VERSION:-$(cat VERSION)}"
APP="dist/Kapis.app"
ARCHS=(--arch arm64 --arch x86_64)

swift build -c release --product Kapis "${ARCHS[@]}"
BIN="$(swift build -c release --product Kapis "${ARCHS[@]}" --show-bin-path)/Kapis"

rm -rf "$APP"
mkdir -p "$APP/Contents/MacOS" "$APP/Contents/Resources"
cp "$BIN" "$APP/Contents/MacOS/Kapis"
cp -R Frames "$APP/Contents/Resources/Frames"
cp Resources/AppIcon.icns Resources/wordmark.png "$APP/Contents/Resources/"
cp LICENSE "$APP/Contents/Resources/LICENSE.txt"
sed "s/__VERSION__/$VERSION/g; s/__BUILD__/${BUILD_NUMBER:-1}/g" Resources/Info.plist > "$APP/Contents/Info.plist"
plutil -lint "$APP/Contents/Info.plist"

if [[ -n "${SIGN_IDENTITY:-}" ]]; then
  codesign --force --options runtime --timestamp --sign "$SIGN_IDENTITY" "$APP"
else
  codesign --force --sign - "$APP"
fi
codesign --verify --strict "$APP"
lipo -archs "$APP/Contents/MacOS/Kapis"
echo "Built $APP $VERSION"
