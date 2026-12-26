<div align = "center">

# Languages

</div>

<div align = "justify">

Every generated file gets **only the blocks of the languages the repository uses**. A project without a `Makefile` gets
no rule for one.

## What Counts As In Use

  * a tracked file, or a new one that is not ignored, outside vendored folders such as `vendor/` and `node_modules/`;
  * a file this run is about to write, usually YAML;
  * a language the user names with `languages=python,sql`. It adds to the languages found and removes none.

The known names are the file names in `resources/languages/`, such as `python`, `sql`, `js`, `powershell`, and `yaml`.

## When To Ask

The script asks, and you pass the question on. Never fill in a language by guessing from the name of the project or
from what the user is working on.

<div align = "center">

| Question | When | Answer |
| :---: | --- | --- |
| `languages` | A new project, or no known language found | Names with commas between them |
| `planned.<language>` | `.gitignore` has a section for a language without a file | `yes` or `no` |
| `windows` | No `.bat`, `.cmd`, or PowerShell file exists | `yes` when they are expected: without the rule, the first one is checked out with LF, which `cmd.exe` can misread |
| `width.<language>` | Most files use another indentation than the default | Recommend the width of the project |

</div>

File types the script does not know are listed as a note. They get LF and nothing else. When the user says which
language they are, and it has a record, name that language.

## Defaults

  * LF everywhere, on Windows too. Windows files (`.bat`, `.cmd`, PowerShell, `.reg`, `.sln`) are CRLF on every system.
    Binary files, icons, patches, and snapshots are never converted.
  * Two spaces for Markdown, Mermaid, HTML, CSS, JavaScript and TypeScript, JSON, YAML, and DBML, and four for the other
    languages. A `Makefile` and Go keep their tabs.
  * The width of the project wins: from its `.editorconfig`, or measured in its files after a yes. The command never
    re-indents spaces.

## A Language Added Later

Run the command again. It adds the block of the new language and changes no other one. Until then the files are stored
with LF and nothing else touches them, so the tabs of a first `Makefile` are safe. `check` names a file type that has no
rule yet.

</div>
