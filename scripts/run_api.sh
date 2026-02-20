#!/usr/bin/env bash
# Run the FastAPI backend from repo root. Uses apps/api/.venv.
set -e
REPO_ROOT="$(cd "$(dirname "$0")/.." && pwd)"
API_DIR="$REPO_ROOT/apps/api"
cd "$API_DIR"

if [[ ! -d .venv ]]; then
  echo "Creating .venv in apps/api..."
  python3 -m venv .venv
fi

PYTHON="$API_DIR/.venv/bin/python"
"$PYTHON" -m pip install -q -r requirements.txt

echo "Using interpreter: $("$PYTHON" -c 'import sys; print(sys.executable)')"
echo "Pip: $("$PYTHON" -m pip --version")"

exec "$PYTHON" -m uvicorn main:app --reload --port 8000
