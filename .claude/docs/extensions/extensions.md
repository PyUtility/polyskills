<div align = "center">

# Extension Library

</div>

<div align = "justify">

`extensions/` holds everything the repository ships to coding assistants: skills, agents, commands, and hooks. Nothing
here is built. The files are Markdown, templates, and a few scripts, read by Claude Code, by Codex, and by the
`polyskills` CLI that installs them one folder at a time.

## Members

<div align = "center">

| Document | Code | Read When |
| :---: | :---: | --- |
| `extensions/skills.md` | `extensions/skills/` | Adding, changing, or registering a skill |
| `extensions/agents.md` | `extensions/agents/` | Changing the Python or SQL agent suites |
| `extensions/commands.md` | `extensions/commands/` | Changing a command, or adding one |
| `extensions/hooks.md` | `extensions/hooks/` | Changing a hook, or adding one |
| `extensions/layout.md` | Several | Changing a path or a sentence that several extensions share |

</div>

## Shared Conventions

  * Each extension is a folder named after it, and `polyskills manager --name <folder>` installs exactly that folder.
    A folder therefore holds everything its extension needs, links nothing outside itself, and starts no other
    extension. Shared paths and sentences are copied from `extensions/layout.md`, never read across folders.
  * Skills, agents, and commands work in any coding assistant that reads Agent Skills. Hooks may be tied to one tool.
  * Markdown follows the `markdown-format` skill. A `SKILL.md` or an agent file opens with YAML frontmatter, then the
    `center` and `justify` div wrappers, uses no emoji in its headings, and ends with a Quick Checklist.
  * Templates carry the suffix `.template` and live in `resources/`. Long guidance lives in `references/`, or in
    `reference/` in older skills, and is read only when a step needs it. The rules of a flag or parameter that changes
    what an extension does, such as `--full-suite` or `--clean-tasks`, live in `rules/` and are read only when the user
    gives it, or when the skill selects that mode itself, as `humanize-text` does with `rules/general.md` for an email.
  * A template is named after the file it becomes, with `.template` at the end and a leading dot kept, such as
    `.gitignore.template`. The owner asked for this on 2026-12-26.
  * An extension with a script may hold its tests in `tests/`, as the hooks and `/code-environment-setup` do. The tests
    build their fixtures at run time.
  * Each kind has a `README.md` index with one Shields.io badge per extension, and the root `README.md` has a count
    badge per kind: `HOOKS`, `SKILLS`, `AGENTS`, and `COMMANDS`. Adding, renaming, or removing an extension updates
    both in the same change.
  * The plugins ship the whole folder; `release.md` covers the manifests.
  * claude.ai refuses the Claude Code keys `argument-hint` and `disable-model-invocation`. Keep them in the source:
    `polyskills export <folder>` converts a copy (see `polyskills.md`), and a test exports every skill and command.

</div>
