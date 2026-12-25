#!/bin/bash
# A real press of the left mouse button: packaging/press_mouse.sh X Y
# "click at" of System Events never reaches the page of the program.
osascript -l JavaScript - "$1" "$2" >/dev/null <<'JS'
ObjC.import("CoreGraphics")
function run([x, y]) {
  const spot = $.CGPointMake(Number(x), Number(y))
  for (const kind of [$.kCGEventMouseMoved, $.kCGEventLeftMouseDown, $.kCGEventLeftMouseUp]) {
    $.CGEventPost($.kCGHIDEventTap, $.CGEventCreateMouseEvent($(), kind, spot, $.kCGMouseButtonLeft))
    delay(0.1)
  }
}
JS
