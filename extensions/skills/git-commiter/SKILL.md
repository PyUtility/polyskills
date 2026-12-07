---
name: git-commiter
description: >-
  Governs every git commit message produced in this repository. Always invoked. Every commit subject **must** start with
  one or more emoji glyphs (e.g. `✨`, `🐛`, `🛠️`, `💣`, `📝`, `🧪`, `🤖`, `📜`, `⭐️`, `🚧`, `💡`) followed by an optional
  Conventional Commit type/scope and a concise imperative summary. Use this skill whenever the user asks to "create a
  commit", "commit the changes", "stage and commit", "write a commit message", "amend the commit", or any other request
  that produces a git commit. The skill encodes the exact emoji vocabulary, subject grammar, free-form body structure (a
  short paragraph followed by `-` bullet points), per-file commit policy, and a per-model `Co-authored-by` trailer
  chosen from the model that actually authored the change.
always_load: true
---

<div align = "center">

# Git Commiter

</div>

<div align = "justify">

This skill governs **every** git commit produced in this repository. The project enforces an emoji-prefixed subject line
on all commits, a structured commit body, and a per-file commit policy when several unrelated files change together.
Read the **entire** skill before staging or committing, even for a single-line change. Never invent emoji or commit
grammar that is not documented here.

## Getting Started

  1. Run `git status --short` to enumerate the working-tree changes - never commit blindly.
  2. Run `git diff --stat` (and `git diff <file>` for each file) to understand what actually changed.
  3. Decide the **commit topology**: one focused commit, or one commit per logically independent file.
  4. Pick the correct **emoji + Conventional Commit type** for each commit (see the vocabulary table below).
  5. Write the message to the file that `git rev-parse --git-path COMMIT_MSG.txt` names and commit with
     `git commit -F <file>` to avoid shell-quoting issues.
  6. Append a `Co-authored-by` trailer that matches the **model used** to author the change (see the Co-author Trailer
     table); never default to Copilot. Omit the trailer entirely if no AI assistant co-authored the commit.

Never skip reading this skill, even for a one-line change.

## Subject Line Grammar

The commit subject is a **single line ≤ 72 characters** built from three parts in this exact order:

```text
<emoji>[<emoji>...] <type>(<scope>): <imperative summary>
```

  * **`<emoji>`** *(mandatory)* - one or more glyphs from the vocabulary table. Multiple glyphs are concatenated with no
    separator (e.g. `✨🤖`, `🛠️🚧`, `🐛🛠️`).
  * **`<type>(<scope>)`** *(recommended)* - Conventional Commit type (`feat`, `fix`, `refactor`, `docs`, `test`,
    `chore`, `ci`, `build`, `perf`, `style`) and an optional parenthesised scope (`tests`, `agents`, `skills`, `cli`,
    `remote`).
  * **`<imperative summary>`** *(mandatory)* - lowercase, imperative mood ("add", "fix", "remove" - not "added",
    "fixes"). No trailing period.

Subject must be on **line 1**, followed by **one blank line**, followed by the optional body. Never put the body on
line 2.

## Emoji Vocabulary

Use **only** the glyphs in this table. They mirror the existing repository history and must not be substituted with
similar Unicode lookalikes.

<div align = "center">

| Emoji | Meaning | Use When | Conventional Type |
| :---: | --- | --- | :---: |
| ✨ | New feature / capability added | Introducing a new module, class, public API, skill, agent, badge | `feat` |
| 🐛 | Bug fix | Fixing incorrect behaviour reproducible by a test or report | `fix` |
| 🛠️ | Refactor / non-bug technical fix | Renames, signature tweaks, internal cleanups, parameter additions | `refactor` |
| 💣 | Breaking refactor / removal | Deleting code, breaking API changes, extracting/promoting helpers | `refactor` |
| 📝 | Documentation change | README/SKILL/AGENT/CHANGELOG updates, docstring-only patches | `docs` |
| 📜 | Long-form documentation note | Adding a new README, design notes, or extensive prose | `docs` |
| 🧪 | Test addition or change | New unittest cases, fixtures, CI matrix updates that ship tests | `test` |
| 🤖 | CI / automation / workflow | `.github/workflows/*.yml`, `.flake8`, lint/build/release config | `ci` / `build` |
| ⭐️ | Badge or visual marker added | Skills README badge, README highlights | `docs` |
| 🚧 | Work-in-progress marker | Pair with another emoji to signal a placeholder or incomplete work | any |
| 💡 | Idea / proposal / new skill body | New skill content (commonly paired with ✨) | `feat` |

