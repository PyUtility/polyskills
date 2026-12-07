<div align = "center">

# Full Agent Suite

</div>

<div align = "justify">

Read this file only when the user asked for the full agent suite: `--full-suite` among the arguments of the skill
(`/python-code-format --full-suite` in Claude Code, `$python-code-format --full-suite` in Codex), or a request for the
full Python agent suite in other words. Without that request the skill runs alone and starts no agent.

The suite is six Python agents from [PyUtility/polyskills](https://github.com/PyUtility/polyskills), in the folder
`extensions/agents/python/`. A subagent cannot start other subagents, so the main session routes the task, runs only the
agents the task needs in the order of the **Orchestration Matrix**, and implements the change itself with this skill.
The suite is a toolbox, not a fixed pipeline - each task runs only the agents it needs.

## Getting Started

  1. Read the task and classify it with the **Task Routing** table below. Select only the agents that task needs.
  2. Decide how the selected agents run (see **Running The Agents**).
  3. Run the selected agents in phase order, honouring the gates in the **Orchestration Matrix**. A gate applies only
     between agents that actually run for the task.
  4. Implement Phase 2 in the main session with this skill.
  5. Report which agents ran, which were skipped and why, and the outcome of every gate.

## Running The Agents

<div align = "center">

| Situation | What To Do |
| :---: | --- |
| Your tool lists the agents and can start subagents | Start each selected agent as a subagent when its phase begins. Pass it the task, the plan, and the report of the phase before it. |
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
           --name python --destination <agent folder of your tool>/python agents
     ```

  2. **Continue with the skill alone.** Implement the change with this skill, and say in the final report that the
     agent phases were skipped.

Never install anything without the user's agreement.

## Task Routing

Start only the agents the task needs. When a task matches more than one row, combine the agents and keep the phase
order.

<div align = "center">

| Task | Agents to Run (in order) | Agents to Skip |
| :---: | --- | --- |
| Trivial edit (typo, docstring, one-line fix) | None - the main session and the skill are enough | All agents |
| New feature or multi-file change | Planning, implementation, reviewer, testing | Debugger unless a failure appears; optimization unless asked |
| Bug fix or failing test | Debugger (on the failing code), the fix, reviewer, testing (regression test) | Planning unless the fix spans several files |
| Code review request | Reviewer | All others |
| Performance, memory, or DRY request | Testing (only if no green suite exists), optimization | Planning unless the change spans several files |
| Writing or extending tests | Testing | All others |
| Security audit request | Security | All others |

</div>

Add the security agent to any task whose diff touches an attack surface - input parsing, network or HTTP calls,
deserialization, `subprocess` or shell execution, authentication, secrets, file paths, or archive extraction. Never
start an agent only because it exists in the suite.

## Orchestration Matrix

<div align = "center">

| Phase # | Agent | DAG Mode | Phase Dependency | Code Writing |
| :---: | :---: | :---: | :---: | :---: |
| **1** | `python-code-planning` | SEQUENTIAL (alone) | - | NO (Write Plans + TODOs + Checklist) |
| **2** | (*implementation by the main agent*) | SEQUENTIAL | PHASE 1 | YES |
| **3A** | `python-code-reviewer` | PARALLEL with 3B | PHASE 2 | NO (READ Only) |
| **3B** | `python-code-debugger` | PARALLEL with 3A | PHASE 2 | NO (READ Only) |
| **4** | `python-code-testing` | SEQUENTIAL (alone) | PHASE 3A + PHASE 3B (green) | YES (only after correctness gate) |
| **5** | `python-code-optimization` | SEQUENTIAL (alone) | PHASE 4 (green) | YES (only after correctness gate) |
| **6** | `python-code-security` | SEQUENTIAL (alone) | PHASE 5 (green) | YES (only after correctness gate) |

</div>

When a phase is skipped, the next selected agent depends on the last phase that ran. In a bug fix, the debugger runs
first against the code that already exists, before the fix is written.

## Coding Mindset

Every agent should answer the question: "would this code pass at a top Python shop or an open-source project?" and
should always check whether groups of code can be streamlined to follow the DRY principle.

## Quick Checklist

  - [ ] Did the user ask for the full suite, with `--full-suite` or in other words?
  - [ ] Did I route the task and start only the agents it needs?
  - [ ] Did the selected agents run in phase order, with the reviewer and debugger in parallel when both ran?
  - [ ] Did every gate between the selected agents pass before the next agent started?
  - [ ] When I ran a phase myself, did the phase of a read-only agent edit nothing?
  - [ ] Did I install nothing without the user's agreement?
  - [ ] Did I report which agents ran, which were skipped and why, and the outcome of every gate?

</div>
