#!/usr/bin/env python3
"""Update exact pins in the shared input-processing dependency group."""

from __future__ import annotations

import argparse
import json
import re
import subprocess
import sys
import tomllib
from pathlib import Path
from urllib.parse import quote
from urllib.request import Request, urlopen

GROUP = "input-processing"
EXACT_PIN = re.compile(
    r"^(?P<name>[A-Za-z0-9_.-]+)==(?P<version>[^;\s]+)$"
)


def latest_version(package: str) -> str:
    """Return the latest version advertised by PyPI."""
    url = f"https://pypi.org/pypi/{quote(package, safe='')}/json"
    request = Request(
        url, headers={"User-Agent": "eed-shared-python-dependency-updater"}
    )
    with urlopen(request, timeout=30) as response:
        payload = json.load(response)
    return payload["info"]["version"]


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--project-dir",
        type=Path,
        default=Path.cwd(),
        help="Project directory containing pyproject.toml (default: cwd)",
    )
    parser.add_argument(
        "--dry-run",
        action="store_true",
        help="Report updates without changing pyproject.toml or uv.lock",
    )
    return parser.parse_args()


def main() -> int:
    args = parse_args()
    project_dir = args.project_dir.resolve()
    with (project_dir / "pyproject.toml").open("rb") as file:
        project = tomllib.load(file)

    requirements = project.get("dependency-groups", {}).get(GROUP)
    if not isinstance(requirements, list):
        raise ValueError(f"Missing dependency group: {GROUP}")

    updates: list[str] = []
    for requirement in requirements:
        if not isinstance(requirement, str):
            raise ValueError(
                f"Unsupported requirement in {GROUP}: {requirement!r}"
            )
        match = EXACT_PIN.fullmatch(requirement)
        if match is None:
            raise ValueError(
                f"Expected an exact == pin in {GROUP}: {requirement!r}"
            )
        package = match.group("name")
        current = match.group("version")
        latest = latest_version(package)
        if latest == current:
            print(f"{package}=={current} (current)")
            continue
        print(f"{package}: {current} -> {latest}")
        updates.append(f"{package}=={latest}")

    if not updates:
        print("No shared dependency updates available.")
        return 0
    if args.dry_run:
        print("Dry run; no files changed.")
        return 0

    subprocess.run(
        ["uv", "add", "--group", GROUP, "--no-sync", *updates],
        cwd=project_dir,
        check=True,
    )
    subprocess.run(["uv", "lock"], cwd=project_dir, check=True)
    return 0


if __name__ == "__main__":
    try:
        raise SystemExit(main())
    except (OSError, KeyError, TypeError, ValueError) as error:
        print(f"error: {error}", file=sys.stderr)
        raise SystemExit(1) from error
    except subprocess.CalledProcessError as error:
        print(f"error: command failed: {error}", file=sys.stderr)
        raise SystemExit(error.returncode) from error
