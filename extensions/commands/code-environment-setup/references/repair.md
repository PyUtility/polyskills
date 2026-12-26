<div align = "center">

# Repair

</div>

<div align = "justify">

The repair changes the files that exist already, after the configuration files are in place. It is the only step that
touches code files, and the guard rail of [SKILL.md](../SKILL.md) stands above it: whitespace only, and never what the
code does.

## Before The Question

  1. Run `show endings` and `show whitespace`, and give the user the number of files per folder and the files that stand
     out: a file whose line endings can be content, a Markdown line break that goes away, a file that is left alone.
  2. Name the open work from the notes: branches that are not merged, stashes, worktrees, and a fork. Each of them gets
     harder to merge after the repair (see [adoption](adoption.md)).
  3. Say what a no means. The configuration files still work for everything new, and an old CRLF file changes completely
     the first time an editor saves it with LF. The CI check then looks only at files that are added later.

The answers are `repair=yes`, `repair=endings` for the line endings only, and `repair=no`. After a yes,
`--except <path>` leaves single files out.

## When The Script Stops

It stops, with nothing changed, on staged files, on files with real edits, during a merge, rebase, cherry-pick, revert,
or bisect, in a sparse checkout, and when a file changed since the look. Files that differ only in their line endings do
not stop it: on Windows they are often the reason for the run. Report the reason and let the user finish or stash the
work. Never stash, reset, or commit it for them.

## What Each Repair Changes

<div align = "center">

| Repair | Changes | Proof Before The Commit |
| :---: | --- | --- |
| `endings` | Files that git stores with CRLF, and files with the wrong ending on this disk only | For each file, the old bytes with CRLF turned into LF equal the new bytes, and its mode is the same |
| `whitespace` | Tabs at the start of a line, trailing whitespace, and the newline at the end | Nothing but that whitespace differs. For Python and JSON, the syntax tree or the data is the same too |

</div>

Each repair either reaches its end or leaves nothing behind. When a proof fails, when another program changes a file in
the meantime, or when a hook of the project rejects the commit or changes files inside it, every file is put back and
the script stops. Report the reason. For a hook, ask the user before you repeat the call with `--skip-hooks`.

Links, submodules, files in Git LFS, binary files, vendored folders, and folders marked `-text` take no part. A private
file, such as `.vscode/settings.json` or `.env.production`, and a file over 5 MB get their line endings repaired when
git tracks them, and nothing from a private file is printed. The whitespace of `.vscode/settings.json` is only checked
after a yes to reading it, and that of a `.env` file or of a file over 5 MB never.

## Whitespace That Is Content

Whitespace inside a string, a heredoc, a template, or a data block belongs to the program. What the script can prove
differs by language:

  * **Python and JSON**: it leaves the lines inside a string alone and repairs the rest. A file that does not parse gets
    its line endings repaired, and nothing else.
  * **Every other language**: a file with a string, a heredoc, or a block over several lines gets its line endings
    repaired, and nothing else. Its other findings are listed as `left`, with the line and the reason.
  * **Markdown**: the lines inside a fenced code block stay as they are, and the rest is repaired.
  * **A tab in the middle of a line** is never changed.

For a file that is listed as `left`, ask the user, and name the lines. When they want it repaired as well, repeat the
step with `--include <path>`. Do not edit the lines yourself, and do not read a yes for one file as a yes for others.

A file with a lone CR, or with a doubled one (`\r\r\n`), is not converted either. It is repaired only when the user
names it with `--include`.

## Afterwards

  * `git blame` would name the repair commits for every repaired line. `blame` lists them in `.git-blame-ignore-revs`.
    GitHub reads that file by itself, and GitLab after a checkbox. For local use the output prints a setting that the
    user runs.
  * The repair commits must not be squashed or rebased later, because that changes their hashes. In a project that
    merges that way, add the hashes of the merged commits in a follow-up instead.
  * The way back, as long as nothing was pushed, is the commit that `write` named as the start of the run. Print
    `git reset --hard <commit>` for the user only when they ask for it, and say that it discards local changes.

</div>
