#!/usr/bin/env bash
# Rotate and compress logs older than 7 days.
set -euo pipefail

LOG_DIR="${LOG_DIR:-logs}"
find "$LOG_DIR" -type f -name "*.log" -mtime +7 -print -exec gzip {} \;
echo "Log rotation complete."
