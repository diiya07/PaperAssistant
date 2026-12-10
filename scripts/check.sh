#!/usr/bin/env bash
# Run before every release:  bash scripts/check.sh
# Needs network for pip-audit and the dev tools (python -m pip install -r requirements-dev.txt).
# Run it inside the project's virtualenv.
set -euo pipefail
cd "$(dirname "$0")/.."

echo "== 1/3 tests (includes hostile-input, performance and secret-hygiene guards) =="
python -m pytest -q

echo "== 2/3 dependency vulnerabilities =="
if [ -f requirements.lock ]; then
  python -m pip_audit -r requirements.lock
else
  echo "No requirements.lock yet. Create it once the app works:  bash scripts/make_lock.sh"
  python -m pip_audit -r requirements.txt
fi

echo "== 3/3 secrets in tracked files =="
if git rev-parse --git-dir >/dev/null 2>&1; then
  ! git ls-files | grep -E '(^|/)\.env$' || { echo "FAIL: .env is tracked by git"; exit 1; }
  ! git grep -n -E 'AIza[0-9A-Za-z_-]{35}' || { echo "FAIL: possible Google API key in git"; exit 1; }
fi
echo "All checks passed."
