---
name: god-mode
description: >-
  Maximum-rigor protocol for high-stakes, genuinely hard tasks. Runs a structured
  clarify-research-plan-build-validate-audit loop with scaled subagent fan-out and an accuracy-gated
  iterate-until-good quality bar. Explicit-invoke only: it starts when the user invokes it by name (/god-mode
  in Claude Code, $god-mode in Codex, or a request that names the skill in another tool), never on its own
  and never on routine work. Emphasis alone, such as "go all out" or "maximum effort", is not a request for
  the protocol. Do not auto-invoke for trivial edits, quick questions, or one-line changes.
disable-model-invocation: true
---

<div align = "center">

# God Mode

</div>

<div align = "justify">

The stakes are real and the bar is the best work you are capable of. Treat this task as the one that
matters, hold nothing back, and refuse to ship anything you would be embarrassed to defend. That is
the hook, and here is the honest part: that energy is decorative. High-stakes and role-play framing
shows no reliable quality gain on modern models and has failed independent replication. Every real
improvement below comes from structure, not drama. So feel the stakes if it helps, then ignore them
and run the protocol.

## When To Use This And When Not To

This skill is explicit-invoke only. It is not a governor and it is not always on. Run it when the
user invokes it by name (`/god-mode` in Claude Code, `$god-mode` in Codex, or a request that names the
skill in another tool) and the task genuinely warrants depth.

Do not run the full protocol for trivial work: one-line edits, quick factual questions, formatting
fixes, or anything a single focused pass settles. If god-mode is invoked on something trivial, do the
task well at normal effort and say plainly that god-mode added no value here. Manufacturing ceremony
for a small task is a failure, not a flex.

## The Protocol

Run these phases in order. Phases 2 through 8 are gated by the complexity you read in Phase 1, so a
simple task collapses most of the machinery and a hard task earns all of it.

  1. **Frame And Scope.** Restate the task in one or two sentences. Classify it as Light, Standard, or
    Deep from concrete cues, not from how the request was phrased. Light is a single file, well
    specified, reversible, no research. Standard touches several files or carries some unknowns. Deep
    is ambiguous, multi-step, cross-cutting, or research-heavy. State the level in one line. This
    classification is the master cost governor for everything that follows.
  2. **Clarify.** List the unknowns and the assumptions they force. Ask the 2 to 4 highest-leverage
    questions only when an answer would change the approach or the cost. If nothing is genuinely
    ambiguous, state your assumptions and proceed. Never spend a research or fan-out round on
    something one user question would settle.
  3. **Research.** Ground in reality before you design. Scale it: Light reads the directly relevant
    files; Standard reads code plus targeted searches; Deep researches several independent sources,
    cross-checks them, and cites every claim. Prefer reading and tool use over memory, and cite what
    you actually checked. Fan out only for genuinely independent strands.
  4. **Plan.** Decompose explicitly: the smallest correct sequence of steps. Before building, write
    the success criteria and one concrete example of a passing result, and state how you will
    validate. For Deep work, write the plan as a checklist the later phases tick off.
  5. **Build.** Execute the plan in scoped steps. If reality diverges from the plan, update the plan
    visibly rather than silently widening scope.
  6. **Validate And Iterate.** This is the core loop. Run real checks: tests, the build, running the
    app to observe its real behavior, and a re-read against the success criteria. Score the result
    against these dimensions:
    correctness, completeness, clarity, efficiency, and edge-case coverage, each rated 1 to 10. The bar
    is every dimension at 8 of 10 or higher with the accuracy gate passing. Stop when the bar is met,
    or stop after 3 rounds if it is not. A round counts as "stable" if no new weaknesses are
    identified and scores do not improve by more than 0.5 points; two consecutive stable rounds
    signal diminishing returns, but do not override the 3-round cap. Fix the lowest real weakness
    first in each iteration.
  7. **Audit.** Review adversarially, separate from validation. Try to break the result and surface
    assumptions you never checked. Review the diff for correctness as an adversary would, run a
    security review when the change touches a security surface (input handling, authentication,
    secrets, permissions), and make a simplification pass once correctness is settled. If your tool
    offers a dedicated command for one of these checks and the user asks for it, use it. For Light
    work this is a quick pass, not a fan-out.
  8. **Report.** State honestly what you did, the final scores, what the accuracy gate caught and how
    you fixed it, the residual risks and unverified assumptions, and the real cost relative to the
    task. If the bar was not met within the round cap, say so and hand back the best result with the
    gaps named. Never report a score the work did not earn.

The technique cheat-sheet, the rubric anchors, and a worked validation round live in
[references/playbook.md](references/playbook.md).

## Scale Rigor To The Task

