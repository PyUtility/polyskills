<div align = "center">

# Hooks

</div>

<div align = "justify">

A git hook runs before every commit, whichever tool starts it: a terminal, an editor button, or an assistant. It repairs
pasted text, such as tabs from a database tool, before the text reaches git.

## Always Ask

The command has a template for two setups. **Ask which one to write in every run**, also when the user seems to have no
preference, and never write both. Show this table, with `.pre-commit-config.yaml` first and marked as recommended:

<div align = "center">

| | `.pre-commit-config.yaml` (Default, Recommended) | `prek.toml` (Only When The User Asks For It) |
| :---: | --- | --- |
| **Read by** | [`pre-commit`](https://github.com/pre-commit/pre-commit) and [`prek`](https://github.com/j178/prek) | `prek` only |
| **After a repair** | The commit stops once. The user sees the change, adds the files, and commits again | The repair goes into the same commit, unseen |
| **UTF-16 files** | The commit stops before a repair could damage them | Not repaired, but committed without a notice |
| **Needs** | Python, and a download on first use | One program, which downloads what the hooks need |
| **Maturity** | Established since 2014 | Younger, below version 1.0, already used by large projects |

</div>

Pass the answer as `--set hooks=pre-commit`, `hooks=prek`, or `hooks=none`. Without an answer no hook is written.

## When The User Picks `prek.toml`

`hooks=prek` in the arguments counts as the first yes only. Name these gaps, then wait for a second yes, and pass it as
`--set prek-confirmed=yes`:

  * Anyone who runs `pre-commit` gets no hooks at all.
  * With both files in a folder, `prek` reads only `prek.toml`. Existing hooks have to move into it first, and when the
    user wants to keep the old file, no `prek.toml` is written.
  * A change inside a docstring, or inside a text over several lines in another language than Python, goes into the
    commit without being seen.
  * With `git commit -a`, `git commit -- <path>`, or a merge with conflicts, the commit stops after all.
  * It needs `prek` 0.6.2 or later, and below version 1.0 an update may change how it behaves.
  * Dependabot does not update it, so the user runs `prek update` by hand.

## The Secret Scanner

Ask every time, and suggest yes. With `secrets=yes`, gitleaks stops a commit that holds a password or a key, and the CI
check scans the pushed commits. Name its limits with the question: false alarms happen, a simple password such as
`DB_PASSWORD=summer` is missed, and lock files, SVG, Office, PDF, and UTF-16 files are skipped.

## Linters

The output asks for each linter on its own whether it joins the hook. A linter in the hook only reports. Where code in
that language exists, the suggested answer is no, because the hook would stop each commit that touches a file with a
finding, also in CI. The configuration file of the linter is a separate offer and helps editors either way.

## What The Hook Leaves Alone

  * Files in which whitespace is content, vendored folders, and files that the repair left alone. They are named in the
    hook file, and the overview says how many there are.
  * A Python file in which a repair would change a string that the program uses. The commit stops and the file stays.
  * A tab in a fenced code block of a Markdown file, and a tab in a shell script, which stops the commit instead.
  * The large file check, the private key check, and gitleaks still see all of these files.

**One gap remains; name it when the user decides:** in a docstring, and in a text over several lines in another language
than Python, the hook can still change a tab at the start of a line or a trailing space.

## What Exists Already

<div align = "center">

| Found | What Happens |
| :---: | --- |
| `.pre-commit-config.yaml` | The missing hooks go to its end after a yes. When its layout allows no safe addition, the lines are printed for the user to paste |
| `prek.toml`, or `prek` settings in `pyproject.toml` or `Cargo.toml` | No YAML file is written beside them, because one would hide the other |
| Husky, Lefthook, or another `core.hooksPath` | Nothing is installed. The output names the line for the present script |
| A plain `.git/hooks/pre-commit` | It is kept as `pre-commit.legacy` and still runs |
| Neither program on the machine | The output shows how to install each. Let the user choose, and install neither yourself |

</div>

</div>
