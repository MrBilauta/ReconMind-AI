#!/usr/bin/env bash
# Bootstrap a fresh dev environment.
set -euo pipefail

cd "$(dirname "$0")/../.."

if [ ! -f .env ]; then
    cp .env.example .env
    echo "Created .env from template — please fill in your secrets."
fi

python -m venv .venv
# shellcheck disable=SC1091
source .venv/bin/activate

pip install --upgrade pip
pip install -e ".[dev]"

echo "Bootstrap complete. Activate with: source .venv/bin/activate"
