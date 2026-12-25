"""Warn at startup when an installed dependency is below the floor requirements.txt declares (#550).

A self-update swaps the bridge code but does not install new dependencies, so the
interpreter can keep an older package than the code now requires. This only reports
it; nothing is installed or changed.
"""
from __future__ import annotations

from importlib import metadata
from pathlib import Path

from packaging.requirements import InvalidRequirement, Requirement

_REQUIREMENTS = Path(__file__).resolve().parents[1] / "requirements.txt"


def below_floor(requirements_file: Path = _REQUIREMENTS) -> list[str]:
    """Human-readable lines for each declared requirement whose installed version does not satisfy it."""
    try:
        lines = requirements_file.read_text(encoding="utf-8").splitlines()
    except OSError:
        return []
    problems: list[str] = []
    for raw in lines:
        line = raw.split("#", 1)[0].strip()
        if not line or line.startswith("-"):
            continue
        try:
            req = Requirement(line)
        except InvalidRequirement:
            continue
        try:
            installed = metadata.version(req.name)
        except metadata.PackageNotFoundError:
            problems.append(f"{req.name} is not installed (required {req.specifier})")
            continue
        if req.specifier and not req.specifier.contains(installed, prereleases=True):
            problems.append(f"{req.name} {installed} is below the required {req.specifier}")
    return problems
