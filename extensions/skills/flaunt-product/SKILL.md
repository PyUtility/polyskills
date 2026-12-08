---
name: flaunt-product
description: >-
  Rewrites or drafts business prose so a product, project or result lands with senior executives as a bold, polished
  story. It names deliverables like products, opens on the gap they close, leads with a headline number when there is
  one, lifts the vocabulary, turns technical detail into business language, and credits leadership, while every number,
  date, owner and capability stays true. Explicit-invoke only: it starts when the user invokes it by name
  (/flaunt-product in Claude Code, $flaunt-product in Codex, or a request that names the skill in another tool), never
  on its own. It starts no other skill. Examples of asking for it: "flaunt this", "make it executive-ready", "pitch this
  to leadership", "talking points for the leadership meeting". Does a short web search for trending executive vocabulary
  only when the user explicitly asks for research. Never for code, commit messages, data files, or legal and safety
  text.
disable-model-invocation: true
---

<div align = "center">

# Flaunt Product

</div>

<div align = "justify">

This skill turns a plain status update into a story senior leaders want to read twice. It borrows the
moves of the best internal launch emails and leadership briefs: give the work a name, open on the gap
it closes, lead with one number when the source has one, and let every capability read like an outcome. The engine
room stays out of sight: leaders hear what the work achieves, in industry language, and never which language,
version or service built it. Then it thanks leadership with grace. One rule keeps it safe. Inflate the
frame, never the facts.

## Getting Started

  1. Run only when the user invoked the skill by name (`/flaunt-product` in Claude Code, `$flaunt-product` in Codex,
     or a request that names the skill in another tool). A tool that cannot enforce this still follows it. It is never
     a silent governor.
  2. Read the **Non-Negotiables** before writing a word. They override every technique below.
  3. Pick the **mode** and the **audience tier** from the tables further down.
  4. Collect the facts first: what was built, what it does, who owns it, the numbers, the dates and
     the status. Write them down before dressing anything up.
  5. Apply the **Flaunt Playbook**, then the Technical Translation and the Vocabulary Ladder in
     [references/vocabulary.md](references/vocabulary.md), then the Flattery Patterns in
     [references/flattery.md](references/flattery.md). Draft from the templates in
     [references/templates.md](references/templates.md). In Research mode, follow
     [references/research.md](references/research.md) first.
  6. Run the **Idempotency Test** and the **Quick Checklist** before returning the text.

## Non-Negotiables

These four rules are gates, not preferences.

  1. **Truth fence.** Never change numbers, dates, names, owners, statuses or scope. Never claim a
     technology, capability, customer or result that does not exist. Polish the framing, the verbs and
     the order, and leave the facts exactly as given. When a claim cannot be traced to the user's
     material, drop it.
  2. **Capability words are earned; vision words are free.** A capability word says what the product
     does today: AI-powered, agentic, autonomous, real-time, predictive. Use one only when it is
     literally true. A vision word speaks about direction, ambition or the industry: AI-ready, built
     for the agentic era, a step towards autonomous operations. Vision words can go wherever they read
     naturally.
  3. **No engine room.** The deliverable never names programming languages, versions, libraries,
     frameworks, APIs, backend services, databases, query languages, servers, file formats, code or
     architecture. Translate each into what it achieves with the Technical Translation table in
     [references/vocabulary.md](references/vocabulary.md). Headline platform brands the organisation already
     celebrates may stay; their versions, components and plumbing go.
  4. **Idempotent by design.** Running this skill on its own output returns that output unchanged, or
     with trivial differences. Never stack a second elevated term on a phrase that already has one,
     never rename something already named, and never add flattery past the budget. The flattery budget is one line
     per section, or one per 150 words, whichever allows fewer; the opening and closing lines count.

## Operating Modes

<div align = "center">

| Mode | Use When | Output |
| :---: | --- | --- |
| Rewrite | The user supplies text to dress up | The same content, re-framed and enriched, structure kept |
| Draft | The user gives facts and wants a new email, note or announcement | A complete piece built from the templates |
| Talking Points | The user will present to a senior leader | Spoken lines in order, flattery lines within budget and a "be ready" list |
| Research | The user explicitly asks to research current buzzwords | A short vetted term list, then the enriched text; without web search, the Vocabulary Ladder only |

</div>

In Rewrite mode, keep the document's headings, order and mandated format unless the user asks
otherwise. The skill works inside the existing slots. It does not redesign the document.

## Audience Tiers

<div align = "center">

| Tier | Reader | Register |
| :---: | :---: | --- |
| Board / Chair | Owners, independent directors | Strategic and brief; stewardship and legacy language; one number, one ask |
| CXO / MD / ED | The top executive team | Vision-led, confident, crisp; credit leadership's direction; a clear ask |
| Function Head | VP, director, department head | Outcome-led with operational proof; name the teams involved |
| Peer | Colleagues in other functions | Collaborative; say what the work gives their team; invite review |