</div>

Pair emoji freely when both apply: `✨🤖` (new agent file is an automation asset), `🐛🛠️` (a bugfix that is also a
refactor), `✨🚧` (new but incomplete scaffold), `💣🚧` (refactor still in flight). Always put the **primary** intent emoji
first.

## Commit Body Template

Whenever the diff is more than a trivial typo, write a free-form body: open with **one short paragraph** describing the
motivation and the gist of the change, then list the concrete details as **bullet points prefixed with `-`**. Do not use
labelled sections - there are no `Why` / `What` / `Style` / `Verification` headings. Fold any style conventions applied
and verification results into the paragraph or the bullets. Keep lines wrapped to ~72 columns.

```text
<emoji> <type>(<scope>): <imperative summary>

One short paragraph stating the motivation and the gist of the change -
what was missing, broken, or sub-optimal, and how this commit resolves
it. Mention applied style conventions and verification inline rather
than in separate labelled sections.

- One bullet per file or per logical unit of change.
- Reference symbols / line numbers when useful (`_extract()`, `base.py`).
- Note project-style conventions applied (PEP-8, reST docstrings).
- Record the verification command and result, e.g.
  `python -m unittest discover -v -s polyskills/tests -t .` -> 18 tests, OK.

Co-authored-by: <Name> <email>
```

## Co-author Trailer

Append a single `Co-authored-by` trailer chosen from the **model that actually authored the change** - never hard-code
Copilot as the default. If a human wrote the commit unaided, omit the trailer entirely. Pick the matching line from the
table below.

<div align = "center">

| Model / Assistant Used | Co-author Trailer to Append |
| :---: | :---: |
| GitHub Copilot | `Co-authored-by: Copilot <223556219+Copilot@users.noreply.github.com>` |
| Claude (Anthropic) | `Co-authored-by: Claude <noreply@anthropic.com>` |
| Human author only | *(no trailer)* |

</div>

When Claude authored the change you may name the exact model in the trailer, e.g.
`Co-authored-by: Claude Opus 4.8 (1M context) <noreply@anthropic.com>`. Use exactly one trailer line and never mix
assistants in a single commit.

## Per-File Commit Policy

When the working tree contains **multiple unrelated changes**, split them into separate commits - one per logically
independent file or feature. Stage explicitly with `git add <file>`; never use `git add -A` or `git add .` for a
multi-file change. The reviewer must be able to revert any one commit without collateral damage.

Group changes into a single commit only when they form **one atomic unit** (e.g. a test file plus the fixture it depends
on, or a feature plus the docs that describe it).

## Working-Tree Analysis Workflow

Before writing any commit message, follow this exact sequence:

  1. **Inspect status** - `git status --short` to list `M`, `A`, `D`, `??` entries. If empty, stop and report
     "nothing to commit".
  2. **Inspect diffs** - `git diff` for unstaged, `git diff --staged` for staged, `git diff --stat` for a summary.
  3. **Classify each change** - assign a Conventional Commit type and an emoji from the table.
  4. **Choose topology** - one commit or several? Use the per-file policy above.
  5. **Draft messages** - subject + structured body for each commit.
  6. **Verify** - run the project's tests / linters before committing if the change touches code.
  7. **Commit** - via `git commit -F <file>` with the file `git rev-parse --git-path COMMIT_MSG.txt` names, then delete
     the file.
  8. **Confirm** - `git log --oneline -5` to verify the new commit(s) landed correctly.

## Commit Execution Recipe

