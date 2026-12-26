<div align = "center">

# Single File Mode

</div>

<div align = "justify">

Read this file only when `--single-file-mode` is among the arguments of the skill (`/python-code-format
--single-file-mode` in Claude Code, `$python-code-format --single-file-mode` in Codex). The flag says that the user asks
for an edit to one file. A request in other words does not turn this file on.

This file takes precedence over `SKILL.md` wherever the two differ, because it limits what the skill reads and writes.
Every other rule of `SKILL.md` still applies to the code inside the file. Here the scratchpad is the one your tool
gives you, or else a new temporary directory outside the project.

## Getting Started

  1. Settle the target file first (see **The Target File**).
  2. Read `SKILL.md` and this file in full, then the target file in full.
  3. Read no template in `resources/`. Only `--code-linting TEMPLATE` reads one.
  4. Edit the target file, and write no other file in the project (see **One File Only**).
  5. Give a file without a header the default of **File Header**, and leave a header that is already there as it is.
  6. Lint the file as **Code Linting** says, and validate it when the **Guard Rail** applies.

## The Target File

  * When the user names no file, or more than one, ask which file is meant. When the answer names no single file, drop
    this mode for the request and say so.
  * A file that does not exist yet can be the target: create that file and no other.
  * Never run this mode on an `__init__.py`. A request for one is likely a mistake: ask the user to clarify, and do not
    run this mode on that file.

## One File Only

Edit only the target file. Write no other file in the project, which overrides `SKILL.md` as below:

  * Never create, align, or extend `.flake8` or `mypy.ini`. When the project already has them, follow them as they are.
  * Never write any other resource file, such as a `config/` sub-package, a requirements file, an `__init__.py`, or a
    test.
  * Never install a missing tool into the project's environment. Offer a virtual environment in the scratchpad, install
    there only with the user's agreement, and otherwise report the check as skipped.
  * Let no check write into the project. Run `mypy` with `--cache-dir` in the scratchpad, point `PYTHONPYCACHEPREFIX`
    at the scratchpad for any command that imports the file, and add `-p no:cacheprovider` to `pytest`. Check the
    syntax with `ast.parse`, never with `py_compile`, which writes `__pycache__` next to the file even with `-B`.
    `flake8` writes nothing.

A change can break another file without touching it: a function, class, or constant that is renamed, removed, or given
a new signature while another file imports or calls it. Before such an edit, search the project for those uses. When
one exists, stop before editing, name the files that would break, and ask the user how to go on.

## Code That Stays In The File

`SKILL.md` sends constants to a `config/` sub-package and abstract base classes to `submodule/base.py`. In this mode
both stay in the target file:

  * A constant goes at the module level of the file, or under the object it belongs to, such as a class constant in
    `SCREAMING_SNAKE_CASE` of the class that uses it. Inside an `enum.Enum`, keep a lookup out of the class body, as
    **Avoid Global Variables** explains. Any other module-level variable still needs the guard rail of that section.
  * An abstract base class sits in the same file, above the classes that inherit from it.

## Changes Inside The File

Apply the house style to the code the request changes, and leave the rest of the file as it is unless the user asks.
When the file is indented in another way than `.editorconfig` sets for it (4 spaces without one), ask before
re-indenting it: tabs and spaces mixed in one block can raise `TabError`.

## Scripts

