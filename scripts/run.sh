#!/usr/bin/env bash
# Start Paper Assistant on macOS, Linux or Ubuntu (also WSL).
#   bash scripts/run.sh          open on this computer only  (http://localhost:8501)
#   bash scripts/run.sh --lan    also reachable from your phone/tablet on the same Wi-Fi
set -euo pipefail
cd "$(dirname "$0")/.."

PY="${PYTHON:-python3}"
command -v "$PY" >/dev/null 2>&1 || { echo "python3 not found. Ubuntu: sudo apt install python3 python3-venv python3-pip"; exit 1; }
if [ ! -d .venv ]; then
  "$PY" -m venv .venv || { echo "Ubuntu/Debian: sudo apt install python3-venv"; exit 1; }
fi
# shellcheck disable=SC1091
source .venv/bin/activate
python -m pip install --quiet --upgrade pip
python -m pip install --quiet -r requirements.txt

ARGS=(--server.port "${PORT:-8501}")
if [ "${1:-}" = "--lan" ]; then
  ARGS+=(--server.address 0.0.0.0)
  IP="$( (hostname -I 2>/dev/null | awk '{print $1}') || true )"
  [ -z "$IP" ] && IP="$( (ipconfig getifaddr en0 2>/dev/null) || true )"
  echo "Open on your phone (same Wi-Fi):  http://${IP:-<this-computer-ip>}:${PORT:-8501}"
  echo "Only do this on a network you trust. Press Ctrl+C to stop."
fi
exec python -m streamlit run app.py "${ARGS[@]}"
