FROM ghcr.io/open-webui/open-webui:v0.14.3-slim

COPY --from=ghcr.io/astral-sh/uv:python3.13-bookworm-slim /usr/local/bin/uv /bin/uv

USER root

COPY pyproject.toml uv.lock README.md /tmp/shared-python/
COPY .devcontainer/shared-linux-tools.env /tmp/shared-linux-tools.env
COPY .devcontainer/export-input-processing-requirements.sh /usr/local/bin/

RUN set -eux; \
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
