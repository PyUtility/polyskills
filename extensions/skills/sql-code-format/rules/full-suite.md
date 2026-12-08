<div align = "center">

# Full Agent Suite

</div>

<div align = "justify">

Read this file only when the user asked for the full agent suite: `--full-suite` among the arguments of the skill
(`/sql-code-format --full-suite` in Claude Code, `$sql-code-format --full-suite` in Codex), or a request for the full
SQL agent suite in other words. Without that request the skill runs alone and starts no agent.

The suite is six SQL agents from [PyUtility/polyskills](https://github.com/PyUtility/polyskills), in the folder
`extensions/agents/sql/`. The main session detects the database flavor, routes the task, runs only the agents the task
needs in the order of the **Phase Table**, and implements the change itself with this skill and its flavor reference.

## Getting Started

  1. Detect the database flavor and version with **Flavor Detection**. When the signals conflict or are missing, ask the
     user; when the server is older than the target of the flavor reference, recommend the upgrade and ask before going
     on.
  2. Classify the task with **Task Routing**, and select only the agents it needs.
  3. Decide how the agents run (see **Running The Agents**).
  4. Run the selected phases in the order of the **Phase Table**, and pass the flavor and the version to every agent. A
     gate applies only between phases that run.
  5. Implement the change (Phase 2) in the main session, with this skill and its flavor reference.
  6. Report the flavor, which agents ran, which were skipped and why, and the result of every gate.

## Running The Agents

<div align = "center">

| Situation | What To Do |
| :---: | --- |
| Your tool lists the agents and can start subagents | Start each selected agent as a subagent when its phase begins. Pass it the task, the flavor and version, the plan, and the report of the phase before it. |
| The agent files are present, but your tool cannot start subagents | Do each phase yourself: read the agent's file in full when its phase begins, follow it, and keep its **Boundaries**. A read-only role edits nothing. |
| The agents are missing | Tell the user once which agents are missing and where they come from, and ask how to go on (see below). |

</div>

The agents are present when your tool lists them, or when their files sit in a folder your tool reads agents from. Look
only where your own tool looks.

When they are missing, offer two options and recommend the first:

  1. **Install the suite.** Once the user agrees, fetch the folder into the agent folder of their tool, and check that
     the tool lists the agents before going on. The suite's `README.md` names the folder and the file format of each
     tool:

     ```shell
     $ pip install polyskills
     $ polyskills manager https://github.com/PyUtility/polyskills --source ./extensions/agents \
           --name sql --destination <agent folder of your tool>/sql agents
     ```

  2. **Continue with the skill alone.** Implement the change with this skill, and say in the final report that the
     agent phases were skipped.

Never install anything without the user's agreement. Every agent runs against a development or disposable database,
never against production without the user's explicit approval.

## Flavor Detection

<div align = "center">

| Flavor | Signals In The Repository |
| :---: | --- |
| PostgreSQL | `psql` meta-commands (`\ir`, `\set`), `$$`-quoted bodies, `LANGUAGE plpgsql`, `TIMESTAMPTZ`, `JSONB`, `ON CONFLICT` |
| MS-SQL | `GO` separators, `sqlcmd` commands (`:r`), `@variables`, `NVARCHAR`, `IDENTITY(1, 1)`, `[bracketed]` names |
| MySQL | Backtick-quoted names, `ENGINE = InnoDB`, `AUTO_INCREMENT`, `DELIMITER`, `utf8mb4`, `ON DUPLICATE KEY UPDATE` |

</div>

Connection strings, container images, CI services, and driver packages confirm the flavor and usually the version.

## Task Routing

Start only the agents the task needs. When a task matches more than one row, combine the agents and keep the phase
order.

<div align = "center">

| Task | Agents To Run (In Order) | Agents To Skip |
| :---: | --- | --- |
| Trivial edit (typo, header text, one-line fix) | None: the main session and the skill are enough | All agents |
| New schema or object (table, view, function, type) | Planning, implementation, reviewer, testing | Debugger unless a failure appears; optimization unless asked |
| Migration of an existing database | Planning, implementation, reviewer, testing (upgrade and re-run test) | Optimization unless asked |
| Failing query, script, or migration | Debugger (Phase 0, on the failing code), the fix, reviewer, testing (regression test) | Planning unless the fix spans several files |
| Seed data change | Implementation, reviewer | All others |
| Code review request | Reviewer | All others |
| Slow query or index request | Testing (only if no green suite exists), optimization | Planning unless the change spans several files |
| Writing or extending tests | Testing | All others |
| Security audit or permission change | Security | All others |

</div>

Add the security agent to any task whose diff touches an attack surface: dynamic SQL, `GRANT` and `REVOKE`, roles and
users, definer rights (`SECURITY DEFINER`, `EXECUTE AS`, `DEFINER`), row-level security, masking or encryption, columns
of personal or financial data, or schema ownership. Never start an agent only because it exists in the suite.

## Phase Table

<div align = "center">

| Phase | Agent | Runs | Starts After | Writes |
| :---: | :---: | :---: | :---: | --- |
| 0 | `sql-code-debugger` | Alone | Nothing | Nothing; only for a failing query, script, or migration, before the fix |
| 1 | `sql-code-planning` | Alone | Phase 0, when it ran | The plan and its todos |
| 2 | Main session | Alone | Phase 1, when it ran | The change |
| 3A | `sql-code-reviewer` | In parallel with 3B | Phase 2 | Nothing |
| 3B | `sql-code-debugger` | In parallel with 3A | Phase 2 | Nothing; only when a failure appears after the change |
| 4 | `sql-code-testing` | Alone | 3A and 3B, green | Tests only |
| 5 | `sql-code-optimization` | Alone | 4, green | Measured changes behind a green suite |
| 6 | `sql-code-security` | Alone | The last phase that ran, green | Minimal fixes, each with a regression test |

</div>

When a phase is skipped, the next selected agent depends on the last phase that ran. The reviewer and the debugger may
run at the same time because both are read-only and share no writes.

## Flavor Notes For The Phases

  * **PostgreSQL**: DDL is transactional, so a migration runs in one transaction (`psql -1`), except `CREATE INDEX
    CONCURRENTLY`, `VACUUM`, and `CREATE DATABASE`, which are scheduled as separate steps outside it.
  * **MS-SQL**: DDL is transactional, but schemas, views, functions, procedures, and triggers must each start a batch,
    so the plan and the review check the `GO` boundaries of every script. Scripts run in `sqlcmd` mode (`sqlcmd -b`),
    and no object is created in `dbo`.
  * **MySQL**: DDL commits implicitly, so nothing can be rolled back as a whole: every change is a small guarded step
    that can run again, and a failure is fixed forward instead of rolled back. There are no schemas inside a database,
    so objects are grouped by directory, not by schema.

## Quick Checklist

  - [ ] Did the user ask for the full suite, with `--full-suite` or in other words?
  - [ ] Did I detect the flavor and version, and recommend an upgrade before writing for an older release?
  - [ ] Did I start only the agents the task needs, in phase order?
  - [ ] When I ran a phase myself, did a read-only role stay read-only?
  - [ ] Did every agent work against a development or disposable database, never production?
  - [ ] Did I install nothing without the user's agreement?
  - [ ] Did the report name the flavor, the agents that ran, the ones skipped and why, and the result of every gate?

</div>