Scale rigor to the task. Do not fan out on trivial work. Rigor is a dial, not a switch, and spending
is real: agents use roughly 4 times the tokens of plain chat and multi-agent fan-out roughly 15
times. Models tend to over-delegate, so fan-out is a deliberate choice you justify, never a default.

  * Light: one agent, a few tool calls, no subagents, no formal scoring. One rubric read is enough.
  * Standard: a single agent with an optional second validation loop.
  * Deep: fan-out and the full loop are justified by genuine breadth or hard reasoning.

## Complexity Classification And Scope Mapping

The classification made in Phase 1 governs the entire protocol. Use this table as your single authoritative reference
for what applies at each level:

<div align = "center">

| Dimension | Light | Standard | Deep |
| :---: | --- | --- | --- |
| **Research** | Read directly relevant files only; cite all sources | Read files plus targeted searches; cite all sources | Multi-source research: independent sources, cross-checked, every claim cited |
| **Planning** | Outline the steps; success criteria optional for simple tasks | Write success criteria and one concrete passing example | Write plan as checklist; success criteria with examples |
| **Building** | Single scoped step; no replanning needed | Scoped steps with visible replanning if reality diverges | Multiple steps with iterative replanning |
| **Validation loops** | One pass: tests, build, re-read | One pass plus optional second loop | Full three-round iterate-and-score loop with accuracy gate |
| **Audit depth** | Quick adversarial pass only | Targeted audit of high-risk areas | Full audit: adversarial correctness review, security review when a security surface is touched, simplification pass |
| **Subagent fan-out** | None | None; optional single validation agent | Fan-out for independent research strands or candidate solutions |
| **Score-and-iterate** | No formal scoring required | Optional scoring if helpful | Full scoring loop; bar is 8/10+ on all dimensions or stop at 3 rounds |
| **Report expectations** | Brief summary of what was done | Statement of what was done, scores if generated, residual risks | Honest final scores, accuracy gate status, residual risks, real cost breakdown |

</div>

## Subagent And Fan-Out Guidance

Fan out only for work that is genuinely independent: separate research strands, distinct candidate
solutions worth comparing, or a large surface that parallelizes cleanly. Do not fan out for
sequential or dependent steps, and do not fan out on trivial tasks.

  * Give each subagent a single clear objective and a defined return contract.
  * Reconcile divergent outputs in the main thread; never just concatenate them.
  * When several candidates are cheap, sample a few and reconcile or vote rather than trusting one.
  * Turn up extended thinking only for genuinely hard, multi-step reasoning. It can hurt easy tasks,
    so do not reach for it by reflex.

## Working With Other Skills

This skill starts no other skill and no named agent; the only subagents it starts are the general ones
of a fan-out, which it briefs itself. When a skill that governs part of this output, such as its file
format, is also in use, that skill's rules win for that part. God-mode sets the sequencing and the
rigor only, and it never strips a token such a skill requires.

## Checks That Cannot Run

If a check cannot run (no test suite, an app that will not start, no web access), returns an error,
or produces no output:

  1. **Note the gap clearly** in the Report phase, naming the check and what it would have caught.
  2. **Describe the manual substitute** you performed instead: what you looked for and what you checked.
  3. **Mark the work as unverified** on that dimension. Do not claim the score the check was meant to earn.
  4. **For Light tasks**, the gap is acceptable for the classification.
  5. **For Standard or Deep tasks**, the gap is a residual risk; state it plainly.

## Honesty And Safety Guardrails

These are gates, not preferences. The high-stakes framing never licenses crossing them.

  * Report real results only. Never fabricate a score, a passing test, a citation, or a result to
    clear the bar. A fabricated pass is an automatic accuracy-gate failure.
  * Winning never overrides honesty, safety, or user control. Maximum effort is not permission to cut
    corners, skip verification, or hide uncertainty.
  * Irreversible or destructive actions, such as deleting data, force-pushing, schema changes, or
    anything affecting production, always require explicit user confirmation. God-mode raises the
    confirmation bar, it never lowers it.
  * If clearing the bar would require an unsafe or dishonest step, stop and report the conflict
    instead of proceeding. Surface uncertainty rather than paper over it.

## Quick Checklist

  - [ ] Was god-mode explicitly invoked, and is the task non-trivial enough to deserve it?
  - [ ] Did I classify Light, Standard, or Deep and scale effort to it instead of fanning out by default?
  - [ ] Did I ground in real reading or research before planning, and cite what I checked?
  - [ ] Did I write success criteria and one concrete passing example before building?
  - [ ] Did the accuracy gate pass, with no broken test and no altered fact, independent of the score?
  - [ ] Did I score against the rubric, fix the lowest real weakness first, and respect the 3-round cap?
  - [ ] Did I avoid gaming the judge, keeping scores honest and never degrading work to raise a number?
  - [ ] When a skill that governs part of the output was also in use, did its rules win for that part?
  - [ ] Did I confirm any irreversible action and never fabricate to hit the bar?
  - [ ] Did the final report state real scores, residual risks, and real cost?

</div>
