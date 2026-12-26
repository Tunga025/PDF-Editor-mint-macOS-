#!/bin/bash
# Install the built disk image like a person would, open a PDF from Finder's side and take pictures.
# Usage: packaging/smoke_test.sh IMAGE.dmg PICTURES_FOLDER
set -euo pipefail
image=$1 out=$2
here=$(cd "$(dirname "$0")" && pwd)
mkdir -p "$out"
sw_vers; uname -m
"$here/window_test.sh" "$image" "$out"
mount=$(hdiutil attach "$image" -nobrowse | grep -o '/Volumes/.*')
built=$(echo "$mount"/*.app)
app="/Applications/$(basename "$built")"
ditto "$built" "$app"
hdiutil detach "$mount" >/dev/null
codesign --verify --deep --strict "$app"
file="$HOME/Documents/ทดสอบ น้ำผู้ใหญ่.pdf"
mkdir -p "$HOME/Documents"; cp "$here/../program/tests/data/chrome.pdf" "$file"
more=(); for name in "ใบเสนอราคา" "สัญญาเช่า" "Report"; do
  cp "$here/../program/tests/data/english-chrome.pdf" "$HOME/Documents/$name.pdf"; more+=("$HOME/Documents/$name.pdf")
done

shot() { sleep "$2"; screencapture -x "$out/$1.png" || echo "no picture: $1"; }
explain_hang() {  # what the program is doing, for the log
  local id; id=$(pgrep -f "$app/Contents/MacOS/PDFThai" | head -1)
  ps -o pid,etime,time,%cpu,state -p "$id"; uptime
  screencapture -x "$out/stuck.png" || true
  osascript -e 'tell application "System Events" to get {name, role} of every window of (every process whose visible is true)' || true
  sample "$id" 3 -mayDie 2>/dev/null | sed -n '/Call graph/,/Total number/p' | cut -c1-170 | head -150
}
time_icon() {  # how long macOS itself needs to draw the icon of an app; Qt asks for one when a window opens
  local begin=$SECONDS
  osascript -l JavaScript - "$1" <<'JS' &
ObjC.import("AppKit")
function run(args) {
  const icon = $.NSWorkspace.sharedWorkspace.iconForFile(args[0])
  return icon.CGImageForProposedRectContextHints(null, $(), $()) ? "drawn" : "no image"
}
JS
  local id=$!
  for _ in $(seq 60); do kill -0 $id 2>/dev/null || break; sleep 1; done
  if kill $id 2>/dev/null; then echo "icon of $1: nothing after 60 s"; else echo "icon of $1: $((SECONDS - begin)) s"; fi
}
windows() { osascript -e 'tell application "System Events" to count windows of (first process whose bundle identifier is "com.pdfthai.editor")' 2>/dev/null || echo 0; }
wait_for_window() {  # a Mac that has just started can be very busy
  local begin=$SECONDS
  while [ $((SECONDS - begin)) -lt 240 ]; do
    [ "$(windows)" -gt 0 ] && { echo "window after $((SECONDS - begin)) s"; return; }
    sleep 2
  done
  explain_hang; time_icon /System/Applications/TextEdit.app
  echo "no window after 240 s"; exit 1
}
mode_is_on() {  # macOS marks the chosen mode in the menu at the top of the screen
  osascript -e 'tell application "System Events" to tell (first process whose bundle identifier is "com.pdfthai.editor") to get value of attribute "AXMenuItemMarkChar" of menu item "'"$1"'" of menu 1 of menu bar item "แก้ไข" of menu bar 1' 2>&1 | grep -q "✓"
}
switch_mode() {  # by keyboard, the way a person does; the program has to answer
  local begin=$SECONDS
  osascript -e 'tell application "System Events" to keystroke "'"$1"'" using command down'
  while [ $((SECONDS - begin)) -lt 60 ]; do
    mode_is_on "$2" && { echo "mode $2 after $((SECONDS - begin)) s"; return; }
    sleep 1
  done
  echo "the mode did not change to $2"
  osascript -e 'tell application "System Events" to tell (first process whose bundle identifier is "com.pdfthai.editor") to get {name, value of attribute "AXMenuItemMarkChar", enabled} of menu items of menu 1 of menu bar item "แก้ไข" of menu bar 1' || true
  explain_hang; return 1
}
PROCESS='first process whose bundle identifier is "com.pdfthai.editor"'
resize() {
  osascript -e 'tell application "System Events"' -e "tell ($PROCESS)" -e 'set position of window 1 to {0, 30}' \
    -e "set size of window 1 to {$1, $2}" -e 'get size of window 1' -e 'end tell' -e 'end tell'
}
menu_bar() { osascript -e "tell application \"System Events\" to tell ($PROCESS) to get name of menu bar items of menu bar 1"; }
choose_language() {  # through the menu at the top of the screen, which has to follow the choice
  osascript -e "tell application \"System Events\" to tell ($PROCESS) to click menu item \"$1\" of menu 1 of last menu bar item of menu bar 1" >/dev/null
  for _ in $(seq 15); do menu_bar | grep -q "$2" && { menu_bar; return; }; sleep 1; done
  echo "the menus did not change to $1"; menu_bar; return 1
}
no_errors() {  # a program that can't start shows a window too, with the reason
  local log="$HOME/Library/Application Support/PDFThai/PDFThai/error.log"
  if [ -s "$log" ]; then cat "$log"; exit 1; fi
}
running() { pgrep -f "$app/Contents/MacOS/PDFThai" >/dev/null; }

open "$app"
wait_for_window
shot start 5
no_errors
resize 700 520; shot start-small 2
resize 900 640; shot start-medium 2
changed=yes; choose_language English Edit || changed=no
shot start-english 2
choose_language ไทย แก้ไข || changed=no
running || { echo "the program did not stay open"; exit 1; }
open -a "$app" "$file"          # the same event Finder sends for a double click
shot reading 6
switched=yes; switch_mode 2 "แก้ไขข้อความ" || switched=no
shot editing 2
resize 700 520; shot editing-small 2
resize 1000 700
"$here/test_printer.sh" Test >/dev/null 2>&1 || echo "no test printer"
osascript -e 'tell application "System Events" to keystroke "p" using command down'; shot printing 6
osascript -e 'tell application "System Events" to key code 53'; sleep 2  # Esc closes the print window
[ "$(windows)" = 1 ] || { echo "the print window is still open"; osascript -e "tell application \"System Events\" to tell ($PROCESS) to get name of windows"; }
running || { echo "the program stopped after opening a file"; exit 1; }
open -a "$app" "${more[@]}"     # several files chosen in Finder at once: each gets a tab
shot tabs 6
osascript -e 'tell application "System Events" to keystroke "w" using command down'; sleep 2
[ "$(windows)" = 1 ] || { echo "Cmd+W closed the window, not the tab"; exit 1; }
shot tab-closed 1
typed=yes; "$here/table_test.sh" "$app" "$out" || typed=no
read_scan=yes; "$here/reading_test.sh" "$app" "$out" || read_scan=no
signed=yes; "$here/signature_test.sh" "$app" "$out" || signed=no
# Qt answers "cancelled" and then closes by itself, so what counts is whether the program is gone.
osascript -e 'with timeout of 30 seconds' -e 'tell application id "com.pdfthai.editor" to quit' -e 'end timeout' || true
for _ in $(seq 20); do running || break; sleep 0.5; done
if running; then explain_hang; echo "the program did not quit"; exit 1; fi
sleep 2  # macOS writes the settings down a little later
defaults export com.pdfthai.PDFThai "$out/settings.plist"
python3 - "$out/settings.plist" <<'PY'
import json, plistlib, sys, unicodedata
with open(sys.argv[1], "rb") as file:
    recent = json.loads(plistlib.load(file)["recent"])
opened = [unicodedata.normalize("NFC", path).rsplit("/", 1)[-1] for path, *_ in recent]
print("files opened:", opened)
assert set(opened) >= {"ทดสอบ น้ำผู้ใหญ่.pdf", "ใบเสนอราคา.pdf", "สัญญาเช่า.pdf", "Report.pdf"}
PY
no_errors
[ $switched$changed$typed$read_scan$signed = yesyesyesyesyes ] || exit 1
open -a "$app" "${more[@]}"     # the same while the program is still starting
wait_for_window
shot tabs-at-start 5
osascript -e 'with timeout of 30 seconds' -e 'tell application id "com.pdfthai.editor" to quit' -e 'end timeout' || true
for _ in $(seq 20); do running || break; sleep 0.5; done
if running; then echo "the program did not quit with tabs open"; exit 1; fi
"$here/update_test.sh" "$app"
echo "smoke test passed"
