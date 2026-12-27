<div align = "center">

# Shared Layout Contract

</div>

<div align = "justify">

Several extensions read or write the same repository paths: `make-adr`, `/vendor-agnostic`, `extend-init`,
`python-code-format`, `noadmin-auto-mode`, `/code-environment-setup`, and the Tasks Checker hook. `humanize-text` and
`/vendor-agnostic` share the headings of two templates. Each one must work when it is installed alone, so none of them
reads another's files. They stay in sync by copying the same rows, sentences, and headings, word for word, from this
page. `polyskills/tests/test_extensions.py` compares the copies, so change a row here first, then in every file it
lists. This page ships with no extension.

## Paths

<div align = "center">

| Path | Used By | How It Is Found |
| :---: | :---: | --- |
| Decisions directory | `make-adr`, `/vendor-agnostic` (with `check.sh`), `extend-init` | The **Decisions Directory** sentence below |
| `docs/tasks/{pending,gaps,risks,deferred,README}.md` | `/vendor-agnostic` | Fixed by its target layout |
| `docs/tasks/pending.md` | Tasks Checker | Its default; `$TASKS_CHECKER_FILE` overrides it |
| `<docs>/gaps.md` | `extend-init` | Its own docs root (`docs=`), a layout that rivals `/vendor-agnostic` |
| Router file | `make-adr`, `/vendor-agnostic`, `extend-init` | The **Recording A Setting** sentence below; `extend-init` routes from `CLAUDE.md` by design |
| Coding assistant folders | `python-code-format` (`.flake8`, `mypy.ini`), `noadmin-auto-mode` (deny rules) | The **Coding Assistant Folders** list below |
| `.flake8`, `mypy.ini` | `python-code-format`, `/code-environment-setup` | At the root. Whichever runs first writes the file, and the other keeps it |
| `.gitattributes`, `.editorconfig` | `/code-environment-setup` writes them; the format skills and `/vendor-agnostic` follow them | At the root |
| `plans/` | `noadmin-auto-mode` | Its default, unless the user or the project names another |

</div>

## Mirrored Sentences

Each sentence stands word for word in every file listed under it; only the line breaks may differ.

### Decisions Directory

```text
The decisions directory is, in this order: the one the user names; the one recorded in the repository, as a line or routing row in `AGENTS.md`, else in `CLAUDE.md`, `GEMINI.md`, or `.github/copilot-instructions.md`, or as a path in an `.adr-dir` file at the root; one that already holds decision records; else `docs/decisions/`.
```

Mirrored in:

  * `extensions/skills/make-adr/SKILL.md`
  * `extensions/commands/vendor-agnostic/references/migration.md`
  * `extensions/skills/extend-init/SKILL.md`

### Recording A Setting

```text
Record it in `AGENTS.md` when that file exists, because every assistant reads it; otherwise in each of `CLAUDE.md`, `GEMINI.md`, and `.github/copilot-instructions.md` that exists.
```

Mirrored in:

  * `extensions/skills/make-adr/SKILL.md`

### Indentation

```text
Indent with what `.editorconfig` sets for the file, or with the default of this skill without one, and never write a tab unless `.editorconfig` asks for it.
```

Mirrored in:

  * `extensions/skills/python-code-format/SKILL.md`
  * `extensions/skills/sql-code-format/reference/general.md`
  * `extensions/skills/dbml-code-format/SKILL.md`

## Shared Headings

`humanize-text` and `/vendor-agnostic` each keep a template for `ARCHITECTURE.md` and one for `PRODUCT.md`, so that
these pages look alike in every repository, whichever of the two wrote them. The copies differ in their links and in
their instructions, and share the headings below, in this order. Neither extension names the other.

### ARCHITECTURE.md

Copies: `extensions/skills/humanize-text/resources/ARCHITECTURE.md.template` and
`extensions/commands/vendor-agnostic/resources/docs/ARCHITECTURE.md.template`.

  1. `## What To Read Before You Change Something`
  2. `## System Overview`
  3. `## Tech Stack`
  4. `## Components`
  5. `### {Component}`
  6. `## Data Flow`
  7. `## Boundaries`
  8. `## Cross-Cutting Concerns`
  9. `## Build And Deploy`
  10. `### Preconditions`, only in `/vendor-agnostic`
  11. `## Quality Gates`
  12. `## Versioning`
  13. `## Extending The System`

### PRODUCT.md

Copies: `extensions/skills/humanize-text/resources/PRODUCT.md.template` and
`extensions/commands/vendor-agnostic/resources/docs/PRODUCT.md.template`.

  1. `## Domain Terms`
  2. `## Users And Flows`
  3. `### {User Or Flow}`
  4. `## Requirements`
  5. `### {Product Or Area}`
  6. `## Business Rules`
  7. `## Product Principles`
  8. `## Where A Feature Belongs`
  9. `## Out Of Scope`

## Coding Assistant Folders

The folders a coding assistant keeps in a repository, which hold no package code: `.agents/`, `.claude/`, `.codex/`,
`.cursor/`, `.gemini/`, and `.opencode/`. Both `python-code-format` templates exclude every one of them. GitHub
Copilot keeps its files under `.github/`, which the templates exclude anyway.

## Changing The Contract

  1. Change the row, the sentence, or the heading on this page.
  2. Copy it, word for word, into every file it lists.
  3. Run `python -m unittest polyskills.tests.test_extensions`.

</div>
