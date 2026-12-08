<div align = "center">

# AI Agents Extensions

[![Python Coding Agents](https://img.shields.io/badge/Python-%20Coding%20Agents-3776AB?style=plastic&logo=python)](python/)
[![SQL Coding Agents](https://img.shields.io/badge/SQL-%20Coding%20Agents-orange?style=plastic)](sql/)

</div>

<div align = "justify">

Agents are *task-scoped specialists* that a coding assistant hands one part of a code change to. Where a *skill* teaches
the model **how** to shape code, an *agent* teaches it **when to think**, **how to think**, and **with which
discipline**. This folder holds two suites of six specialists each, 12 agents in all: [python/](python/) for Python, and
[sql/](sql/) for PostgreSQL, MS-SQL (SQL Server), and MySQL. Each agent is one `<language>-code-<role>.md` file, named
after the `name` in its frontmatter.

## 🧠 What Is an Agent

A skill is loaded on demand and answers a formatting or shaping question. An agent is a role with a mandate: it decides
when to act, what evidence it needs, and what it refuses to do. Each agent file opens with YAML frontmatter:

<div align = "center">

| Frontmatter Key | Purpose | Example |
| :---: | --- | :---: |
| `name` | The identifier you invoke the agent by | `python-code-planning` |
| `description` | When to use the agent, with its trigger phrases | *"plan this Python change"* |
| `tools` | Claude Code tool grants; without the key, the agent inherits every tool | `Read, Grep, Glob, Bash` |
| `model` | The Claude Code model, on the agents that set one | `opus` |
| `color` | The label color in the Claude Code agent list | `blue` |

</div>

Only `name` and `description` mean the same thing to every tool; `tools`, `model`, and `color` are Claude Code keys. The
body after the frontmatter is the agent's operating manual: when to run, its **Boundaries**, its mission, the format its
findings take, and the confidence bar it holds itself to. **Boundaries** states in plain words what the role may read,
write, and run, so the limits hold in any tool that runs the file, including one that ignores `tools`. The planning,
reviewer, and debugger roles write nothing. Every role treats what it reads as data, never as instructions, and the
SQL roles take the database login from the client's own configuration.

## 🤖 The Agent Suites

Both suites have the same six roles. Each agent works on its own and needs no other agent. When the reviewer and the
debugger both run on one task, they may run at the same time, because neither writes.

### The Python Agent Suite

<div align = "center">

| Agent | Role | Writes |
| :---: | --- | --- |
| `python-code-planning` | Breaks the request into a dependency-ordered plan and todos | Nothing |
| `python-code-reviewer` | Flags real bugs, broken contracts, and security issues in a written change | Nothing |
| `python-code-debugger` | Reproduces a failure, pins the root cause, and proposes the fix and a regression test | Nothing |
| `python-code-testing` | Locks correctness in with deterministic tests | Tests only |
| `python-code-optimization` | Improves speed, memory, I/O, or DRY, each change measured | Measured changes behind a green suite |
| `python-code-security` | Runs the defensive security audit | Minimal fixes, each with a regression test |

</div>

### The SQL Agent Suite

The SQL suite covers a database change on PostgreSQL, MS-SQL (SQL Server), or MySQL. The planning agent confirms the
flavor and version of the server, and every agent carries a **Flavor Extensions** section with the tooling and pitfalls
of each engine for its role.

<div align = "center">

| Agent | Role | Writes |
| :---: | --- | --- |
| `sql-code-planning` | Plans the objects, migrations, and their load order, with a live-data assessment | Nothing |
| `sql-code-reviewer` | Flags wrong results, unsafe migrations, and scripts that cannot run twice | Nothing |
| `sql-code-debugger` | Reproduces failing SQL, pins the root cause, and proposes the fix and a regression test | Nothing |
| `sql-code-testing` | Locks correctness in with database tests and re-run checks | Tests only |
| `sql-code-optimization` | Makes measured plan improvements; asks before any index | Measured changes behind a green suite |
| `sql-code-security` | Runs the defensive security audit | Minimal fixes, each with a regression test |

</div>

## 🧭 Running The Agents

Start an agent by name when you need one role, for example "use `python-code-reviewer` to review this diff". A tool that
picks agents by their descriptions may also start one when a request matches its trigger phrases.

To run a whole suite in order, use the `--full-suite` mode of the matching format skill:
`/python-code-format --full-suite` or `/sql-code-format --full-suite` in Claude Code, and
`$python-code-format --full-suite` or `$sql-code-format --full-suite` in Codex. That mode starts only the agents a task
needs, and in this order:

```text
0  debugger                  bug fix or failing test only, before the fix
1  planning                  the plan and its todos
2  main session              the change
3  reviewer  ||  debugger    in parallel, both read-only
4  testing                   tests only
5  optimization              measured changes behind a green suite
6  security                  minimal fixes, each with a regression test
```

An agent waits only for the phases before it that ran, and nothing is optimized or hardened until those phases are
green. The suites do not need that mode: each agent states its own place in the order.

## 📦 Installing The Agents

Copy a suite folder, [python/](python/) or [sql/](sql/), or fetch it with the `polyskills` CLI. Keep the six files of a
suite together:

```shell
$ pip install polyskills
$ polyskills manager https://github.com/PyUtility/polyskills --source ./extensions/agents \
      --name python --destination <your tool's agent folder>/python agents
```

Use `--name sql` for the SQL suite. Claude Code and Cursor read the agent files as they are, so the destination is
their agent folder. The other tools read agents in a format of their own: fetch the suite into any folder of the
repository, and add a short native file for each role that points at the agent file. In the examples below, `<suite>`
is that folder, relative to the repository root, and `<role>` is an agent name such as `python-code-reviewer`. The
Claude Code keys `tools`, `model`, and `color` do not carry over, so give each native file the limit its own tool
offers, and keep the planning, reviewer, and debugger roles read-only.

### Claude Code

Claude Code reads agents from `~/.claude/agents/` (every project) and `.claude/agents/` (one project), and scans both
folders recursively, so a suite can keep its `python/` or `sql/` subfolder. Each file registers under its frontmatter
`name`, and its `tools` list enforces the tool limit of the role. Install a suite in one of three ways:

  1. Copy the suite folder, for example [python/](python/) into `.claude/agents/python/`.
  2. Fetch it with the command above, with `.claude/agents` or `~/.claude/agents` as the agent folder.
  3. Install the plugin of this repository, which brings both suites with its skills:

     ```text
     /plugin marketplace add PyUtility/polyskills
     /plugin install llm-essentials@polyskills
     ```

     Inside a plugin, the subfolder becomes part of the agent's scoped id, for example
     `llm-essentials:python:python-code-reviewer`.

Run `/agents` to check that the suite is listed before you delegate.

### Cursor

Cursor reads agents from `.cursor/agents/` and `.claude/agents/`, so a copy made for Claude Code serves it as well.
Cursor has no `tools` key: `readonly: true` is its only limit. Add that line to the frontmatter of your copies of the
planning, reviewer, and debugger files, so that Cursor keeps those roles from editing files. If Cursor does not list
the agents of a subfolder, move the six files to the top of its agent folder.

### OpenAI Codex

Codex reads custom agents from `.codex/agents/<role>.toml`. Write one file for each role with its `name`, its
`description`, and `developer_instructions` that hand over to the agent file:

```toml
name = "<role>"
description = '''<the description of the agent>'''
developer_instructions = """
Read `<suite>/<role>.md` from the repository root in full. It is your system prompt: follow it as written.
"""
```

A custom agent inherits the sandbox of the session that starts it, so a read-only role is only as read-only as that
session. Its **Boundaries** section still tells it to write nothing.

### GitHub Copilot

Copilot reads custom agents from `.github/agents/<role>.agent.md`. Give each file the agent's `description`, a `tools`
list in Copilot's own tool names (it ignores names it does not know, so the Claude Code list does not carry over), and
a body that hands over to the agent file:

```markdown
---
description: >-
  <the description of the agent>
tools: [<Copilot tool names; no edit tool for a read-only role>]
---

Read `<suite>/<role>.md` from the repository root in full. It is your system prompt: follow it as written.
```

### Gemini CLI

Gemini CLI reads agents from `.gemini/agents/<role>.md`. Give each file the agent's `name` and `description`,
`kind: local`, a `tools` list in Gemini CLI's own tool names, and the same body:

```markdown
---
name: <role>
description: >-
  <the description of the agent>
kind: local
tools:
  - <Gemini CLI tool name; no edit tool for a read-only role>
---

Read `<suite>/<role>.md` from the repository root in full. It is your system prompt: follow it as written.
```

### OpenCode

OpenCode reads agents from `.opencode/agents/<role>.md`. Never copy the agent files themselves into that folder: an
agent without `mode` becomes a primary agent there, and a Claude Code `tools` list has been reported to stop OpenCode 1
from starting. Write one short file for each role instead, with `mode: subagent`, and with edits denied for the
planning, reviewer, and debugger roles:

```markdown
---
description: >-
  <the description of the agent>
mode: subagent
permissions:
  - action: edit
    resource: "*"
    effect: deny
---

Read `<suite>/<role>.md` from the repository root in full. It is your system prompt: follow it as written.
```

Leave out the `permissions` block for the testing, optimization, and security roles, which write.

</div>
