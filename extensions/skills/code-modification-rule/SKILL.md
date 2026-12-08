---
name: code-modification-rule
description: >-
  Adds dated modification annotations (`refactor`, `..versionadded::`, and `..versionchanged::`) to the header of a
  changed file, in the comment syntax of any programming language. Explicit-invoke only: it starts when the user invokes
  it by name (/code-modification-rule in Claude Code, $code-modification-rule in Codex, or a request that names the
  skill in another tool), never on its own and never as the default of another skill. Examples of asking for it: "add
  modification notes", "annotate the change", "add a versionadded note", "add a versionchanged note", "add a refactor
  note". Recommends the Better Comments extension only when the user works in VS Code or a fork of it and asks about it.
disable-model-invocation: true
---

<div align = "center">

# Code Modification Rule

</div>

<div align = "justify">

The skill records *what changed and when* directly in the header of a modified file, with three annotations in a
reST-inspired style. It is language-agnostic: an annotation uses the comment marker of the file's language, so the
same rule works for SQL, Python, JavaScript, and any other language. It is an **extension**, applied only when the
user explicitly invokes it; alongside a language skill, the language skill decides the header layout and the line
limits, and this skill only adds the annotation lines.

## Getting Started

  1. Run only when the user invoked the skill by name (`/code-modification-rule` in Claude Code,
     `$code-modification-rule` in Codex, or a request that names the skill in another tool). A tool that cannot enforce
     this still follows it. Never add an annotation on your own, and never as the default of another skill.
  2. Read the **entire** target file and its header. When a language skill is also in use, follow its header layout and
     line limits; otherwise use the defaults in **Working With Other Skills**.
  3. Pick the annotation for each change (see **Annotations**) and write it as the last lines of the header, above its
     closing line.
  4. Mention the Better Comments extension only when the user works in VS Code or a fork of it and asks how to
     highlight the annotations: recommend it once, and set it up only on request, with
     [references/better-comments.md](references/better-comments.md).

## Annotations

Use the below annotations as the last lines of the header (above the closing line), using the below template for the
use cases. Their style is reST-inspired: reStructuredText (Sphinx) writes `.. versionadded:: <version>`, with a space
after the two dots and a version number, while these annotations drop the space and take a date.

<div align = "center">

| Annotation | Use When | Example |
| :---: | --- | :---: |
| `refactor` | The code was restructured without changing what it does | `refactor 2026-10-29 Split the loader in two.` |
| `..versionadded::` | A new field, column, parameter, function, or option was added | `..versionadded:: 2026-10-29 Added is_active.` |
| `..versionchanged::` | An existing field or behaviour was changed | `..versionchanged:: 2026-10-29 Rounds to four places.` |

</div>

Every annotation follows the same template - `<comment-marker> <annotation> <YYYY-MM-DD> <short-description>`:

  * Write the annotation exactly as listed in the table.
  * Use the date of the change in ISO format (`YYYY-MM-DD`), today's date for a new change.
  * Keep the description to one short sentence that fits the line limit (the language skill's, or 120 columns).
  * Write one annotation per change, the newest last, and never edit or delete an earlier annotation.
  * When the file has no header, ask the user whether to add one (following the language skill, or as the comment block
    of **Working With Other Skills**) before annotating it.

## Comment Markers

Inside a header that is a block comment, start the annotation with the line-comment marker of the language; inside a
docstring header (Python) or the block comment of a language without a line-comment marker, write it bare at the start
of the line:

<div align = "center">

| Language Family | Marker | Annotation Line |
| :---: | :---: | :---: |
| SQL, Lua, Haskell | `--` | `-- ..versionadded:: <date> <description>` |
| C, C++, C#, Java, JavaScript, TypeScript, Go, Rust, Kotlin, Swift, PHP | `//` | `// ..versionadded:: <date> <description>` |
| Shell, R, Ruby, Perl, YAML, TOML, PowerShell | `#` | `# ..versionadded:: <date> <description>` |
| LaTeX, MATLAB, Erlang | `%` | `% ..versionadded:: <date> <description>` |
| Lisp, Clojure, INI, Assembly | `;` | `; ..versionadded:: <date> <description>` |
| Python (docstring header), HTML, XML, Markdown, CSS | none | `..versionadded:: <date> <description>` |

</div>

For example, in the header of a SQL file:

```sql
/*********************************************************************
<Description of the object, as the language skill requires.>

-- ..versionadded:: 2026-10-14 Vendor text, unit and active flags.
-- ..versionchanged:: 2026-10-29 Prices now keep four decimals.
*********************************************************************/
```

## Working With Other Skills

This skill starts no other skill or agent. When a skill that governs part of this output, such as its file format, is
also in use, that skill's rules win for that part: a language skill owns the header layout, its width, and the line
limits, and this skill only adds annotation lines inside them. Invoke the skill by name; in Claude Code,
`/code-modification-rule` must open the message, because a second command after it is passed on as text and never runs.
A language skill that applies to the changed file still runs alongside it.

When no language skill is active, use these defaults:

  * The header is the comment block at the top of the file, below any line that must come first, such as a shebang.
  * Every annotation line stays within 120 columns.

## Quick Checklist

  - [ ] Was the skill invoked by name, never applied by default or implicitly?
  - [ ] Is every annotation `refactor`, `..versionadded::`, or `..versionchanged::`, written exactly as listed?
  - [ ] Does every annotation carry an ISO date and one short description?
  - [ ] Are the annotations the last lines of the header, above its closing line, with the newest last?
  - [ ] Does every annotation use the comment marker of the language (or none in a docstring or block-only comment)?
  - [ ] Does every line respect the line limit of the language skill in use, or 120 columns without one?
  - [ ] Did I leave every earlier annotation untouched?
  - [ ] Did I mention Better Comments only when the user works in VS Code or a fork and asked, at most once, and never
    install it?

</div>
