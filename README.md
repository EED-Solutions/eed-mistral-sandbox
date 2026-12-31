# eed-mistral-sandbox

Run secure, private, and cost-efficient AI models on your Windows PC — built for developers and everyday users alike.

- **Secure** — Everything runs sandboxed in Docker containers with tightly limited access to your file system. Your API key is stored encrypted in a DuckDB vault and decrypted only when starting a tool — never written to disk in plain text. Note: the key is exposed as an environment variable (`MISTRAL_API_KEY`) during the tool session.
- **Private** — Powered by Mistral AI. Mistral's servers are in the EU, but their [DPA](https://legal.mistral.ai/terms/data-processing-addendum/) allows data transfers to third countries under [EU Standard Contractual Clauses](https://eur-lex.europa.eu/eli/dec_impl/2021/914/oj?uri=CELEX:32021D0914) (Module 4) where GDPR criteria are met. You are responsible for verifying Mistral's data processing practices for your account and use case.
- **Cheap** — Mistral 5 Nano is one of the most cost-efficient models available, rivalling Claude Haiku 5.5 in quality.
- **Capable** — With Mistral 5 Flash and GLM 5.4 (Mistral Hosted), you get models that compete with Anthropic's frontier models.
- **Agentic** — The container includes a sandboxed Chromium browser (viewable via noVNC). Combined with the encrypted credential vault, you can build agents that autonomously handle tasks like logging into emails, summarizing, and prioritizing — all within the secure container boundary.
- **Well-equipped** — Comes with PDF/OCR/image processing libraries, MS Office document processing for Word, PowerPoint and Excel (`python-docx`, `python-pptx`, `openpyxl`, `XlsxWriter`, `python-calamine`), a DuckDB database with Quack and DuckLake extensions, and modern CLI tools (`eza`, `fzf`, `ripgrep`, `gh`, `starship`).

