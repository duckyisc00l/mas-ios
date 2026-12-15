#!/bin/bash
# Pictures of the converted app's home screen icon in the booted iPhone Simulator (after ci/sim/run.sh):
# the home screen pages, and Spotlight search for the app's name (its top hit shows the icon).
# Usage: ci/sim/homeicon.sh <.app> <out dir>   Writes <out>/home-*.png and <out>/home-search.png.
set -u
APP="$1"; OUT="$2"; mkdir -p "$OUT"
UDID=$(xcrun simctl list devices booted -j | python3 -c 'import json,sys; d=json.load(sys.stdin)["devices"]; print(next((x["udid"] for v in d.values() for x in v), ""))')
[ -n "$UDID" ] || { echo "no booted simulator"; exit 1; }
BID=$(/usr/libexec/PlistBuddy -c "Print :CFBundleIdentifier" "$APP/Info.plist")
LABEL=$(/usr/libexec/PlistBuddy -c "Print :CFBundleDisplayName" "$APP/Info.plist" 2>/dev/null || basename "$APP" .app)
AX=$(cat /tmp/simprep/axe.path 2>/dev/null); [ -x "$AX" ] || AX=$(find /tmp/axe1 /tmp/axe2 -type f -name axe -perm -u+x 2>/dev/null | head -1)
shot() { xcrun simctl io "$UDID" screenshot "$OUT/$1.png" > /dev/null 2>&1; }
xcrun simctl terminate "$UDID" "$BID" 2>/dev/null; sleep 1
if [ -n "$AX" ]; then
  "$AX" button home --udid "$UDID" > /dev/null 2>&1; sleep 2; shot home-1
  # newly installed apps go on the last page: swipe left through the pages
  for p in 2 3 4; do "$AX" swipe --start-x 350 --start-y 450 --end-x 40 --end-y 450 --udid "$UDID" > /dev/null 2>&1; sleep 1.5; shot home-$p; done
  "$AX" button home --udid "$UDID" > /dev/null 2>&1; sleep 1.5
  "$AX" swipe --start-x 200 --start-y 350 --end-x 200 --end-y 650 --udid "$UDID" > /dev/null 2>&1; sleep 1.5
  "$AX" type "$LABEL" --udid "$UDID" > /dev/null 2>&1; sleep 2.5; shot home-search
  "$AX" button home --udid "$UDID" > /dev/null 2>&1
else
  xcrun simctl launch "$UDID" com.apple.springboard > /dev/null 2>&1; sleep 2; shot home-1
fi
# the icon files iOS will read, for the record
{ echo "icon keys:"; /usr/libexec/PlistBuddy -c "Print :CFBundleIcons" "$APP/Info.plist" 2>&1; ls "$APP" | grep -E "AppIcon|Assets.car"; } > "$OUT/home-icon.txt"
ls "$OUT"/home-*.png 2>/dev/null
