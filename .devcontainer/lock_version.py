#!/usr/bin/env python3
"""Print one package version from a uv.lock file."""

from __future__ import annotations

import sys
import tomllib
from pathlib import Path


def main() -> int:
    if len(sys.argv) != 3:
        print("Usage: lock_version.py <uv.lock> <package>", file=sys.stderr)
        return 2

    lock_path = Path(sys.argv[1])
    package_name = sys.argv[2]
    with lock_path.open("rb") as file:
        lock = tomllib.load(file)

    versions = [
        package["version"]
        for package in lock.get("package", [])
        if package.get("name") == package_name
    ]
    if len(versions) != 1:
        print(
            f"Expected exactly one {package_name!r} package in {lock_path}, "
            f"found {len(versions)}",
            file=sys.stderr,
        )
        return 1

    print(versions[0])
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
