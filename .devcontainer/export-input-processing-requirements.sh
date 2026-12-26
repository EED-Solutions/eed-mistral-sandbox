#!/usr/bin/env bash
set -euo pipefail

if [[ "$#" -ne 2 ]]; then
    echo "Usage: $0 <project-directory> <requirements-file>" >&2
    exit 2
fi

uv export \
    --project "$1" \
    --locked \
    --only-group input-processing \
    --no-emit-project \
    --no-annotate \
    --no-header \
    --format requirements.txt \
    --output-file "$2"
