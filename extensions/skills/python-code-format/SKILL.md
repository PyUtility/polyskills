---
name: python-code-format
description: >-
  Governs all Python code formatting, editing, reviews, modification, and creation from scratch. Always read the file in
  full before writing or modifying Python code, even for a small change. Use this skill when a user asks to create,
  edit, update, review or modify any content of a '*.py' file, or any Python code in a project that references this
  skill. It runs alone and starts no agent. Only when the user passes --full-suite does it also run the Python agent
  suite in phase order.
argument-hint: "[--full-suite] [--single-file-mode [--code-linting ON|TEMPLATE|OFF]]"
---

<div align = "center">

# Python Code Format

</div>

<div align = "justify">

This skill analyzes Python coding patterns and applies them consistently when creating, editing, or modifying Python
files. The skill is to be used when you are working with a `*.py` file extension.

## Getting Started

The default indentation is 4 spaces. Indent with what `.editorconfig` sets for the file, or with the default of this
skill without one, and never write a tab unless `.editorconfig` asks for it. Always use production style coding, and try
to reuse already existing code (DRY principle of coding).

  1. Read the **entire** target file first - understand context, imports, and existing style.
  2. Always follow the PEP 8 standard to write production grade code. Where this skill or the project `.flake8` differs
     from PEP 8 (for example `arg : int` or `ge = 10`), the skill and `.flake8` take precedence.
  3. Always check if .flake8 file is present in the project root and follow the linting standard. Create the file or
     align it with the template as described in the **Flake8 Configuration** section.
  4. Always check if `mypy.ini` file is present in the project root, and create it from the template when it is missing
     as described in the **Mypy Configuration** section.
  5. Run this skill on its own. Start the Python agents only when the user asked for the full suite (see **Full Agent
     Suite**).
  6. When the user passed `--single-file-mode`, follow **Single File Mode**: it takes precedence over steps 3 and 4
     and over the reading of resources.
  7. Apply every rule before generating output. Read the entire skill file.

Never skip reading the skill or its resources even for small changes; only `--single-file-mode` limits the resources
you read.

## Full Agent Suite

