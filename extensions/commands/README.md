<div align = "center">

# AI Commands Extensions

[![Code Environment Setup](https://img.shields.io/badge/Code%20Environment-%20Setup-FAB040?style=plastic&logo=editorconfig&logoColor=black)](code-environment-setup/SKILL.md)
[![Park And Replay](https://img.shields.io/badge/Park%20And-%20Replay-F05032?style=plastic&logo=git)](park-and-replay/SKILL.md)
[![Vendor Agnostic](https://img.shields.io/badge/Vendor-%20Agnostic-2E7D32?style=plastic)](vendor-agnostic/SKILL.md)

</div>

<div align = "justify">

A command is a task the user starts by name, such as `/vendor-agnostic`. Unlike a skill it never starts on its own: it
does one large job when it is called, and nothing otherwise. Each command is a folder with a `SKILL.md`, because a
command with templates and references has to find them: Claude Code gives a skill folder its own path, and gives none to
a single command file.

## Available Commands

<div align = "center">

| Command | Arguments | Purpose |
| :---: | :---: | --- |
| [`/code-environment-setup`](code-environment-setup/SKILL.md) | `[check\|machine] [languages=...] [hooks=pre-commit\|prek] [with=...]` | Sets up a new or existing repository once, so that line endings, tabs, and trailing whitespace stay the same in every editor and on every system. It writes `.gitattributes`, `.editorconfig`, `.gitignore`, a commit hook, a CI check, and more, only for the languages in use, then repairs existing files without changing code. Each step waits for your yes. |
| [`/park-and-replay`](park-and-replay/SKILL.md) | `[--revalidate-on-done] [--show-commit]` | Parks a large uncommitted change in a stash on a branch of its own, groups it by purpose, and replays the groups one at a time: each approved group becomes a commit, and the branch is merged into `master`, or the branch you name, after you confirm. With each group it names the parked changes still to come in the same files. |
| [`/vendor-agnostic`](vendor-agnostic/SKILL.md) | `[vendor ...] [links=pointer\|symlink] [--clean-tasks] [--work-order]` | Moves a repository to one shared layer (`AGENTS.md`, `.agents/`, `docs/`) with thin entry points for Claude Code, Gemini CLI and Antigravity, and GitHub Copilot. Its flags tidy the checklists of `docs/tasks/` or order their open work. |

</div>

## Installing a Command

Install the folder where your tool looks for **skills**, under its own name:

```shell
$ polyskills manager https://github.com/PyUtility/polyskills \
      --source ./extensions/commands \
      --name vendor-agnostic \
      --destination ~/.claude/skills/vendor-agnostic \
      skills
```

  * Codex, Cursor, OpenCode, Gemini CLI, and GitHub Copilot read skills from `.agents/skills/` in a project, so
    `--destination ./.agents/skills/vendor-agnostic` serves them.
  * The Claude Code plugin of this repository carries the commands as `/llm-essentials:<command>`.
  * Do not copy the folder into `~/.claude/commands/`. There, Claude Code turns every `.md` file of the references into
    a command of its own, and the command cannot find its templates.

## Adding a Command

  1. Create `<command>/SKILL.md`, with `disable-model-invocation: true` and an `argument-hint` in the frontmatter, so
     that only the user starts it. Add `agents/openai.yaml` with `allow_implicit_invocation: false` for Codex.
  2. Put templates into `resources/` with the suffix `.template`, references into `references/`, and scripts into
     `scripts/`.
  3. Add a badge and a table row for the command to this file, and update the `COMMANDS` count badge of the root
     `README.md`.

The plugin manifest loads this folder through its `skills` key and sets `commands` to an empty list. Without the empty
list, Claude Code scans the folder for single command files, and this `README.md` would become a command as well.

</div>
