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

  * **`/code-environment-setup` on Windows (2026-12-26).** The suite passes on Windows in CI, but nobody has used the
    command there with real editors. Before it is announced as ready for Windows, run `machine` and `check` there, make
    one edit each in VS Code, Notepad++, SQL Server Management Studio, pgAdmin, and Jupyter, and commit from the VS Code
    button. `git diff --stat` has to show only the edited lines.
  * **The generated workflows on GitHub (2026-12-26).** `code-environment.yml` passed there in this repository, without
    its secret scan. `dependency-audit.yml` ran only as scripts in a local shell.
  * **Adaptive formatting in SQL Server Management Studio (2026-12-26).** Visual Studio has the option under Text Editor
    > Advanced. Its place in Management Studio is not confirmed.

## Known Defects

  * `polyskills.md` says two things that the code does not do: `get()` called from Python records no fetch, as only
    `_dispatch()` in `cli.py` records one, and `list_installations()` and `get_installation()` create the directory of
    the database.
  * `SSL_CERT_FILE` has no effect, although `polyskills.md` and the comments in `cli.py` and `sources.py` name it:
    `requests` 2.32 reads only `REQUESTS_CA_BUNDLE` and `CURL_CA_BUNDLE`. This matters behind a proxy that replaces
    certificates.
  * The `manager` example in the root `README.md` for `python-code-reviewer` fails, because the agents are files inside
    `python/`; `--name python` works. The README also says that `--pagination` affects `list`, while only the listing of
    tags uses it, and that the package needs only the standard library, while it needs `requests` and `sqlalchemy`.
  * `manager` accepts only `skills` and `agents`, while `CHANGELOG.md` and `extensions/extensions.md` promise every
    kind. A command is installed as `skills` today.
  * The license link of the root `README.md` points to `(...)`.
  * `extensions/hooks.md` is wrong about the Tasks Checker on two points: it also counts open items that start with `*`
    or `+`, indented or not, and a copy with CRLF line endings exits with 2 instead of 0.
  * `testing.md` names the value `1` for `POLYSKILLS_RUN_LIVE` and `POLYSKILLS_NO_VERIFY`, but any value that is not
    empty turns them on, `0` included.
  * No test compares the two copies of the Better Comments tag template (see `extensions/skills.md`).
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
