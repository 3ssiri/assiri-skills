#!/usr/bin/env python3
"""Shared helpers for the 3ssiri skills repository."""
from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path
import re
from typing import Any

import yaml
from yaml.constructor import ConstructorError
from yaml.events import (
    AliasEvent,
    MappingEndEvent,
    MappingStartEvent,
    ScalarEvent,
    SequenceEndEvent,
    SequenceStartEvent,
)
from yaml.nodes import MappingNode, ScalarNode, SequenceNode

NAME_RE = re.compile(r"^[a-z0-9]+(?:-[a-z0-9]+)*$")
SEMVER_RE = re.compile(
    r"^(0|[1-9][0-9]*)\.(0|[1-9][0-9]*)\.(0|[1-9][0-9]*)"
    r"(?:-((?:0|[1-9][0-9]*|[0-9]*[A-Za-z-][0-9A-Za-z-]*)"
    r"(?:\.(?:0|[1-9][0-9]*|[0-9]*[A-Za-z-][0-9A-Za-z-]*))*))?"
    r"(?:\+([0-9A-Za-z-]+(?:\.[0-9A-Za-z-]+)*))?$"
)

# Mirror PyYAML SafeLoader's YAML 1.1 integer resolver, including its accepted
# underscore placement, while preventing malformed base-prefixed values such as
# `0b_` and `0x_` from reaching the integer constructor with no actual digit.
# This keeps local typing aligned with ordinary SafeLoader consumers.
_STRICT_YAML_INT_RE = re.compile(
    r"^(?:"
    r"[-+]?0b(?=[0-1_]*[0-1])[0-1_]+|"
    r"[-+]?0[0-7_]+|"
    r"[-+]?(?:0|[1-9][0-9_]*)|"
    r"[-+]?0x(?=[0-9A-Fa-f_]*[0-9A-Fa-f])[0-9A-Fa-f_]+|"
    r"[-+]?[1-9][0-9_]*(?::[0-5]?[0-9])+"
    r")$"
)

# YAML 1.2 Core resolves several plain scalars differently from PyYAML's
# YAML 1.1 SafeLoader. We only reject an implicitly resolved scalar when the
# local resolver says it is a string but this grammar says a 1.2 consumer may
# retype it. Explicit tags such as `!!str` are authoritative and portable.
_YAML_12_NON_STRING_PLAIN_RE = re.compile(
    r"^(?:"
    r"~|null|Null|NULL|"
    r"true|True|TRUE|false|False|FALSE|"
    r"[-+]?(?:[0-9]+|0o[0-7]+|0x[0-9A-Fa-f]+)|"
    r"[-+]?(?:"
    r"(?:[0-9]+\.[0-9]*|\.[0-9]+)(?:[eE][-+]?[0-9]+)?|"
    r"[0-9]+[eE][-+]?[0-9]+|"
    r"\.(?:inf|Inf|INF)"
    r")|"
    r"\.(?:nan|NaN|NAN)"
    r")$"
)

_MAX_YAML_COLLECTION_DEPTH = 64


class SkillFrontmatterLoader(yaml.SafeLoader):
    """Safe YAML 1.1 loader with crash-safe scalars and no aliases."""

    def compose_node(self, parent: Any, index: Any) -> Any:
        # Agent Skills metadata does not need aliases. Reject them before
        # construction so a tiny frontmatter block cannot create an alias graph
        # that expands exponentially when catalog fields are rendered.
        if self.check_event(AliasEvent):
            event = self.peek_event()
            raise ConstructorError(
                None,
                None,
                "YAML aliases are not allowed in skill frontmatter",
                event.start_mark,
            )
        return super().compose_node(parent, index)


SkillFrontmatterLoader.yaml_implicit_resolvers = {
    key: list(value) for key, value in yaml.SafeLoader.yaml_implicit_resolvers.items()
}
for _key, _resolvers in list(SkillFrontmatterLoader.yaml_implicit_resolvers.items()):
    SkillFrontmatterLoader.yaml_implicit_resolvers[_key] = [
        entry for entry in _resolvers if entry[0] != "tag:yaml.org,2002:int"
    ]
SkillFrontmatterLoader.add_implicit_resolver(
    "tag:yaml.org,2002:int",
    _STRICT_YAML_INT_RE,
    list("-+0123456789"),
)


class SkillFrontmatterDumper(yaml.SafeDumper):
    """Safe dumper that always quotes strings for YAML 1.1/1.2 portability."""


