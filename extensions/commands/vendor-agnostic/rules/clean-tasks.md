<div align = "center">

# Clean Tasks

</div>

<div align = "justify">

`/vendor-agnostic --clean-tasks` tidies the checklists under `docs/tasks/`: `pending.md`, `gaps.md`, `risks.md`, and
`deferred.md`. It runs only when the user gives the flag, never as part of a migration or a refresh. It changes no file
outside `docs/tasks/`, except the routing row of `AGENTS.md` when no checklist is left.

## Before Anything Changes

  1. The directory is in a git repository with at least one commit, and `git status --short -- docs/tasks` is empty.
     Otherwise ask the user to commit or stash those files first, so that one diff holds the whole cleanup.
  2. Read every page of `docs/tasks/` in full.
  3. Work out the cleanup list from the steps below: each item to delete, each pair to merge, and each link to add,
     with its page and date. Show it, and wait. Apply only what the user approved.

## Step 1: Delete Old Closed Items

A closed item is ticked and carries its closing date: `(done YYYY-MM-DD)` in `pending.md`, `(resolved YYYY-MM-DD)`
in `gaps.md` and `risks.md`, and `(resumed YYYY-MM-DD)` in `deferred.md`.

  * Delete a closed item whose closing date is more than one month before today. On 2026-12-07, for example, the
    cleanup deletes what was closed before 2026-11-07.
  * An item ticked without a date takes the date of the commit that ticked it, the oldest one that
    `git log --format=%as -S "<its ticked line>" -- <page>` lists. When git cannot tell, keep the item and name it in
    the report. Never guess a date.
  * An open item stays, whatever its age.
  * A date heading left without items goes. A page left without items is removed with `git rm`, and
    `docs/tasks/README.md` stops naming it. When no page is left, the README goes too, and so does the routing row of
    `AGENTS.md` that names it.

## Step 2: Merge Duplicates

Two items on the same page are duplicates when they ask for the same outcome, whatever their wording.

  * Merge them into the older item, the one under the older date. It keeps its date, takes the higher criticality of
    the two, and takes in every detail that only the newer item had, such as a condition, a link, or a reason. When
    its criticality rises, it moves within its date, so that the date still runs `[RED]` → `[YELLOW]` → `[GREEN]`.
  * Delete the newer item.
  * When one of the two is closed and the other open, the work came back: they are related, not duplicates.
  * Items on different pages are never duplicates. A gap whose decision opened a task, and a risk with the task that
    closes it, belong together by design: link them in step 3.

## Step 3: Link Related Items

Items are related when they touch the same thing without asking for the same outcome, on one page or on two.

  * Give the newer item a link to the older one at its end, to the page and the date the older item sits under:
    `Related: {older item} ([gaps.md](gaps.md#2026-11-30)).`
  * Add each link once, and merge only duplicates.

## Step 4: Fix The References

Re-point every reference to an item that a merge removed to the item that took it in, and remove every reference to an
item that step 1 deleted: a `Related` link, a pointer to `deferred.md`, and a name in the `Blocks` list of a deferred
entry. A link to a date heading that went points at the date the item now sits under, or else at the page alone.

## Step 5: Check And Report

  1. Run `scripts/check.sh` (see [validation](../references/validation.md)), and fix every line it reports for
     `docs/tasks/`.
  2. Report what was deleted, merged, and linked, each item with its page and date, and every item kept because its
     closing date was unknown.
  3. Propose a commit for the cleanup. Commit only when the user asks.

</div>
