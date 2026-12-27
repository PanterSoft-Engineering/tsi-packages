#!/usr/bin/env bash
# Outputs the packages (one per line) whose newest version changed since BASE_REF.
# Only that version is built in CI, so a change to older ones is left out.
# Usage: changed-packages.sh <base_ref> [path_filter]
#   base_ref: e.g. origin/main or HEAD^
#   path_filter: default "packages/" (only paths under this are considered)
# Exit: 0 if changed list computed (may be empty), 1 on usage/error.

set -euo pipefail

BASE_REF="${1:?Usage: $0 <base_ref> [path_filter]}"
PATH_FILTER="${2:-packages/}"

if ! git rev-parse --verify "$BASE_REF" >/dev/null 2>&1; then
  echo "Error: invalid base ref: $BASE_REF" >&2
  exit 1
fi

git diff --name-only "$BASE_REF" -- "$PATH_FILTER" | sort -u | python3 -I -c '
import json, pathlib, subprocess, sys

def newest(text):
    data = json.loads(text)
    return (data.get("versions") or [data])[0]

for line in sys.stdin:
    path = pathlib.Path(line.strip())
    if path.suffix != ".json":
        continue
    old = subprocess.run(["git", "show", f"{sys.argv[1]}:{path}"], capture_output=True, text=True)
    # An unreadable file is a change: the build or the validation reports it.
    try:
        if old.returncode == 0 and newest(old.stdout) == newest(path.read_text(encoding="utf-8")):
            continue
    except (OSError, ValueError):
        pass
    print(path.stem)
' "$BASE_REF"
