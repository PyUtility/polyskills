<div align = "center">

# Show Commit

</div>

<div align = "justify">

`/park-and-replay --show-commit` shows each commit message in the chat, so the user reads the exact message that went
into the history. It runs only when the user gives the flag. Without it, a commit is reported in one line: its short
hash and its subject.

## What To Show

Right after each commit of an approved group, show:

  1. The group and the short hash, such as `G3 a1b2c3d`.
  2. The full message in a `text` code block: the subject, the body, and every trailer. Read it back from git with
     `git log -1 --format=%B`, never from the draft, since a hook may have changed it.
  3. The files of the commit, from `git show --stat --format= HEAD`.

Show the message after the commit is made, not before. The user approved the group, and the message is shown so it can
be read and checked, not to hold the commit back.

## When The User Wants Another Wording

Reword only on the user's request, and only the last commit of the branch, while it is not merged:

```shell
$ git commit --amend --file=<message file>
```

The working tree is clean at that point, so the amend changes the message and nothing else. Show the new message the
same way, and record the new hash in the plan. An earlier commit is never reworded: name it, and leave the choice of a
history rewrite to the user, outside this command.

</div>
