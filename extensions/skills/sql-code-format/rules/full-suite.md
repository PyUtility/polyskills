<div align = "center">

# Full Agent Suite

</div>

<div align = "justify">

Read this file only when the user asked for the full agent suite: `--full-suite` among the arguments of the skill
(`/sql-code-format --full-suite` in Claude Code, `$sql-code-format --full-suite` in Codex), or a request for the full
SQL agent suite in other words. Without that request the skill runs alone and starts no agent.

The suite is six SQL agents from [PyUtility/polyskills](https://github.com/PyUtility/polyskills), in the folder
`extensions/agents/sql/`. A subagent cannot start other subagents, so the main session routes the task, runs only the
agents the task needs in the order of the **Orchestration Matrix**, and implements the change itself with this skill.
The suite is a toolbox, not a fixed pipeline - each task runs only the agents it needs, and every agent applies the
extensions of the detected database flavor.

## Getting Started

  1. Detect the database flavor and version with the **Flavor Detection** table below. When the signals conflict or are
     missing, ask the user; when the server is older than the target of the flavor reference, recommend the upgrade and
     ask before continuing.
  2. Classify the task with the **Task Routing** table and select only the agents that task needs.
  3. Decide how the selected agents run (see **Running The Agents**).
  4. Run the selected agents in phase order, honouring the gates in the **Orchestration Matrix**, and pass the flavor
     and version to every agent. A gate applies only between agents that actually run for the task.
  5. Implement Phase 2 in the main session with this skill and its flavor reference.
  6. Report the flavor, which agents ran, which were skipped and why, and the outcome of every gate.

## Running The Agents

<div align = "center">

| Situation | What To Do |
| :---: | --- |
| Your tool lists the agents and can start subagents | Start each selected agent as a subagent when its phase begins. Pass it the task, the flavor and version, the plan, and the report of the phase before it. |
| The agent files are present, but your tool cannot start subagents | Do each phase yourself: read the agent's file in full when its phase begins and follow it. An agent whose `tools` list has no `Write` or `Edit` is read-only, so its phase edits nothing. |
| The agents are missing | Tell the user once which agents are missing and where they come from, and ask how to go on (see below). |

</div>

The agents are present when your tool lists them, or when their files sit in a folder your tool reads agents from. Look
only where your own tool looks.

When they are missing, offer two options and recommend the first:

  1. **Install the suite.** Once the user agrees, fetch the folder into the folder your tool reads agents from (in
     Claude Code, `~/.claude/agents/` or `<project>/.claude/agents/`), and check that the tool lists the agents before
     going on:

     ```shell
     $ pip install polyskills
     $ polyskills manager https://github.com/PyUtility/polyskills --source ./extensions/agents \
           --name sql --destination <agent folder of your tool>/sql agents
     ```

  2. **Continue with the skill alone.** Implement the change with this skill, and say in the final report that the
     agent phases were skipped.

Never install anything without the user's agreement.

## Flavor Detection

<div align = "center">

| Flavor | Signals in the Repository |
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

| Task | Agents to Run (in order) | Agents to Skip |
| :---: | --- | --- |
| Trivial edit (typo, header text, one-line fix) | None - the main session and the skill are enough | All agents |
| New schema or object (table, view, function, type) | Planning, implementation, reviewer, testing | Debugger unless a failure appears; optimization unless asked |
| Migration of an existing database | Planning, implementation, reviewer, testing (upgrade and re-run test) | Optimization unless asked |
| Failing query, script, or migration | Debugger (on the failing code), the fix, reviewer, testing (regression test) | Planning unless the fix spans several files |
| Seed data change | Implementation, reviewer | All others |
| Code review request | Reviewer | All others |
| Slow query or index request | Testing (only if no green suite exists), optimization | Planning unless the change spans several files |
| Writing or extending tests | Testing | All others |
| Security audit or permission change | Security | All others |

</div>

Add the security agent to any task whose diff touches an attack surface - dynamic SQL, `GRANT` and `REVOKE`, roles and
users, definer rights (`SECURITY DEFINER`, `EXECUTE AS`, `DEFINER`), row-level security, masking or encryption, columns
of personal or financial data, or schema ownership. Never start an agent only because it exists in the suite.

## Orchestration Matrix

<div align = "center">

| Phase # | Agent | DAG Mode | Phase Dependency | Code Writing |
| :---: | :---: | :---: | :---: | :---: |
| **1** | `sql-code-planning` | SEQUENTIAL (alone) | - | NO (Write Plans + TODOs + Checklist) |
| **2** | (*implementation by the main agent*) | SEQUENTIAL | PHASE 1 | YES |
| **3A** | `sql-code-reviewer` | PARALLEL with 3B | PHASE 2 | NO (READ Only) |
| **3B** | `sql-code-debugger` | PARALLEL with 3A | PHASE 2 | NO (READ Only) |
| **4** | `sql-code-testing` | SEQUENTIAL (alone) | PHASE 3A + PHASE 3B (green) | YES (only after correctness gate) |
| **5** | `sql-code-optimization` | SEQUENTIAL (alone) | PHASE 4 (green) | YES (only after correctness gate) |
| **6** | `sql-code-security` | SEQUENTIAL (alone) | PHASE 5 (green) | YES (only after correctness gate) |

</div>

When a phase is skipped, the next selected agent depends on the last phase that ran. In a bug fix, the debugger runs
first against the code that already exists, before the fix is written. Every agent runs against a development or
disposable database - never against production without the user's explicit approval.

## Flavor Extensions

### PostgreSQL

  * DDL is transactional, so a migration runs in one transaction (`psql -1`), except `CREATE INDEX CONCURRENTLY`,
    `VACUUM`, and `CREATE DATABASE`, which are scheduled as separate steps outside it.
  * PostgreSQL 18 is the default target; on an older release, the upgrade is recommended and confirmed first.

### MS-SQL

  * DDL is transactional, but schemas, views, functions, procedures, and triggers must each start a batch, so the plan
    and the review check the `GO` boundaries of every script.
  * Scripts run in `sqlcmd` mode (`sqlcmd -b`), and no object is created in `dbo`.

### MySQL

  * DDL commits implicitly, so nothing can be rolled back as a whole: every change is a small guarded step that can run
    again, and a failure is fixed forward instead of rolled back.
  * There are no schemas inside a database, so objects are grouped by directory, not by schema.

## Quick Checklist

  - [ ] Did the user ask for the full suite, with `--full-suite` or in other words?
  - [ ] Did I detect the flavor and version, and recommend an upgrade before writing for an older release?
  - [ ] Did I route the task and start only the agents it needs?
  - [ ] Did the selected agents run in phase order, with the reviewer and debugger in parallel when both ran?
  - [ ] Did every gate between the selected agents pass before the next agent started?
  - [ ] Did every agent work against a development or disposable database, never production?
  - [ ] When I ran a phase myself, did the phase of a read-only agent edit nothing?
  - [ ] Did I install nothing without the user's agreement?
  - [ ] Did I report the flavor, which agents ran, which were skipped and why, and the outcome of every gate?

</div>
