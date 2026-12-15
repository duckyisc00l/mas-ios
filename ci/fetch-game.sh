#!/bin/bash
# Download DDLC (free, from Team Salvato's itch.io page) and the newest Monika After Story release,
# and put them together into <out>/game. Nothing here is ever committed or uploaded unlocked.
#   ci/fetch-game.sh <out dir>
set -euo pipefail
out="$1"; here="$(cd "$(dirname "$0")" && pwd)"
mkdir -p "$out/dl" "$out/ddlc" "$out/proj"

# DDLC (PC build: same game data as Mac/Linux)
python3 -I "$here/itch_fetch.py" https://teamsalvato.itch.io/ddlc "$out/dl/itch" > /dev/null
zip=$(ls -S "$out"/dl/itch/files/*.zip | head -1)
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
