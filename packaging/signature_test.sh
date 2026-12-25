#!/bin/bash
# Choose a JPG photo of a signature in the installed app, the way a person does, and see that the app remembers it.
# Usage: packaging/signature_test.sh APP PICTURES_FOLDER   (the app is running and shows a document)
set -euo pipefail
app=$1 out=$2
here=$(cd "$(dirname "$0")" && pwd)
saved="$HOME/Library/Application Support/PDFThai/PDFThai/signatures"
photo="$HOME/Documents/signature.jpg"
sips -s format jpeg -Z 1200 "$here/../program/tests/data/chrome.pdf" --out "$photo" >/dev/null
sips -c 90 600 --cropOffset 30 40 "$photo" >/dev/null

in_app() { osascript -e 'tell application "System Events" to tell (first process whose bundle identifier is "com.pdfthai.editor")' "$@" -e 'end tell'; }
press() {  # the button or tab with this name
  in_app -e 'repeat with part in (entire contents of front window as list)' -e 'try' \
    -e "if (name of part is \"$1\") or (title of part is \"$1\") or (description of part is \"$1\") then" \
    -e 'perform action "AXPress" of part' -e 'return "pressed"' -e 'end if' -e 'end try' -e 'end repeat' -e 'error "there is no such button"' \
    >/dev/null || { echo "could not press $1"; screencapture -x "$out/signature-stuck.png"; exit 1; }
}

in_app -e 'with timeout of 5 seconds' -e 'click menu item "ใส่ลายเซ็น" of menu 1 of menu bar item "เครื่องมือ" of menu bar 1' -e 'end timeout' >/dev/null 2>&1 || true
sleep 2
press "ใช้รูปลายเซ็นของฉัน"; sleep 1
press "เลือกรูปลายเซ็นจากเครื่อง…"; sleep 3
in_app -e 'keystroke "g" using {command down, shift down}'; sleep 2      # the file window of macOS: go to a path
in_app -e "keystroke \"$photo\""; sleep 1
in_app -e 'key code 36'; sleep 2
in_app -e 'key code 36'; sleep 3
screencapture -x "$out/signature.png"
press "เลือกตำแหน่ง"; sleep 2
in_app -e 'key code 53'     # do not place it
count=$(find "$saved" -name '*.png' 2>/dev/null | wc -l | tr -d ' ')
echo "signatures remembered: $count"
[ "$count" = 1 ]
echo "signature test passed"
