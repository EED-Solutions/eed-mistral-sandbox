#!/usr/bin/env bash
set -euo pipefail

root="${1:-.}"

duckdb_version_file="$root/.devcontainer/shared-linux-tools.env"
if [[ ! -f "$duckdb_version_file" ]]; then
    echo "Missing shared Linux tools version file: $duckdb_version_file" >&2
    exit 1
fi

duckdb_version="$(
    tr -d '\r' < "$duckdb_version_file" |
        sed -nE 's/^DUCKDB_VERSION=([0-9]+\.[0-9]+\.[0-9]+)$/\1/p'
)"
if [[ -z "$duckdb_version" ]]; then
    echo "Expected one semantic DUCKDB_VERSION in $duckdb_version_file." >&2
    exit 1
fi

for dockerfile in \
    "$root/.devcontainer/Dockerfile" \
    "$root/.devcontainer/open-webui.Dockerfile"; do
    if ! grep -Fqx \
        'COPY .devcontainer/shared-linux-tools.env /tmp/shared-linux-tools.env' \
        "$dockerfile" ||
        ! grep -Fq "tr -d '\\r' < /tmp/shared-linux-tools.env" "$dockerfile" ||
        ! grep -Fq '${DUCKDB_VERSION}' "$dockerfile"; then
        echo "$dockerfile must install DuckDB using the shared Linux tools version file." >&2
        exit 1
    fi
done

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

dev_tesseract_packages="$(
    awk '{ package = $1; gsub(/[^[:alnum:]-]/, "", package); if (package ~ /^tesseract-ocr(-[[:alnum:]-]+)?$/) print package }' \
        "$root/.devcontainer/Dockerfile" | LC_ALL=C sort -u
)"
webui_tesseract_packages="$(
    awk '{ package = $1; gsub(/[^[:alnum:]-]/, "", package); if (package ~ /^tesseract-ocr(-[[:alnum:]-]+)?$/) print package }' \
        "$root/.devcontainer/open-webui.Dockerfile" | LC_ALL=C sort -u
)"
if [[ -z "$dev_tesseract_packages" || "$dev_tesseract_packages" != "$webui_tesseract_packages" ]]; then
    echo "Tesseract packages must match; found '$dev_tesseract_packages' and '$webui_tesseract_packages'." >&2
    exit 1
fi

echo "DuckDB version source matches both images: $duckdb_version"
echo "UV tags match: $uv_base_tag"
echo "Open WebUI tags match: $open_webui_base_tag"
echo "Tesseract packages match:"
printf '%s\n' "$dev_tesseract_packages"
