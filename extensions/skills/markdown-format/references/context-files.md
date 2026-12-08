<div align = "center">

# Context File Exception

</div>

<div align = "justify">

This reference backs the `markdown-format` skill. Read it before creating or editing a context file.

## Why They Differ

`CLAUDE.md` (and `CLAUDE.local.md`), `AGENTS.md`, `GEMINI.md`, and `.github/copilot-instructions.md` are not pages for
people to read. Coding assistants load them into the model context as instructions at the start of every session: Claude
Code, for example, loads every `CLAUDE.md` from the working directory up to the root, plus one in a subdirectory when
Claude works on files there (see the [Claude Code memory docs](https://code.claude.com/docs/en/memory)). Decoration in
these files costs context on every request, and some syntax has a special meaning, so this skill governs them only in
part.

## Rules

When creating or editing one of them:

  * Do **not** add the `center` and `justify` div wrappers, badges, or emoji heading prefixes. Claude Code strips only
    block-level HTML comments (`<!-- ... -->`) before loading; any other HTML reaches the model as raw text. An existing
    `AGENTS.md` that uses the wrappers keeps them until the user asks to restructure it.
  * Do **not** add YAML frontmatter. It has no meaning in these files - in Claude Code, only `.claude/rules/*.md` files
    read frontmatter, and only the `paths:` field.
  * Any `@path` outside a code span or fenced code block is parsed as an import of that file, in `CLAUDE.md`, in an
    `AGENTS.md` it imports, and in other vendors' files as well. Keep real imports outside code, and wrap every other
    literal `@` (an @-handle, a decorator) in backticks.
  * Keep the file short and specific - the official guidance is under 200 lines, using plain headings and bullet lists.
    An entry point that only hands over to `AGENTS.md` stays under 15 lines.
  * Claude Code edits the file itself (`/init`, or a request to remember something), so keep a flat layout that new
    content can be appended to.
  * The remaining universal rules still apply: ATX headings in Title Case, `  * ` lists, fenced code blocks with a
    language, inline links, no em or en dash, and the 120-character line limit.

</div>
