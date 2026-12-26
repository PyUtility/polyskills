<div align = "center">

# Check

</div>

<div align = "justify">

`/code-environment-setup check` reports what is wrong with the setup of a repository. It changes nothing, asks nothing,
and fetches nothing, so it also fits a script or a CI job.

```shell
$ python3 "<folder>/scripts/environment.py" check
```

## What Counts As A Problem

The call exits with `1` when it finds one of these, and names the file:

  * a file that git stores with the wrong line endings, or that has them only on this disk;
  * tabs at the start of a line, trailing whitespace, or a missing final newline that the repair would change;
  * rules that contradict each other: `.gitattributes` and `.editorconfig` ask for different endings, a script with `#!`
    is checked out with CRLF, binary data is marked as text, or `prek.toml` hides a `.pre-commit-config.yaml`.

## What Is Only A Note

A line that starts with `note:` never changes the exit code. That covers a missing or incomplete configuration file, a
file type without a rule, an ignored file that is still tracked, and a text file that is not UTF-8. An offer the user
declined earlier stays declined; only a new full run asks again.

## Report

  1. Name the problems first, grouped by kind, then the notes that matter for this project. Leave the rest out.
  2. Say what fixes them: a full run of `/code-environment-setup` for files and repairs. Do not start it yourself.
  3. When a file type has no rule yet, a full run adds only the missing block (see [languages](languages.md)).
  4. The settings of VS Code are checked only with `--read-editor-settings`, after a yes. The files it would read are
     named by `look`.

Exit code `2` means that the check could not run. Report the reason after `Stopped:`.

</div>
