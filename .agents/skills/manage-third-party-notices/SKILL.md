---
name: manage-third-party-notices
description: Maintain third-party license notices when adding, removing, or updating software included in this repository's containers.
---

# Manage third-party notices

Keep license notices accurate for software redistributed in either container.
The repository's own MIT license does not relicense dependencies or vendor
tools. This skill covers notice maintenance, not legal advice or a guarantee
that a distribution is compliant.

## Repository notice locations

- `THIRD_PARTY_NOTICES.md` is the notice index shipped in both images.
- Both `.devcontainer/Dockerfile` and
  `.devcontainer/open-webui.Dockerfile` install notices under
  `/usr/share/licenses/eed-mistral-sandbox/`.
- The project `LICENSE` must be copied into that directory in both images.
- Shared Python dependencies are declared in `pyproject.toml` and locked in
  `uv.lock`; their package license files are retained in distribution metadata.
- Debian package notices are retained under `/usr/share/doc/<package>/copyright`.
- The shared DuckDB version comes from
  `.devcontainer/shared-linux-tools.env`.

## When adding or updating software

1. Determine which image or images actually contain the software. Check the
   Dockerfiles, package manifests and lockfiles; do not add a notice for a
   tool that is only used in development outside the image.
2. Verify the exact version and license using the upstream release, source
   repository, package metadata, or vendor terms. Prefer version-matched,
   authoritative sources over generic search results.
3. Distinguish standard open-source licenses from custom or proprietary terms.
   Do not characterize vendor terms (for example, Claude Code or Open WebUI's
   custom license) as open source, assert compatibility, or imply legal
   approval. Flag unclear or restrictive terms for the user to resolve.
4. Review obligations beyond attribution, including copyleft/source-offer
   requirements, required NOTICE files, trademark clauses, and usage limits.
   For example, retain eza's EUPL-1.2 license and identify its corresponding
   source repository.
5. Preserve full license and copyright texts in the image when required.
   A URL alone is not a substitute when the license requires distributing a
   copy of its terms. For dynamically versioned tools, fetch the license for
   the exact installed version and fail the image build if that license is
   unavailable; do not silently substitute a different version's license.
6. Update `THIRD_PARTY_NOTICES.md` with the component, version or version
   source, license/terms, and in-image location of the full notice. Keep
   package-managed notice locations accurate. Remove entries and staged files
   when software is removed.
7. If package metadata is missing, contradictory, or marks a package
   proprietary without explaining its grant, do not guess. Report the evidence
   and ask for clarification or legal review before presenting the software as
   cleared for redistribution.

## Verify

1. Build each affected image without recreating or stopping running services.
2. Inspect the built image to confirm the project license, notice index, and
   expected third-party license files exist and are non-empty at
   `/usr/share/licenses/eed-mistral-sandbox/`.
3. Check that version-specific notices match the installed versions and that
   package-manager notices remain present in their documented locations.
4. Run `git diff --check` and review the notice changes alongside the
   dependency and Dockerfile changes.

Do not claim the notice index is a complete SBOM unless a full inventory of
the image, including transitive operating-system, Python, browser, and
standalone binary components, has been generated and checked.
