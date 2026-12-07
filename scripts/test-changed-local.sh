#!/usr/bin/env bash
# Build the packages this branch changes on THIS machine, the way the PR
# workflow does, into a throwaway prefix.
#
# Usage: test-changed-local.sh [--list] [BASE_REF] (default: origin/main)
#   TSI=/path/to/tsi   tsi binary to use (default: tsi on PATH)
#   TSI_PREFIX=DIR     keep and reuse an install prefix (default: a new temp dir)
#
# PATH is reduced to the system directories so that Homebrew and other local
# tools do not hide a missing dependency. This is not a sandbox: only run it
# on a branch whose build commands you trust.
set -euo pipefail

LIST=false
[ "${1:-}" = "--list" ] && { LIST=true; shift; }
BASE_REF="${1:-origin/main}"
cd "$(dirname "${BASH_SOURCE[0]}")/.."

base="$(git merge-base "$BASE_REF" HEAD)"
changed="$(bash scripts/changed-packages.sh "$base")"
PKGS=()
for pkg in $changed; do
  [ -f "packages/$pkg.json" ] && PKGS+=("$pkg")
done
[ ${#PKGS[@]} -gt 0 ] || { echo "No changed packages since $BASE_REF."; exit 0; }
echo "Changed packages: ${PKGS[*]}"
[ "$LIST" = false ] || exit 0

tsi_bin="$(command -v "${TSI:-tsi}")" || { echo "Error: tsi not found; set TSI=/path/to/tsi" >&2; exit 1; }
tsi_dir="$(cd "$(dirname "$tsi_bin")" && pwd)"
prefix="${TSI_PREFIX:-$(mktemp -d "${TMPDIR:-/tmp}/tsi-local.XXXXXX")}"
export PATH="$tsi_dir:/usr/bin:/bin:/usr/sbin:/sbin"
echo "Prefix: $prefix (delete it when done)"

"$tsi_bin" update --local "$PWD/packages" --prefix "$prefix"
rc=0
bash scripts/build-all-packages.sh --prefix "$prefix" "${PKGS[@]}" || rc=1
bash scripts/check-linkage.sh "$prefix" "${PKGS[@]}" || rc=1
exit $rc
