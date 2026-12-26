<div align = "center">

# Hooks

</div>

<div align = "justify">

`extensions/hooks/<Tool> (<Kind of Tool>)/` holds one hook per folder. There are two, and they share nothing. Read this
before changing either or adding a hook.

<div align = "center">

| Hook | Runs | Language | Does |
| :---: | :---: | :---: | --- |
| `Better Comments (VS Code Extension)/` | On demand | Python | Syncs a shared set of comment tags between the VS Code settings and this repository |
| `Tasks Checker (Claude Code Hook)/` | Claude Code `Stop` | POSIX sh | Asks Claude to tick the tasks a turn completed in a Markdown checklist |

</div>

## Better Comments

  * `pull.py` brings the tags of `settings.json.template` into the VS Code settings, and `push.py` proposes the tags
    added locally as a pull request, much like `git pull` and `git push`. The template is the source of truth.
  * Both run only when called; nothing registers them to run on their own. Each takes `--help`.
  * They use the standard library only and follow `python-code-format`, so they run the same on Windows, macOS, and
    Linux. They need Python 3.9 or later and a git client on the `PATH`, and `push.py` creates the pull request itself
    when a signed-in GitHub CLI (`gh`) is present.
  * They name no skill: a plain script that any assistant, or the user, can run. `push.py` commits with the scope
    `hooks`.
  * `pull.py` reads the settings once to fail before the clone, and again after it, so an edit saved meanwhile is
    kept. A new settings file gets the user's default mode, not the `0600` of a temporary file.
  * `pull.py` warns when git does not ignore the `settings.json.bak` it leaves, as after a `--workspace` pull, so the
    backup is not committed by mistake.
  * Every URL a hook prints loses its user and password, up to the last `@` before the host, so a password with a
    raw `@` is removed too.
  * `push.py` commits and pushes with the user's git configuration, so their global hooks and commit signing apply.
    `--no-verify` skips both for one run, under the rules of `rules/no-verify.md`. On 2026-12-08 the owner chose this
    opt-in flag over turning them off for every run, and asked for its rules in `rules/`.

## Tasks Checker

  * `tasks-checker.sh` reads the checklist from `$TASKS_CHECKER_FILE`, or else `docs/tasks/pending.md`, and counts the
    lines that start with `- [ ]`, minus those that match the extended regular expression `$TASKS_CHECKER_SKIP`. It
    never edits the checklist: Claude judges what is done and ticks it.
  * The untracked files are listed with `git ls-files -z` and hashed in one `git hash-object --stdin-paths` call, so a
    non-ASCII name counts too. Run from a terminal, it reads no event from stdin.
  * The command of `settings.json.template` runs the script only when it exists, so a clone without it never blocks a
    stop.
  * The old defaults, `docs/tasks.md` and a root `tasks.md`, were dropped on 2026-12-07, and `docs/tasks/tasks.md` on
    2026-12-11, when the owner renamed the checklist: every project of the owner keeps it in `docs/tasks/pending.md`.
    A test proves that none of the three is read.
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

On 2026-12-08 the Better Comments suite passed 59 tests in about a minute on Windows, with one skipped there (the
file mode test needs POSIX). On 2026-12-11 the Tasks Checker suite passed 28 of 28 in Git Bash. The Tasks Checker last
ran in WSL with dash on 2026-11-30, before the default path changed.

## Pitfalls And Limits

  * The folder names hold spaces and parentheses, so quote them in every command.
  * CI runs neither suite, nor flake8 on these folders, because `.flake8` excludes `extensions/`. Run them by hand.
  * Line endings follow `.gitattributes`, which keeps `*.sh` on LF. A script checked out with CRLF fails in `sh`.
  * A new hook needs a folder named after its tool, a `README.md` that says when it runs and how to call it, a badge and
    a row in `extensions/hooks/README.md`, and the `HOOKS` count badge of the root `README.md`.

</div>
