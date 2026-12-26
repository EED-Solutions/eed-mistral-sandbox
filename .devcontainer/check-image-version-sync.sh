#!/usr/bin/env bash
set -euo pipefail

root="${1:-.}"

uv_base_tag="$(
    sed -nE \
        's/^FROM ghcr\.io\/astral-sh\/uv:([^[:space:]]+).*$/\1/p' \
        "$root/.devcontainer/Dockerfile"
)"
uv_copy_tag="$(
    sed -nE \
        's/^COPY --from=ghcr\.io\/astral-sh\/uv:([^[:space:]]+).*$/\1/p' \
        "$root/.devcontainer/open-webui.Dockerfile"
)"

if [[ -z "$uv_base_tag" || "$uv_base_tag" != "$uv_copy_tag" ]]; then
    echo "UV image tags must match; found '$uv_base_tag' and '$uv_copy_tag'." >&2
    exit 1
fi

open_webui_base_tag="$(
    sed -nE \
        's/^FROM ghcr\.io\/open-webui\/open-webui:(v[^[:space:]]+)-slim$/\1/p' \
        "$root/.devcontainer/open-webui.Dockerfile"
)"
open_webui_compose_tag="$(
    sed -nE \
        's/^[[:space:]]*image: eed-mistral-sandbox-open-webui:(v[^[:space:]]+)$/\1/p' \
        "$root/docker-compose.yml"
)"

if [[ -z "$open_webui_base_tag" || "$open_webui_base_tag" != "$open_webui_compose_tag" ]]; then
    echo "Open WebUI image tags must match; found '$open_webui_base_tag' and '$open_webui_compose_tag'." >&2
    exit 1
fi

echo "UV tags match: $uv_base_tag"
echo "Open WebUI tags match: $open_webui_base_tag"
