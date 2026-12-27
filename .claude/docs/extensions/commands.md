<div align = "center">

# Commands

</div>

<div align = "justify">

`extensions/commands/<name>/` holds commands: skills that only the user starts by name. There are three,
`/code-environment-setup`, `/park-and-replay`, and `/vendor-agnostic`. Read this before changing one or adding a
command. The guide for users is `extensions/commands/README.md`.

## How A Command Is Built

  * A command is a folder with a `SKILL.md` whose frontmatter sets `disable-model-invocation: true` and an
    `argument-hint`, and an `agents/openai.yaml` with `allow_implicit_invocation: false` for Codex.
  * Templates go in `resources/` with the suffix `.template`, references in `references/`, and scripts in `scripts/`.
  * The plugin loads the folder through the `skills` key of `extensions/.claude-plugin/plugin.json` and sets `commands`
    to an empty list. Without that list, Claude Code would turn `extensions/commands/README.md` into a command.
  * Installed by hand, a command goes into a skills directory, never into `~/.claude/commands/`, where every reference
    file would become a command of its own.

## The Vendor-Agnostic Command

`/vendor-agnostic` moves a repository to one routed `AGENTS.md`, shared skills and agents under `.agents/`, pages under
`docs/`, and a thin entry point for each vendor.

  * `scripts/check.sh` validates the result and writes nothing. It is POSIX `sh` and `awk` with no arrays, no `local`,
    and no interval expressions, so dash, busybox, BSD awk, and mawk all run it. On Windows, run it with the `sh` of
    Git for Windows.
  * The `sh` of macOS is bash 3.2, which cannot parse a `case` pattern without an opening parenthesis inside `$( )`.
    From 2026-12-23 to 2026-12-27 the script stopped there with a syntax error. Write `(pattern)` in such a place, and
    run `/bin/sh -n scripts/check.sh` on macOS after a change.
  * `.gitattributes` keeps every `*.sh` file at LF line endings, also in a Windows checkout.
  * Git for Windows ships GNU grep 3.0, which aborts with a core dump on `-i` together with `-F`. `check.sh` lowers
    the names with `tr` and then matches them with `-F`, so a case-insensitive fixed match never needs both flags.
  * Its two decision templates in `resources/docs/decisions/` are exact copies of the `make-adr` templates. Change them
    in `extensions/skills/make-adr/resources/` first, then copy them over. `check.sh` knows the `make-adr` placeholders
    and flags a half-filled record in the decisions directory.
  * Its `ARCHITECTURE.md` and `PRODUCT.md` templates share their headings, in order, with a second copy outside this
    folder, listed in `extensions/layout.md`. Change the list there first, then both copies. Since 2026-12-27 a refresh
    leaves the headings and columns of older pages alone: only what the code contradicts is drift.
  * `check.sh` finds the decisions directory in the order of the **Decisions Directory** sentence of
    `extensions/layout.md`: a line in the instruction files, then `.adr-dir`, then a folder that holds numbered
    records, then `docs/decisions/`. It prints which one it used. `migration.md` holds the same sentence.
  * `CLAUDE.md.template` imports the memory file through `@{memory path}`, so a project keeps its own path.
  * Its component page template, `resources/docs/components/name.md.template`, serves only a repository whose code is
    mostly JavaScript or TypeScript. Every other repository keeps component detail in `docs/ARCHITECTURE.md`, so a
    change to what a component page holds also touches `ARCHITECTURE.md.template`.
  * The other page templates that mirror the code serve only a repository whose code has that part: `backend/`,
    `backend/routes/`, `frontend/`, and `middleware/` hold a `name.md.template`, one page per part; `database/` holds a
    `README`, `extensions`, `security`, and `schemas/name.md.template`; `applications/`, `services/`, and `packages/`
    hold a `README.md.template`, which gives `docs/<kind>.md` for one and the index of `docs/<kind>/` for several.
    `services/` and `packages/` also hold a `name.md.template` for one whose code has no `README.md` beside it.
    The evidence for each kind, which kind claims a part that two could, and when a count change moves pages are in
    the **Pages That Mirror The Code** section of `migration.md`. A change to a kind touches its templates, that
    section, the routing rows of `AGENTS.md.template`, the two tables of `ARCHITECTURE.md.template` and
    `docs/README.md.template`, and `check_pages` in `check.sh`.
  * The owner decided on 2026-12-23: with several applications, the pages of one application nest in
    `docs/applications/<app>/`; the index of services and of packages links the `README.md` beside the code of each;
    `backend/` and `frontend/` take the modules of each side in any language, beside `components/`; and a service is
    anything that runs on its own and that other parts call, a separate database included. Nesting the components of
    one application in its folder follows from the first decision.
  * On 2026-12-24 the owner moved the pages of routes from `docs/routes/` into `docs/backend/routes/`, also in the
    folder of an application. They sit there even when no other back-end page exists. `check.sh` warns about the old
    folder, and it does not let the row `docs/backend/<name>.md` stand in for the row of the routes, although a `*` in
    a shell pattern also matches a `/`.
  * After the validation of 2026-12-23 the owner approved, the same day: a page that mirrors the code is never folded
    however short, since the fold rule covers only topic pages; the components verdict is made per application, and a
    mixed repository defaults to no; parts that ship together are one application; a service or package without a
    `README.md` gets its own page; a table cell the sources do not state reads `Not recorded`; and a page past 200
    lines warns, outside `docs/archive/`, `docs/tasks/`, and the decisions directory.
  * `resources/docs/tasks/` holds four checklist templates, `pending`, `gaps`, `risks`, and `deferred`, and the `README`
    that points at them. They share one item format: dated `##` groups, newest first, and items that open with `[RED]`,
    `[YELLOW]`, or `[GREEN]`, in that order within a date. A change to it touches all four templates, the Tasks, Gaps,
    And Risks section of `migration.md`, `check_checklists` in `check.sh`, and the two files of `rules/`.
  * The single-page `resources/docs/tasks.md.template` was removed on 2026-12-07, and on 2026-12-11 the owner renamed
    `resources/docs/tasks/tasks.md.template` to `pending.md.template`. The old pages, `docs/tasks.md` and
    `docs/tasks/tasks.md`, are still named in the refresh steps of `SKILL.md`, `migration.md`, and `check.sh`, which
    move either one to `docs/tasks/pending.md` when an earlier run left it.
  * `rules/` holds the jobs of the two flags: `clean-tasks.md` for `--clean-tasks` and `work-order.md` for
    `--work-order`. Each runs only when the user gives its flag, never inside a migration or a refresh. Keeping a
    flag's rules in `rules/` is the shared convention; see `extensions.md`.

