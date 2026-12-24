#!/bin/zsh -f
set -eu
cd -- "${0:A:h}/../.."
export PATH="$HOME/.local/bin:/opt/homebrew/bin:$PATH"
export PYTHONPATH="$PWD"
exec "${WORKBENCH_PYTHON:-$PWD/.venv/bin/python}" -m sites.workbench.launch "$@"
