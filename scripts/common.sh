#!/usr/bin/env bash
set -Eeuo pipefail
ROOT=$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")/.." && pwd)
cd "$ROOT"
# Scope the endpoint to this process; do not change the user's Docker context.
if [[ -z ${DOCKER_HOST:-} && -S /run/user/$(id -u)/docker.sock ]]; then
  export DOCKER_HOST=unix:///run/user/$(id -u)/docker.sock
fi
mkdir -p .runtime docs/evidence