By default this skill works alone: it never starts, looks for, or asks about an agent. When the arguments the user gave
include `--full-suite` (`/python-code-format --full-suite` in Claude Code, `$python-code-format --full-suite` in Codex),
or the user asks for the full Python agent suite, read [rules/full-suite.md](rules/full-suite.md) in full and
follow it. It routes the task to the Python agents of [PyUtility/polyskills](https://github.com/PyUtility/polyskills)
and runs only the ones the task needs, in phase order, while the main session implements the change with this skill.

## Single File Mode

When the arguments the user gave include `--single-file-mode` (`/python-code-format --single-file-mode` in Claude
Code, `$python-code-format --single-file-mode` in Codex), read [rules/single-file-mode.md](rules/single-file-mode.md)
in full before anything else and follow it. The flag asks for an edit to one file other than an `__init__.py`: the
skill edits only that file, writes no other file in the project, and gives a file without a header a default header of
its own. Its `--code-linting ON|TEMPLATE|OFF` argument sets the linting, `OFF` by default, and only `TEMPLATE` reads a
template. It takes precedence over the rest of this skill wherever the two differ.

## Naming Convention

<div align = "center">

| Element/Attribute Name | Naming Convention | Example Names | Additional Remark(s) |
| :---: | :---: | :---: | --- |
| Module Files | `snake_case` | `calendar.py` | Try to use single word names. |
| Class Names | `PascalCase` | `LeavePlanner` `PersonConstruct` | |
| Function Names | `snake_case` | `long_weekends()` | |
| Private Method | `_leading_underscore` | `_generate_key` | Never use `__name__` - it is reserved for Python special methods. |
| Variable Names | `snake_case` | `first_name` | |
| Constants or ENUM Members | `SCREAMING_SNAKE_CASE` | `MONDAY` | |
| Loop/Comprehension Variables | Short Meaningful Name | `cur` `idx` `nxt` `key` `value` | |

</div>

IMPORTANT: If any code file or module is following a different naming convention (like `camelCase`) then preserve the
original format and write accordingly.

Try to use `enum.Enum` for constants that need to be grouped.

## Critical & Mandatory Rules

These rules are critical and mandatory. Always double check these rules are followed and maintained across the code or
module directory. The rules are always mandatory.

### File Header Rules

Every `*.py` file must begin with a module-level docstring that must follow the `reStructuredText` and `sphinx` rules.
The code documents will be generated using `sphinx` with `myst_parser` extension. Always follow the basic snippet.

```python
# -*- encoding: utf-8 -*-

"""
<Multi-paragraph description: what the module does, why it exists,
how it fits in the package architecture, and any important usage
notes. Always use proper sentence casing.>

:NOTE: <Any critical behavioral notes or caveats.>
"""

import ...
```

With `--single-file-mode`, the header in [rules/single-file-mode.md](rules/single-file-mode.md) replaces this snippet.

Rules for import statements:

  * Standard library first, then third-party, then local imports.
  * Use standard alias names for module imports (like `import datetime as dt` `import pandas as pd`)
  * Always use absolute package paths - no relative imports.

### Line Length

Keep every line within **70 characters** by default. A line may extend up to the **hard maximum of 88 characters** only
for long words and links (a URL, a long identifier, or a file path) that cannot be split. When the project `.flake8`
sets a different `max-line-length`, the stricter of the two values is the hard maximum.

### Type Hinting

Always use type hints for input attributes and output for functions. Always place a space before and after the colon and
equal sign for type hints. When a signature does not fit on one line, break after the opening bracket, indent the
parameters one level deeper than `def`, and put the closing bracket with the return type on its own line at the `def`
indentation. Example:

```python
def function(arg1 : int, arg2 : str, ..., argN : int = 10) -> float:
    ...


def function_with_kwargs(
    arg1 : int, arg2 : str, ..., argN : int = 10, **kwargs
) -> float:
    ...
```

If a function does not return anything, then explicitly mention `-> None` in output type hint. Always annotate **every**
parameter and return type. For Python 3.9 and later use built-in generics (`list[int]`, `dict[str, int]`,
`tuple[int, ...]`) and `collections.abc.Callable`. Use the `typing` aliases (`List`, `Dict`, `Tuple`, `Callable`) only
when the project supports an older Python version (check `requires-python` in `pyproject.toml`) or the file already
uses them.

### Keyword Arguments & Field Constraints - Spacing Rule

Always place spaces around every mathematical operator. Aligning the `:` of annotations or the `=` of assignments across
a block of related lines is allowed (flake8 `E203` and `E221` are ignored). Examples of spacing around keywords, field
constraints, and alignment are as below.

```python
...

from pydantic import Field

x = (10 + 20) / 30
y : float = Field(..., ge = 0, le = 100)

first_name : str = "John"
age        : int = 30
```

### Docstring Format

Use `reStructuredText` style docstring always. Ensure that you always use `-` instead of `—` (never use em dash -
mandatory). Examples of docstring style for different sections are as below:

```python
def function(...) -> ...:
    """
    <Multi-paragraph that explains what the function does in brief and
    its intended usage. Explain why the function exists, what it does,
    any algorithm details and examples of usage in code-blocks if
    helpful. Can span multiple paragraphs if necessary.>

    :type  arg1: int
    :param arg1: Lorem ipsum dolor. Lorem ipsum dolor. Lorem ipsum
        dolor. Lorem ipsum dolor. Lorem ipsum dolor.

    :type  arg2: float
    :param arg2: ...

    **Keyword Arguments**

    <Short 2-3 lines explaining the usage and importance of keyword
    argument for the function.>

        * **kwarg1** (*int*): Lorem ipsum dolor. Lorem ipsum dolor.
            Lorem ipsum dolor. Lorem ipsum dolor. Lorem ipsum dolor.

        * **kwarg2** (*int*): ...

    **Example Usage**

    <For each example, provide a short 2-3 lines summary about the
    example and then use code-block.>

    .. code-block:: python

        ...

    :raises ...: Lorem ipsum dolor. Lorem ipsum dolor. Lorem ipsum
        dolor. Lorem ipsum dolor. Lorem ipsum dolor.

    :rtype:   <type>
    :returns: Lorem ipsum dolor. Lorem ipsum dolor. Lorem ipsum dolor.
        Lorem ipsum dolor. Lorem ipsum dolor. Lorem ipsum dolor.
    """

    ...


class ClassName:
    """
    <Multi-paragraph explaining what the class does, always try to
    use a base class architecture using ``abc.ABC`` to provide
    abstract and then inherit features to concrete class. The
    docstring can span multiple paragraphs.>

    :type  arg1: ...
    :param arg1: ...
    """

    def __init__(self, ...) -> None:
        ...


    def function(self, ...) -> ...:
        """
        <Follow the same function style docstring. Always explain what
        the function does.>
        """

        ...


    @property
    def my_property(self) -> ...:
        """
        <Follow the same function style docstring. Always explain what
        the function does.>
        """

        ...
```

Rules for docstring documentation:

  * Opening `"""` on its own line with the text starting on the next line, closing `"""` on its own line.
  * For attribute annotation use `:type  param: <type>` (two spaces before param name for alignment) followed by
    `:param arg: ...`. Always place one blank line between description and param block.
  * Separate every block (description, parameters, keyword arguments, examples, raises, and returns) with one blank
    line, and indent the continuation lines of a field by four spaces.
  * `:rtype:` then `:returns:` for return documentation. Also, use `:raises ...:` to document errors (if any) for the
    function.
  * If the function returns `None` (i.e. annotated `-> None`), omit the `:rtype:` and `:returns:` block entirely - do
    not document a `None` return.
  * Use double backticks for inline code in docstrings (for example ``` ``value`` ```). Use `:mod:`, `:class:`, `:func:`
    roles as in reStructuredText for cross-references.
  * Separate methods inside a class with two blank lines (flake8 `E303` is ignored).

### Comment Style

Do not put in-line comments unless the function block does a non-standard operation. Do not put comment to separate out
blocks of code unless you are explicitly asked to do so. Always use special tags as below for in-line comments when
doing a code refactoring or there is a major change (ignore for small changes).

```python
# ! critical / important note - something the reader must not miss
# ? informational note - explains a decision or points to a reference

# regular single-line comment - plain explanation
```

Do not add dated change annotations, such as `..versionchanged::`, unless the user asks for them. Never add comments
explaining obvious code. Only comment where intent is non-obvious, or does not follow standard approach. A single space
before an inline comment is allowed (flake8 `E261` is ignored).

### Comprehension Patterns

Keep a simple `list` or `dict` comprehension on one line, and split it across multiple lines only when it does not fit
the line limit. Never place a space just inside the brackets or braces (flake8 `E201` and `E202`). Example:

```python
days = [day for day in ... if ...]
days = {key : value for key, value in ... if ...}
```

### Avoid Global Variables

Never define a global variable: a name assigned at module level, such as `GLOBAL_VARIABLES = {...}` or a lookup table
that a single function reads. A global is never the obvious or production grade choice. Any code can change it, it
hides what a function depends on, and it lives as long as the process. Keep every value in the narrowest scope that
uses it:

  * A value that one function or method needs is a local variable of that function.
  * A value that the caller decides is a parameter, with a default value when one applies.
  * A value that an object keeps between calls is an attribute of the instance, set in `__init__`.

For example, a lookup that only a property reads belongs inside that property. Never write it as below:

```python
from enum import Enum


class Weekday(Enum):
    MONDAY = 1
    TUESDAY = 2


    @property
    def label(self) -> str:
        return LABELS[self]


LABELS : dict[Weekday, str] = {
    Weekday.MONDAY : "Mon", Weekday.TUESDAY : "Tue"
}
```

Write the lookup as a local variable of the property instead:

```python
from enum import Enum


class Weekday(Enum):
    MONDAY = 1
    TUESDAY = 2


    @property
    def label(self) -> str:
        labels : dict[Weekday, str] = {
            Weekday.MONDAY : "Mon", Weekday.TUESDAY : "Tue"
        }

        return labels[self]
```

Inside an `enum.Enum`, do not move the lookup into the class body either, as Python turns that assignment into one more
member, and do not name the property `value`, which hides the value of every member.

Constants and configuration are the only exception, and they never sit at the top of the module that uses them: put
them in the `config/` sub-package, such as `module/config/static.py` or `module/config/constant.py`. When the package
has no `config/` yet, ask the user before creating it. Module metadata that this skill asks for, such as `__version__`
in the top `__init__.py`, is not a global variable.

**Guard rail.** When no other way remains than a module-level variable outside `config/`, ask the user for confirmation
before writing it, and name the variable and the reason no narrower scope works. Never add one silently.

## Module Structure & Rules

When working on a module, the following additional rules must be followed. A typical Python module directory structure
with important files is as follows:

```shell
.github/
    CODEOWNERS
    workflows/
        linting.yml # checks for code linting using .flake8
        publish.yml # auto-publish package in PyPI on GitHub Release
module/
    __init__.py
    api.py # public functions of the package
    config/ # constants and configuration, never module globals
        __init__.py
        constant.py
        static.py
    submodule/
        __init__.py
        ...
    ...
    error/
        __init__.py
        exceptions.py
        warnings.py
    tests/
        __init__.py
        ...
.flake8
.gitignore
mypy.ini
pyproject.toml
...
```

### Flake8 Configuration

The `.flake8` file in the project root is the linting standard for the code. The default configuration is
[`resources/.flake8.template`](./resources/.flake8.template), and its `extend-ignore` codes allow the spacing,
alignment, and blank line rules of this skill. Check the project root before writing any code and act as below:

  * **File is missing** - create `.flake8` from the template in the exact same layout. Replace `<package>` with the
    package name and `<additional-directory>` with a directory to skip (or remove that entry).
  * **File does not follow the template** - adjust it to the template layout (sections, comments, and indentation) while
    respecting every rule that is already in the file. Keep the existing `exclude` or `extend-exclude`,
    `per-file-ignores`, `max-line-length`, and any other option values as they are - only adjust the structure.
  * **Existing `extend-ignore` codes** - never remove a code that is already in the file, even if the template does not
    have it. The final list is always the existing codes expanded with the template codes.
  * **Template codes missing from the file** - always ask the user for confirmation before adding them and proceeding
    further; never add them silently. If the user declines, keep the list as is and write code that passes the existing
    rules.

After writing code, run `flake8` (when available) on the changed files or package directories and fix every reported
violation. Never run a bare `flake8 .` - it also walks any virtual environment that the configuration does not exclude.

### Mypy Configuration

The `mypy.ini` file in the project root is the type checking standard, and it enforces the **Type Hinting** rules. The
default configuration is [`resources/mypy.ini.template`](./resources/mypy.ini.template). Check the project root before
writing any code and act as below:

  * **File is missing** - create `mypy.ini` from the template in the exact same layout. Replace `<x.y>` with the lowest
    Python version in `requires-python` of `pyproject.toml`, `<package>` with the package name, and
    `<additional-directory>` with a directory to skip (or remove that entry).
  * **Plugins** - keep a plugin in `plugins`, with its own section (such as `[pydantic-mypy]` for `pydantic.mypy`), only
    when the package imports the library of that plugin. Remove both when it does not, and remove the `plugins` option
    when no plugin is left. Never add a deprecated plugin, such as the SQLAlchemy or the NumPy plugin.
  * **Per-module sections** - keep a `[mypy-<module>.*]` section (such as `[mypy-asyncpg.*]`) only for a third-party
    module that the package imports, that ships no type hints, and that has no stubs installed. Add one for each such
    module, and prefer installing its stubs (for example `types-PyYAML`) to ignoring the import.
  * **Configured elsewhere** - mypy reads a single configuration file and `mypy.ini` comes first, so a new `mypy.ini`
    silently replaces a `[tool.mypy]` section in `pyproject.toml`, a `[mypy]` section in `setup.cfg`, or a `.mypy.ini`.
    When one of them exists, ask the user before creating `mypy.ini`.
  * **File exists** - keep its settings as they are. When a change starts importing a library that needs a plugin or a
    per-module section, ask the user before adding it; never add it silently.

Keep every comment of `mypy.ini` on a line of its own: configparser reads a comment written after a value as part of
that value, which breaks the option.

### Requirements Files

Create, update, or test a requirements file **only** when the user asks for it - never create one automatically. Then
read [references/requirements.md](references/requirements.md) in full and follow it: it covers the two templates
(`requirements.txt` for runtime, `requirements-dev.txt` for development and linting tools), exact pins, grouping, and
testing the environment in a `venv`.

### Module Level Initialization File

The module level top initialization file (`module/__init__.py`) must follow the below snippet:

```python
# -*- encoding: utf-8 -*-

"""
<Short One-Line Summary of the Module - Use Title Case>
=======================================================

<Multi-paragraph description: what the module does, why it exists,
how it fits in the package architecture, and any important usage
notes. Always use proper sentence casing.>
"""

__version__ = "v1.0.0"

# init-time options registrations, use api.py for public functions

```

Other submodule level initialization files (`module/sub/__init__.py`) must follow the below snippet:

```python
# -*- encoding: utf-8 -*-

"""
<Short One-Line Summary of the Module - Use Title Case>
-------------------------------------------------------

<Multi-paragraph description: what the module does, why it exists,
how it fits in the package architecture, and any important usage
notes. Always use proper sentence casing.>
"""

```

Do not create the directories from the structure above (such as `error/` or `tests/`) unless you are asked to. Always
try to use abstract methods (group abstract class under `submodule/base.py` file) whenever possible such that the code
can be easily extended.

## Quick Checklist Before Generating Python Code

  - [ ] Does the file start with a `# -*- encoding: utf-8 -*-` line and module docstring?
  - [ ] Are imports in the correct order (stdlib → third-party → local)?
  - [ ] Are all imports absolute (no relative imports)?
  - [ ] Do all type-hint annotations use a space before the colon (`name : type`)?
  - [ ] Does every function annotate its return type (`-> None` when nothing is returned)?
  - [ ] Is there a space before and after every mathematical operator?
  - [ ] Does every public method/class/function have a reST-style docstring?
  - [ ] Is there no em dash (`—`) in code, comments, or docstrings?
  - [ ] Are private methods prefixed with a single underscore (`_method`), never wrapped as `__method__`?
  - [ ] Is indentation consistently what `.editorconfig` sets for the file, or 4 spaces without one?
  - [ ] Are lines within the 70-character limit (up to a max. of 88 characters only for long words and links)?
  - [ ] Is PEP production style with DRY principle followed in writing code?
  - [ ] Is every value in the narrowest scope that uses it, with no global variable (constants and configuration only in
    `config/`, any other global only after the user confirmed it)?
  - [ ] Is `.flake8` in the project root and aligned with the template (missing ignore codes confirmed by the user),
    unless `--single-file-mode` was given?
  - [ ] Does the changed code pass `flake8` with the project configuration?
  - [ ] Is `mypy.ini` in the project root (created from the template when missing), with a plugin or a per-module
    section only for a library the package imports, unless `--single-file-mode` was given?
  - [ ] Was a requirements file created, updated, or tested in a `venv` only because the user asked for it?
  - [ ] Does every requirements file follow the templates (exact pins, `### Group ###` headers, `# !` / `# ?` notes)?
  - [ ] Did I start the Python agents only because the user asked for the full suite (`--full-suite`)?
  - [ ] With `--single-file-mode`, did I edit only the target file and write no other file in the project, with
    `.flake8` and `mypy.ini` left as they were?

</div>
