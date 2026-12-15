#!/bin/bash
# Get DDLC (the user's own free download) and the newest Monika After Story release,
# and put them together into <out>/game. Nothing here is ever committed or uploaded unlocked.
#   ci/fetch-game.sh <out dir>
set -euo pipefail
out="$1"; here="$(cd "$(dirname "$0")" && pwd)"
mkdir -p "$out/dl" "$out/proj"

# DDLC's game folder: the user's own copy, stored LOCKED on branch ddlc-locked (checked out to ./ddlc-locked
# by the workflow). Only the DDLC_KEY secret opens it.
L="${DDLC_LOCKED:-ddlc-locked}"
[ -n "${DDLC_KEY:-}" ] || { echo "::error::DDLC_KEY secret missing"; exit 1; }
cat "$L"/ddlc-game.enc.part* > "$out/dl/ddlc.enc"
echo "$(cat "$L/ddlc-game.enc.sha256")  $out/dl/ddlc.enc" | sha256sum -c --quiet
printf '%s' "$DDLC_KEY" > "$out/dl/k"
openssl enc -d -aes-256-cbc -pbkdf2 -pass "file:$out/dl/k" -in "$out/dl/ddlc.enc" | tar xf - -C "$out/proj"
rm -f "$out/dl/k" "$out/dl/ddlc.enc"
[ -f "$out/proj/game/scripts.rpa" ] || { echo "::error::no DDLC game folder"; exit 1; }
echo "DDLC: $(du -sh "$out/proj/game" | cut -f1)"

# Monika After Story: the release "Mod" zip (not the source zip)
tag=$(gh api repos/Monika-After-Story/MonikaModDev/releases/latest --jq .tag_name)
names=$(gh api "repos/Monika-After-Story/MonikaModDev/releases/tags/$tag" --jq '.assets[].name')
# the standard "-Mod.zip" (Dlx = deluxe extras); fall back to any mod zip
asset=$(echo "$names" | grep -iE -- '-Mod\.zip$' | head -1); [ -n "$asset" ] || asset=$(echo "$names" | grep -iE 'mod.*\.zip$' | grep -viE 'source' | head -1)
echo "MAS release: $tag ($asset)"
gh release download "$tag" -R Monika-After-Story/MonikaModDev -p "$asset" -D "$out/dl"
mkdir -p "$out/mas" && unzip -q "$out/dl/$asset" -d "$out/mas"
# the zip's contents go straight into DDLC's base folder (they hold a game/ folder)
mg=$(dirname "$(find "$out/mas" -maxdepth 3 -type d -name game | head -1)")
cp -R "$mg"/. "$out/proj/"
echo "$tag" > "$out/mas-version.txt"
echo "game files: $(find "$out/proj/game" -type f | wc -l), $(du -sh "$out/proj/game" | cut -f1)"
