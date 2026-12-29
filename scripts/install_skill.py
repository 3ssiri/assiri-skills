#!/usr/bin/env python3
"""Install one repository skill into a supported agent skill directory."""
from __future__ import annotations

import argparse
from pathlib import Path
import shutil
import sys

from skilllib import discover_skills, repo_root_from

USER_TARGETS = {
    "agents": Path("~/.agents/skills").expanduser(),
    "cursor": Path("~/.cursor/skills").expanduser(),
    "claude": Path("~/.claude/skills").expanduser(),
    "codex": Path("~/.codex/skills").expanduser(),
    "hermes": Path("~/.hermes/skills").expanduser(),
}
PROJECT_TARGETS = {
    "agents": Path(".agents/skills"),
    "cursor": Path(".cursor/skills"),
    "claude": Path(".claude/skills"),
    "codex": Path(".codex/skills"),
}


def available(root: Path) -> dict[str, Path]:
    return {str(s.metadata.get("name", s.root.name)): s.root for s in discover_skills(root)}


def resolve_destination(args: argparse.Namespace, skill_name: str) -> Path:
    if args.dest:
        return Path(args.dest).expanduser().resolve() / skill_name
    if args.scope == "user":
        return USER_TARGETS[args.target] / skill_name
    if args.target == "hermes":
        raise SystemExit(
            "Hermes project-scope preset is intentionally not guessed. "
            "Use --scope user, a Hermes tap, or provide --dest explicitly."
        )
    project_dir = Path(args.project_dir or ".").expanduser().resolve()
    return project_dir / PROJECT_TARGETS[args.target] / skill_name


def _path_after_unlink(path: Path) -> Path:
    """Resolve the parent while preserving the final pathname itself.

    An existing destination may be a symlink to the canonical skill. During a
    forced refresh that symlink is removed before copying/linking, so resolving
    the final component would validate the wrong path. Resolving only the parent
    models the pathname that remains after unlinking and also exposes symlinked
    parent directories that lead back into the source tree.
    """
    return path.parent.resolve(strict=False) / path.name


def ensure_non_overlapping_paths(source: Path, destination: Path) -> None:
    """Refuse installs that could mutate or recursively copy the source tree."""
    source_resolved = source.resolve()
    destination_after_unlink = _path_after_unlink(destination)
    if (
        destination_after_unlink == source_resolved
        or source_resolved in destination_after_unlink.parents
        or destination_after_unlink in source_resolved.parents
    ):
        raise ValueError(
            "Refusing to install into an overlapping source/destination path: "
            f"source={source_resolved}, destination={destination_after_unlink}"
        )


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("skill", nargs="?", help="skill name under skills/")
    parser.add_argument("--target", choices=sorted(USER_TARGETS), default="agents")
    parser.add_argument("--scope", choices=["user", "project"], default="user")
    parser.add_argument("--project-dir", help="project root for project-scope installs")
    parser.add_argument("--dest", help="custom skills root; overrides target/scope")
    parser.add_argument("--link", action="store_true", help="symlink instead of copy")
    parser.add_argument("--force", action="store_true", help="replace an existing install")
    parser.add_argument("--list", action="store_true", help="list available skills")
    args = parser.parse_args()

    root = repo_root_from(__file__)
    skills = available(root)
    if args.list:
        for name in sorted(skills):
            print(name)
        return 0
    if not args.skill:
        parser.error("skill is required unless --list is used")
    if args.skill not in skills:
        print(f"Unknown skill: {args.skill}", file=sys.stderr)
        print("Available: " + ", ".join(sorted(skills)), file=sys.stderr)
        return 2

    source = skills[args.skill]
    destination = resolve_destination(args, args.skill)
    try:
        ensure_non_overlapping_paths(source, destination)
    except ValueError as exc:
        print(str(exc), file=sys.stderr)
        return 4

    if destination.exists() or destination.is_symlink():
        if not args.force:
            print(f"Destination already exists: {destination}", file=sys.stderr)
            print("Use --force to replace it.", file=sys.stderr)
            return 3
        if destination.is_symlink() or destination.is_file():
            destination.unlink()
        else:
            shutil.rmtree(destination)

    destination.parent.mkdir(parents=True, exist_ok=True)
    if args.link:
        destination.symlink_to(source.resolve(), target_is_directory=True)
        action = "Linked"
    else:
        shutil.copytree(source, destination, ignore=shutil.ignore_patterns("__pycache__", "*.pyc", ".DS_Store"))
        action = "Installed"
    print(f"{action} {args.skill} -> {destination}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
