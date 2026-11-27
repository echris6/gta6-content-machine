#!/usr/bin/env bash
# Run any command with the keys from .env loaded (keys are only ever sent as HTTP headers, never printed).
# Usage: lib/env.sh python3 research/scrapers/x_search.py out.json "GTA 6 filter:videos"
ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
[ -f "$ROOT/.env" ] || { echo "No .env found. Run: ./machine setup" >&2; exit 1; }
set -a; . "$ROOT/.env"; set +a
exec "$@"
