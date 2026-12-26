#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")"
PYTHON="${PYTHON:-python3}"

"$PYTHON" Scripts/Verify_FORMIS_Sample.py
"$PYTHON" -m unittest discover -s tests -v
"$PYTHON" Scripts/check_versioning.py
if "$PYTHON" -c "import yaml" >/dev/null 2>&1; then
  "$PYTHON" Scripts/render_manuscript.py --root . --validate-only
else
  echo "run.sh: PyYAML unavailable; skipping manuscript validation (install pyyaml or use uv --with pyyaml)" >&2
fi
