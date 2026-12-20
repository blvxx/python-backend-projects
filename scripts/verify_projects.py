#!/usr/bin/env python3
"""Install and verify each backend child project in its own temporary venv.

This root helper deliberately does not define shared dependencies. Each child
project installs only its own requirements and runs its existing offline CI
checks. Live providers and shared-service URLs are removed from the child test
environment so the default run cannot accidentally call external services.
"""

from __future__ import annotations

import argparse
import os
import subprocess
import sys
import tempfile
import venv
from dataclasses import dataclass
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]

SENSITIVE_OR_LIVE_ENV = (
    "OPENAI_API_KEY",
    "OPENAI_MODEL",
    "BOT_TOKEN",
    "ADMIN_CHAT_ID",
    "ADMIN_USER_ID",
    "DATABASE_URL",
    "REDIS_URL",
    "WEBHOOK_SECRET",
    "WEBHOOK_URL",
)


@dataclass(frozen=True)
class Project:
    key: str
    label: str
    path: str
    requirements: str
    checks: tuple[tuple[str, ...], ...]


PROJECTS = (
    Project(
        key="business",
        label="SME AI Business Assistant prototype",
        path="ai-business-assistant-product/prototype",
        requirements="requirements.txt",
        checks=(
            ("-m", "compileall", "-q", "."),
            ("-m", "pytest", "-q"),
        ),
    ),
    Project(
        key="triage",
        label="AI Support Triage Agent",
        path="ai-support-triage-agent",
        requirements="requirements.txt",
        checks=(
            ("-m", "ruff", "check", "src", "tests", "evals"),
            ("-m", "pytest", "-q"),
            ("-m", "src.cli", "--help"),
        ),
    ),
    Project(
        key="telegram",
        label="Telegram Business Assistant",
        path="telegram-business-assistant",
        requirements="requirements-dev.txt",
        checks=(
            ("-m", "ruff", "check", "src", "tests"),
            ("-m", "pytest", "-q"),
        ),
    ),
)


def _python_in(environment: Path) -> Path:
    if os.name == "nt":
        return environment / "Scripts" / "python.exe"
    return environment / "bin" / "python"


def _offline_environment() -> dict[str, str]:
    environment = os.environ.copy()
    for key in SENSITIVE_OR_LIVE_ENV:
        environment.pop(key, None)
    # Do not let a developer's global import path leak into an isolated child.
    environment.pop("PYTHONPATH", None)
    environment["PIP_NO_INPUT"] = "1"
    environment["PIP_DISABLE_PIP_VERSION_CHECK"] = "1"
    environment["PYTHONDONTWRITEBYTECODE"] = "1"
    return environment


def _run(command: list[str], *, cwd: Path, environment: dict[str, str]) -> bool:
    print(f"\n$ {' '.join(command)}", flush=True)
    completed = subprocess.run(command, cwd=cwd, env=environment, check=False)
    return completed.returncode == 0


def verify_project(project: Project, temporary_root: Path) -> bool:
    project_root = ROOT / project.path
    requirements = project_root / project.requirements
    if not project_root.is_dir():
        print(f"[FAIL] {project.label}: directory not found: {project.path}")
        return False
    if not requirements.is_file():
        print(f"[FAIL] {project.label}: requirements not found: {requirements}")
        return False

    environment_path = temporary_root / project.key
    print(f"\n{'=' * 72}\n{project.label}\nDirectory: {project.path}\n{'=' * 72}", flush=True)

    try:
        venv.EnvBuilder(with_pip=True, clear=True).create(environment_path)
    except (OSError, subprocess.SubprocessError) as error:
        print(f"[FAIL] Could not create isolated environment: {type(error).__name__}: {error}")
        return False

    python = _python_in(environment_path)
    child_environment = _offline_environment()

    if not _run(
        [str(python), "-m", "pip", "install", "-r", project.requirements],
        cwd=project_root,
        environment=child_environment,
    ):
        print(f"[FAIL] Dependency installation failed: {project.label}")
        return False

    for check in project.checks:
        if not _run([str(python), *check], cwd=project_root, environment=child_environment):
            print(f"[FAIL] Check failed in {project.label}: {' '.join(check)}")
            return False

    print(f"[PASS] {project.label}", flush=True)
    return True


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        description="Verify each independent backend project in a temporary environment."
    )
    parser.add_argument(
        "--project",
        choices=("all", *(project.key for project in PROJECTS)),
        default="all",
        help="Select one child project or all three (default: all).",
    )
    return parser.parse_args()


def main() -> int:
    args = parse_args()
    selected = PROJECTS if args.project == "all" else tuple(
        project for project in PROJECTS if project.key == args.project
    )

    print("Python Backend Projects — isolated verification", flush=True)
    print("Each child gets a temporary virtual environment; no shared requirements are installed.")
    print("Live API keys and PostgreSQL/Redis service URLs are removed from test subprocesses.")

    results: list[tuple[str, bool]] = []
    with tempfile.TemporaryDirectory(prefix="python-backend-projects-verify-") as directory:
        temporary_root = Path(directory)
        for project in selected:
            results.append((project.label, verify_project(project, temporary_root)))

    print("\nVerification summary")
    for label, passed in results:
        print(f"{'PASS' if passed else 'FAIL'}  {label}")
    failed = [label for label, passed in results if not passed]
    print(f"\n{len(results) - len(failed)}/{len(results)} projects passed.")
    return 1 if failed else 0


if __name__ == "__main__":
    raise SystemExit(main())
