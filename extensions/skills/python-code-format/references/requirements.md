<div align = "center">

# Requirements Files

</div>

<div align = "justify">

Read this file only when the user asks to create, update, or test a requirements file. Never create one automatically.

## Writing The Files

Use [`requirements.txt.template`](../resources/requirements.txt.template) for runtime dependencies and
[`requirements-dev.txt.template`](../resources/requirements-dev.txt.template) for development and linting tools, and
follow the same convention:

  * Open the file with a header comment that states its purpose and the exact `pip install` command.
  * Pin every package to an exact version (`package==x.y.z`) and write its name as published on PyPI, with any extras
    (for example `PyYAML` or `SQLAlchemy[asyncio]`).
  * Group packages under a `### Group Name ###` header with one blank line between groups, and keep packages without a
    comment in alphabetical order within the group.
  * Explain a package only when the reason is not obvious, in a comment directly above it - `# !` for a pin that must
    not move without re-verification, `# ?` for why or how the package is used. Put one blank line before each comment.
  * Keep development and linting tools in `requirements-dev.txt`, which starts with `-r requirements.txt` - anything in
    `requirements.txt` ships to production.
  * Keep every line of a requirements file within 79 characters.
  * When updating an existing file, apply the convention to the entries you add or change, and keep its existing
    groups, order, and comments unless the user asks to restructure it.

## Testing The Environment

Test the requirements in a virtual environment **only** when the user asks for it (for example "test the environment",
"test the package", or "test the requirements"). Create the environment in a `venv` directory at the project root - if
`venv` already exists, ask the user before reusing or recreating it. Install with the command from the file's header
comment (including any flags such as `--only-binary=:all:`), then check for dependency conflicts:

```shell
$ python -m venv venv
$ venv/bin/python -m pip install -r requirements.txt -r requirements-dev.txt
$ venv/bin/python -m pip check
```

On Windows, use `venv\Scripts\python` in place of `venv/bin/python`. When the user asks to test the package, also run
the project's test suite (for example `venv/bin/python -m pytest`) and `flake8` on the package directories from the same
environment.

## Quick Checklist

  - [ ] Was a requirements file created, updated, or tested in a `venv` only because the user asked for it?
  - [ ] Does every requirements file follow the templates (exact pins, `### Group ###` headers, `# !` / `# ?` notes)?

</div>
