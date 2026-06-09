#!/usr/bin/env bash
# Entrypoint for the HexStrike API container.
set -euo pipefail

case "${1:-serve}" in
    serve)
        exec hexstrike serve --host 0.0.0.0 --port "${API_PORT:-8000}"
        ;;
    repl)
        exec hexstrike repl
        ;;
    agents)
        exec hexstrike agents
        ;;
    tools)
        exec hexstrike tools
        ;;
    *)
        exec "$@"
        ;;
esac
