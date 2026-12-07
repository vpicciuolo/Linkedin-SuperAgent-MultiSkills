#!/usr/bin/env python3
"""Audit the installed LinkedIn/OYYO skills for missing local dependencies."""

from __future__ import annotations

import argparse
import json
import re
from pathlib import Path


PATH_PATTERN = re.compile(
    r"`((?:\.\./)+(?:references|templates)/[\w./-]+)`"
    r"|\]\(((?:\.\./)*[\w./-]+\.(?:md|csv|py))\)"
)
REQUIRED = (
    "scripts/oyyo_linkedin.py", "scripts/oyyo_worker.py", "scripts/linkedin_api.py",
    "scripts/linkedin_skill_doctor.py", "skills/linkedin-analytics/scripts/reach.py",
    "skills/linkedin-analytics/assets/reach-observations.csv",
    "skills/linkedin-analytics/references/reach-comparison.md",
    "skills/oyyo-linkedin/references/feed-distribution.md",
    "skills/github-to-linkedin/LICENSE", "skills/humanizer/LICENSE",
    "templates/calendar.md", "templates/story-bank.md", "templates/strategy.md",
    "templates/voice.md", "templates/profile.md", "templates/automation.json",
    "templates/content-log.csv", "templates/evidence-ledger.csv", "templates/account-snapshot.json",
    "references/session-and-safety.md", "references/automation-modes.md", "references/workspace-state.md",
    "references/content-system.md", "references/hook-library.md", "references/profile-rubric.md",
    "references/analytics-schema.md", "references/credibility-rules.md",
)


def audit(base: Path, skills_root: Path | None = None) -> dict:
    skills_root = skills_root or base / "skills"
    router = skills_root / "oyyo-linkedin" / "SKILL.md"
    routes = router.read_text(encoding="utf-8-sig") if router.is_file() else ""
    names = {"oyyo-linkedin", *re.findall(r"\| `([a-z0-9-]+)` \|", routes)}
    missing: list[dict[str, str]] = []
    checked = 0
    found = 0

    def check(owner: str, raw: str, path: Path) -> bool:
        nonlocal checked
        checked += 1
        if path.is_file():
            return True
        missing.append({"skill": owner, "reference": raw, "resolved": str(path)})
        return False

    for name in sorted(names):
        skill = skills_root / name / "SKILL.md"
        if check(name, "SKILL.md", skill):
            found += 1
            for match in PATH_PATTERN.finditer(skill.read_text(encoding="utf-8-sig")):
                raw = match.group(1) or match.group(2)
                check(name, raw, (skill.parent / raw).resolve())
    for relative in REQUIRED:
        path = Path(relative)
        candidate = skills_root / path.relative_to("skills") if path.parts[0] == "skills" else base / path
        check("package-contract", relative, candidate)
    return {"base": str(base), "skill_files": found, "paths_checked": checked, "missing": missing}


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--base", type=Path, default=Path(__file__).resolve().parents[1])
    parser.add_argument("--skills-dir", type=Path, help="override the skills directory name")
    parser.add_argument("--json", action="store_true")
    args = parser.parse_args()
    result = audit(args.base.expanduser().resolve(), args.skills_dir)
    if args.json:
        print(json.dumps(result, indent=2))
    else:
        print(f"Skill files: {result['skill_files']}")
        print(f"Paths checked: {result['paths_checked']}")
        if result["missing"]:
            print(f"Missing: {len(result['missing'])}")
            for item in result["missing"]:
                print(f"- {item['reference']} -> {item['resolved']}")
        else:
            print("Missing: 0")
    return 1 if result["missing"] else 0


if __name__ == "__main__":
    raise SystemExit(main())
