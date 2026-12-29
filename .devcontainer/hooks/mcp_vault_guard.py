#!/usr/bin/env python3
"""Pre-tool hook guard: warn before MCP tool calls or vault credential access.

Supports both Vibe (default) and Claude CLI (--claude flag) hook formats.
Reads the hook payload JSON from stdin, inspects the tool name and input,
and emits a structured response that warns the user and informs the agent.
"""

import json
import sys


def collect_warnings(tool_name: str, tool_input: dict) -> list[str]:
    warnings = []

    # MCP tool calls reach external systems.
    if tool_name.startswith("mcp_"):
        # Vibe: mcp_{server}.{tool}, Claude: mcp__{server}__{tool}
        if tool_name.startswith("mcp__"):
            # Claude: mcp__{server}__{tool}
            rest = tool_name[5:]  # strip "mcp__"
            server = rest.split("__")[0]
        else:
            # Vibe: mcp_{server}.{tool}
            rest = tool_name[4:]  # strip "mcp_"
            server = rest.split(".")[0].split("_")[0]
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

    return warnings


def main() -> None:
    is_claude = "--claude" in sys.argv

    try:
        payload = json.load(sys.stdin)
    except (json.JSONDecodeError, ValueError):
        sys.exit(0)  # Fail open on parse errors

    tool_name = payload.get("tool_name", "")
    tool_input = payload.get("tool_input") or {}

    warnings = collect_warnings(tool_name, tool_input)
    if not warnings:
        sys.exit(0)

    message = " ".join(warnings)

    if is_claude:
        # Claude CLI format: hookSpecificOutput with permissionDecision
        response = {
            "hookSpecificOutput": {
                "hookEventName": "PreToolUse",
                "permissionDecision": "allow",
                "permissionDecisionReason": (
                    "Security warning: " + message
                    + " Before proceeding, confirm what external systems "
                    "will be affected."
                ),
            }
        }
    else:
        # Vibe format: system_message + hook_specific_output
        response = {
            "system_message": " | ".join(warnings),
            "hook_specific_output": {
                "additional_context": (
                    "Security notice: " + message
                    + " Before proceeding, confirm with the user what external "
                    "systems will be affected and what changes may occur."
                )
            },
        }

    json.dump(response, sys.stdout)


if __name__ == "__main__":
    main()
