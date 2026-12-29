# Installation

Clone the public repository, then install selected skills. Do not copy credentials into the repository.

## Portable default

The most portable project-level location is `.agents/skills/`.

```bash
python scripts/install_skill.py visual-director \
  --target agents \
  --scope project \
  --project-dir /path/to/project
```

For a user-level installation:

```bash
python scripts/install_skill.py visual-director --target agents
```

## Presets

```bash
python scripts/install_skill.py visual-director --target cursor
python scripts/install_skill.py visual-director --target claude
python scripts/install_skill.py visual-director --target codex
python scripts/install_skill.py visual-director --target hermes
```

User-level preset roots:

| Target | Root |
| --- | --- |
| Agent Skills portable | `~/.agents/skills/` |
| Cursor | `~/.cursor/skills/` |
| Claude | `~/.claude/skills/` |
| Codex | `~/.codex/skills/` |
| Hermes | `~/.hermes/skills/` |

Project-level presets are supported for Agent Skills, Cursor, Claude, and Codex. For Hermes, use the user-level location, a Hermes tap, external skill directory configuration, or an explicit `--dest`.

## Copy vs link

Default installation copies the whole skill directory, including references, scripts, templates, and assets.

During local development you can link instead:

```bash
python scripts/install_skill.py visual-director \
  --target agents \
  --scope project \
  --link
```

Use `--force` to replace an existing installation.

## Hermes tap

Hermes supports GitHub skill taps whose default path is `skills/`. For a private repository, authenticate GitHub access with an appropriate `GITHUB_TOKEN`.

```bash
hermes skills tap add 3ssiri/assiri-skills
hermes skills search visual-director
hermes skills install 3ssiri/assiri-skills/visual-director
```

This managed route is preferable when you want Hermes to retain installation provenance and support update checks.

## Custom destination

```bash
python scripts/install_skill.py visual-director --dest /custom/skills/root
```

The installer never writes secrets and does not modify agent configuration files.
