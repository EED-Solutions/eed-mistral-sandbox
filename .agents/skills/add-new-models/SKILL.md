---
name: add-new-models
description: Add or update models across this repository's Open WebUI, Mistral Vibe, and Claude CLI integrations. Use when adding, removing, renaming, or changing the default for a Mistral-hosted model.
---

# Add or update hosted models

Keep the model integrations and their documentation consistent. Before editing,
inspect the current configuration and verify the model's exact API identifier
and availability in Mistral's current official documentation. Do not infer an
API ID from a display name.

When adding a model, before editing, ask the user whether it should become the
default in Open WebUI, Claude CLI, and/or Mistral Vibe. Let them choose any
combination of clients or none; if adding multiple models, ask which model
should be the default for each selected client. Use the available structured
question mechanism (the `ask_user` tool in Copilot) and wait for the answer
before editing. Never infer a default choice; if they choose none, preserve
all defaults.

## Integration points

- **Mistral Vibe:** Add or update the model preset in `.vibe/config.toml`. If
  selected as the default, set `active_model` to that preset's alias.
- **Claude CLI:** Add or update the provider model mapping in
  `.devcontainer/litellm-config.yaml`, the accepted model and aliases in
  `.devcontainer/run-ai-cli.sh`, and the VS Code model picker in
  `.vscode/tasks.json`. Keep user-facing labels and aliases consistent. If
  selected as the default, update both the picker default and the script's
  fallback model.
- **Open WebUI:** It connects directly to Mistral and discovers models from
  Mistral's models API. Do not add a duplicate LiteLLM mapping for Open WebUI.
  Change `DEFAULT_MODELS` in `docker-compose.yml` only when the user selects
  Open WebUI as a target for the default change.
- **Documentation:** Update the corresponding model lists and usage examples
  in `README.md`.

Use the canonical provider API ID for requests, and use descriptive labels
only for user-facing names. Preserve existing defaults and model behavior
unless the user explicitly requests a change. Do not alter credentials,
authentication, or unrelated model settings.

## Verify

1. Confirm every requested model is represented in the correct integrations
   and that the API IDs, Claude aliases, and picker options agree.
2. Validate the edited TOML, YAML, JSON, and shell files with available
   project tools; at minimum, parse `.vscode/tasks.json`, run `bash -n` on
   `.devcontainer/run-ai-cli.sh`, and check `git diff --check`.
3. Review the diff for unintended default or credential changes.
4. Do not make a live provider request unless the user asks for one; it can
   incur usage charges.
