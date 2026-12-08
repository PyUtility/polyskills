<div align = "center">

# CHANGELOG.md Layout

</div>

<div align = "justify">

This reference backs the `markdown-format` skill. Read it before creating or restructuring a `CHANGELOG.md`.

## The Template

Build a new `CHANGELOG.md`, or restructure an existing one when the user asks, from
[`resources/CHANGELOG.md.template`](../resources/CHANGELOG.md.template). The template is based on
[Keep a Changelog](https://keepachangelog.com/en/1.1.0/) and carries two variants:

  * **Python project** - keep the `{PYTHON: ...}` text (the project adheres to PEP 440) and the
    `{{ ### FOR PYTHON PROJECT:: ... }}` block, a collapsible `PEP0440` Styling Guide with the PyPI-to-semver mapping
    table.
  * **Non-Python project** - keep the `{NOT PYTHON: ...}` text (the project adheres to Semantic Versioning) and drop the
    Python-only block.

## Filling It In

Detect the variant from the project - a `pyproject.toml`, `setup.py`, or `setup.cfg` marks a Python package. If it is
unclear (no packaging file, or a mixed-language repository), ask the user which variant to use before writing the file.
Then:

  * Remove the variant markers and replace every placeholder (`{repository}`, `v{}`, the release title and date, and
    the `<...>` descriptions).
  * Keep the **Release Note(s)** section and its collapsible legend: 🎉 major feature, ✨ feature enhancement, 🛠️
    patch/fix, ⚙️ code efficiency, and 💣 code refactoring.
  * Give each `major.minor` release a `###` heading, `` ### <Release Title> | `vX.Y.Z` (<yyyy-mm-dd>) ``, followed by a
    short description and a `  * ` list whose items start with the matching legend emoji. Patch (`micro`) releases and
    version identifiers go under `####` headings.
  * Add the newest release at the top of the release notes. Legend emoji start list items - never put them in headings.

</div>
