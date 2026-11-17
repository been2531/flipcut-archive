#!/bin/bash
# Headless one-shot produce for cron / Routinizer.
# Usage: scripts/produce.sh <episode> [ggt.py produce args...]
# Example: scripts/produce.sh darien_gap
#          scripts/produce.sh hormuz_bypass --no-notify
#          scripts/produce.sh darien_gap --end 90 --chunks 2 --no-notify
set -euo pipefail
ROOT="$(cd "$(dirname "$0")/.." && pwd)"
cd "$ROOT/ggt_template"
export GGT_WHISPER_MODEL="${GGT_WHISPER_MODEL:-small.en}"
exec python3 ggt.py produce "$@"
