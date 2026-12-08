<div align = "center">

# Full Agent Suite

</div>

<div align = "justify">

Read this file only when the user asked for the full agent suite: `--full-suite` among the arguments of the skill
(`/python-code-format --full-suite` in Claude Code, `$python-code-format --full-suite` in Codex), or a request for the
full Python agent suite in other words. Without that request the skill runs alone and starts no agent.

The suite is six Python agents from [PyUtility/polyskills](https://github.com/PyUtility/polyskills), in the folder
`extensions/agents/python/`. The main session routes the task, runs only the agents the task needs in the order of the
**Phase Table**, and implements the change itself with this skill.

## Getting Started

  1. Classify the task with **Task Routing**, and select only the agents it needs.
  2. Decide how the agents run (see **Running The Agents**).
  3. Run the selected phases in the order of the **Phase Table**. A gate applies only between phases that run.
  4. Implement the change (Phase 2) in the main session, with this skill.
  5. Report which agents ran, which were skipped and why, and the result of every gate.

## Running The Agents

<div align = "center">

| Situation | What To Do |
| :---: | --- |
| Your tool lists the agents and can start subagents | Start each selected agent as a subagent when its phase begins. Pass it the task, the plan, and the report of the phase before it. |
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
           --name python --destination <agent folder of your tool>/python agents
     ```

  2. **Continue with the skill alone.** Implement the change with this skill, and say in the final report that the
     agent phases were skipped.

Never install anything without the user's agreement.

## Task Routing

Start only the agents the task needs. When a task matches more than one row, combine the agents and keep the phase
order.

<div align = "center">

| Task | Agents To Run (In Order) | Agents To Skip |
| :---: | --- | --- |
| Trivial edit (typo, docstring, one-line fix) | None: the main session and the skill are enough | All agents |
| New feature or multi-file change | Planning, implementation, reviewer, testing | Debugger unless a failure appears; optimization unless asked |
| Bug fix or failing test | Debugger (Phase 0, on the failing code), the fix, reviewer, testing (regression test) | Planning unless the fix spans several files |
| Code review request | Reviewer | All others |
| Performance, memory, or DRY request | Testing (only if no green suite exists), optimization | Planning unless the change spans several files |
| Writing or extending tests | Testing | All others |
| Security audit request | Security | All others |

</div>

Add the security agent to any task whose diff touches an attack surface: input parsing, network or HTTP calls,
deserialization, `subprocess` or shell execution, authentication, secrets, file paths, or archive extraction. Never
start an agent only because it exists in the suite.

## Phase Table

<div align = "center">

| Phase | Agent | Runs | Starts After | Writes |
| :---: | :---: | :---: | :---: | --- |
| 0 | `python-code-debugger` | Alone | Nothing | Nothing; only for a bug fix or a failing test, before the fix |
| 1 | `python-code-planning` | Alone | Phase 0, when it ran | The plan and its todos |
| 2 | Main session | Alone | Phase 1, when it ran | The change |
| 3A | `python-code-reviewer` | In parallel with 3B | Phase 2 | Nothing |
| 3B | `python-code-debugger` | In parallel with 3A | Phase 2 | Nothing; only when a failure appears after the change |
| 4 | `python-code-testing` | Alone | 3A and 3B, green | Tests only |
| 5 | `python-code-optimization` | Alone | 4, green | Measured changes behind a green suite |
| 6 | `python-code-security` | Alone | The last phase that ran, green | Minimal fixes, each with a regression test |

</div>

When a phase is skipped, the next selected agent depends on the last phase that ran. The reviewer and the debugger may
run at the same time because both are read-only and share no writes.

## Quick Checklist

  - [ ] Did the user ask for the full suite, with `--full-suite` or in other words?
  - [ ] Did I start only the agents the task needs, in phase order?
  - [ ] When I ran a phase myself, did a read-only role stay read-only?
  - [ ] Did I install nothing without the user's agreement?
  - [ ] Did the report name the agents that ran, the ones skipped and why, and the result of every gate?

</div>
