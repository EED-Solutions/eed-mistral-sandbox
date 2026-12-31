FROM ghcr.io/astral-sh/uv:python3.13-bookworm-slim

WORKDIR /workspace

ARG TARGETARCH
ARG CLAUDE_CODE_VERSION=2.1.358
ARG MISTRAL_VIBE_VERSION=3.2.10

RUN set -eux; \
    apt-get update; \
    apt-get install -y --no-install-recommends \
        bash \
        ca-certificates \
        curl \
        fd-find \
        fzf \
        git \
        gnupg \
        less \
        nano \
        procps \
        ripgrep \
        tar \
        tesseract-ocr \
        tesseract-ocr-deu \
        tesseract-ocr-eng \
        unzip; \
    mkdir -p /usr/share/keyrings; \
    curl -fsSL https://cli.github.com/packages/githubcli-archive-keyring.gpg | \
        gpg --dearmor -o /usr/share/keyrings/githubcli-archive-keyring.gpg; \
    echo "deb [arch=$(dpkg --print-architecture) signed-by=/usr/share/keyrings/githubcli-archive-keyring.gpg] https://cli.github.com/packages stable main" \
        > /etc/apt/sources.list.d/github-cli.list; \
    apt-get update; \
    apt-get install -y --no-install-recommends gh; \
    ln -s /usr/bin/fdfind /usr/local/bin/fd; \
    mkdir -p /usr/local/share/fzf /tmp/fzf-package; \
    cd /tmp; \
    apt-get download fzf; \
    dpkg-deb -x fzf_*.deb /tmp/fzf-package; \
    install -m 0644 /tmp/fzf-package/usr/share/doc/fzf/examples/key-bindings.bash \
        /usr/local/share/fzf/key-bindings.bash; \
    rm -rf /tmp/fzf-package /tmp/fzf_*.deb; \
    rm -rf /var/lib/apt/lists/*

COPY pyproject.toml uv.lock /opt/input-processing/
COPY .devcontainer/lock_version.py /usr/local/bin/lock-version.py
RUN uv sync \
    --project /opt/input-processing \
    --frozen \
    --only-group input-processing \
    --no-install-project \
    --no-install-workspace

COPY .devcontainer/read-input.sh /usr/local/bin/read-input
RUN sed -i 's/\r$//' /usr/local/bin/read-input && \
    chmod 0755 /usr/local/bin/read-input

RUN set -eux; \
    case "${TARGETARCH}" in \
        amd64) eza_arch=x86_64; eza_sha256=35c70c5c43c29108075e58b893234c67ef585f0b53a7eaf8e9e7d4eec9f339b4 ;; \
        arm64) eza_arch=aarch64; eza_sha256=40b87ae8628aa2ff0f0d2dc24ab52f689631366385c3da630bae745671fd71ec ;; \
        *) echo "Unsupported architecture for eza: ${TARGETARCH}" >&2; exit 1 ;; \
    esac; \
    curl -fsSL "https://github.com/eza-community/eza/releases/download/v0.23.5/eza_${eza_arch}-unknown-linux-gnu.tar.gz" \
        -o /tmp/eza.tar.gz; \
    echo "${eza_sha256}  /tmp/eza.tar.gz" | sha256sum -c -; \
    tar -xzf /tmp/eza.tar.gz -C /usr/local/bin ./eza; \
    rm /tmp/eza.tar.gz; \
    curl -fsSL https://starship.rs/install.sh | sh -s -- --yes --bin-dir /usr/local/bin

RUN set -eux; \
    DUCKDB_VERSION="$(python3 /usr/local/bin/lock-version.py /opt/input-processing/uv.lock duckdb)"; \
    export DUCKDB_VERSION; \
    curl -fsSL https://install.duckdb.org -o /tmp/install-duckdb.sh; \
    sh /tmp/install-duckdb.sh; \
    install -m 0755 "/root/.duckdb/cli/${DUCKDB_VERSION}/duckdb" /usr/local/bin/duckdb; \
    rm /tmp/install-duckdb.sh; \
    duckdb --version

# Playwright-Browser ins Image backen; das Python-Package selbst kommt
# aus der Projekt-Umgebung (pyproject dev-group, gleiche Version pinnen).
# Bibliotheken bewusst per Hand statt `--with-deps`: Liste abgeleitet aus
# Chromium-eigener deb.deps + ldd-Schluss einer Chromium-1255-Binärdatei.
ENV PLAYWRIGHT_BROWSERS_PATH=/ms-playwright
RUN set -eux; \
    PLAYWRIGHT_VERSION="$(python3 /usr/local/bin/lock-version.py /opt/input-processing/uv.lock playwright)"; \
    export PLAYWRIGHT_VERSION; \
    apt-get update; \
    apt-get install -y --no-install-recommends \
        fonts-liberation \
        fonts-noto-color-emoji \
        libasound2 \
        libatk-bridge2.0-0 \
        libatk1.0-0 \
        libatspi2.0-0 \
        libatomic1 \
        libcairo2 \
        libcups2 \
        libdbus-1-3 \
        libdrm2 \
        libgbm1 \
        libglib2.0-0 \
        libnspr4 \
        libnss3 \
        libpango-1.0-0 \
        libwayland-client0 \
        libx11-6 \
        libxcb1 \
        libxcomposite1 \
        libxdamage1 \
        libxext6 \
        libxfixes3 \
        libxkbcommon0 \
        libxrandr2; \
    uvx --from "playwright==${PLAYWRIGHT_VERSION}" playwright install chromium; \
    apt-get clean; \
    rm -rf /var/lib/apt/lists/* /root/.cache/uv

RUN set -eux; \
    chrome="$(find /ms-playwright -type f -path '*/chrome-linux*/chrome' -print -quit)"; \
    test -n "${chrome}"; \
    missing="$(ldd "${chrome}" | grep 'not found' || true)"; \
    if [ -n "${missing}" ]; then \
        printf '%s\n' "${missing}" >&2; \
        exit 1; \
    fi

