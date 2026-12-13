#!/usr/bin/env bash
# Re-resolve local-server/constraints.txt: every package, direct and transitive, pinned to
# one version, for the desktop payload (app/build_payload.sh) and both CI installs.
#
# Usage: local-server/scripts/refresh_constraints.sh           (re-resolve from today's releases)
#        local-server/scripts/refresh_constraints.sh --keep    (re-pin only what requirements changed)
#
# The file is resolved from requirements.txt + requirements-dev.txt for Python 3.14 across
# platforms (uv's --universal), so the one file serves macOS arm64 (the payload) and the
# Linux CI runners: packages only one platform needs carry an environment marker.
# After a refresh, run the unit tests and rebuild the payload before committing.
set -euo pipefail

cd "$(dirname "$0")/.."

compile_constraints() {
  uv pip compile --universal --python-version 3.14 --no-annotate \
    --custom-compile-command "scripts/refresh_constraints.sh" \
    "$@" requirements.txt requirements-dev.txt -o constraints.txt
}

case "${1:-}" in
  "") compile_constraints --upgrade ;;
  --keep) compile_constraints ;;
  *) echo "usage: scripts/refresh_constraints.sh [--keep]" >&2; exit 2 ;;
esac
