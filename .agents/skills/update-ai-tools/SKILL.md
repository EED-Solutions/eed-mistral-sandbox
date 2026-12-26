---
name: update-ai-tools
description: Update this repository's Open WebUI, Claude Code CLI, or Mistral Vibe versions. Use when asked to upgrade these tools, refresh their container image, or handle an upstream release notification.
---

# Update the AI tools

Update only the tool and version the user requested. Before changing files,
check the official release notes and supported distribution method for that
version. Review breaking changes, security notes, and data migrations. If the
requested version or target is unclear, ask the user before proceeding.

## Version locations

- **Open WebUI:** Keep the upstream base image tag in
  `.devcontainer/open-webui.Dockerfile` and the local image tag in
  `docker-compose.yml` on the same version. Preserve the `-slim` upstream
  variant and rebuild/recreate only the `open-webui` service.
- **uv image:** The `ai` base image tag in `.devcontainer/Dockerfile` and the
  uv binary source tag in `.devcontainer/open-webui.Dockerfile` must match.
  Weekly Dependabot checks raise PRs for available Docker image updates; CI
  rejects mismatched uv tags and mismatched Open WebUI base/local tags.
- **Claude Code CLI:** The installer is run in `.devcontainer/Dockerfile`.
  Keep `CLAUDE_CODE_VERSION` pinned to an exact release and pass it to the
  official installer. Keep `DISABLE_UPDATES=1` so the installed CLI does not
  update itself outside the image build.
- **Mistral Vibe:** The `ai` image currently installs `mistral-vibe` using
  `uv tool install` in `.devcontainer/Dockerfile`. Keep
  `MISTRAL_VIBE_VERSION` pinned to an exact package release using uv's
  `package==version` syntax. Do not change the lockfile unless the package is
  managed there.

Keep all three tools pinned to exact versions; a Docker build must not silently
resolve a newer CLI release. To upgrade one, verify its upstream release and
update only its version pin. Never rely on a Docker cache hit or cache miss to
choose a tool version.

Claude Code CLI and Mistral Vibe share the `ai` container. Rebuilding and
recreating that service interrupts its running sessions; check for active
sessions and ask before terminating them. Preserve named volumes and local
bind-mounted data; never use `docker compose down -v`.

Version upgrades are separate from model additions. Do not change model
presets, API IDs, or default model selections unless the user also requests
those changes. Keep custom entrypoints, credential handling, Compose
networking, and persistent data mounts intact.

## Verify

1. Confirm the requested release exists in the upstream project and its
   container, package, or installer supports exact-version installation.
2. Update every version pin for that tool; keep the Open WebUI base and local
   image tags synchronized. Keep both uv image tags identical.
3. Run `docker compose config` and build the affected image. Recreate only the
   relevant service after checking that doing so will not interrupt active
   sessions.
4. Verify the installed application version from the built image/container
   using its official version command or image metadata; it must match the pin.
5. Review `git diff --check` and confirm no unrelated settings, credentials,
   or persistent data were changed.
