#!/bin/bash
# Prebuilt engine shells live as assets of the "engine-shells" release.
#   ci/fast/shells.sh has <asset>          exit 0 if the asset exists
#   ci/fast/shells.sh get <asset> <dir>    download it
#   ci/fast/shells.sh put <file>           upload (replacing any old copy)
set -euo pipefail
R="${GITHUB_REPOSITORY:?}"
case "$1" in
  has) gh release view engine-shells -R "$R" --json assets -q '.assets[].name' 2>/dev/null | grep -qxF "$2" ;;
  get) gh release download engine-shells -R "$R" -p "$2" -D "$3" --clobber ;;
  put) gh release view engine-shells -R "$R" > /dev/null 2>&1 || gh release create engine-shells -R "$R" --prerelease \
         --title "Prebuilt engine shells" --notes "Engine apps compiled once per engine version. The fast routes drop each game's data in on Linux." 2>/dev/null || true
       gh release upload engine-shells "$2" -R "$R" --clobber ;;
  *) echo "usage: $0 has|get|put ..." >&2; exit 2 ;;
esac
