FROM ghcr.io/open-webui/open-webui:v0.14.3-slim

COPY --from=ghcr.io/astral-sh/uv:python3.13-bookworm-slim /usr/local/bin/uv /bin/uv

# Open WebUI upstream runs as root (UID 0) — non-root support is a known
# upstream limitation (open-webui/open-webui#959). See README security section.
# hadolint ignore=DL3002
USER root

COPY pyproject.toml uv.lock README.md /tmp/shared-python/
COPY .devcontainer/shared-linux-tools.env /tmp/shared-linux-tools.env
COPY .devcontainer/export-input-processing-requirements.sh /usr/local/bin/

RUN set -eux; \
    uv_version="$(uv --version | awk '{print $2}')"; \
    mkdir -p /usr/share/licenses/eed-mistral-sandbox/third-party/uv; \
    curl -fsSL "https://raw.githubusercontent.com/astral-sh/uv/${uv_version}/LICENSE-MIT" \
        -o /usr/share/licenses/eed-mistral-sandbox/third-party/uv/LICENSE-MIT; \
    curl -fsSL "https://raw.githubusercontent.com/astral-sh/uv/${uv_version}/LICENSE-APACHE" \
        -o /usr/share/licenses/eed-mistral-sandbox/third-party/uv/LICENSE-APACHE; \
    bash /usr/local/bin/export-input-processing-requirements.sh \
        /tmp/shared-python /tmp/shared-python/requirements.txt; \
    python3 -m pip install --no-cache-dir --require-hashes \
        -r /tmp/shared-python/requirements.txt; \
    rm -rf /tmp/shared-python /usr/local/bin/export-input-processing-requirements.sh /bin/uv; \
    apt-get update; \
    apt-get install -y --no-install-recommends \
        tesseract-ocr \
        tesseract-ocr-deu \
        tesseract-ocr-eng; \
    rm -rf /var/lib/apt/lists/*; \
    DUCKDB_VERSION="$(tr -d '\r' < /tmp/shared-linux-tools.env | sed -n 's/^DUCKDB_VERSION=//p')"; \
    export DUCKDB_VERSION; \
    curl -fsSL https://install.duckdb.org -o /tmp/install-duckdb.sh; \
    sh /tmp/install-duckdb.sh; \
    install -m 0755 "/root/.duckdb/cli/${DUCKDB_VERSION}/duckdb" /usr/local/bin/duckdb; \
    rm -rf /tmp/install-duckdb.sh /root/.duckdb /tmp/shared-linux-tools.env; \
    duckdb --version

COPY .devcontainer/open-webui-entrypoint.sh /usr/local/bin/open-webui-entrypoint
RUN sed -i 's/\r$//' /usr/local/bin/open-webui-entrypoint && \
    chmod 0755 /usr/local/bin/open-webui-entrypoint

CMD ["bash", "/usr/local/bin/open-webui-entrypoint"]

COPY LICENSE THIRD_PARTY_NOTICES.md /usr/share/licenses/eed-mistral-sandbox/
COPY .devcontainer/shared-linux-tools.env /tmp/shared-linux-tools-license.env
RUN set -eux; \
    licenses=/usr/share/licenses/eed-mistral-sandbox/third-party; \
    mkdir -p "$licenses/duckdb" "$licenses/open-webui"; \
    duckdb_version="$(tr -d '\r' < /tmp/shared-linux-tools-license.env | sed -n 's/^DUCKDB_VERSION=//p')"; \
    curl -fsSL "https://raw.githubusercontent.com/duckdb/duckdb/v${duckdb_version}/LICENSE" \
        -o "$licenses/duckdb/LICENSE"; \
    curl -fsSL https://raw.githubusercontent.com/open-webui/open-webui/v0.14.3/LICENSE \
        -o "$licenses/open-webui/LICENSE"; \
    rm /tmp/shared-linux-tools-license.env