</div>

Address senior readers by title or name. Do not assume gender: avoid "Sir" or "Madam" unless the
user supplies the form of address.

## The Flaunt Playbook

  1. **Name it like a product.** Give an unnamed deliverable a short, memorable name and a role, such
     as `<Name>, the <domain> assistant` or `<Name> platform`. Name only what is unnamed. Never rename
     an official programme, and call something an agent only when it acts on its own.
  2. **Open on the gap, then close it.** One sentence names the pain. The next says the work closes
     it. A promise of one view of `<thing>` from `<start>` to `<finish>` is strong when it is true.
  3. **Lead with one headline number, when the source has one.** Delivered against committed, hours given back, value
     at stake or coverage. One number beats five. Never invent one: without a number, lead with the gap the work
     closes.
  4. **Write capabilities as outcomes.** Open each bullet with a short verb phrase in bold, such as
     "Decide earlier", "Catch it before it costs", "Close the loop" or "See across silos", then give one
     line of concrete proof from the user's facts.
  5. **Show the cross-functional halo.** Name every function that benefits from the work or reads its
     output together. Shared ownership reads as scale.
  6. **Signal control and humility, only when true.** When the user's material shows governance, add one line that
     says so, for example that every flag goes to its control owner for review and nothing is auto-concluded. It makes
     the ambition believable. Never invent a control.
  7. **Close on a modest first step.** State what was run, on what scope, and who is reviewing it.
     Restraint at the end earns the confidence at the top.
  8. **Frame the ask as momentum.** "Two things would help us finish strongly" lands better than a
     list of needs. Keep it to two or three specific asks.
  9. **Credit the framework.** Tie the work to the leadership initiative, operating model or strategy
     the user's material names, and say how it shaped the result.

## Idempotency Test

Before returning, re-read the output as if it were fresh input.

  * Would the ladder still add something? If a phrase already sits on an elevated rung, leave it.
  * Is any technical term left? Translate it. Never re-translate a phrase already in executive language.
  * Was anything named twice, or renamed when it already had a name? Revert it.
  * Is the flattery budget exceeded? Remove the weakest line.
  * Did any number, date, owner or status drift from the source? Restore it.

If the input already passes these checks and the Quick Checklist, return it unchanged and say so in
one line.

## Working With Other Skills

This skill stands alone: it needs no other skill and starts no other skill or agent. When a skill that
governs part of this output, such as its file format or document layout, is also in use, that skill's
rules win for that part, and this skill decides the wording inside the slots it leaves open. When a
skill that only refines style is also in use, this skill's vocabulary, framing, and flattery stay. When
two rules disagree about a sentence, the truth fence wins first, the format skill second, and this
skill decides the wording.

## What Not To Do

  * Do not apply this skill to code, commit messages, data files, or legal and safety text.
  * Do not fabricate metrics, customers, awards, approvals or quotes.
  * Do not call a report "AI", a script "an agent", or a batch job "real-time".
  * Do not name programming languages, versions, APIs, databases, servers, file formats or architecture
    in the deliverable. Say what they achieve instead.
  * Do not bury the ask, and do not ask for more than three things.
  * Do not stack buzzwords. A "next-gen AI-powered agentic hyper-automation platform" impresses no one.
  * Do not flatter personal traits, repeat thanks or overrun the flattery budget.
  * Do not rename official programmes, change headings the user asked to keep, or reorder a mandated
    format.
  * Never write an em dash (`—`) or an en dash (`–`). In a sentence, use a comma, a colon, parentheses, or a full stop
    instead. Between a label and its text, as in a list item, and in a range such as `1-10`, use a hyphen-minus (`-`).

## Quick Checklist

  - [ ] Did the user invoke this skill by name?
  - [ ] Are all numbers, dates, names, owners and statuses identical to the source?
  - [ ] Is every capability word (AI-powered, agentic, real-time, predictive) literally true?
  - [ ] Is the deliverable free of technical wording, versions and architecture detail?
  - [ ] Does the piece open on the gap and lead with one headline number when the source has one?
  - [ ] Does each capability bullet read as an outcome, with concrete proof?
  - [ ] Is the flattery specific, within budget (Talking Points included) and free of invented actions?
  - [ ] Is the ask specific, framed as momentum and limited to three items?
  - [ ] Is the form of address gender-neutral unless the user supplied one?
  - [ ] Would a second run of this skill change nothing?
  - [ ] If Research mode ran, did the user see the vetted term list, or hear that no web search was available?
  - [ ] If Research mode ran, did every query stay free of product names, clients, and figures?

</div>
