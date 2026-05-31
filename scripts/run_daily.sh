#!/usr/bin/env bash
set -euo pipefail

REPO_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
cd "$REPO_DIR"

if [[ -d .venv ]]; then
  # shellcheck disable=SC1091
  source .venv/bin/activate
fi

python -m ads_optimizer --config "${OPTIMIZER_CONFIG:-config.yaml}" "${OPTIMIZER_MODE:---dry-run}"
