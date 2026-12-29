# Compatibility

The repository targets the open `SKILL.md` Agent Skills convention. Each skill is a directory with YAML frontmatter in `SKILL.md` and optional `references/`, `scripts/`, `templates/`, or `assets/`.

## Compatibility policy

The canonical skill must remain model- and host-neutral. Host adapters may add metadata or installation instructions, but they must not become the only source of the workflow.

| Host | Supported path/pattern | Repository stance |
| --- | --- | --- |
| Cursor | `.agents/skills/`, `.cursor/skills/`, user equivalents; also reads Claude/Codex paths | First-class |
| Claude / Claude Code | Agent Skills `SKILL.md`; `~/.claude/skills/` or project `.claude/skills/` | First-class |
| Codex | Agent Skills; `~/.codex/skills/` or project `.codex/skills/` | First-class |
| Hermes Agent | `~/.hermes/skills/` plus GitHub taps/external skill directories | First-class |
| Other Agent Skills hosts | `.agents/skills/` or host-specific discovery path | Compatible when supported |

## Authoring intersection

To maximize portability:

- require only `name` and `description` for the cross-host contract;
- use lowercase hyphenated names and keep them <=64 characters;
- keep descriptions <=1024 characters;
- keep references one level from `SKILL.md` when practical;
- keep provider/model instructions in references or adapters, not in the shared semantic core;
- use forward-slash paths in documentation;
- keep deterministic scripts self-contained and explicit about dependencies.

Hermes has additional recommended metadata and style conventions. Add them only when they help Hermes without making the skill invalid elsewhere.

## Sources checked for this policy

- Cursor Agent Skills documentation: `https://cursor.com/docs/skills`
- Anthropic Skill authoring guidance: `https://docs.claude.com/`
- Hermes Skills System documentation in `NousResearch/hermes-agent`
- OpenAI Skills guidance and Agent Skills support

Host behavior evolves, so discovery paths should be re-verified before any breaking installer change.
