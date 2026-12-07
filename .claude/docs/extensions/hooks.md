<div align = "center">

# Hooks

</div>

<div align = "justify">

`extensions/hooks/<Tool> (<Kind of Tool>)/` holds one hook per folder. There are two, and they share nothing. Read this
before changing either or adding a hook.

<div align = "center">

| Hook | Runs | Language | Does |
| :---: | :---: | :---: | --- |
| `Better Comments (VS Code Extension)/` | On demand | Python | Syncs the comment tags of `code-modification-rule` between the VS Code settings and this repository |
| `Tasks Checker (Claude Code Hook)/` | Claude Code `Stop` | POSIX sh | Asks Claude to tick the tasks a turn completed in a Markdown checklist |

</div>

## Better Comments

  * `pull.py` brings the tags of `settings.json.template` into the VS Code settings, and `push.py` proposes the tags
    added locally as a pull request, much like `git pull` and `git push`. The template is the source of truth.
  * Both run only when called; nothing registers them to run on their own. Each takes `--help`.
  * They use the standard library only and follow `python-code-format`, so they run the same on Windows, macOS, and
    Linux. They need Python 3.9 or later and a git client on the `PATH`, and `push.py` creates the pull request itself
    when a signed-in GitHub CLI (`gh`) is present.

## Tasks Checker

  * `tasks-checker.sh` reads the checklist from `$TASKS_CHECKER_FILE`, or else `docs/tasks/tasks.md`, and counts the
    lines that start with `- [ ]`. It never edits the checklist: Claude judges what is done and ticks it.
  * The old defaults, `docs/tasks.md` and a root `tasks.md`, were dropped on 2026-12-07: every project of the owner
    keeps its checklist in `docs/tasks/tasks.md`. A test proves that neither is read.
  * It asks only when the work outside the checklist changed since the last check and the checklist did not. The
    fingerprint lives in `<git dir>/tasks-checker`, and `stop_hook_active` keeps it from looping.
  * It needs only git and a POSIX shell, and exits `0` on every error. The plugin does not register it: a project copies
    the script into `.claude/hooks/` and merges `settings.json.template`.
  * It knows nothing of the commands or skills of this library, and none of them depends on it. Keep it that way.

## Commands

```shell
$ cd "extensions/hooks/Better Comments (VS Code Extension)"
$ python -m unittest discover -s tests -t .

$ cd "extensions/hooks/Tasks Checker (Claude Code Hook)"
$ sh tests/test.sh
```

On 2026-11-26 the Better Comments suite ran 54 tests in about a minute. On 2026-12-07 the Tasks Checker suite passed 20
of 20 in Git Bash. It last ran in WSL with dash on 2026-11-30, before the default path changed.

## Pitfalls And Limits

  * The folder names hold spaces and parentheses, so quote them in every command.
  * CI runs neither suite, nor flake8 on these folders, because `.flake8` excludes `extensions/`. Run them by hand.
  * `.gitattributes` keeps `*.sh` on LF line endings. A script checked out with CRLF fails in `sh`.
  * A new hook needs a folder named after its tool, a `README.md` that says when it runs and how to call it, a badge and
    a row in `extensions/hooks/README.md`, and the `HOOKS` count badge of the root `README.md`.

</div>