## The Park-And-Replay Command

`/park-and-replay` turns one large uncommitted change into reviewed commits. It parks the change in a stash on a
`park-and-replay/<name>` branch, groups it, replays the groups one at a time for the user's answer, and merges the
branch into the target after the user confirms.

  * It names no other skill. A commit message follows the repository's own convention, so whatever governs commits
    in the user's setup applies on its own.
  * It refers to the stash by its commit, never `stash@{0}`, and keeps its plan in the git directory
    (`git rev-parse --git-path`), never in the working tree. Both let a run resume in a new session.
  * With every group it shows, it names the parked changes still to come in the same files. The owner asked for
    this on 2026-12-08.
  * The merge target is `master`, or `main` in a repository without `master`, unless the user names a branch or
    picks the one the work started from.
  * The guard rail numbers (500 lines, 10 files, documentation at most half) stand in the description, the body of
    `SKILL.md`, and `resources/replay-plan.md.template`. Change the three together.
  * `rules/` holds its two flags: `revalidate-on-done.md`, and `show-commit.md`, which shows the message after the
    commit is made.
  * `references/replay.md` holds the git commands of every step, tested on Git 2.56 on 2026-12-08.
    `git stash show --include-untracked` needs Git 2.32 or later, and the reference names the fallback.

## The Code-Environment-Setup Command

