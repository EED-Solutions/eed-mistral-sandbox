#!/usr/bin/env bash
set -euo pipefail

readonly python=/opt/input-processing/.venv/bin/python
readonly script=/workspace/src/eed_mistral_sandbox/read_input.py

if [[ ! -x "$python" || ! -f "$script" ]]; then
    echo "Input-processing runtime or script is missing; rebuild the ai image." >&2
    exit 1
fi

exec "$python" "$script" "$@"
