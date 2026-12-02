#!/usr/bin/env bash
# Build the release app and its DMG.
#
# Usage: app/build_release.sh [--skip-payload]
#
# 1. builds the payload (build_payload.sh), unless --skip-payload and one is already there;
# 2. signs every Mach-O file in it (.so, .dylib, executables), ad-hoc until a Developer ID
#    exists. Tauri signs the shell and the app but leaves the files in Resources alone;
# 3. runs `tauri build --bundles app,dmg`, which signs the app (ad-hoc) over the signed parts;
# 4. checks `codesign --verify --deep --strict` and prints the app and DMG sizes.
#
# Output: app/src-tauri/target/release/bundle/{macos/Context Studio.app,dmg/*.dmg}
# Needs what build_payload.sh needs, plus app/node_modules (npm ci in app/) and Rust.
set -euo pipefail

APP="$(cd "$(dirname "$0")" && pwd)"
PAYLOAD="$APP/payload"
BUNDLE="$APP/src-tauri/target/release/bundle"

[[ -d "$APP/node_modules" ]] || { echo "run npm ci in app/ first" >&2; exit 1; }
if [[ "${1:-}" != "--skip-payload" || ! -x "$PAYLOAD/python/bin/python3" ]]; then
  "$APP/build_payload.sh"
fi

# Ad-hoc sign every Mach-O file under the payload, so the whole tree is signed the same way.
echo "==> Signing the payload's native files (ad-hoc)"
signed=0
while IFS= read -r -d '' file; do
  if [[ "$(file -b "$file")" == *Mach-O* ]]; then
    codesign --force --sign - "$file" 2> /dev/null || { echo "could not sign $file" >&2; exit 1; }
    signed=$((signed + 1))
  fi
done < <(find "$PAYLOAD" -type f \( -name '*.so' -o -name '*.dylib' -o -perm -u+x \) -print0)
echo "    signed $signed files"

echo "==> tauri build"
rm -rf "$BUNDLE"
(cd "$APP" && npm run tauri -- build --bundles app,dmg)

APP_BUNDLE="$BUNDLE/macos/Context Studio.app"
DMG="$(ls "$BUNDLE"/dmg/*.dmg)"

echo "==> Verifying the signature"
codesign --verify --deep --strict --verbose=2 "$APP_BUNDLE"

echo "==> Sizes"
app_mib=$(( $(du -sAk "$APP_BUNDLE" | cut -f1) / 1024 ))
dmg_mib=$(( $(stat -f %z "$DMG") / 1048576 ))
echo "    app: ${app_mib} MiB, $(find "$APP_BUNDLE" -type f | wc -l | tr -d ' ') files"
echo "    dmg: ${dmg_mib} MiB"
echo "    $APP_BUNDLE"
echo "    $DMG"
