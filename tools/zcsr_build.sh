#!/usr/bin/env sh
# ZCSR workspace build entry: thin POSIX sh frontend.
#
# This script only locates a Python interpreter and execs tools/zcsr_build.py.
# It does not duplicate CMake, dependency-order or build-management logic; the
# Python entry remains the single build manager. All arguments are passed
# through unchanged.

set -eu

script_dir=$(dirname -- "$0")
entry="$script_dir/zcsr_build.py"

if [ ! -f "$entry" ]; then
    echo "error: cannot find $entry next to $0" >&2
    exit 1
fi

# Probe that the candidate interpreter actually launches: on Windows the
# `python` App Execution Alias stub can be on PATH without Python installed.
if command -v python3 >/dev/null 2>&1 && python3 -c 'import sys' >/dev/null 2>&1; then
    exec python3 "$entry" "$@"
fi

if command -v python >/dev/null 2>&1 && python -c 'import sys' >/dev/null 2>&1; then
    exec python "$entry" "$@"
fi

if command -v py >/dev/null 2>&1 && py -3 -c 'import sys' >/dev/null 2>&1; then
    exec py -3 "$entry" "$@"
fi

echo "error: no Python interpreter found (tried python3, python, py -3); install Python 3.13 or newer" >&2
exit 1