# Live-Betrachtung des automatisierten Browsers (NoVNC unter Port 6080)
RUN set -eux; \
    apt-get update; \
    apt-get install -y --no-install-recommends \
        novnc \
        websockify \
        x11vnc \
        xvfb; \
    apt-get clean; \
    rm -rf /var/lib/apt/lists/*

RUN useradd -m vscode && \
    mkdir -p /home/vscode/.vibe && \
    printf '\nif [[ $- == *i* ]]; then\n  source /usr/local/share/fzf/key-bindings.bash\n  eval "$(starship init bash)"\nfi\n' >> /home/vscode/.bashrc && \
    chown -R vscode:vscode /home/vscode
ENV UV_TOOL_BIN_DIR=/home/vscode/.local/bin
ENV PATH="/home/vscode/.local/bin:${PATH}"
USER vscode
RUN set -eux; \
    curl -fsSL https://claude.ai/install.sh -o /tmp/install-claude.sh; \
    bash /tmp/install-claude.sh "${CLAUDE_CODE_VERSION}"; \
    rm /tmp/install-claude.sh; \
    claude --version
ENV DISABLE_UPDATES=1
RUN duckdb -c "INSTALL encodings; INSTALL excel; INSTALL httpfs; INSTALL quack; INSTALL sqlite; INSTALL ducklake" && \
    uv tool install "mistral-vibe==${MISTRAL_VIBE_VERSION}" && \
    vibe --version

USER root
COPY LICENSE THIRD_PARTY_NOTICES.md /usr/share/licenses/eed-mistral-sandbox/
RUN set -eux; \
    licenses=/usr/share/licenses/eed-mistral-sandbox/third-party; \
    mkdir -p "$licenses/duckdb" "$licenses/eza" "$licenses/starship" "$licenses/uv"; \
    duckdb_version="$(python3 /usr/local/bin/lock-version.py /opt/input-processing/uv.lock duckdb)"; \
    curl -fsSL "https://raw.githubusercontent.com/duckdb/duckdb/v${duckdb_version}/LICENSE" \
        -o "$licenses/duckdb/LICENSE"; \
    curl -fsSL https://raw.githubusercontent.com/eza-community/eza/v0.23.5/LICENSE.txt \
        -o "$licenses/eza/LICENSE.txt"; \
    starship_version="$(starship --version | sed -n 's/^starship \([^ ]*\).*/\1/p')"; \
    test -n "$starship_version"; \
    curl -fsSL "https://raw.githubusercontent.com/starship/starship/v${starship_version}/LICENSE" \
        -o "$licenses/starship/LICENSE"; \
    uv_version="$(uv --version | awk '{print $2}')"; \
    curl -fsSL "https://raw.githubusercontent.com/astral-sh/uv/${uv_version}/LICENSE-MIT" \
        -o "$licenses/uv/LICENSE-MIT"; \
    curl -fsSL "https://raw.githubusercontent.com/astral-sh/uv/${uv_version}/LICENSE-APACHE" \
        -o "$licenses/uv/LICENSE-APACHE"
RUN set -eux; \
    git --version; \
    rg --version; \
    duckdb -c "SELECT 1"; \
    tmpdir="$(mktemp -d)"; \
    git -C "$tmpdir" init -q; \
    git -C "$tmpdir" status --short; \
    rm -rf "$tmpdir"
USER vscode
