<div align = "center">

# Assistant Files

</div>

<div align = "justify">

A file counts when a coding assistant loads it as instructions: one in the table, any `SKILL.md`, any file beside a
`SKILL.md`, and any file that one of these imports with `@path`. Resolve a symlink before you decide. A page that such a
file only points to, such as one in `.claude/docs/`, is an ordinary document.

<div align = "center">

| Tool | Files And Folders |
| :---: | --- |
| Several tools | `AGENTS.md` at any depth, `.agents/skills/` |
| Claude Code | `CLAUDE.md`, `CLAUDE.local.md`, `.claude/rules/`, `.claude/skills/`, `.claude/commands/`, `.claude/agents/`, the same under `~/.claude/`, and its memory files |
| Codex | `AGENTS.override.md`, `~/.codex/AGENTS.md`, and the names in `project_doc_fallback_filenames` |
| Cursor | `.cursor/rules/`, `.cursor/skills/`, `.cursorrules` |
| Windsurf, Devin | `.windsurf/`, `.windsurfrules`, `.devin/`, `AGENT.md`, `AGENTS.local.md` |
| Gemini CLI | `GEMINI.md`, `.gemini/skills/`, `.gemini/commands/`, and the names in `context.fileName` |
| GitHub Copilot | `.github/copilot-instructions.md`, `.github/instructions/`, `.github/prompts/`, `.github/agents/`, `.github/skills/` |
| Antigravity | `.agents/rules/`, `.agent/rules/`, `.agents/AGENTS.md`, `.agents/GEMINI.md` |

</div>

Change nothing, and ask:

> `<path>` is read by coding assistants as instructions. Rewriting it for people can remove rules they rely on, so I
> have not changed it. How should I format it?
>
> 1. Write a separate developer document at `<proposed path>` and leave this file as it is (recommended).
> 2. Tighten the wording in place, and keep every instruction, heading, and its order.
> 3. Rewrite this file for developers anyway.
> 4. Leave it.

Pasted text of such a file is rewritten, because nothing can be overwritten, with the line: "This reads like an
assistant file. Do not paste this version over the original."

</div>