def _represent_quoted_string(dumper: yaml.SafeDumper, value: str) -> yaml.nodes.ScalarNode:
    return dumper.represent_scalar("tag:yaml.org,2002:str", value, style='"')


SkillFrontmatterDumper.add_representer(str, _represent_quoted_string)


@dataclass(frozen=True)
class Skill:
    root: Path
    file: Path
    metadata: dict[str, Any]
    body: str


def dump_frontmatter(metadata: dict[str, Any]) -> str:
    """Serialize metadata as portable YAML frontmatter.

    All strings are double-quoted deliberately. PyYAML uses YAML 1.1 resolver
    semantics, while some Agent Skills consumers use YAML 1.2 where plain
    scalars such as `1e3` and `0o7` are numeric. Quoting removes that ambiguity.
    """
    dumped = yaml.dump(
        metadata,
        Dumper=SkillFrontmatterDumper,
        allow_unicode=True,
        sort_keys=False,
        default_flow_style=False,
        width=4096,
    ).rstrip("\n")
    return f"---\n{dumped}\n---\n"


def _preflight_frontmatter(raw: str) -> None:
    """Reject alias graphs and excessive collection nesting before composing."""
    depth = 0
    for event in yaml.parse(raw, Loader=SkillFrontmatterLoader):
        if isinstance(event, AliasEvent):
            raise ValueError("YAML aliases are not allowed in skill frontmatter")
        if isinstance(event, (MappingStartEvent, SequenceStartEvent)):
            depth += 1
            if depth > _MAX_YAML_COLLECTION_DEPTH:
                raise ValueError(
                    f"YAML frontmatter nesting exceeds {_MAX_YAML_COLLECTION_DEPTH} collections"
                )
        elif isinstance(event, (MappingEndEvent, SequenceEndEvent)):
            depth -= 1


def _reject_yaml_12_ambiguous_plain_strings(raw: str) -> None:
    """Require quotes only for implicit local strings retyped by YAML 1.2."""
    explicit_scalar_offsets = {
        event.start_mark.index
        for event in yaml.parse(raw, Loader=SkillFrontmatterLoader)
        if isinstance(event, ScalarEvent) and event.tag is not None
    }

    root = yaml.compose(raw, Loader=SkillFrontmatterLoader)
    if root is None:
        return

    stack: list[yaml.nodes.Node] = [root]
    while stack:
        node = stack.pop()
        if isinstance(node, ScalarNode):
            if (
                node.start_mark.index not in explicit_scalar_offsets
                and node.tag == "tag:yaml.org,2002:str"
                and node.style is None
                and _YAML_12_NON_STRING_PLAIN_RE.fullmatch(node.value)
            ):
                raise ValueError(
                    "plain YAML scalar is ambiguous between YAML 1.1 and YAML 1.2; "
                    f"quote it explicitly: {node.value!r}"
                )
        elif isinstance(node, SequenceNode):
            stack.extend(node.value)
        elif isinstance(node, MappingNode):
            for key_node, value_node in node.value:
                stack.append(key_node)
                stack.append(value_node)


def parse_frontmatter(text: str) -> tuple[dict[str, Any], str]:
    """Parse exact-delimited YAML frontmatter using a safe standard loader."""
    normalized = text.replace("\r\n", "\n").replace("\r", "\n")
    lines = normalized.split("\n")
    if not lines or lines[0] != "---":
        raise ValueError("SKILL.md must start with YAML frontmatter ('---').")

    try:
        end = lines.index("---", 1)
    except ValueError as exc:
        raise ValueError("SKILL.md frontmatter is not closed with an exact '---' line.") from exc

    raw = "\n".join(lines[1:end])
    body = "\n".join(lines[end + 1 :]).lstrip("\n")
    try:
        _preflight_frontmatter(raw)
        _reject_yaml_12_ambiguous_plain_strings(raw)
        parsed = yaml.load(raw, Loader=SkillFrontmatterLoader)
    except (
        yaml.YAMLError,
        ValueError,
        OverflowError,
        KeyError,
        IndexError,
        AttributeError,
        RecursionError,
    ) as exc:
        # Some PyYAML parser/constructor paths can raise built-in exceptions
        # after syntactically valid input reaches composition/construction.
        # Normalize them for every validator/catalog/installer caller instead
        # of leaking tracebacks. The preflight depth cap prevents ordinary deep
        # collection input from reaching Python's recursion limit in the first
        # place; RecursionError remains as a final defensive backstop.
        raise ValueError(f"Invalid YAML frontmatter: {exc}") from exc

    if parsed is None:
        metadata: dict[str, Any] = {}
    elif not isinstance(parsed, dict):
        raise ValueError("SKILL.md frontmatter must be a YAML mapping.")
    else:
        if any(not isinstance(key, str) for key in parsed):
            raise ValueError("SKILL.md frontmatter keys must be strings.")
        metadata = parsed
    return metadata, body


