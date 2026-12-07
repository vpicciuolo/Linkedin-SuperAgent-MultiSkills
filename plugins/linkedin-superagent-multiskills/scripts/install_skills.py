#!/usr/bin/env python3
"""Install OYYO LinkedIn skills into any local Agent Skills directory.

VINCENZO PICCIUOLO (C) 2026 HRN INNOVATION TECHNOLOGIES LTD
SPDX-License-Identifier: MIT
"""

from __future__ import annotations

import argparse
import shutil
from pathlib import Path

PLUGIN_ROOT = Path(__file__).resolve().parent.parent
SKILLS_ROOT = PLUGIN_ROOT / "skills"
RUNTIME_TOOLS = ("oyyo_linkedin.py", "oyyo_worker.py", "linkedin_api.py", "linkedin_skill_doctor.py")


def install(target: Path, force: bool = False) -> dict[str, list[str]]:
    target = target.expanduser().resolve()
    if target.is_relative_to(SKILLS_ROOT) or target.parent == PLUGIN_ROOT:
        raise ValueError("choose a separate destination outside the source installation")
    target.mkdir(parents=True, exist_ok=True)
    installed: list[str] = []
    skipped: list[str] = []
    for source in sorted(path.parent for path in SKILLS_ROOT.glob("*/SKILL.md")):
        destination = target / source.name
        if destination.exists():
            if not force:
                skipped.append(source.name)
                continue
            shutil.rmtree(destination)
        shutil.copytree(source, destination, ignore=shutil.ignore_patterns("__pycache__", "*.pyc", "*.bak"))
        installed.append(source.name)
    # Skill instructions resolve ../../references and ../../scripts from each skill.
    support = [PLUGIN_ROOT / "scripts" / name for name in RUNTIME_TOOLS]
    for directory in ("references", "templates"):
        support.extend(path for path in (PLUGIN_ROOT / directory).iterdir() if path.is_file())
    conflicts: list[str] = []
    for source in sorted(support):
        relative = source.relative_to(PLUGIN_ROOT)
        destination = target.parent / relative
        if destination.parent.is_symlink() or destination.is_symlink():
            conflicts.append(str(relative))
            continue
        if destination.exists() and not force:
            if not destination.is_file() or destination.read_bytes() != source.read_bytes():
                conflicts.append(str(relative))
            continue
        destination.parent.mkdir(parents=True, exist_ok=True)
        shutil.copy2(source, destination)
    return {"target": [str(target)], "installed": installed, "skipped": skipped, "conflicts": conflicts}


def main() -> int:
    parser = argparse.ArgumentParser(description="Install OYYO LinkedIn skills locally")
    parser.add_argument("--target", type=Path, required=True, help="destination Agent Skills directory")
    parser.add_argument("--force", action="store_true", help="replace matching skill folders and shared runtime files")
    args = parser.parse_args()
    result = install(args.target, force=args.force)
    print(f"Target: {result['target'][0]}")
    print(f"Installed: {len(result['installed'])}")
    print(f"Skipped: {len(result['skipped'])}")
    for path in result["conflicts"]:
        print(f"Preserved differing shared file: {path}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
