#!/bin/bash
# Read the letters of a scanned page with the installed app, first by itself and then through its window.
# Usage: packaging/reading_test.sh APP PICTURES_FOLDER   (the app is installed and running)
set -euo pipefail
app=$1 out=$2
here=$(cd "$(dirname "$0")" && pwd)
work=$(mktemp -d)
page="$here/../program/tests/data/chrome.pdf"
sips -s format jpeg -s formatOptions 95 -Z 2400 "$page" --out "$work/page.jpg" >/dev/null  # a JPG has white paper, a BMP made straight from a PDF has see-through paper
sips -s format bmp "$work/page.jpg" --out "$work/page.bmp" >/dev/null
sips -s format pdf "$work/page.bmp" --out "$HOME/Documents/สแกน.pdf" >/dev/null

python3 - "$work/page.bmp" "$work/page" <<'PY'
import json, struct, sys
data = open(sys.argv[1], "rb").read()
start, width, height, bits = *struct.unpack_from("<I4xii", data, 10), struct.unpack_from("<H", data, 28)[0]
step, line = bits // 8, (width * bits + 31) // 32 * 4
rows = [data[start + y * line:start + y * line + width * step][1::step] for y in range(abs(height))]  # green is near to grey
if height > 0:  # stored from the bottom up
    rows.reverse()
brightness = sum(map(sum, rows)) / len(rows) / width
print(f"the scan is {width} x {abs(height)}, {bits} bits, brightness {brightness:.0f} of 255")
assert brightness > 200, "the paper of the scan is not white"
with open(sys.argv[2], "wb") as file:
    file.write(json.dumps({"width": width, "height": abs(height), "dpi": abs(height) / 11}).encode() + b"\n" + b"".join(rows))
PY
languages=$(find "$app/Contents" -name tessdata -type d | head -1)
windows_of_app() {  # what the Dock shows; the reader must not add to it
  osascript -e 'tell application "System Events" to count (every process whose bundle identifier is "com.pdfthai.editor" and background only is false)'
}
begin=$SECONDS
"$app/Contents/MacOS/PDFThai" --read-letters "$work/page" "$languages/tha.traineddata|$languages/eng.traineddata" 300 300 > "$work/lines" 2> "$work/errors" &
reader=$!
most=0
while kill -0 $reader 2>/dev/null; do
  now=$(windows_of_app); [ "$now" -gt "$most" ] && most=$now
  sleep 0.2
done
wait $reader || { echo "the reader failed"; cat "$work/errors"; exit 1; }
echo "read in $((SECONDS - begin)) s, programs in the Dock at most $most"
[ "$most" -le 1 ] || { echo "the reader shows up in the Dock"; exit 1; }
python3 - "$work/lines" <<'PY'
import json, sys
text = "\n".join("".join(" " * bool(word[5]) + word[0] for word in json.loads(line)["words"]) for line in open(sys.argv[1], encoding="utf-8"))
print(text)
for wanted in ("บันทึกข้อความ", "ผู้จัดการ", "English", "15,000"):
    assert wanted in text, wanted
PY

open -a "$app" "$HOME/Documents/สแกน.pdf"; sleep 5
osascript -e 'tell application "System Events" to tell (first process whose bundle identifier is "com.pdfthai.editor")' \
  -e 'set position of window 1 to {0, 30}' -e 'set size of window 1 to {900, 640}' -e 'keystroke "2" using command down' -e 'end tell'
sleep 2
osascript -l JavaScript >/dev/null <<'JS'   # a real press of the mouse; "click at" of System Events never reaches the page
ObjC.import("CoreGraphics")
const heading = $.CGPointMake(363, 271)
for (const kind of [$.kCGEventMouseMoved, $.kCGEventLeftMouseDown, $.kCGEventLeftMouseUp]) {
  $.CGEventPost($.kCGHIDEventTap, $.CGEventCreateMouseEvent($(), kind, heading, $.kCGMouseButtonLeft))
  delay(0.1)
}
JS
seen=no; for _ in $(seq 20); do pgrep -f -- "--read-letters" >/dev/null && { seen=yes; break; }; sleep 0.2; done
echo "the window started the reader: $seen"
for _ in $(seq 60); do pgrep -f -- "--read-letters" >/dev/null || break; sleep 1; done
sleep 2; screencapture -x "$out/scan.png"
[ $seen = yes ]
osascript -e 'tell application "System Events" to key code 51'; sleep 2      # Delete takes the chosen word away
screencapture -x "$out/scan-deleted.png"
osascript -e 'tell application "System Events" to tell (first process whose bundle identifier is "com.pdfthai.editor") to get enabled of menu item "เลิกทำ" of menu 1 of menu bar item "แก้ไข" of menu bar 1' \
  | grep -qx true || { echo "no word was chosen by the click"; exit 1; }
osascript -e 'tell application "System Events" to keystroke "z" using command down'; sleep 1
echo "reading test passed"
