#!/usr/bin/env bash
# Cross-platform Open WebUI launcher for Windows (Git Bash), macOS, and Linux.
set -euo pipefail

cd "$(dirname "$0")"

if ! command -v docker >/dev/null 2>&1; then
    echo "Error: Docker CLI not found. Install Docker Desktop and ensure docker is on PATH." >&2
    exit 1
fi

# Detect OS for Docker Desktop start and browser opening.
os="$(uname -s)"
case "$os" in
    MINGW*|MSYS*|CYGWIN*)
        is_windows=true
        browser_open() { start "" "$1" >/dev/null 2>&1; }
        ;;
    Darwin)
        is_windows=false
        browser_open() { open "$1" >/dev/null 2>&1; }
        ;;
    Linux)
        is_windows=false
        browser_open() { xdg-open "$1" >/dev/null 2>&1; }
        ;;
    *)
        is_windows=false
        browser_open() { echo "Open http://localhost:3000 in your browser"; }
        ;;
esac

if ! docker info >/dev/null 2>&1; then
    if [[ "$is_windows" == true ]]; then
        echo "Starting Docker Desktop..."
        docker desktop start || true
        deadline=$((SECONDS + 180))
        until docker info >/dev/null 2>&1; do
            if (( SECONDS > deadline )); then
                echo "Error: Docker Engine did not become ready within three minutes." >&2
                exit 1
            fi
            sleep 2
        done
    else
        echo "Error: Docker Engine is not running. Start Docker and try again." >&2
        exit 1
    fi
fi

echo "Building and starting Open WebUI..."
docker compose up --build --detach open-webui

# Verify the container is running.
if ! docker compose ps --status running --services 2>/dev/null | grep -q open-webui; then
    echo "Error: open-webui container is not running." >&2
    docker compose ps >&2
    exit 1
fi

# Verify the vault file is mounted.
if ! docker compose exec open-webui test -f /run/credentials/credentials.duckdb 2>/dev/null; then
    echo "Error: credentials.duckdb is not mounted into the container." >&2
    echo "Set up docker-compose.override.yml with the vault mount (see README step 4)." >&2
    exit 1
fi

echo "Enter the vault passphrase when prompted. Keep this window open while using Open WebUI."

# Open browser in background once Open WebUI is reachable.
(
    deadline=$((SECONDS + 300))
    until (echo > /dev/tcp/127.0.0.1/3000) 2>/dev/null; do
        if (( SECONDS > deadline )); then
            echo "Warning: Open WebUI did not become reachable; the browser was not opened." >&2
            exit 0
        fi
        sleep 2
    done
    browser_open "http://localhost:3000"
) &
browser_pid=$!

cleanup() {
    kill "$browser_pid" 2>/dev/null || true
}
trap cleanup EXIT

# Run the entrypoint interactively inside the running container.
docker compose exec --interactive --tty open-webui bash /usr/local/bin/open-webui-entrypoint
