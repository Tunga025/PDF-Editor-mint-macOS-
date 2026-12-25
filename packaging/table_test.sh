#!/bin/bash
# Type into the cells of a table with the installed app, the way a person does, save, and read the file again.
# Usage: packaging/table_test.sh APP PICTURES_FOLDER   (the app is installed and running)
set -euo pipefail
app=$1 out=$2
here=$(cd "$(dirname "$0")" && pwd)
file="$HOME/Documents/ตาราง.pdf"
cp "$here/../program/tests/data/chrome.pdf" "$file"

press_key() { osascript -e "tell application \"System Events\" to key code $1 ${2:+using $2 down}"; sleep 1; }
type_over() { osascript -e 'tell application "System Events" to keystroke "a" using command down' -e "tell application \"System Events\" to keystroke \"$1\""; sleep 1; }
tab=48 enter=36 escape=53

open -a "$app" "$file"; sleep 4
osascript -e 'tell application "System Events" to tell (first process whose bundle identifier is "com.pdfthai.editor")' \
  -e 'set position of window 1 to {0, 30}' -e 'set size of window 1 to {900, 640}' -e 'keystroke "2" using command down' -e 'end tell'
sleep 3
"$here/press_mouse.sh" 325 469; sleep 1       # the cell with the number 2
type_over 777
press_key $tab
type_over 888                                 # the cell of the price
screencapture -x "$out/table-typing.png"
press_key $tab shift
type_over 999                                 # the first cell again
press_key $enter
"$here/press_mouse.sh" 280 438; sleep 1       # a cell of the first row
type_over zzz
press_key $escape
screencapture -x "$out/table.png"
osascript -e 'tell application "System Events" to keystroke "s" using command down'; sleep 3

osascript -l JavaScript - "$file" > "$out/../table.txt" <<'JS'
ObjC.import("Quartz")
function run([path]) {
  return $.PDFDocument.alloc.initWithURL($.NSURL.fileURLWithPath(path)).string.js
}
JS
cat "$out/../table.txt"
for wanted in 999 888; do grep -q "$wanted" "$out/../table.txt" || { echo "$wanted is not in the saved table"; exit 1; }; done
for unwanted in 777 zzz 15,000; do ! grep -q "$unwanted" "$out/../table.txt" || { echo "$unwanted is in the saved table"; exit 1; }; done
osascript -e 'tell application "System Events" to keystroke "w" using command down'; sleep 1
echo "table test passed"
