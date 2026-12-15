#!/bin/bash
# Compile only our own .rpy files to .rpyc, in a scratch project, and put the .rpyc into the game.
# (Compiling inside the real game folder stopped MAS's own scripts from loading.)
#   ci/compile_ours.sh <ren'py sdk dir> <game dir> <our .rpy files...>
set -euo pipefail
sdk="$1"; game="$2"; shift 2
scratch="$(mktemp -d)"; mkdir -p "$scratch/game"
printf 'label start:\n    return\n' > "$scratch/game/script.rpy"
cp "$@" "$scratch/game/"
(cd "$sdk" && SDL_VIDEODRIVER=dummy SDL_AUDIODRIVER=dummy timeout 600 ./renpy.sh "$scratch" compile) 2>&1 | tail -3
for f in "$@"; do
  b="$(basename "$f")"
  test -f "$scratch/game/${b}c" || { echo "::error::$b did not compile"; exit 1; }
  cp "$scratch/game/${b}c" "$game/"
  rm -f "$game/$b"
done
rm -rf "$scratch"
echo "compiled: $*"
