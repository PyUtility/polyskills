---
name: park-and-replay
description: >-
  Turns one large uncommitted change into a reviewed series of commits. It parks the change in a git stash on a new
  park-and-replay/<name> branch, groups it by purpose in a temporary plan, and replays the groups one at a time: an
  approved group becomes a commit, a group the user wants changed is reworked and shown again, and a rejected group is
  dropped. When every group is decided, it merges the branch into master, or the branch the user names, only after the
  user confirms. --revalidate-on-done runs the project's checks first, and --show-commit shows each commit message. It
  warns, and goes on only if the user insists, when the change is under 500 lines, under 10 files, or mostly
  documentation. Explicit-invoke only: it starts when the user invokes it by name (/park-and-replay in Claude Code,
  $park-and-replay in Codex, or a request that names the command in another tool), never on its own. Trigger phrases:
  the /park-and-replay command, "park and replay", "park the changes and replay them".
disable-model-invocation: true
argument-hint: "[--revalidate-on-done] [--show-commit]"
---

<div align = "center">

# Park And Replay

</div>

<div align = "justify">

A large change is hard to review as one diff, and hard to take back in part once it is committed. This command parks
the whole change in a git stash on a branch of its own, splits it into groups that each make sense alone, and brings
the groups back one at a time. The user approves, changes, or rejects each one, and only approved groups become
commits. Nothing is lost on the way: the stash keeps every parked change until the user agrees to drop it.

## Getting Started

  1. Run this command only when the user invoked it by name: `/park-and-replay` in Claude Code, `$park-and-replay` in
     Codex, or a request that names the command in another tool. Never start it on your own, or as a step of another
     task.
  2. Read this whole file, then [replay](references/replay.md), which holds the git commands of every step. With a
     flag, also read its file in `rules/`: [revalidate on done](rules/revalidate-on-done.md) or
     [show commit](rules/show-commit.md).
  3. Find the folder of this command. Your tool names it when it loads this file (Claude Code calls it the base
     directory). The plan template is in `resources/`. When it is missing, stop and say so; never rebuild it from
     memory.
  4. Change nothing before the user has answered the question of the current step. Reading is free.
  5. Ask when a group, an answer, or a conflict is unclear. Guessing costs more than a question.
  6. A hook or a permission that denies a git command has answered. Stop and report it; never take another route
     around it.

## Arguments

```text
/park-and-replay [--revalidate-on-done] [--show-commit]
```

The arguments are whatever the user typed after the command name, in any order.

<div align = "center">

| Argument | Default | Meaning |
| :---: | :---: | --- |
| `--revalidate-on-done` | Off | After the last group, run the project's tests and checks before the merge question (see [revalidate on done](rules/revalidate-on-done.md)) |
| `--show-commit` | Off | After each commit, show its full message in the chat (see [show commit](rules/show-commit.md)) |

</div>

  * Without `--show-commit`, each commit is reported in one line: its short hash and its subject.
  * An unknown argument stops the run. Name the two known flags and ask.
  * A branch the user names in the request, such as "merge it into develop", is the merge target of **Step 1**.

## Before You Start

Stop and say why, with nothing changed, when:

  * the folder is not a git repository, or the branch has no commit yet;
  * a merge, rebase, cherry-pick, revert, or bisect is in progress;
  * `HEAD` is detached, so there is no branch the work started from;
  * nothing is uncommitted. The command parks uncommitted work only (staged, unstaged, and untracked files), so a large
    change that is already committed is out of its reach.

When the current branch is a `park-and-replay/` branch, or a plan already exists in the git directory, a run was left
open: follow **Resume** instead of starting again.

## Guard Rail

Measure the change before anything else (the commands are in [replay](references/replay.md)):

  * **Lines**: the inserted plus the deleted lines of every changed file, staged or not, and every line of each
    untracked file. A binary file counts as a file only.
  * **Files**: every changed, deleted, renamed, and untracked file. Ignored files take no part.
  * **Documentation**: the share of the lines that fall in `*.md`, `*.mdx`, `*.rst`, `*.adoc`, and `*.txt` files, and
    in any file under a `docs/` folder.

The command fits a change of 500 lines or more, across 10 files or more, of which documentation is half or less. When
any of the three falls short, show the three numbers, name the one that fell short, and say that the command is not
recommended for this change. Go on only when the user insists; otherwise stop with nothing changed. Record the numbers
and the answer in the plan.

## Workflow

### Step 1: Name The Branch And The Target

  1. Propose `park-and-replay/<adjective>-<noun>`, two random lower-case words such as `park-and-replay/amber-falcon`,
     that no local or remote-tracking branch uses.
  2. Propose the merge target: `master`, or `main` in a repository without `master`. A branch the user named is the
     target instead. When the work started on another branch, name that branch as well, and let the user pick.
  3. Wait until the user confirms both, or gives others. Then record the starting branch and its commit, and create the
     branch from the current commit. The uncommitted changes come along.

### Step 2: Park The Changes

Stash everything, untracked files included, with a message that names the branch. Record the commit of the stash and
use only that from now on: `stash@{0}` moves whenever another stash is pushed. Then check that the working tree is
clean and that the stash holds every file the guard rail counted. When it does not, stop and report. Never go on with
part of the change parked.

### Step 3: Group The Changes

