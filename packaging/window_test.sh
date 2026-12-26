#!/bin/bash
# Open the disk image like a double click does and take pictures of its window, in the light and the dark look of macOS.
# Usage: packaging/window_test.sh IMAGE.dmg PICTURES_FOLDER
set -euo pipefail
image=$1 out=$2
mkdir -p "$out"
dark_look() { osascript -e "tell application \"System Events\" to tell appearance preferences to set dark mode to $1"; sleep 2; }
finder_window() { osascript -e "tell application \"Finder\" to get $1 of front Finder window"; }

open "$image"
for _ in $(seq 30); do ls -d /Volumes/PDF\ Editor\ Mint* >/dev/null 2>&1 && break; sleep 1; done
sleep 6
screencapture -x "$out/installer.png"
volume=$(ls -d /Volumes/PDF\ Editor\ Mint* | head -1)
echo "installer window: $(finder_window name), at $(finder_window bounds)"
[ "$(finder_window name)" = "$(basename "$volume")" ] || { echo "the window of the disk image did not open by itself"; exit 1; }
dark_look true;  screencapture -x "$out/installer-dark.png"; dark_look false
osascript -e 'tell application "Finder" to close front Finder window'
hdiutil detach "$volume" >/dev/null || { sleep 5; hdiutil detach "$volume" -force >/dev/null; }
echo "window test passed"
