#!/usr/bin/env python3
"""Validate every skill under skills/ using only the Python standard library."""
from __future__ import annotations

from skilllib import discover_skills, repo_root_from, validate_skill


def main() -> int:
    root = repo_root_from(__file__)
    try:
        skills = discover_skills(root)
    except (OSError, ValueError) as exc:
        print(f"ERROR: {exc}")
        return 1
    if not skills:
        print("ERROR: no skills found under skills/")
        return 1

    errors_total = 0
    warnings_total = 0
    for skill in skills:
        errors, warnings = validate_skill(skill)
        label = skill.metadata.get("name") or skill.root.name
        print(f"\n[{label}]")
        for warning in warnings:
            print(f"  WARN: {warning}")
            warnings_total += 1
        for error in errors:
            print(f"  ERROR: {error}")
            errors_total += 1
        if not errors:
            print("  OK")

    print(f"\nValidated {len(skills)} skill(s): {errors_total} error(s), {warnings_total} warning(s).")
    return 1 if errors_total else 0


if __name__ == "__main__":
    raise SystemExit(main())
