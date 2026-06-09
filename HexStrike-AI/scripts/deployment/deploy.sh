#!/usr/bin/env bash
# Deploy the API to a target environment (staging or production).
# Usage: ./scripts/deployment/deploy.sh staging
set -euo pipefail

ENV="${1:-staging}"
echo "Deploying to $ENV ..."

# Place your real deployment logic here (kubectl apply, helm upgrade, ssh, etc.).
echo "(stub) Would deploy hexstrike-ai to $ENV."
echo "Done."