Whether you want a coding assistant in your terminal ([Mistral Vibe CLI](https://github.com/mistralai/mistral-vibe), [Claude CLI](https://docs.anthropic.com/en/docs/claude-code) via LiteLLM) or a full chat UI for everyday use ([Open WebUI](https://openwebui.com)), this repo has you covered.

| Open WebUI | Mistral Vibe CLI | Claude CLI |
| --- | --- | --- |
| ![Open WebUI](https://cdn.openwebui.com/open-webui-demo.gif) | ![Vibe CLI](https://raw.githubusercontent.com/mistralai/mistral-vibe/main/client-e2e/goldens/banner/lechonk/snapshot_00_step0.svg) | ![Claude CLI](https://raw.githubusercontent.com/anthropics/claude-code-playground/main/claude-code/mods/replay-theater/screenshots/replay-theater-80-columns.png) |

[Open WebUI docs](https://docs.openwebui.com) · [Vibe CLI docs](https://github.com/mistralai/mistral-vibe) · [Claude Code docs](https://docs.anthropic.com/en/docs/claude-code)

> **Independent project:** This is not a Mistral AI project. `eed-mistral-sandbox` is an independent open-source project and is not affiliated with, endorsed, or sponsored by Mistral AI. All product and company names are trademarks of their respective owners.

## Security and your responsibility

The sandbox limits what the agent can reach, but it does not remove your responsibility as the user:

- **Review before you execute.** The agent can modify any writable file, including scripts and configuration that your Windows host executes later (VS Code tasks, `start-open-webui.sh`, `docker-compose.override.yml`, Dockerfiles on the next image build). Review the diff before running VS Code tasks or host scripts.
- **Do not execute Python scripts on Windows that the agent modified without reviewing them first.** Code the agent writes runs inside the Linux container, but a script you run on your host runs with your Windows permissions.
- **The Mistral API key is available at runtime.** Vibe CLI holds `MISTRAL_API_KEY` in its environment for the whole session, so the agent can make billable API calls. We recommend setting a spending limit in the Mistral console, or using pay-as-you-go without automatic recharge.
- **External systems need explicit credentials.** By default, no GitHub credentials are provided. The agent can only act on systems whose credentials are available inside the container (for example a GitHub token or SSH keys you mount). If you provide them, the agent can use them — push branches, trigger CI, incur costs.
- **MCP servers extend the agent's reach to external systems.** When you connect an MCP server (e.g. Atlassian), the agent can read and modify data in that system using the credentials you provide. Review what each server can access before connecting it.
- **Writable mounts are trust boundaries.** Folders mounted read-write (by default this repo, plus whatever your `docker-compose.override.yml` adds) can be changed by the agent. Mount additional folders read-only and grant write access per repository only where needed.
- **Containers have full internet access.** By default, Docker containers can reach any external server. The agent could exfiltrate data (file contents, vault secrets) to external endpoints or download malicious code. Network allowlisting is not implemented — rely on the encrypted vault, mount restrictions, and spending limits as the primary defenses. For stricter isolation, add firewall rules at the Docker host level.

#### MCP and vault guard hook

This repo ships a `pre_tool` hook that warns before the agent calls MCP tools or accesses the credential vault:

- **Vibe:** `.vibe/hooks.toml` (auto-loaded when this folder is trusted by Vibe)
- **Claude CLI:** `.claude/settings.json` (`PreToolUse` hook)
- **Guard script:** `.devcontainer/hooks/mcp_vault_guard.py` (supports both formats)

The hook fires before every tool call. When it detects:
- An MCP tool call (`mcp_*`), it warns that an external system will be contacted
- A command referencing `credentials.duckdb` or `run-ai-cli.sh`, it warns that the API key will be loaded for billable calls

It shows a `system_message` to you and adds `additional_context` to inform the agent to confirm external effects before proceeding.

#### Running Open WebUI as non-root (hardening)

The upstream Open WebUI image runs as root (UID 0) — non-root support is a known upstream limitation ([#959](https://github.com/open-webui/open-webui/issues/959)). For additional hardening, you can rebuild the image with a non-root user in your `docker-compose.override.yml`:

```yaml
services:
  open-webui:
    build:
      context: .
      dockerfile: .devcontainer/open-webui.Dockerfile
      args:
        UID: "1001"
        GID: "1001"
```

And add to the Dockerfile after all root installation steps:

```dockerfile
ARG UID=1001
ARG GID=1001
RUN groupadd -r app --gid=$GID && \
    useradd -r -g app --uid=$UID --shell=/bin/bash --create-home app && \
    chown -R $UID:$GID /app
USER $UID:$GID
```

> **Note:** Open WebUI maintainers do not officially support non-root. Test thoroughly — you may encounter permission errors with mounted volumes.

---

## Getting Started

This setup prioritizes secure API key handling. Your Mistral key is stored once in an encrypted DuckDB database (`credentials.duckdb`) and shared by all tools — Vibe CLI, Claude CLI, and Open WebUI. It is decrypted on-demand when starting a tool and exposed as an environment variable only for the duration of that session.

### 1. Get your Mistral API key

Create a [Mistral AI account](https://console.mistral.ai) with a paid (pay-as-you-go) subscription, then generate an API key in the [Mistral console](https://docs.mistral.ai/getting-started/quickstart/).

> **Recommended:** Pay-as-you-go (PAYG) — you only pay for what you use. Mistral 5 Nano is extremely cheap.

> **Data processing is your responsibility:** The containers send your prompts and files to the Mistral API. Mistral's [DPA](https://legal.mistral.ai/terms/data-processing-addendum/) allows data transfers to third countries under [EU Standard Contractual Clauses](https://eur-lex.europa.eu/eli/dec_impl/2021/914/oj?uri=CELEX:32021D0914) (Module 4) where GDPR criteria are met. Check Mistral's terms and your account/region settings before use.

### 2. Install prerequisites

| Tool | Purpose | Install |
| --- | --- | --- |
| **Docker Desktop** | Runs the sandboxed containers | [docker.com](https://www.docker.com/products/docker-desktop/) |
| **Git** | Clones this repository | [git-scm.com](https://git-scm.com/download/win) |
| **Git Bash** (Windows) | Runs bash scripts and vault setup | Included with Git for Windows |
| **DuckDB CLI** | Creates and manages the encrypted credential vault | [duckdb.org](https://duckdb.org/docs/2.0/installation?platform=windows&environment=cli) |

### 3. Clone the repository

```powershell
git clone https://github.com/EED-Solutions/eed-mistral-sandbox.git
cd eed-mistral-sandbox
```

### 4. Configure folder access

Create a local `docker-compose.override.yml` file (git-ignored) in the repository root to grant the containers read/write access to specific folders on your PC:

```yaml
services:
  ai:
    volumes:
      # Read-only: input files for the AI to process
      - type: bind
        source: 'C:/Users/<your-user>/Documents/ai-read'
        target: /data/read
        read_only: true
      # Read/write: output files generated by the AI
      - type: bind
        source: 'C:/Users/<your-user>/Documents/ai-write'
        target: /data/write
  open-webui:
    volumes:
      # The encrypted credential vault (created in next step)
      - type: bind
        source: ./credentials.duckdb
        target: /run/credentials/credentials.duckdb
        read_only: true
      # Open WebUI data directory
      - type: bind
        source: 'C:/Users/<your-user>/Documents/ai-open-webui'
        target: /app/backend/data
      # Read-only input folder for Open WebUI
      - type: bind
        source: 'C:/Users/<your-user>/Documents/ai-read'
        target: /data/read
        read_only: true
```

Replace the paths with folders on your own machine. Create these folders before starting the containers.

### 5. Set up the encrypted credential vault

Create `credentials.duckdb` and store your Mistral API key. Run these commands in a **bash shell** (Git Bash on Windows, or a terminal on Linux/macOS) from the repository root. If `credentials.duckdb` already exists, delete it first.

```bash
# Set a vault passphrase (entered invisibly)
IFS= read -r -s -p "New vault passphrase: " CREDENTIALS_DB_PASSWORD
printf '\n'
export CREDENTIALS_DB_PASSWORD

# Create the encrypted vault and credentials table
duckdb -c "
ATTACH 'credentials.duckdb' AS vault
    (ENCRYPTION_KEY getenv('CREDENTIALS_DB_PASSWORD'));
CREATE TABLE vault.credentials (
    service VARCHAR NOT NULL,
    name VARCHAR NOT NULL,
    secret_value VARCHAR NOT NULL,
    PRIMARY KEY (service, name)
);"

# Insert your Mistral API key (entered invisibly)
IFS= read -r -s -p "Mistral API key: " MISTRAL_API_KEY
printf '\n'
export MISTRAL_API_KEY

duckdb -c "
ATTACH 'credentials.duckdb' AS vault
    (ENCRYPTION_KEY getenv('CREDENTIALS_DB_PASSWORD'));
INSERT INTO vault.credentials VALUES
    ('mistral', 'api_key', getenv('MISTRAL_API_KEY'));"

# Clear environment variables
unset CREDENTIALS_DB_PASSWORD MISTRAL_API_KEY
```

> **Important:** Keep the vault passphrase safe. It is required every time you start Open WebUI, Vibe CLI, or LiteLLM. There is no way to recover a lost passphrase — you would need to recreate the vault.

### 6. Start Open WebUI

**Windows:** Open **Git Bash** (or use the VS Code task **Open WebUI: Start**) and run:

```bash
bash start-open-webui.sh
```

**Linux/macOS:** Run:

```bash
./start-open-webui.sh
```

You will be prompted for the **vault passphrase** (input is hidden). Enter it to unlock the API key. The browser opens automatically at http://localhost:3000 — create your first account and start chatting.

> Keep the terminal window open while using Open WebUI. To stop it, close the window or run **Open WebUI: Stop** from VS Code tasks.

---

## Using Vibe CLI

[Mistral Vibe](https://github.com/mistralai/mistral-vibe) is the interactive coding assistant CLI, similar to Claude Code. It uses the same encrypted credential vault as Open WebUI and Claude CLI — your Mistral API key is read from `credentials.duckdb` at startup and exposed as `MISTRAL_API_KEY` for the session.

### From VS Code (recommended)

1. Open the repository in a **local VS Code window** (not inside the Dev Container)
2. Press `Ctrl+Shift+P` → **Tasks: Run Task**
3. Select **Mistral Vibe: Start assistant**

You will be prompted for the vault passphrase. Vibe opens in a new integrated terminal, authenticated with your Mistral API key. The project-level `.vibe/config.toml` pre-configures model presets (Mistral 5 Nano is the default).

**Approval policy:** Defaults to `smart-approve` (auto-approves safe actions, asks for risky ones). `VIBE_APPROVAL_POLICY` is an environment variable set in your `docker-compose.override.yml` — it is not an entry in `~/.vibe/config.toml`. To change it, set:

```yaml
services:
  ai:
    environment:
      VIBE_APPROVAL_POLICY: auto-approve  # options: ask, accept-edits, smart-approve, auto-approve
```

Then recreate the container with the VS Code task **Docker: Start development container** (`Ctrl+Shift+P` → **Tasks: Run Task**).

### From Docker directly

```powershell
docker compose exec ai bash /workspace/.devcontainer/run-ai-cli.sh vibe
```

### Connect MCP servers (e.g. Atlassian)

> **Tip:** If an MCP server accepts an API key or similar credential, you can store it in `credentials.duckdb` alongside your Mistral key (e.g. service `atlassian`, name `api_key`) for consistent secret management.

1. Open a container shell: **Docker: Open container shell**
2. Add the server: `vibe mcp add atlassian --url https://mcp.atlassian.com/v2/mcp --no-login`
3. Start **Mistral Vibe: Start OAuth browser** and open http://localhost:6080/vnc.html
4. In Vibe, run `/mcp login atlassian` and authenticate in the noVNC browser

---

## Using Claude CLI with Mistral

Claude CLI can use Mistral models through a local [LiteLLM](https://docs.litellm.ai) proxy. The API key is read from the encrypted vault at startup and held in the LiteLLM process environment.

### 1. Start the LiteLLM proxy

In VS Code: **Tasks: Run Task** → **LiteLLM: Start server**

You will be prompted for the vault passphrase. Leave this terminal running.

### 2. Start Claude CLI

In another terminal: **Tasks: Run Task** → **Claude CLI: Start assistant**

Choose a model when prompted: `mistral-5-nano` (default), `mistral-large-latest`, `mistral-small-latest`, `codestral-latest`, `mistral-5-flash`, or GLM variants.

Claude CLI now uses Mistral-hosted models through the local proxy at `http://127.0.0.1:4000`.

---

## Reference

Additional details and configuration reference for the containers.

### Container tools

The `ai` container includes `eza` (modern `ls`), `fzf` (fuzzy finder with `Ctrl+R` history search and `Ctrl+T` file search), and Starship (prompt). DuckDB 2.0.1 is installed with the `encodings`, `excel`, `httpfs`, `quack`, `sqlite`, and `ducklake` extensions. A Chromium browser (via Playwright) with noVNC visualization is available at http://localhost:6080/vnc.html for sandboxed browsing and OAuth flows.

### Vibe model presets

The project-level `.vibe/config.toml` adds Codestral, Mistral Large, Mistral Small, Mistral 5 Nano, Mistral 5 Flash, GLM 5.3 Flash, and GLM 5.4 (Mistral Hosted) as selectable model presets. When Vibe is launched via the vault-fed task, the Mistral API key is provided through the `MISTRAL_API_KEY` environment variable. Mistral 5 Nano is the project default. The project must be trusted for Vibe to load project-level configuration.

### Skills

Vibe and GitHub Copilot discover skills under `.agents/skills`; Claude Code discovers them under `.claude/skills`. The `add-new-models`, `update-ai-tools`, and `update-shared-python-dependencies` skills keep model integrations and container versions in sync. Run `/reload` in Vibe to discover new skills; restart Claude Code after changing a skill.

### Testing the LiteLLM proxy

While **LiteLLM: Start server** is running, test the proxy-to-Mistral connection from a second shell in the container:

```bash
curl --fail-with-body --silent --show-error \
  http://127.0.0.1:4000/v1/chat/completions \
  -H 'Content-Type: application/json' \
  -d '{"model":"mistral-large-latest","messages":[{"role":"user","content":"Reply with OK only."}],"max_tokens":64}'
```

A `401` with `Invalid API Key` means Mistral rejected the vault credential. To test a different model, replace the `model` field.

### Open WebUI: Thinking filter

Mistral streams `thinking` and `text` as structured objects inside `delta.content`, while Open WebUI expects a string. To display reasoning in the normal reasoning panel, create a Filter in **Admin Panel > Functions** and paste the contents of `src/eed_mistral_sandbox/open_webui_mistral_thinking_filter.py`. Activate the filter and make it global.

**Auto-generation features (known limitation):** Mistral's structured response format (`list` instead of `string`) breaks Open WebUI's auto-generation features with `AttributeError: 'list' object has no attribute 'find'`. Open WebUI v0.14.3 does not support environment variables to disable these features. You can toggle them **off** in **Admin Panel > Settings > Features** (*Follow Up Generation*, *Title Generation*, *Tags Generation*), but due to `ENABLE_PERSISTENT_CONFIG=False` (which keeps the API key environment-only and out of Open WebUI's database), these settings **revert on every container restart**. This is an accepted trade-off: the API key is never written to the database, prioritizing security over convenience. The error is cosmetic — chat functionality is unaffected.

### Open WebUI: File input tools

To let chats list and process files from `/data/read`, create a Tool under **Workspace > Tools** and paste `src/eed_mistral_sandbox/open_webui_input_tools.py`. It supports listing, UTF-8 text files, PDF text extraction, and German/English image OCR (Tesseract, local). The image tool also sends a resized copy to Mistral Small for visual understanding — image contents leave the computer and may incur PAYG usage. After importing, grant read access to the appropriate Open WebUI accounts or groups.

### Reading files from Vibe and Claude

The `ai` image includes local German and English Tesseract OCR plus Python dependencies for PDF text extraction. Vibe and Claude can use the shared `read-input` command:

```sh
read-input list
read-input text "notes/meeting.md"
read-input pdf "reports/summary.pdf" --start-page 1 --page-count 10
read-input image "photos/receipt.jpg"
```

Paths are relative to the read-only `/data/read` mount. Supports `.txt`, `.md`, `.csv`, `.json`, `.log`, PDF, and image files. Image OCR runs locally without API charges.

### Container mounts

The committed `docker-compose.yml` defines these mounts. User-specific Windows folder mounts (read/write access to local folders) are configured separately in the git-ignored `docker-compose.override.yml` — see [Getting Started](#4-configure-folder-access).

| Source | Container path | Access |
| --- | --- | --- |
| Repository root (`.`) | `/workspace` (in `ai`) | Read/write |
| `vibe-home` volume | `/home/vscode/.vibe` (in `ai`) | Read/write |
| `open-webui-data` volume | `/app/backend/data` (in `open-webui`) | Read/write |

Inside the container, user-specific mount paths are also available as environment variables: `DATA_READ_DIR`, `HOST_DEV_DIR`, `DATA_WRITE_DIR`.

### GitHub Codespaces

The devcontainer configuration uses Docker Compose and could potentially run in GitHub Codespaces. However, `credentials.duckdb` and `docker-compose.override.yml` are git-ignored and won't be present, so the vault-based authentication and Windows folder mounts would need manual setup. Full Codespaces support is a potential future development step.

### Mac and Linux compatibility

The core stack (Docker, docker-compose, bash, DuckDB CLI) runs on Windows, macOS, and Linux. The vault setup uses bash commands that work on Git Bash (Windows), Linux, and macOS.

**Currently tested:** Windows (with Git Bash).

**Not yet tested:** macOS and Linux. The bash launcher (`start-open-webui.sh`) and bash vault setup are cross-platform, but may need minor adjustments:

- `docker-compose.override.yml` paths are OS-specific (users set their own)
- VS Code tasks use `MSYS_NO_PATHCONV` (Git Bash specific, harmless on native bash)

Community contributions for macOS/Linux testing are welcome.

---

## Sandbox container image

Version tags matching `X.Y.Z` publish the development container image to `ghcr.io/eed-solutions/eed-mistral-sandbox:X.Y.Z`. The image is built from `.devcontainer/Dockerfile` and contains the base Mistral Vibe environment; wiki tools and wiki content belong in separate repositories.

The first published image is private by default. Change the package visibility to **Public** in GitHub Packages before using it as a base image in other public repositories. To automatically rebuild `eed-wiki-runtime` after a version is published, configure a repository secret named `WIKI_RUNTIME_DISPATCH_TOKEN` with permission to dispatch workflows in that repository. The runtime rebuild workflow can also be started manually.

## License and third-party notices

The project code is licensed under the [MIT License](./LICENSE). The container images bundle third-party software that remains under its own licenses — see [THIRD_PARTY_NOTICES.md](./THIRD_PARTY_NOTICES.md) for the included components and their license texts.

You are responsible for checking that you are allowed to use this software and its third-party components in your context (license conditions, redistribution rights, compliance requirements). The software is provided without warranty of any kind.

## Tests

Tests are in `tests/` and run via pytest (included in the `dev` dependency group). Run them with:

```powershell
uv run pytest
```

Test coverage:

- `test_container_sync.py` — validates that container images stay in sync (DuckDB version, UV tags, Open WebUI tags, Tesseract packages) and that `uv export` produces valid requirements
- `test_read_input.py` — tests for the `read-input` file processing helper
- `test_open_webui_input_tools.py` — tests for Open WebUI workspace tools
- `test_open_webui_mistral_thinking_filter.py` — tests for the Mistral thinking filter
- `test_package_import.py`, `test_hello_world.py` — basic package tests

## GitHub Actions

CI workflows use shared actions and reusable workflows from the EED-Solutions organization:

### Workflows

| Workflow | Trigger | Description |
|----------|---------|-------------|
| `ci.yml` | Push to `main`, PR `opened`/`synchronize` | Lint (Ruff, hadolint), Pytests, Coverage. Skips markdown-only changes (`*.md`, `docs/**`). |
| `docker-build.yml` | PR `ready_for_review`, Renovate PR updates, manual dispatch | Builds `ai` and `open-webui` Docker images. Skips draft PRs; other PRs build on `ready_for_review`. |
| `publish-container.yml` | Version tags (`X.Y.Z`) | Builds and pushes the dev container image to GHCR. |
| `update-shared-python-dependencies.yml` | Weekly, manual | Updates Python dependency pins via `uv`, opens a PR when changes are available. |

### Shared actions

- **Composite actions** (`EED-Solutions/eed_composite_actions`) — Dockerfile linting (hadolint), checkout, `uv` installation
- **Reusable workflows** (`EED-Solutions/eed_reusable_workflows`) — Ruff linting, pytest, and pytest with coverage

Version updates for shared Python dependencies use `update-shared-python-dependencies.yml` instead of native Dependabot. `.github/dependabot.yml` has been removed.

As a trial, the hosted [Mend Renovate app](https://developer.mend.io/github/EED-Solutions/eed-mistral-sandbox) also evaluates `renovate.json` for Python dependency updates. It runs in a weekly window on Mondays before 06:00 UTC and provides a dependency dashboard issue. Docker and GitHub Actions update managers are disabled during the trial. The existing `update-shared-python-dependencies.yml` job remains active until Renovate pull requests have been verified.
