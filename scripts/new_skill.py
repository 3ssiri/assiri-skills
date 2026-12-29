#!/usr/bin/env python3
"""Create a new skill from the repository template."""
from __future__ import annotations

import argparse

from skilllib import NAME_RE, SEMVER_RE, dump_frontmatter, repo_root_from


def render_skill_template(
    template_body: str,
    *,
    name: str,
    description: str,
    version: str,
    author: str,
) -> str:
    """Render a new SKILL.md using standard YAML serialization."""
    metadata = {
        "name": name,
        "description": description,
        "version": version,
        "author": author,
        "source": "self",
        "source_type": "self",
    }
    body = template_body.replace("{{name}}", name).lstrip("\n")
    return dump_frontmatter(metadata) + "\n" + body


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("name")
    parser.add_argument("--description", required=True)
    parser.add_argument("--author", default="3ssiri")
    parser.add_argument("--version", default="0.1.0")
    args = parser.parse_args()

    if not NAME_RE.fullmatch(args.name) or len(args.name) > 64:
        parser.error("name must be <=64 chars and use lowercase letters, numbers, and hyphens")
    description = args.description.strip()
    if not description or len(description) > 1024:
        parser.error("description must be 1..1024 characters")
    if not SEMVER_RE.fullmatch(args.version):
        parser.error("version must use SemVer 2.0.0, e.g. 1.0.0 or 1.0.0-alpha+build")
    if not args.author.strip():
        parser.error("author must not be empty")

    root = repo_root_from(__file__)
    target = root / "skills" / args.name
    if target.exists():
        parser.error(f"skill already exists: {target.relative_to(root)}")

    template_body = (root / "templates" / "skill" / "SKILL.md").read_text(encoding="utf-8")
    content = render_skill_template(
        template_body,
        name=args.name,
        description=description,
        version=args.version,
        author=args.author.strip(),
    )

    target.mkdir(parents=True)
    for child in ("references", "scripts", "templates"):
        (target / child).mkdir()
    (target / "SKILL.md").write_text(content, encoding="utf-8")
    print(f"Created skills/{args.name}/SKILL.md")
    print("Next: edit the skill, validate it, then regenerate CATALOG.md")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
