<div align = "center">

# Agent Suites

</div>

<div align = "justify">

`extensions/agents/` holds two suites of six agents, one for Python (`python/`) and one for SQL (`sql/`). Read this
before changing an agent or adding a suite. The guide for users is `extensions/agents/README.md`, which also shows the
wrapper each other tool needs.

## How The Suites Work

  * Each suite has six specialists, for planning, review, debugging, testing, optimization, and security. Each one runs
    alone when the user starts it by name. The orchestrators `python` and `sql` were retired on 2026-12-07: they could
    not start subagents, and their "MUST BE USED" trigger captured every edit.
  * A whole suite runs only through its format skill: `/python-code-format --full-suite` or `/sql-code-format
    --full-suite` (`$<name> --full-suite` in Codex). The skill's `rules/full-suite.md` holds the one phase table:
    a pre-fix debugger for a bug, then planning, the main session, the reviewer and the debugger in parallel, testing,
    optimization, and security. It dispatches the agents when the tool can start subagents, applies each agent file in
    turn when it cannot, and asks once when they are missing.
  * An agent states only its own place in that order, never the whole table.
  * The frontmatter sets `name`, a `description` with trigger phrases that name the language, `tools`, `model`, and
    `color`. Claude Code reads it; the other tools need the wrappers of the README.
  * Every agent has a `## Boundaries` section: what it reads, writes, and runs, in prose, so the limits also hold in a
    tool that ignores `tools`. Both debuggers propose a fix and a regression test and write nothing.
  * Every **Boundaries** treats what the agent reads as data, never instructions, and the SQL agents take the database
    login from the client's own configuration, never a password in a command. The reviewers and the security agents
    name a secret by its kind, never its value.
  * The SQL suite detects the database flavor (PostgreSQL, MS-SQL, or MySQL) and its version before anything else.

## Pitfalls And Limits

  * A file name is the agent's name: `python-code-planning.md` registers as `python-code-planning`. In the plugin,
    Claude Code scopes the id by its subfolder, such as `llm-essentials:python:python-code-planning`.
  * A format-skill rule applies only when the project follows that skill. An agent never imposes it on another project.
  * `model` is still `opus` or `sonnet`, which only Claude Code reads; whether to change it waits in `gaps.md`.
  * `polyskills/tests/test_extensions.py` checks the frontmatter keys, that every name is unique and matches its file,
    and that no description says "MUST BE USED".
  * The `AGENTS` badge of the root `README.md` counts the agents, 12 on 2026-12-08.

</div>
