# AGENTS.md

These instructions apply to the entire repository.

## Purpose

`3ssiri-skills` is the public library for reusable 3ssiri-owned Agent Skills. Keep shared workflows here; keep production runtime code in the consuming application unless the code is genuinely part of the skill package.

## Before editing a skill

1. Read the target `SKILL.md` and directly referenced files.
2. Preserve portability across Agent Skills hosts unless the change is explicitly host-specific.
3. Do not copy a whole third-party skill or dataset into this repository without checking provenance and license requirements.
4. Never add credentials, tokens, cookies, private keys, real `.env` values, or production secrets.

## Required checks after changes

Run:

```bash
python scripts/validate_skills.py
python scripts/generate_catalog.py
python scripts/generate_catalog.py --check
python -m unittest discover -s tests -v
```

If a skill contract changes materially, bump its semantic version.

## New skills

Prefer:

```bash
python scripts/new_skill.py <name> --description "What it does and when to use it."
```

Keep `SKILL.md` concise and use `references/`, `scripts/`, `templates/`, and `assets/` for progressive disclosure.

## Project profiles

Profiles may tighten shared behavior for a consuming project, but must not silently weaken safety, factuality, licensing, accessibility, or authorization constraints.

## Catalog

`CATALOG.md` is generated. Do not edit it manually.
