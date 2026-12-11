<div align = "center">

# Tasks Checker Hook

[![Claude Code](https://img.shields.io/badge/Claude-%20Code-D97757?style=plastic&logo=anthropic)](https://code.claude.com/docs/en/hooks)
[![Git](https://img.shields.io/badge/Git-%20Client-F05032?style=plastic&logo=git)](https://git-scm.com)
[![POSIX sh](https://img.shields.io/badge/POSIX-%20sh-4EAA25?style=plastic&logo=gnubash)](https://pubs.opengroup.org/onlinepubs/9799919799/utilities/sh.html)

</div>

<div align = "justify">

A Claude Code `Stop` hook that keeps a Markdown task checklist honest. When Claude ends a turn in which files changed,
and the checklist still has open tasks but was not touched, the hook stops Claude once and asks it to tick every task
that the turn completed. A script cannot tell whether a task is done, so the hook does not try: Claude reads the
checklist and decides, and the hook makes sure it never forgets to look.

## Requirements

  * Claude Code, which runs the hook at the end of every turn.
  * A git client on the `PATH`, and the project in a git repository. Outside one, the hook does nothing.
  * A POSIX shell. Linux and macOS have one. On Windows, Claude Code runs hooks in Git Bash, which comes with Git for
    Windows.

## Install

  1. Copy [`tasks-checker.sh`](./tasks-checker.sh) to `.claude/hooks/tasks-checker.sh` in the project.
  2. Merge [`settings.json.template`](./settings.json.template) into `.claude/settings.json` to share the hook with the
     team, or into `.claude/settings.local.json` to keep it to yourself. When the file already has a `Stop` entry, add
     the hook to its list. The command runs the script only when it exists, so a clone without it is never blocked.
  3. Start a new Claude Code session, and run `/hooks` to see it under `Stop`.

## The Checklist

The hook reads the first file it finds of `$TASKS_CHECKER_FILE` and `docs/tasks/pending.md`, relative to the root of
the repository. Without one, it does nothing. An open task is any line that starts with `- [ ]` (`*` or `+` also count),
so any checklist works. This layout keeps the history readable:

```markdown
## 2026-11-30

  - [ ] [RED] **Add a retry to the fetch.** Done when the fetch test passes.
  - [x] [YELLOW] **Rename the CLI flag.** Done when the old flag warns. (done 2026-12-01)
```

Give each task the conditions that prove it done. Claude ticks a task only when every one of them holds, and adds the
date. A priority marker such as `[RED]` is optional; the hook ignores it.

## How It Works

On every `Stop` event, the hook hashes the work outside the checklist (the commit at `HEAD`, the staged and unstaged
changes, and the untracked files with their content) and the checklist itself, and compares both with the last check:

<div align = "center">

| Since The Last Check | Result |
| :---: | --- |
| Nothing changed | Claude stops |
| Files changed, and the checklist changed too | Claude stops: it already worked on the checklist |
| Files changed, the checklist did not, and it has open tasks | The hook asks Claude to tick the tasks it completed |
| Files changed, and the checklist has no open task | Claude stops |
| Claude is already continuing because of a stop hook | Claude stops, and the state counts as checked |

</div>

The fingerprint of the last check lives in the git directory, in the file `tasks-checker`, so it is never committed and
each clone keeps its own. The first run in a clone only records it. The hook asks at most once for the same state, so it
never loops.

## Options

<div align = "center">

| Variable | Default | Description |
| :---: | :---: | --- |
| `TASKS_CHECKER_FILE` | none | The checklist, relative to the repository root, tried before `docs/tasks/pending.md` |
| `TASKS_CHECKER_SKIP` | none | An extended regular expression; an open task whose line matches it does not count |

</div>

Set a variable in the hook command, before the script runs. This one reads `TODO.md` and skips the tasks that wait for
someone else:

```json
"command": "f=\"${CLAUDE_PROJECT_DIR}/.claude/hooks/tasks-checker.sh\"; [ ! -f \"$f\" ] || TASKS_CHECKER_FILE=TODO.md TASKS_CHECKER_SKIP='Waiting for' sh \"$f\""
```

## Exit Codes

<div align = "center">

| Code | Meaning |
| :---: | --- |
| `0` | Nothing to check. Errors end here too, so the hook never keeps Claude from stopping because of itself. |
| `2` | Claude should check the tasks; the message for Claude is on stderr |

</div>

## Limits

  * Editing the checklist in a turn counts as having looked at it. A turn that adds a task and completes another one is
    not checked.
  * Work done before the first run is part of the baseline, and is never checked.
  * Every untracked file is hashed at each stop, in one call to git. A large folder that git does not ignore slows the
    hook down.
  * Run by hand from a terminal, the hook reads no event, so it behaves as on a normal stop.
  * The hook runs in Claude Code only. Other assistants follow the checklist only when their instructions say so.

## Tests

The tests need git and nothing else. They run the hook against throwaway repositories in a temporary folder, with a git
identity of their own.

```shell
$ cd "extensions/hooks/Tasks Checker (Claude Code Hook)"
$ sh tests/test.sh
```

</div>
