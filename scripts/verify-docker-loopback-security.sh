#!/usr/bin/env bash
source "$(dirname "$0")/common.sh"
# Default: verify then clean up. --keep-running is only for authentic live screenshots.
exec python3 scripts/run-verification.py "$@"
