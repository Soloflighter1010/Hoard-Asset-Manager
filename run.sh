#!/usr/bin/env sh
# Start Hoard (it opens in your browser), or run one of its commands: ./run.sh sync, ./run.sh verify, ...
cd "$(dirname "$0")"
[ -x .venv/bin/python ] || ./setup.sh
# Python can keep running old compiled copies of files updated over an old install, so it writes none of its own:
# Hoard writes copies checked by each file's hash, which are never used for a file that has changed (hoard/bytecode.py).
export PYTHONDONTWRITEBYTECODE=1
exec .venv/bin/python -m hoard "$@"
