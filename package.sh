#!/usr/bin/env bash
# Build a runnable Windows zip with the exe, replaceable assets and docs.
set -euo pipefail

ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
VERSION="${VERSION:-0.6.1}"
EXE="$ROOT/build/DeskToy.exe"
STAGE="$ROOT/dist/DeskToy-${VERSION}-win64"
ZIP="$ROOT/dist/DeskToy-${VERSION}-win64.zip"

if [[ ! -f "$EXE" ]]; then
    echo "error: $EXE not found; run ./build.sh first" >&2
    exit 1
fi

rm -rf "$STAGE" "$ZIP"
mkdir -p "$STAGE/assets" "$STAGE/docs"
cp "$EXE" "$STAGE/DeskToy.exe"
cp -r "$ROOT/assets/frames" "$STAGE/assets/frames"
cp "$ROOT/assets/icon.ico" "$STAGE/assets/icon.ico"
cp "$ROOT/README.md" "$STAGE/README.md"
cp "$ROOT/docs/wine-idle.png" "$ROOT/docs/wine-pet.png" "$ROOT/docs/wine-sleep.png" \
   "$ROOT/docs/wine-idle-skin-a.png" "$ROOT/docs/wine-idle-skin-b.png" \
   "$ROOT/docs/wine-pet-skin-b.png" \
   "$ROOT/docs/wine-dance.png" "$ROOT/docs/wine-emotion.png" "$ROOT/docs/wine-reminder.png" \
   "$ROOT/docs/wine-menu-dance.png" "$ROOT/docs/wine-menu-skin.png" \
   "$ROOT/docs/preview_frames.png" "$ROOT/docs/preview_actions.png" \
   "$ROOT/docs/preview_frames_skin_b.png" "$ROOT/docs/preview_actions_skin_b.png" \
   "$STAGE/docs/"

(
    cd "$ROOT/dist"
    zip -9 -r -q "$(basename "$ZIP")" "$(basename "$STAGE")"
)

mkdir -p "$ROOT/release"
cp "$ZIP" "$ROOT/release/$(basename "$ZIP")"

echo "Packaged: $ZIP"
echo "Release copy: $ROOT/release/$(basename "$ZIP")"
ls -lh "$ROOT/release/$(basename "$ZIP")"
sha256sum "$ROOT/release/$(basename "$ZIP")"
