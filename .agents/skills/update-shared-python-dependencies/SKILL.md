---
name: update-shared-python-dependencies
description: Add, update, or remove Python packages shared by the development and Open WebUI containers using the project's uv lock.
---

# Manage shared Python dependencies

Keep the membership and versions of packages used by both containers in one
place: the `input-processing` dependency group in `pyproject.toml`, with
resolved versions and hashes in `uv.lock`. The `dev` dependency group includes
`input-processing`.

The Open WebUI image exports and installs that same locked group through
`.devcontainer/export-input-processing-requirements.sh`. Do not add package
version pins for these dependencies directly to `.devcontainer/open-webui.Dockerfile`.

## Check all shared packages

1. Read the direct pins from the `input-processing` group in `pyproject.toml`
   and include transitive packages when checking the exported requirements.
2. Run `uv lock --check`, then export the group with
   `bash .devcontainer/export-input-processing-requirements.sh . <output-file>`.
3. Compare the locked versions with upstream release metadata, such as the
   PyPI JSON API, and review release notes for newer versions. Do not use
   `uv list`; it is not a uv subcommand. Use `uv pip list` only to inspect an
   installed environment.
4. Report current versions, available updates, and compatibility notes without
   changing files during an audit.

## Add or update a shared package

1. Confirm the package is needed in both containers. Check the requested
   release's upstream information for compatibility or breaking changes.
2. Add or update its pin in the `input-processing` group, preferably with
   `uv add --group input-processing "package==version"`. Then run `uv lock` to
   refresh `uv.lock` if needed. Do not edit the lockfile by hand.
3. Export the group with
   `bash .devcontainer/export-input-processing-requirements.sh . <output-file>`
   and confirm the package appears at the requested version.
4. Add or update focused tests for behavior that depends on the package. Run
   those tests and `uv lock --check`.
5. Build the Open WebUI image when practical. Its Dockerfile exports this
   group and installs with hashes, so a package added here is included without
   another version entry in the Dockerfile.

CI runs the same export script and checks that it produces a non-empty export.
It does not keep a second hard-coded list of shared package names.

## Remove a shared package

Remove it from the `input-processing` group with `uv remove --group
input-processing package`, then refresh and check `uv.lock`. Remove or update
tests only when their covered behavior is also being removed; do not leave a
package pin in the Open WebUI Dockerfile.

This skill covers shared Python package dependencies only. It does not update
the Python interpreter versions, the Open WebUI application image, OS packages,
or unrelated AI tools.
