<div align = "center">

# Replay Commands

</div>

<div align = "justify">

The git commands behind each step of `/park-and-replay`. In them, `<stash>` is the stash commit that the plan records,
`<base>` the commit the branch started from, `<branch>` the branch `park-and-replay/<name>`, and `<target>` the merge
target. Every path goes after `--`, so a file name that starts with a dash stays a file name.

## Measure The Change

```shell
$ git diff HEAD --numstat -M                  # added and deleted lines per changed file; "-" marks a binary file
$ git ls-files --others --exclude-standard    # the untracked files, ignored ones left out
```

`git diff HEAD` leaves untracked files out, so count their lines from the files themselves.

## Name The Branch

```shell
$ git symbolic-ref --short HEAD                        # the starting branch; fails on a detached HEAD
$ git rev-parse HEAD                                   # its commit, the <base> of the plan
$ git branch --all --list "*park-and-replay/<name>"    # prints nothing when no local or remote branch has the name
$ git show-ref --verify --quiet refs/heads/master      # succeeds when the default target exists
$ git switch -c <branch>                               # the uncommitted changes come along
```

## Park

```shell
$ git stash push --include-untracked --message "park-and-replay/<name>: parked <yyyy-mm-dd>"
$ git rev-parse "stash@{0}"                                  # the <stash> to record, right after the push
$ git status --porcelain                                     # prints nothing after a full park
$ git stash show --include-untracked --name-status <stash>   # every parked file
```

`git stash show --include-untracked` needs Git 2.32 or later. With an older git, list the tracked files with
`git diff --name-status <base> <stash>`, and the untracked ones with `git ls-tree -r --name-only <stash>^3`.

## Read The Parked Diff

```shell
$ git diff --stat -M <base> <stash>          # the tracked changes, one line per file
$ git diff -M <base> <stash> -- <path>       # the change of one tracked file
$ git ls-tree -r --name-only <stash>^3       # the untracked files; <stash>^3 exists only when there were any
$ git show <stash>^3:<path>                  # the content of one untracked file
```

## Bring In A Group

<div align = "center">

| Part | How |
| :---: | --- |
| A whole changed file | `git restore --source=<stash> --worktree -- <path>` |
| A whole deleted file | The same command. The file is not in the stash, so `git restore` removes it. |
| A new file | `git restore --source=<stash>^3 --worktree -- <path>`, then `git add --intent-to-add -- <path>` so that `git diff` shows it |
| Part of a file | Write the file as the branch has it, plus only this group's hunks, with your edit tool or with `git apply` on a patch of those hunks |

</div>

  * A file that holds hunks of several groups is brought in by its hunks every time, never as a whole file, or the
    hunks of the other groups would come along.
  * Check the result: `git diff -- <paths>` shows this group's hunks and nothing else.
  * When a hunk no longer applies, because an earlier group or an edit the user asked for moved its lines, show the
    conflict and propose the merged text. Never pick a side without the user.

## Show A Group

```shell
$ git diff --stat -- <paths>         # the summary
$ git diff -- <paths>                # the whole diff
$ git diff -R <stash> -- <path>      # what the stash still holds for a tracked file beyond the working tree
$ git diff -R <stash>^3 -- <path>    # the same for a new file
```

The plan names the groups still to come for each file. The last two commands check it: every hunk they print belongs
to a pending group, a rejected group, or an edit the user asked for. Report a hunk that belongs to none.

## Approve

```shell
$ git add -- <paths>                       # also records a deletion
$ git diff --cached --name-status          # only the group's paths are staged
$ git commit --file=<message file>
$ git log -1 --format="%h %s"              # the one-line report
```

Write the message file into the git directory as well, such as `park-and-replay/COMMIT_MSG` under the path that
`git rev-parse --git-path` gives, and delete it after the commit.

  * When a hook fails the commit, report its output, leave the group in the working tree, and ask.
  * When a hook rewrites files, show its edits as part of the group, and wait for the answer again.

## Reject Or Later

```shell
$ git restore --source=HEAD --staged --worktree -- <paths>
```

This puts every path back as the branch has it, and removes a new file that was added with `--intent-to-add`. A new
file added without it stays behind as an untracked file: delete it.

## Find The Stash Entry

```shell
$ git cat-file -e "<stash>^{commit}"      # the parked commit still exists
$ git stash list --format="%gd %H"        # the entry whose hash is <stash>, such as stash@{2}
$ git stash drop "stash@{2}"              # only after the user's own yes at the end
```

## Account For Every Change

```shell
$ git diff --stat HEAD <stash>            # tracked: what the branch still lacks of the parked state
$ git cat-file -e HEAD:<path>             # untracked: succeeds when a file of <stash>^3 was committed
```

Every difference left belongs to a rejected group or to an edit the user asked for, and every file of `<stash>^3` is in
`HEAD` or in a rejected group.

## Merge

```shell
$ git log --oneline <target>..<branch>              # the commits the merge brings in
$ git merge-base --is-ancestor <target> <branch>    # succeeds when a fast-forward is possible
$ git switch <target>
$ git merge --ff-only <branch>                      # when the target has not moved
$ git merge --no-ff <branch>                        # when it has, and the user chose a merge commit
$ git merge --abort                                 # on a conflict
```

</div>
