# Project Memory

Durable memory for every session in this repository, kept in git so that it survives a new machine, account, or
checkout path. `CLAUDE.md` imports it, so it loads on every request: keep it short and put the detail in
`.claude/docs/`.

## Owner Preferences

  * For a design change to a skill or a command, and for review findings, list the items first (with a 0-10 score and
    research against published standards when asked) and wait for the owner's decision on each before editing. The
    owner often approves a subset and holds the rest, so implement only what was approved and name what still waits.
  * When a rule change touches what a template holds, update the template in the same change, unasked. The owner had
    to ask for this more than once.
  * A hook and a command stay independent: neither names, links, nor needs the other. Asked on 2026-11-30 for the
    Tasks Checker hook and `/vendor-agnostic`.
  * Every skill, agent, and command works alone and in any coding assistant: invoking one never starts another, apart
    from a format skill's agent suite on `--full-suite`. Shared paths are kept in sync by copying from
    `.claude/docs/extensions/layout.md`. Asked on 2026-12-07.
  * Tasks, gaps, and risks each get their own checklist, grouped under dated headings, newest first, with every item
    marked `[RED]`, `[YELLOW]`, or `[GREEN]` and sorted in that order within a date. Asked on 2026-12-07 for
    `/vendor-agnostic`.
  * Line endings, indentation, and trailing whitespace follow `.gitattributes` and `.editorconfig`: LF everywhere, CRLF
    for Windows-native files. Convert files only through `/code-environment-setup`, after a yes. This repository had
    that run on 2026-12-26. Decided on 2026-12-26; it replaces the rule of 2026-12-07 never to normalize them.
  * A template is named after the file it becomes, with `.template` at the end and a leading dot kept, such as
    `.gitignore.template`. Asked on 2026-12-26.
  * The owner writes `LICENSE`, `CODEOWNERS`, and pull request templates by hand: no extension creates them. Asked on
    2026-12-26.
  * The rules of a flag or parameter that changes what a skill, a command, or a hook script does (such as
    `--full-suite`, `--clean-tasks`, or `--no-verify`) live in `rules/`, not in `references/`, which only extends the
    skill's own guidance. Asked on 2026-12-07 for the two code format skills, and on 2026-12-08 for the Better Comments
    hook.
  * Whenever a change is brought back from a stash, name the other parked changes still to come in the same files.
    Asked on 2026-12-08 for `/park-and-replay`.

## Environment

  * The checkout path holds spaces, brackets, and parentheses: quote every path in shell commands.

## Decisions And Changes

  * 2026-11-26: Decision records follow the `make-adr` skill. `/vendor-agnostic` keeps exact copies of its two
    templates, changed in `make-adr` first; see `extensions/commands.md`.
  * 2026-12-07, from the extensions audit:
      * The format skills run alone; `--full-suite` runs their agent suite. The orchestrators were retired.
      * `code-modification-rule`, `flaunt-product`, `god-mode`, and `noadmin-auto-mode` start only by name, enforced
        by `disable-model-invocation` and `agents/openai.yaml`.
      * `humanize-text` runs only on request; its governor mode and `always_load` were removed.
      * Agents keep their Claude Code frontmatter, carry their limits in a Boundaries section, and get documented
        wrappers for the other tools.
  * 2026-12-08: the Better Comments `..versionrelease::` tag stays in both tag copies, and `push.py --no-verify` is an
    opt-in flag with its rules in `rules/no-verify.md`.
  * 2026-12-08: `/park-and-replay` is a command. It merges into `master` (else `main`, or a branch the user names or
    started from), `--show-commit` shows the message after the commit, and its plan lives in the git directory.
  * 2026-12-09: `python-code-format --single-file-mode` edits only the named file (never an `__init__.py`), writes
    nothing else, lints only as `--code-linting ON|TEMPLATE|OFF` says (`OFF` by default), validates in the scratchpad
    under its guard rail (`max`, `ultracode`, or `--full-suite`), and keeps an existing header; its rules live in
    `rules/single-file-mode.md`.
  * 2026-12-10: `sequential-agent-run` is an explicit-invoke skill. It queues a task's runs by kind and priority, runs
    them one at a time, and records each in a tracker under the system temp folder. The user changes the work only in
    the chat, and the tracker is read again only after a context compaction or to resume after a pause or in a new
    session. A finished batch never ends the skill; a later task with several runs asks sequence or parallel. The
    ordering rules moved there: `noadmin-auto-mode` dropped `rules/workflows.md` and keeps only its plan log of each
    run.
  * 2026-12-20: in `make-adr`, writing into a decision that is still `PROPOSED` adds no new date to the file: it is
    edited in place, with no dated entry, no `(added ...)`, and the same `Created On`. Only
    additions made after acceptance are dated.
  * 2026-12-23: `/vendor-agnostic` writes pages for routes, middleware, a back end and a front end, the database,
    and the applications, services, and packages, only where the code has that part. One application, service, or
    package gets `docs/<kind>.md`, several a folder; the pages of each application of several nest in
    `docs/applications/<app>/`. Those pages are never folded, and the components verdict is made per application.
    See `extensions/commands.md`.
  * 2026-12-24: `/vendor-agnostic` keeps the pages of routes in `docs/backend/routes/`, no longer in `docs/routes/`,
    also inside the folder of an application. `middleware/` stays beside `backend/`.

  * 2026-12-26: `/code-environment-setup` is a command for any user, so no text in it names a person, a machine, or a
    private project. It creates the files first and repairs second, and never changes code: where code would have to
    change, it asks. It writes only the blocks of languages in use, and asks in a new project. It always asks which hook
    to write: `.pre-commit-config.yaml` by default, `prek.toml` only on request and after its gaps were named. It never
    runs `git config` and never writes an editor setting; it prints the command and the user runs it.
  * 2026-12-26: its Dependabot template uses the label `bot/dependabot` with one of `dependencies/docker`,
    `dependencies/ghactions`, `dependencies/pip`, or `dependencies/pre-commit`, a weekly schedule, and a `cooldown` of
    7 days. In `.gitignore`, the templates of Toptal come first, and a rule for a secret is added only where they do not
    cover it.

  * 2026-12-27: `/humanize-text` writes for experienced engineers by default, with those rules in `SKILL.md`;
    `--general` covers any other text and uses no template; `--level` takes `EXPERT` (the default, which cuts basics and
    reports them), `MODERATE`, or `STARTER` (from the very basics up to expert). It changes no assistant file before the
    user says how, and an existing README, ARCHITECTURE, or PRODUCT file keeps its headings while its gaps are filled.
  * 2026-12-27: `/humanize-text` and `/vendor-agnostic` share the headings of two templates and never name each other;
    see `extensions/layout.md`.
  * 2026-12-27: skills keep `argument-hint`, and `polyskills export` writes the copy for claude.ai. There are few users,
    so a skill may change without staying compatible with its old version.

## Open Items

  * The plugin versions, the held agent `model` values (D7), the meaning of `..versionrelease::`, the unverified facts,
    and the defects listed in `gaps.md` wait for the owner.
