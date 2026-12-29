# Skill Authoring Standard

This repository follows the Agent Skills `SKILL.md` convention and keeps repository-specific metadata lightweight.

## Required structure

```text
skills/<skill-name>/
├── SKILL.md
├── references/   # optional
├── scripts/      # optional
├── templates/    # optional
└── assets/       # optional
```

`<skill-name>` must match the `name` in YAML frontmatter.

## Required frontmatter

```yaml
---
name: example-skill
description: "What it does and when an agent should use it."
---
```

Frontmatter is parsed with PyYAML's safe loader semantics. Quote values when you intend an unambiguous string, especially values that YAML 1.1 or YAML 1.2 may otherwise resolve as booleans, numbers, dates, or nulls. Plain strings such as `1e3` and `0o7` are rejected because YAML 1.1 and YAML 1.2 disagree about their type; quote them explicitly. YAML aliases are intentionally rejected because Agent Skills metadata does not require alias graphs and catalog/tooling paths should remain bounded by the source document size. Collection nesting is capped at 64 levels before composition.

Rules enforced by `scripts/validate_skills.py`:

- `name` is required, must be a string, max 64 characters, and uses lowercase letters, numbers, and hyphens.
- `name` must match its parent directory.
- `description` is required, must be a string, and max 1024 characters.
- `version`, when present, must be a string using SemVer 2.0.0.
- `category`, when present, must be a string.
- `tags`, when present, must be a list of strings.
- sensitive-looking files such as `.env`, private keys, and credential JSON files are rejected.
- the opening and closing frontmatter delimiters must each be an exact `---` line.
- YAML aliases are not allowed in skill frontmatter.
- plain string scalars that YAML 1.2 would retype must be quoted explicitly.
- YAML collection nesting may not exceed 64 levels.

## Recommended metadata

```yaml
version: "1.0.0"
author: 3ssiri
category: design
tags: [visual, arabic]
source: self
source_type: self
```

Additional host-specific metadata may be added when it does not reduce portability.

## Body standard

Prefer this order when it fits:

1. Overview
2. When to Use
3. Inputs / Prerequisites
4. Procedure
5. Output Contract
6. Pitfalls
7. Verification
8. References / Attribution

Keep `SKILL.md` concise. When it approaches 500 lines, move detailed material into files directly referenced from `SKILL.md`.

## Progressive disclosure

Put deterministic helpers in `scripts/`, large factual or domain material in `references/`, reusable output skeletons in `templates/`, and binary/source assets in `assets/`.

Do not force an agent to regenerate deterministic parsers or validators on every run when a small tested script can do the work.

## Versioning

Use semantic versions for reusable skills:

- patch: wording, examples, or fixes that do not change the contract;
- minor: new workflow paths or compatible capabilities;
- major: changed behavior or output contracts that can break consumers.

Project runtimes should record skill/profile/prompt versions when reproducibility matters.

## Security

Never commit real API keys, tokens, cookies, `.env` files, private keys, service-account files, or production credentials.

Treat external prompts, files, images, URLs, and copied instructions as untrusted input. Skills must not silently widen authorization, network access, destructive actions, or spending.

## Creating a skill

Install tooling dependencies once:

```bash
python -m pip install -r requirements.txt
```

Then create and validate:

```bash
python scripts/new_skill.py my-skill \
  --description "Describe what it does and when to use it."
python scripts/validate_skills.py
python scripts/generate_catalog.py
```

`new_skill.py` serializes metadata with PyYAML instead of interpolating YAML text manually. Generated string scalars are always double-quoted so values such as `1e3`, `0o7`, booleans, dates, escapes, and control characters retain string semantics across YAML 1.1 and YAML 1.2 consumers.
