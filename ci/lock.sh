#!/bin/bash
# Lock files before they leave the runner (this repo is public).
#   ci/lock.sh <name> <file or folder>...   ->  <name>.enc + <name>.key.enc
# Only the holder of the private key (never in this repo) can open them.
set -euo pipefail
name="$1"; shift
tar czf "$name.tgz" "$@"
openssl rand -out "$name.k" 32
openssl enc -aes-256-cbc -pbkdf2 -salt -pass "file:$name.k" -in "$name.tgz" -out "$name.enc"
openssl pkeyutl -encrypt -pubin -inkey "$(dirname "$0")/lock.pub" -pkeyopt rsa_padding_mode:oaep -in "$name.k" -out "$name.key.enc"
rm -f "$name.k" "$name.tgz"
echo "locked $name ($(du -h "$name.enc" | cut -f1))"
