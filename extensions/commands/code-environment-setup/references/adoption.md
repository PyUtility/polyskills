<div align = "center">

# Adoption

</div>

<div align = "justify">

One run sets up one clone of one repository. This page holds what the other branches, clones, and repositories need. The
commands here are for the user: show them, and run none of them on your own.

## Open Branches

Merge or close them before the repair. A branch that stays open merges like this:

```shell
$ git merge -X renormalize master
```

That removes the conflicts that come from line endings, not those from tabs and trailing whitespace.

## Every Other Clone

A pull alone leaves files on disk whose stored content did not change, so an old clone keeps its old line endings. **A
fresh clone is the safest way.** To keep a clone instead:

  1. Commit and push everything. `git status --short` has to print nothing, and neither may this command, which shows
     files whose local edits git was told to hide (on Windows, run it in Git Bash):

     ```shell
     $ git ls-files -v | grep '^[a-zS]'
     ```

  2. Pull, then write every file again. This discards local changes that were not committed:

     ```shell
     $ git read-tree --empty && git -c submodule.recurse=false reset --hard
     ```

  3. Install the commit hook, `pre-commit install --allow-missing-config` or the same with `prek`, and run
     `/code-environment-setup check`.

## The Hook In Each Clone

Git does not copy hooks. The output of a run ends with a two-line note that holds the install command. The user pastes
it into `README.md` or `CONTRIBUTING.md`, or nobody else learns about the hook. Where the hook is missing, commits still
work, `.gitattributes` still sets the line endings, and the CI check catches the rest.

## Several Repositories

Start with one, use it on every operating system for a few days, and then go on one at a time. Leave out projects that
belong to someone else: in a fork, a repair makes every later merge from the original project conflict.

## The Settings Of Git

`/code-environment-setup machine` explains `core.autocrlf` on each computer. It matters only in repositories that have
no rules of their own.

</div>
