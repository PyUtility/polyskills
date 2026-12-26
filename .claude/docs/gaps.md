<div align = "center">

# Known Gaps

</div>

<div align = "justify">

What the documents could not settle, and what the repository gets wrong today. Nothing here was fixed on a guess: each
item waits for the owner. Remove an item once it is resolved.

## Open Questions

  * **Plugin versions.** The three plugin manifests say `2.0.0` while the package is `v2.1.0`. It is not settled
    whether the plugin keeps a version of its own.
  * **Agent `model` values (D7, held on 2026-12-07).** Every agent sets `model: opus` or `model: sonnet`, which only
    Claude Code reads. The choice is `inherit`, which Cursor and Gemini CLI also accept, or no key at all.
  * **What `..versionrelease::` marks.** On 2026-12-08 the owner kept the tag, so the Better Comments hook template
    and `code-modification-rule` both color it. No document says what it marks, so the skill never writes it.
  * **Facts not verified (2026-12-07).** The OpenAI documentation is blocked on this network, and no MySQL server was
    at hand:
      * Whether Codex limits a skill description to 500 characters. Every description is under 1,024, but 11 of the
        13 are over 500, all but `dbml-code-format` and `python-code-format`.
      * Whether the `skills` key of the Codex plugin manifest takes a list. If it does, `./commands/` can ship
        the three commands; `AGENTS.md` documents a manual install until then.
      * Whether Claude Code resolves the plugin's scoped agent ids, such as `llm-essentials:python:<name>`, when a
        body names the bare agent. Check with `/agents` after installing the plugin.
      * The MySQL 8.4 behaviour of the corrected `mysql.md` DDL, and whether Cursor lists agents in subfolders.
  * **The `tests/__init__.py` of the Better Comments hook (2026-12-08).** `python-code-format` underlines the title
    of a top `__init__.py` with `=` and of a sub-package with `-`. The hook folder is not a package, so `tests/` is a
    top package and keeps `=`, yet it has no `__version__`, which the top snippet asks for.

  * **`/code-environment-setup` on Windows (2026-12-26).** The suite ran on macOS only. Before the command is announced
    as ready for Windows, run `machine` and `check` there, make one edit each in VS Code, Notepad++, SQL Server
    Management Studio, pgAdmin, and Jupyter, and commit from the VS Code button. `git diff --stat` has to show only the
    edited lines.
  * **The generated workflows on GitHub (2026-12-26).** Their scripts ran in a local shell, and zizmor accepts the
    files, but neither workflow has run on GitHub yet.
  * **Adaptive formatting in SQL Server Management Studio (2026-12-26).** Visual Studio has the option under Text Editor
    > Advanced. Its place in Management Studio is not confirmed.
  * **This repository has not been repaired (2026-12-26).** Git stores 163 of its files with CRLF. The first use of
    `/code-environment-setup` here waits until the command is committed.

## Known Defects

  * `README.md` links to `./library/agents/` and `./library//skills/`, which do not exist. The folders are
    `extensions/agents/` and `extensions/skills/`.
  * The `list` example in `README.md` shows four skills; the repository has twelve.
  * `CHANGELOG.md` points its commit log at `PyUtility/autoholidays`, another repository.
  * `tests.yml` passes `GITHUB_TOKEN` to raise the rate limit but never sets `POLYSKILLS_RUN_LIVE`, so CI runs no live
    test.
  * `SupportedTools` in `polyskills/apps/tools.py` lists only Claude Code and GitHub Copilot, and its docstring still
    promises a converter to prompts that does not exist. The CLI help no longer claims one.
  * `polyskills/apps/__init__.py` and `polyskills/error/warnings.py` are empty, so they lack the docstring that
    `python-code-format` asks of every file: a titled one for the sub-package, a plain one for the module.

</div>
