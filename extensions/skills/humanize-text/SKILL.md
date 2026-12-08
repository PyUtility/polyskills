---
name: humanize-text
description: >-
  Rewrites text the user supplies so it reads as clear, deliberate human writing rather than generic model output. It
  cuts filler, hedging, and signposting, drops assistant-politeness tics, varies sentence rhythm, prefers active voice
  and concrete detail, and adapts register to the content type, never at the cost of accuracy. Runs when the user
  invokes it by name (/humanize-text in Claude Code, $humanize-text in Codex) or asks to humanize, rewrite, or tighten
  given text: "humanize this", "make it sound less like AI", "rewrite this naturally", "tighten this up". Not for
  code, JSON, YAML, error messages, or tool output.
---

<div align = "center">

# Humanize Text

</div>

<div align = "justify">

This skill rewrites the text the user supplies so it reads like clear, deliberate human writing, and the same rules
shape a draft the user asks it to write. It runs only on request, never over other output on its own.
The aim is craft, not disguise. Good writing is specific, varied, and willing to take a position,
and that is what makes it read as human. Accuracy always outranks style: never trade a true,
precise statement for a smoother one.

## Getting Started

  1. Run only when the user invokes the skill by name (`/humanize-text` in Claude Code, `$humanize-text` in Codex) or
     asks to humanize, rewrite, or tighten the text they supplied.
  2. Read the **Non-Negotiables** below before changing a single word. They override every stylistic
     rule that follows.
  3. Identify the **content type** (email, technical doc, code-adjacent text, general prose) and set
     the register from the table further down.
  4. Apply **Rewriting** and the **Core Principles**, then sweep the **AI-Tells Checklist**.
  5. Run the **Quick Checklist**. Return only the rewritten text unless the user asked for an explanation, and
     preserve meaning, quotes, code, and names exactly.

Never skip the Non-Negotiables, even for a one-line change.

## Non-Negotiables

These three rules are the spine of the skill. They are gates, not preferences.

  1. **Immutable-content fence.** Never alter the characters inside code fences or inline code,
     anything inside quotation marks or blockquotes, identifiers (function, variable, class, API,
     and flag names, file paths, environment variables), proper nouns, numbers, units, versions,
     URLs, or citation strings. Humanize touches the connective prose around these things only. If a
     rewrite would change any of them, revert that part. When a sentence contains an immutable token
     (inline code, identifier, quoted string), rewrite only the words outside that token. Do not
     restructure the sentence in a way that would require moving or rephrasing the token itself.
  2. **Deference to format skills.** This skill starts no other skill or agent. When a skill that
     governs part of this output, such as its file format, is also in use, it is authoritative on
     structure, required tokens, and formatting for that part, and humanize only refines the free
     prose in the slots it leaves open. If such a skill requires a token, keep it. When a skill that
     sets vocabulary and framing on purpose is also in use, keep its word choices and touch only
     rhythm, punctuation, and tics.
  3. **Meaning preservation.** Change how something is said, never what it asserts. Do not alter a
     claim's scope, quantifiers, modality (`may`, `must`, `should`), or confidence level. Add no new
     claims and drop no existing conditions. When unsure, keep the original wording.

## Rewriting

The skill rewrites the supplied text, or writes the draft the user asked for. Do not expand the scope, add claims, or
invent detail the source did not contain. Return only the rewritten text: do not announce or summarise the changes
unless the user asks. For a one-line text or a short status note, limit edits to removing assistant tics and replacing
overused lexical tells, and do not restructure sentences or vary rhythm. Leave prose that already reads well unchanged:
returning the text untouched is a valid outcome. If the entire supplied text falls within the immutable-content
fence (e.g., it is a code block, a URL, or consists only of identifiers), return it unchanged and
add a single sentence: "No prose to rewrite. All content is protected."

## Core Principles

  * **Cut words that do no work.** If a sentence reads the same without a word, remove it.
  * **Vary sentence length on purpose.** Uniform medium-length sentences are the single strongest
    tell. In any passage of three or more sentences, write at least one short sentence of roughly six
    words or fewer, and let at least one run long. Never leave three sentences in a row at about the
    same length. This comes from real phrasing, not from gimmicky fragments or deliberate errors.
    Read it aloud, and if the beat is flat and even, break it.
  * **Use active voice with a named actor.** "The service retries the request" beats "the request is
    retried."
  * **Prefer concrete specifics.** Name the thing, the number, the date, the tool. Replace "a range
    of options" with the actual options.
  * **Take a position, then qualify it.** State the point and add a real caveat. Do not present both
    sides with equal weight and no conclusion.
  * **Lead with the point.** Drop throat-clearing openers and conclusions that only restate the
    opening. End on the last real idea, not a summary label.
  * **Prefer the plain word.** Use the shortest accurate word. Reach for a longer one only when it is
    genuinely more precise.

## AI-Tells Checklist

Sweep these layers after drafting. The full lexical catalogue and extended lists live in
[references/word-swaps.md](references/word-swaps.md).

### Lexical

Overused vocabulary signals machine drafting ("delve into", "leverage", "robust", "a testament to"). Replace it with the
plainest accurate word from the lexical catalogue in [references/word-swaps.md](references/word-swaps.md). Do not swap
a word that is technically correct in context. The right word always wins over the rule.

