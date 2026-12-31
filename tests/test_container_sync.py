"""Validate container image synchronization.

Replaces .devcontainer/check-container-sync.sh and
.devcontainer/export-input-processing-requirements.sh as pytest tests.
"""

import re
import subprocess
import tomllib
from pathlib import Path

import pytest


def _read(path: Path) -> str:
    return path.read_text(encoding="utf-8").replace("\r\n", "\n")


@pytest.fixture(scope="module")
def repo_root() -> Path:
    return Path(__file__).parents[1]


@pytest.fixture(scope="module")
def dev_dockerfile(repo_root: Path) -> str:
    return _read(repo_root / ".devcontainer" / "Dockerfile")


@pytest.fixture(scope="module")
def webui_dockerfile(repo_root: Path) -> str:
    return _read(repo_root / ".devcontainer" / "open-webui.Dockerfile")


@pytest.fixture(scope="module")
def compose_yml(repo_root: Path) -> str:
    return _read(repo_root / "docker-compose.yml")


def _locked_version(repo_root: Path, package: str) -> str:
    with (repo_root / "uv.lock").open("rb") as file:
        lock = tomllib.load(file)
    versions = [
        item["version"]
        for item in lock.get("package", [])
        if item.get("name") == package
    ]
    assert len(versions) == 1, f"Expected one locked {package} package"
    return versions[0]


def test_python_tool_pins_match_lock(repo_root: Path) -> None:
    with (repo_root / "pyproject.toml").open("rb") as file:
        project = tomllib.load(file)
    groups = project["dependency-groups"]
    for package, group in [("duckdb", "input-processing"), ("playwright", "dev")]:
        version = _locked_version(repo_root, package)
        assert f"{package}=={version}" in groups[group]


def test_dockerfiles_derive_versions_from_lock(
    dev_dockerfile: str, webui_dockerfile: str
) -> None:
    for name, content in [
        ("Dockerfile", dev_dockerfile),
        ("open-webui.Dockerfile", webui_dockerfile),
    ]:
        assert "lock-version.py" in content, f"{name} must read versions from uv.lock"
        assert "shared-linux-tools.env" not in content
        assert "${DUCKDB_VERSION}" in content
    assert "PLAYWRIGHT_VERSION" in dev_dockerfile
    assert "uvx --from playwright==" not in dev_dockerfile


@pytest.mark.parametrize("package", ["duckdb", "playwright"])
def test_lock_version_helper(repo_root: Path, package: str) -> None:
    result = subprocess.run(
        [
            "python3",
            str(repo_root / ".devcontainer" / "lock_version.py"),
            str(repo_root / "uv.lock"),
            package,
        ],
        capture_output=True,
        text=True,
    )
    assert result.returncode == 0, result.stderr
    assert result.stdout.strip() == _locked_version(repo_root, package)


def test_uv_tags_match(dev_dockerfile: str, webui_dockerfile: str) -> None:
    base = re.search(
        r"^FROM ghcr\.io/astral-sh/uv:(\S+)", dev_dockerfile, re.MULTILINE
    )
    copy = re.search(
        r"^COPY --from=ghcr\.io/astral-sh/uv:(\S+)",
        webui_dockerfile,
        re.MULTILINE,
    )
    assert base and copy, "Could not find UV image tags in Dockerfiles"
    assert base.group(1) == copy.group(1), (
        f"UV tags must match: '{base.group(1)}' vs '{copy.group(1)}'"
    )


def test_openwebui_tags_match(
    webui_dockerfile: str, compose_yml: str
) -> None:
    base = re.search(
        r"^FROM ghcr\.io/open-webui/open-webui:(v\S+)-slim$",
        webui_dockerfile,
        re.MULTILINE,
    )
    compose = re.search(
        r"^\s*image: eed-mistral-sandbox-open-webui:(v\S+)$",
        compose_yml,
        re.MULTILINE,
    )
    assert base and compose, "Could not find Open WebUI image tags"
    assert base.group(1) == compose.group(1), (
        f"Open WebUI tags must match: "
        f"'{base.group(1)}' vs '{compose.group(1)}'"
    )


def _tesseract_packages(content: str) -> set[str]:
    packages = set()
    for line in content.splitlines():
        parts = line.split()
        if not parts:
            continue
        pkg = re.sub(r"[^a-zA-Z0-9-]", "", parts[0])
        if re.match(r"^tesseract-ocr(-[a-zA-Z0-9-]+)?$", pkg):
            packages.add(pkg)
    return packages


def test_tesseract_packages_match(
    dev_dockerfile: str, webui_dockerfile: str
) -> None:
    dev_pkgs = _tesseract_packages(dev_dockerfile)
    webui_pkgs = _tesseract_packages(webui_dockerfile)
    assert dev_pkgs, "No tesseract packages found in Dockerfile"
    assert dev_pkgs == webui_pkgs, (
        f"Tesseract packages must match: "
        f"'{sorted(dev_pkgs)}' vs '{sorted(webui_pkgs)}'"
    )


def test_export_input_processing_requirements(
    repo_root: Path, tmp_path: Path
) -> None:
    """Validate that uv export produces a non-empty requirements file."""
    output_file = tmp_path / "requirements.txt"
    result = subprocess.run(
        [
            "uv",
            "export",
            "--project",
            str(repo_root),
            "--locked",
            "--only-group",
            "input-processing",
            "--no-emit-project",
            "--no-annotate",
            "--no-header",
            "--format",
            "requirements.txt",
            "--output-file",
            str(output_file),
        ],
        capture_output=True,
        text=True,
    )
    assert result.returncode == 0, f"uv export failed: {result.stderr}"
    assert output_file.is_file(), "Requirements file was not created"
    assert output_file.stat().st_size > 0, "Requirements file is empty"