Because Windows shells (PowerShell, cmd) mangle multi-line strings and emoji glyphs, **always** write the commit message
to a temporary file and pass it via `-F`. Never use `git commit -m "..."` for non-trivial messages. Put the file at the
path that `git rev-parse --git-path COMMIT_MSG.txt` prints, never at a path built from `.git/` by hand: in a linked
worktree or a submodule, `.git` is a file, not a folder. Use the one name `COMMIT_MSG.txt` for every commit, and delete
the file after each one.

```python
# canonical Python recipe used throughout this repository
import os
import subprocess

repo = "<absolute-path-to-repo>"

# --git-path prints a path relative to cwd, or an absolute one in a
# linked worktree or a submodule; os.path.join() keeps that unchanged
msg_path = os.path.join(repo, subprocess.run(
    ["git", "rev-parse", "--git-path", "COMMIT_MSG.txt"],
    cwd = repo, check = True, capture_output = True, text = True
).stdout.strip())

# choose the Co-authored-by trailer from the model used (see the
# table); do not hard-code Copilot. Use Claude's trailer when Claude
# authored it.
with open(msg_path, "w", encoding = "utf-8") as f:
    f.write("""✨ feat(scope): one-line imperative summary

One short paragraph stating the motivation and the gist of the change,
with applied style conventions and verification mentioned inline.

- concrete change, one bullet per file or logical unit
- reference symbols / line numbers when useful (`_extract()`)
- verification: `python -m unittest discover -v -s polyskills/tests`
  -> OK

Co-authored-by: Claude <noreply@anthropic.com>
""")

subprocess.run(
    ["git", "add", "<file-1>", "<file-2>"], cwd = repo, check = True
)
subprocess.run(
    ["git", "commit", "-F", msg_path], cwd = repo, check = True
)
os.remove(msg_path)
```

## Reference Examples

The project's existing history is the canonical reference. The commits below are exemplary - copy their shape, never
their content verbatim.

```text
🧪 test(tests): add cross-platform skill installation tests
💣 refactor(tests): promote _extract() to base + add USER_SKILL_ROOT/SKILL_FILENAME
📝 docs(skills): add markdown-format badge to skills README
✨💡 feat(skills): add markdown-format skill
✨🤖 feat(agents): add python-code-reviewer agent
🤖 added .github/workflows/publish.yml create PyPI release
🐛 bugfix: format string requires pagination; updated docstring
✨🚧 initialize polyskills/error/... and polyskills/extensions/... module
```

## Hard Don'ts

  * Never commit without an emoji prefix - this is **mandatory** in every commit on every branch.
  * Never use `git add -A` / `git add .` when several unrelated files are dirty.
  * Never use `git commit -m` for a multi-line / structured body on Windows.
  * Never paste emoji from a thesaurus - use **only** the glyphs in the vocabulary table.
  * Never hard-code `Co-authored-by: Copilot` as the default - the trailer **must** match the model that authored the
    change, and is omitted entirely when no AI assistant was involved.
  * Never write past-tense or third-person subjects ("added", "fixes") - always imperative ("add", "fix").
  * Never include a trailing period on the subject line.
  * Never exceed 72 characters on the subject; wrap body at ~72.

## Quick Checklist

Before invoking `git commit`, tick every box:

  - [ ] `git status --short` was inspected.
  - [ ] `git diff` (or `--staged`) was reviewed file-by-file.
  - [ ] Subject starts with one or more emoji from the vocabulary table.
  - [ ] Subject uses lowercase imperative mood, no trailing period, ≤ 72 chars.
  - [ ] Conventional Commit `type(scope)` is correct for the change.
  - [ ] Body is a short paragraph followed by `-` bullets (for non-trivial diffs) - no `Why` / `What` / `Style` /
    `Verification` sections.
  - [ ] `Co-authored-by` trailer matches the model used (not defaulted to Copilot), or is omitted if no AI assistant.
  - [ ] Multi-file commits respect the per-file policy.
  - [ ] Tests / linters were run when the change touches code.
  - [ ] Commit was created via `git commit -F` with the file `git rev-parse --git-path COMMIT_MSG.txt` names, not `-m`.
  - [ ] `git log --oneline -1` was inspected after committing.

</div>