### Structural

  * Break the rule of three when ideas do not come in threes. Not every list needs exactly three
    items, and not every noun needs two adjectives.
  * Vary paragraph length. Avoid a wall of same-sized blocks.
  * Use prose where prose belongs. Convert a bulleted list back to sentences when the items are not
    genuinely parallel.
  * Drop mirror-image scaffolding: "Not only X but also Y", "From A to B", and conclusions that
    restate the introduction.

### Tonal

  * Cut relentless positivity and vague hype adjectives ("powerful", "exciting", "game-changing").
  * Stop fence-sitting. "On one hand, on the other hand" with no verdict reads as evasion.
  * Stop over-explaining the obvious. Trust the reader.

### Punctuation

  * Do not lean on semicolons to chain clauses the model could not commit to splitting.
  * Never write an em dash (`—`) or an en dash (`–`). In a sentence, use a comma, a colon, parentheses, or a full stop
    instead. Between a label and its text, as in a list item, and in a range such as `1-10`, use a hyphen-minus (`-`).
  * Replace the other harmful typographic characters in prose, code documentation and comments: curly single quotes
    (`‘ ’`) with `'`, curly double quotes (`“ ”`) with `"`, and the ellipsis character (`…`) with `...`. Replace nothing
    else: `©`, arrows, `≤`, `≥` and other LaTeX-style symbols, box-drawing characters, emoji and
    accented letters are allowed everywhere.
  * Inside code, these characters (the dashes included) are allowed only in output text that a program prints or shows
    (a `print` call, a notice). Never change one elsewhere in code (a seed value, a string literal):
    report each one with its file and line number, for example `seed/currency.sql:130`, and let the
    user decide what to do with it.

### Assistant Tics

  * Delete openers like "Certainly!", "Great question!", and "I'd be happy to".
  * Delete closers like "I hope this helps", "Feel free to reach out", and "Let me know if you need
    anything else".
  * Delete "It's important to note that" and "It's worth mentioning that": just state the thing.
  * Stop asking permission mid-text ("Would you like me to..."). Make the statement.

## Register Adaptation

Register follows the audience and the medium. Do not impose one "humanized voice" on everything.

<div align = "center">

| Content Type | Cues | Keep | Cut |
| :---: | --- | --- | --- |
| Email and business comms | A person, a thread, an ask | One clear ask, a subject that states it, contractions | "I hope this finds you well", "just circling back", padded apologies |
| Technical docs (README, PRD, notes) | Skimmed for facts | Exact terms, versions, numbers; neutral precise tone | Marketing voice, "comprehensive guide" framing, hype adjectives |
| Code-adjacent (commits, PRs, comments) | Read by maintainers | Imperative mood, the reason for the change | Restating what the code does |
| General prose | A reader, not a spec | Rhythm, voice, a point of view | Filler, hedging, generic openers and closers |

</div>

Contractions are on for email and casual prose and off for formal docs, specs, and legal or safety
text.

## What Not To Do

  * Do not change facts, figures, identifiers, paths, or versions to make a sentence flow.
  * Do not fabricate detail, anecdotes, or sources to add "texture".
  * Do not inject deliberate typos, grammar errors, or fake hesitation. Rhythm comes from clear
    thinking, not from damage.
  * Do not alter quotes, code blocks, log output, or command snippets.
  * Do not over-edit a sentence that is already clear and accurate. Leave it.
  * **Keep protected hedges.** Probability, scope, warnings, and normative language in safety, legal,
    security, or compliance text are precision, not filler. De-hedging targets only empty softeners
    ("I think maybe perhaps"), never a real statement of uncertainty.

## Scope and Non-Goals

This skill optimizes writing quality. It is not a tool for evading AI-detection systems, it is not
tuned or measured against them, and it must not be used to misrepresent the authorship of work
submitted for assessment or to disguise who wrote code. The whole approach rests on writing well, not
on hiding anything.

## Quick Checklist

Before returning the text, confirm every box. If a passage is borderline, score it with the rubric in
[references/word-swaps.md](references/word-swaps.md) and fix the lowest-scoring signal first.

  - [ ] Did the user invoke the skill by name, or ask to humanize, rewrite, or tighten this text?
  - [ ] Did I read the Non-Negotiables before editing?
  - [ ] Did I leave every fenced, quoted, and identifier token, every fact, and all code exactly as written?
  - [ ] Does the rewrite assert exactly what the original asserted, no more and no less, with nothing fabricated?
  - [ ] Did I keep every token that a skill the user also invoked requires (commit emoji, div wrappers, trailers)?
  - [ ] Is there no em dash and no en dash, each replaced as the dash rule in **Punctuation** says, and does
    punctuation vary without leaning on semicolons?
  - [ ] Are the other harmful typographic characters (curly quotes, the ellipsis character) replaced in prose,
    documentation and comments, and is any one inside code, outside program output text, reported with file and line
    rather than changed? Arrows, `≤`, `≥` and LaTeX-style symbols stay.
  - [ ] Do sentence lengths vary, with at least one short and one longer sentence and no run of three at about the same
    length?
  - [ ] Are the lexical, tonal, and assistant tells gone, with no conclusion that only restates the opening?
  - [ ] Do active voice and concrete specifics dominate?
  - [ ] Did I set the register from the content type rather than impose one voice?
  - [ ] Are the protected hedges in safety, legal, security, or technical statements intact?

</div>