`/code-environment-setup` sets a repository up once, so that git, editors, one commit hook, and CI keep line endings,
indentation, and trailing whitespace the same without an assistant. It is written for any user: no text in the folder
names a person, a machine, or a private project.

  * **The guard rail comes first.** In an existing file it changes only line endings, tabs at the start of a line,
    trailing whitespace, and the final newline, after a yes. It never changes code, and asks where code would have to
    change. `whitespace.py` proves that before a file is written.
  * **Files first, then the repair**, each in a commit of its own, and the hook last. The owner set the order on
    2026-12-26.
  * **One record per language** in `resources/languages/<key>.json` feeds `.gitattributes`, `.editorconfig`, both hook
    setups, the check of the VS Code settings, and the repair. Only the blocks of languages in use are written. A new
    language needs one record and no code; `tests/test_languages.py` checks that the results agree.
  * **The hook is always a question.** `.pre-commit-config.yaml` is the default. `prek.toml` needs a second yes after
    its gaps were named. The two never exist together.
  * **Templates** use `<<name>>` for a value and `#? name`, `#? not name`, and `#? end` around a part; `templates.py`
    fills them. The part `#? note` of `.gitignore.template` is never written. `.gitignore` itself is fetched from Toptal
    after a yes, and a rule for a secret is added only when git finds that nothing covers it.
  * `linters/.flake8.template` and `linters/mypy.ini.template` are exact copies from `python-code-format`; change them
    there first. `test_extensions.py` compares them.
  * **Versions are pinned** in the templates of `resources/hooks/` and `resources/github/`, by commit hash where
    possible. Raise them there, and the versions of `pre-commit`, `prek`, `pip-audit`, and `uv` in `github.py` and in
    the audit template. The checksum of gitleaks belongs to its version.
  * The script asks through a list: `look` prints open questions, `--set key=value` answers them, and the state lives in
    the git folder. It opens `.env` and the VS Code settings only with their flags, and prints no line of a file.
  * It writes no `LICENSE`, `CODEOWNERS`, or pull request template: the owner writes those by hand (2026-12-26).
  * It uses only the standard library and has to run on Python 3.9. Its suite is described in `testing.md`.

## Pitfalls And Limits

  * In `/code-environment-setup`, `git check-ignore` refuses to run with `GIT_LITERAL_PATHSPECS`, which `repository.py`
    sets for every other call. A failing git call has to stop the run: read as "nothing found", it once switched a
    safety check off.
  * File names of an untrusted repository reach generated files. Pass them through `plain` in `templates.py`, `_literal`
    in `hooks.py`, or `escape` in `attributes.py`; a line break in a folder name could otherwise add a step to a
    workflow.

  * `check.sh` checks the repository it runs in (`git rev-parse --show-toplevel`). Test a change in a scratch git
    repository, not in this one.
  * The template markers differ inside the command: `{name}`, `{{ OPTIONAL: ... }}`, and the criticality choice
    `[RED/YELLOW/GREEN]` in its own templates, the `make-adr` markers in the two decision templates. `check.sh` takes
    `[RED/YELLOW/GREEN]` outside a code span for template text, so a template that names it keeps it in a code span.
  * `check.sh` finds a one-word lower-case placeholder only by its word. A new one in a template, such as `{owner}`,
    needs its word in the lists of `check_placeholders`, or a page that keeps it passes.
  * `check.sh` takes no `{word}` right after a `/` or a `$` for a placeholder, so a route such as `/users/{name}` and
    a variable such as `${HOME}` pass. A template placeholder right after a `/`, as in `schemas/{name}.md`, is caught
    only through another placeholder on its line, such as the link text `[{name}.md]`, so keep one there.
  * `check_placeholders` also scans the pointer files under `.claude/skills/` and `.claude/agents/`, and the limit of
    a page, `PAGE_LINES`, is the 200 lines that `SKILL.md` and `migration.md` name. Change them together.
  * `check.sh` takes a page with the heading `## Pitfalls And Limits` outside a components folder for a component page
    left by an earlier run. Keep that heading out of every other template: the other page templates use `## Pitfalls`.
  * `check.sh` skips a `{{ OPTIONAL` marker inside a code span, so a skill can document it, since 2026-12-07. A root
    file such as `AGENTS.md` counts it even there, as it counts every other placeholder.
  * In this repository, where skills and agents are Markdown, the documentation share of the `/park-and-replay`
    guard rail warns on most changes. The user can insist, and the command goes on.

</div>