def discover_skills(repo_root: Path) -> list[Skill]:
    skills_root = repo_root / "skills"
    if not skills_root.is_dir():
        return []
    found: list[Skill] = []
    for skill_file in sorted(skills_root.glob("*/SKILL.md")):
        metadata, body = parse_frontmatter(skill_file.read_text(encoding="utf-8"))
        found.append(Skill(skill_file.parent, skill_file, metadata, body))
    return found


def _is_sensitive_filename(path: Path) -> bool:
    name = path.name.lower()
    if name == ".env" or (name.startswith(".env.") and name != ".env.example"):
        return True
    if name in {"id_rsa", "id_ed25519"}:
        return True
    if path.suffix.lower() in {".pem", ".p12", ".pfx"}:
        return True
    if path.suffix.lower() == ".json":
        credential_markers = (
            "credential",
            "service-account",
            "service_account",
            "client-secret",
            "client_secret",
            "firebase-adminsdk",
        )
        return any(marker in name for marker in credential_markers)
    return False


def validate_skill(skill: Skill) -> tuple[list[str], list[str]]:
    errors: list[str] = []
    warnings: list[str] = []
    md = skill.metadata
    slug = skill.root.name

    if "name" not in md:
        errors.append("missing required frontmatter field: name")
        name = ""
    else:
        raw_name = md["name"]
        if not isinstance(raw_name, str):
            errors.append("name must be a string")
            name = ""
        else:
            name = raw_name.strip()
            if not name:
                errors.append("missing required frontmatter field: name")
            elif not NAME_RE.fullmatch(name):
                errors.append("name must contain only lowercase letters, numbers, and hyphens")
            elif len(name) > 64:
                errors.append("name must be at most 64 characters")
            elif name != slug:
                errors.append(f"name '{name}' must match directory '{slug}'")

    if "description" not in md:
        errors.append("missing required frontmatter field: description")
    else:
        raw_description = md["description"]
        if not isinstance(raw_description, str):
            errors.append("description must be a string")
        else:
            description = raw_description.strip()
            if not description:
                errors.append("missing required frontmatter field: description")
            elif len(description) > 1024:
                errors.append("description must be at most 1024 characters")

    allowed = {"name", "description", "license", "compatibility", "metadata", "allowed-tools"}
    for field in sorted(set(md) - allowed):
        errors.append(f"unsupported frontmatter field: {field}")
    for field in ("license", "compatibility", "allowed-tools"):
        if field in md and not isinstance(md[field], str):
            errors.append(f"{field} must be a string")
    if isinstance(md.get("compatibility"), str) and not 1 <= len(md["compatibility"].strip()) <= 500:
        errors.append("compatibility must be 1..500 characters")
    info = md.get("metadata", {})
    if not isinstance(info, dict):
        errors.append("metadata must be a mapping of strings to strings")
        info = {}
    else:
        for key, value in info.items():
            if not isinstance(key, str) or not isinstance(value, str):
                errors.append(f"metadata field {key!r} must be a string")
    version = info.get("version")
    if not version:
        warnings.append("version is recommended for reproducibility")
    elif not isinstance(version, str) or not SEMVER_RE.fullmatch(version.strip()):
        errors.append("version should use SemVer 2.0.0, e.g. 1.0.0 or 1.0.0-alpha+build")
    author = info.get("author")
    if not isinstance(author, str) or not author.strip():
        warnings.append("author is recommended")
    # Legacy invalid values still receive clear diagnostics while the fields are rejected.
    tags = md.get("tags")
    if tags is not None and (not isinstance(tags, list) or any(not isinstance(tag,str) for tag in tags)):
        errors.append("tags must be a list of strings")
    if "category" in md and not isinstance(md["category"], str):
        errors.append("category must be a string")

    body_lines = skill.body.count("\n") + 1 if skill.body else 0
    if body_lines > 500:
        warnings.append(f"SKILL.md body has {body_lines} lines; move detail into references/scripts/templates")

    for path in skill.root.rglob("*"):
        if path.is_file() and _is_sensitive_filename(path):
            errors.append(f"sensitive-looking file must not be committed: {path.relative_to(skill.root)}")
    return errors, warnings


def repo_root_from(script_file: str) -> Path:
    return Path(script_file).resolve().parents[1]
