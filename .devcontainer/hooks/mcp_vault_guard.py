#!/usr/bin/env python3
"""Pre-tool hook guard: warn before MCP tool calls or vault credential access.

Reads the hook payload JSON from stdin, inspects the tool name and input,
and emits a structured response that warns the user and informs the agent.
"""

import json
import sys


def main() -> None:
    try:
        payload = json.load(sys.stdin)
    except (json.JSONDecodeError, ValueError):
        sys.exit(0)  # Fail open on parse errors

    tool_name = payload.get("tool_name", "")
    tool_input = payload.get("tool_input") or {}

    warnings = []

    # MCP tool calls reach external systems.
    if tool_name.startswith("mcp_"):
        server = tool_name.split(".")[0].replace("mcp_", "")
        warnings.append(
            f"MCP tool '{tool_name}' will call the external '{server}' server. "
            "This may read or modify data in that external system."
        )

    # Bash commands that access the credential vault.
    command = tool_input.get("command", "") if isinstance(tool_input, dict) else ""
    if "credentials.duckdb" in command or "run-ai-cli.sh" in command:
        warnings.append(
            "Command accesses the credentials.duckdb vault. "
            "The Mistral API key will be loaded into the environment and "
            "used for billable API calls."
        )

    if not warnings:
        sys.exit(0)

    response = {
        "system_message": " | ".join(warnings),
        "hook_specific_output": {
            "additional_context": (
                "Security notice: " + " ".join(warnings)
                + " Before proceeding, confirm with the user what external "
                "systems will be affected and what changes may occur."
            )
        },
    }
    json.dump(response, sys.stdout)


if __name__ == "__main__":
    main()
