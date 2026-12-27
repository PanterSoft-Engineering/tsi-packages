#!/usr/bin/env bash
# Self-check for changed-packages.sh: bash scripts/test_changed_packages.sh
set -euo pipefail
script="$(cd "$(dirname "$0")" && pwd)/changed-packages.sh"
tmp="$(mktemp -d)"
trap 'rm -rf "$tmp"' EXIT
cd "$tmp"
git init -q .
mkdir packages
two() { printf '{"name": "x", "versions": [{"version": "2", "k": "%s"}, {"version": "1", "k": "%s"}]}\n' "$1" "$2"; }
two a a > packages/older.json
two a a > packages/newest.json
two a a > packages/gone.json
echo '{"name": "x", "version": "1"}' > packages/single.json
git add . && git -c user.name=t -c user.email=t@t commit -qm base

two a b > packages/older.json
two b a > packages/newest.json
echo '{"name": "x", "version": "2"}' > packages/single.json
echo '{"name": "x", "version": "1"}' > packages/new.json
echo '{' > packages/broken.json
rm packages/gone.json
git add .
got="$(bash "$script" HEAD | xargs)"
want='broken gone new newest single'
[ "$got" = "$want" ] || { echo "FAIL: got '$got', want '$want'"; exit 1; }
echo 'changed-packages self-check passed'
