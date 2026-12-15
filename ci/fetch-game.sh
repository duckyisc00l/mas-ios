#!/bin/bash
# Get DDLC (the user's own free download) and the newest Monika After Story release,
# and put them together into <out>/game. Nothing here is ever committed or uploaded unlocked.
#   ci/fetch-game.sh <out dir>
set -euo pipefail
out="$1"; here="$(cd "$(dirname "$0")" && pwd)"
mkdir -p "$out/dl" "$out/ddlc" "$out/proj"

# DDLC comes from the user's own download, kept in their PRIVATE repo mas-ios-data (release "data").
# The workflow reads it with the DATA_TOKEN secret (read-only to that one repo). Cached between runs.
zip=$(ls -S "${DDLC_CACHE:-/nonexistent}"/*.zip 2>/dev/null | head -1 || true)
if [ -z "$zip" ]; then
  [ -n "${DATA_TOKEN:-}" ] || { echo "::error::DATA_TOKEN secret missing"; exit 1; }
  id=$(GH_TOKEN="$DATA_TOKEN" gh api repos/duckyisc00l/mas-ios-data/releases/tags/data --jq '[.assets[] | select(.name|test("(?i)\\.zip$"))] | sort_by(.size) | last | .id')
  [ -n "$id" ] && [ "$id" != null ] || { echo "::error::no DDLC zip on mas-ios-data's data release"; exit 1; }
  mkdir -p "${DDLC_CACHE:-$out/dl}"; zip="${DDLC_CACHE:-$out/dl}/ddlc.zip"
  GH_TOKEN="$DATA_TOKEN" gh api -H 'Accept: application/octet-stream' "repos/duckyisc00l/mas-ios-data/releases/assets/$id" > "$zip"
fi
echo "DDLC download: $(basename "$zip") $(du -h "$zip" | cut -f1)"
unzip -q "$zip" -d "$out/ddlc"
g=$(dirname "$(find "$out/ddlc" -name 'scripts.rpa' | head -1)")
[ -d "$g" ] || { echo "::error::no DDLC game folder"; exit 1; }
cp -R "$g" "$out/proj/game"

# Monika After Story: the release "Mod" zip (not the source zip)
tag=$(gh api repos/Monika-After-Story/MonikaModDev/releases/latest --jq .tag_name)
asset=$(gh api "repos/Monika-After-Story/MonikaModDev/releases/tags/$tag" --jq '.assets[].name' | grep -iE 'mod.*\.zip$' | grep -viE 'source|dix|spritepack' | head -1)
echo "MAS release: $tag ($asset)"
gh release download "$tag" -R Monika-After-Story/MonikaModDev -p "$asset" -D "$out/dl"
mkdir -p "$out/mas" && unzip -q "$out/dl/$asset" -d "$out/mas"
# the zip's contents go straight into DDLC's base folder (they hold a game/ folder)
mg=$(dirname "$(find "$out/mas" -maxdepth 3 -type d -name game | head -1)")
cp -R "$mg"/. "$out/proj/"
echo "$tag" > "$out/mas-version.txt"
echo "game files: $(find "$out/proj/game" -type f | wc -l), $(du -sh "$out/proj/game" | cut -f1)"
