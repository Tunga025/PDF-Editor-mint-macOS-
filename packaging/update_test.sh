#!/bin/bash
# Let the installed app be replaced by a newer one, the way the program's own update does it.
# Usage: packaging/update_test.sh APP   (installed and not running)
set -euo pipefail
app=$1
here=$(cd "$(dirname "$0")" && pwd)
work=$(mktemp -d)
mkdir "$work/disk"
ditto "$app" "$work/disk/$(basename "$app")"
newer="$work/disk/$(basename "$app")"
/usr/libexec/PlistBuddy -c "Set :CFBundleShortVersionString 99.0.0" "$newer/Contents/Info.plist"
codesign --force --deep --sign - "$newer"
for _ in 1 2 3 4 5; do hdiutil create -ov -volname Update -srcfolder "$work/disk" -format UDZO "$work/new.dmg" >/dev/null && break; sleep 20; done

version() { /usr/libexec/PlistBuddy -c "Print :CFBundleShortVersionString" "$app/Contents/Info.plist"; }
running() { pgrep -f "$app/Contents/MacOS/PDFThai" >/dev/null; }
before=$(version)
open "$app"
for _ in $(seq 60); do running && break; sleep 1; done
sleep 5
PYTHONPATH="$here/../program" python3 - "$app" "$work/new.dmg" "$(pgrep -f "$app/Contents/MacOS/PDFThai" | head -1)" <<'PY'
import sys
from pathlib import Path
from pdfthai.system.macos_update import MacUpdate, obstacle
app, image, process = Path(sys.argv[1]), Path(sys.argv[2]), int(sys.argv[3])
assert obstacle(app) is None, obstacle(app)
update = MacUpdate(app, image)
update.prepare()
update.swap_after_quit(process)
PY
[ "$(version)" = "$before" ] || { echo "the app changed while it was running"; exit 1; }
osascript -e 'tell application id "com.pdfthai.editor" to quit' || true
for _ in $(seq 60); do [ "$(version 2>/dev/null)" = 99.0.0 ] && running && break; sleep 1; done
echo "version before $before, after $(version), running: $(running && echo yes || echo no)"
[ "$(version)" = 99.0.0 ] && running
codesign --verify --deep --strict "$app"
sleep 3; ls -A "$(dirname "$app")" | grep -- "-old.app\|-new.app" && { echo "left something behind"; exit 1; }
echo "update test passed"
