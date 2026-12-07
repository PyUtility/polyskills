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
  * Tasks, gaps, and risks each get their own checklist, grouped under dated headings, newest first, with every item
    marked `[RED]`, `[YELLOW]`, or `[GREEN]` and sorted in that order within a date. Asked on 2026-12-07 for
    `/vendor-agnostic`.
  * Never normalize line endings or flag CRLF and LF as a problem: git handles them, and the owner works on both
    Windows and Linux. Leave each file's endings as they are. Asked on 2026-12-07.
  * The rules of a flag or parameter that changes what a skill or command does (such as `--full-suite` or
    `--clean-tasks`) live in `rules/`, not in `references/`, which only extends the skill's own guidance. Asked on
    2026-12-07 for the two code format skills.

## Environment

  * The checkout path holds spaces, brackets, and parentheses: quote every path in shell commands.

## Decisions And Changes

  * 2026-11-26: Decision records follow the `make-adr` skill. `/vendor-agnostic` keeps exact copies of its two
    templates, changed in `make-adr` first; see `extensions/commands.md`.

## Open Items

  * The plugin versions, the registrations, and the defects listed in `gaps.md` wait for the owner.
