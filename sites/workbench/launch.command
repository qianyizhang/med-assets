#!/bin/zsh -f
set -eu
cd -- "${0:A:h}/../.."
export PATH="$HOME/.local/bin:/opt/homebrew/bin:$PATH"
export PYTHONPATH="$PWD"
if [[ -n "${WORKBENCH_PYTHON:-}" ]]; then
  exec "$WORKBENCH_PYTHON" -m sites.workbench.launch "$@"
fi
export UV_CACHE_DIR="${WORKBENCH_UV_CACHE:-${UV_CACHE_DIR:-$HOME/.cache/uv}}"
exec uv run --offline --no-sync --with pillow==13.0.0 python -m sites.workbench.launch "$@"