When the target file runs as a script, its script code goes in a function named `main()`, and the block under
`if __name__ == "__main__":` only calls it. A name assigned in that block is a module global, which **Avoid Global
Variables** forbids, and the [Python documentation](https://docs.python.org/3/library/__main__.html#idiomatic-usage)
also keeps that block as short as possible.

```python
def main() -> None:
    """
    <What the script does when it runs.>
    """

    ...


if __name__ == "__main__":
    main()
```

When the file already has such a function under another name, keep that name. When the user asks for something else,
follow the request. As **Changes Inside The File** says, move code into `main()` only when the request changes it.

## File Header

A file without a header starts with the header below, which replaces the snippet of **File Header Rules** in
`SKILL.md`:

```python
# -*- encoding: utf-8 -*-

"""
<Single Line Title Case: Title of the Code File>
<Multi-paragraph description: what the module does, why it exists,
how it fits in the package architecture, and any important usage
notes. Always use proper sentence casing.>

:NOTE: <Any critical behavioral notes or caveats.>

@author:  Debmalya Pramanik
@version: v1.0.0
"""

import ...
```

When the user has already written a header in some other format, respect it and do not alter it. When a file gets the
default header, these lines keep their place:

  * A shebang stays on line 1, and the encoding line goes on line 1 or 2 ([PEP 263](https://peps.python.org/pep-0263/)),
    never lower. A file that already has an encoding line keeps it and gets no second one.
  * License or SPDX comments and a `# /// script` block ([PEP 723](https://peps.python.org/pep-0723/)) stay above the
    docstring.
  * After the docstring come `from __future__` imports, then module dunders such as `__all__`
    ([PEP 8](https://peps.python.org/pep-0008/#module-level-dunder-names)), then the other imports.

## Code Linting

`--code-linting <value>` sets how the target file is linted after the change, as in `/python-code-format
--single-file-mode --code-linting TEMPLATE` in Claude Code. It goes with `--single-file-mode` and does nothing without
it. When the value is none of the three below, ask the user which one is meant.

<div align = "center">

| Value | What To Do |
| :---: | --- |
| `OFF` (default) | Lint nothing. A missing `--code-linting` means `OFF`. |
| `ON` | Run `flake8` and `mypy` from the project root, so each finds its configuration the usual way: the project's own, else its defaults. |
| `TEMPLATE` | Copy `.flake8.template` and `mypy.ini.template` from `resources/` into the scratchpad, fill them as **Flake8 Configuration** and **Mypy Configuration** of `SKILL.md` describe, and point the tools at the copies. |

</div>

```shell
# --code-linting ON
$ flake8 <file>
$ mypy --follow-imports=silent --cache-dir <scratchpad>/.mypy_cache <file>

# --code-linting TEMPLATE
$ flake8 --config <scratchpad>/.flake8 <file>
$ mypy --config-file <scratchpad>/mypy.ini --follow-imports=silent \
      --cache-dir <scratchpad>/.mypy_cache <file>
```

`flake8 --config` makes the copy the only configuration flake8 reads, and `--follow-imports=silent` lets mypy read the
modules the file imports without reporting their errors. Fix every violation reported in the target file. Name an
error from any other file in the report, and leave it unfixed.

## Guard Rail

The guard rail applies when your tool reports that the session runs at the `max` effort level or with `ultracode` on
(both in Claude Code), when the user says so, or when the user also passed `--full-suite`. In a tool that reports
neither, only `--full-suite` or the user's own words turn it on. After writing the code, validate the target file in
the scratchpad:

  * Check its syntax with `ast.parse`.
  * Lint it as **Code Linting** says. With `OFF`, the syntax check and the tests of **With The Full Suite** are the
    whole validation.
  * Write every file the validation needs or makes into the scratchpad, never into the project.
  * Fix every violation reported in the target file.

## With The Full Suite

`--full-suite` runs the agents of [full-suite.md](full-suite.md), and in this mode every agent writes only to the
target file. Tell each agent so when you start it. A test, including the regression test of a security fix, goes to
the scratchpad and runs there, with `PYTHONPYCACHEPREFIX` pointed at the scratchpad. Report the tests, and keep none
in the project unless the user asks.

## Quick Checklist

  - [ ] Did the user pass `--single-file-mode` among the arguments of the skill?
  - [ ] Is the target one file that the user named, and not an `__init__.py`?
  - [ ] Did I edit only the target file, and write or install nothing else in the project, not even a cache?
  - [ ] Before renaming, removing, or changing a name that other files use, did I stop and ask, naming those files?
  - [ ] Did I read no template in `resources/`, apart from `--code-linting TEMPLATE`?
  - [ ] Did constants and abstract base classes stay in the target file?
  - [ ] Did I restyle only the code the request changed?
  - [ ] Does a script keep its code in `main()`, or in the entry function it already had, with only the call under
    `if __name__ == "__main__":`?
  - [ ] Does a file that had no header now start with the default header, with the shebang, encoding, license, and
    `__future__` lines in place, and is an existing header unchanged?
  - [ ] Did I lint as `--code-linting` said, with `OFF` when it was missing?
  - [ ] When the guard rail applied, did I validate the file in the scratchpad, with every agent writing only to the
    target file and every test kept in the scratchpad?

</div>