Read the whole parked diff, then group it by purpose:

  * A group is one change the user can approve or reject alone, and revert alone once it is committed.
  * A test goes with the code it tests, a documentation change with the change it describes, and a renamed file with
    the files that point at it.
  * A file whose changes serve two purposes is split by hunk, and each part goes to its own group.
  * A group that others build on comes first.
  * A group stays small enough to read in one sitting; split one that is not.
  * Every parked change belongs to exactly one group: none is left out, and none is in two.

Write the plan from [the template](resources/replay-plan.md.template) into the git directory, as
`park-and-replay/<name>.md` under the path that `git rev-parse --git-path` gives. There it is never committed, stashed,
or cleaned, and it works in a linked worktree too. Replace every placeholder in braces, such as `{name}`.

Show the user the list of groups: the ID, the title, the files, and the lines of each. The user may merge, split,
reorder, or drop groups. Replay nothing before the user approves the list, and keep the plan in step with it.

### Step 4: Replay Each Group

Take the groups in the order of the plan. For each one:

  1. Bring in only this group's changes, as [replay](references/replay.md) shows for a whole file, a new file, a
     deleted file, and part of a file.
  2. Show the group: its ID and title, what it changes and why, each file with its lines, and the diff. When the diff
     is long, show the summary and the main hunks, and leave the whole diff in the working tree for the editor.
  3. Name the changes still to come. For each file of the group that later groups change as well, name those groups,
     their lines in the file, and what they do there. When no file of the group has more to come, say so in one line.
     Never leave this out.
  4. Wait for the answer, and act on it as **Answers** says. Update the plan after every answer, before anything else.
  5. Start the next group only on a clean working tree.

### Step 5: Finish

When every group is approved, rejected, or folded into another:

  1. Account for every parked change: each one is in a commit of the branch, in a rejected group, or replaced by an
     edit the user asked for. Report anything else before going on.
  2. With `--revalidate-on-done`, run the checks of [revalidate on done](rules/revalidate-on-done.md) and report them.
  3. Sum up the run: each approved group with its commit, each rejected group, and each edit the user asked for.
  4. Ask whether to merge the branch into the target, and list the commits the merge brings in. Merge only on a yes:
     fast-forward when the target has not moved; when it has, ask whether to make a merge commit or to stop and keep
     the branch. On a conflict, abort the merge, name the files, and leave both branches as they were. Never push.
  5. After the merge, offer to delete the branch, to drop the stash, and to delete the plan, and ask about each one
     separately. Before the stash is dropped, name the rejected groups whose only copy it holds.

## Answers

<div align = "center">

| Answer | What Happens |
| :---: | --- |
| Approve | Stage exactly the group's paths and commit them, with a message in the repository's own convention: the rules of its instruction files, or else the style of its recent history. Record the commit in the plan, then report it: one line, or the full message with `--show-commit`. |
| Change | Make the edits the user asked for on top of the group, show the new diff and what changed since the last showing, and wait again. The edits become part of the group. |
| Reject | Put the group's paths back as the branch has them, remove the files the group created, and mark it rejected. Its changes stay in the stash. |
| Fold | Bring the groups the user names into this one, show the combined group, and wait again. Each folded group is marked `folded into` this one. |
| Later | Put the group's paths back, move the group to the end of the plan, and go on with the next one. |

</div>

An answer that fits none of these, or fits two, gets a question. An approval of several groups at once is a fold: bring
them in together, show them, and wait.

## Resume

The plan records every answer and commit, so a run can go on in a new session. When the command starts and finds an
open run:

  1. Read the plan. Check that its stash commit still exists, and that the branch holds the commits the plan lists.
  2. Tell the user where the run stopped: the groups decided, the group on show, and the groups to come.
  3. Ask whether to resume. On a yes, show the group on show again, or start the next pending group.

When the plan and the repository disagree, report what differs and ask. Never rebuild the plan from guesses.

## What Not To Do

  * Do not start without an explicit request, and do not create the branch before the user confirmed its name.
  * Do not commit a group the user has not approved, and do not stage with `git add -A`, `git add .`, or `git add -u`.
  * Do not pass `--no-verify`, and do not amend, rebase, reset, or force anything, apart from rewording the last commit
    when the user asks for it.
  * Do not pop, drop, or clear the stash during the run, and do not drop it at the end without its own yes.
  * Do not resolve a conflict out of sight: show it, propose a resolution, and wait.
  * Do not change anything outside the group on show, apart from the edits the user asked for.
  * Do not merge without the user's yes, and do not push.
  * Do not write the plan into the working tree.

## Quick Checklist

  - [ ] Did the user invoke the command by name?
  - [ ] Did the guard rail run first, and did I go past a warning only because the user insisted?
  - [ ] Did the user confirm the branch name and the merge target before I created the branch?
  - [ ] Did the stash hold every change, and did I use its commit, never `stash@{0}`, from then on?
  - [ ] Does every parked change belong to exactly one group, and did the user approve the list of groups?
  - [ ] With each group, did I name the changes still to come in its files, or say that none are?
  - [ ] Did each commit hold only an approved group, staged by its paths, with a message in the repository's
    convention?
  - [ ] Was the plan up to date after every answer?
  - [ ] Was every parked change committed, rejected, or replaced by an asked edit before the merge question?
  - [ ] Did the merge, the branch deletion, and the stash drop each wait for their own yes, with nothing pushed?

</div>
