#!/bin/bash
# Packs dist/Kapis.app into dist/Kapis-<version>.dmg, with a shortcut to Applications.
set -euo pipefail
cd "$(dirname "$0")/.."

VERSION="${VERSION:-$(cat VERSION)}"
STAGE="$(mktemp -d)"
trap 'rm -rf "$STAGE"' EXIT
cp -R dist/Kapis.app "$STAGE/"
ln -s /Applications "$STAGE/Applications"
DMG="dist/Kapis-$VERSION.dmg"
rm -f "$DMG"
hdiutil create -volname kapis -srcfolder "$STAGE" -format UDZO -quiet "$DMG"
[[ -z "${SIGN_IDENTITY:-}" ]] || codesign --timestamp --sign "$SIGN_IDENTITY" "$DMG"
shasum -a 256 "$DMG"
