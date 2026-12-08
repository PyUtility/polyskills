<div align = "center">

# Skills

</div>

<div align = "justify">

`extensions/skills/<name>/` holds one Agent Skill per folder: a `SKILL.md`, plus `resources/`, `references/`, or
`rules/` where the skill needs them. Read this before adding, changing, or registering a skill.

## How A Skill Is Built

  * **Frontmatter.** `name` matches the folder name in kebab-case. `description` says when the skill applies and ends
    with its trigger phrases, within the 1,024 characters the Agent Skills standard allows. A Claude Code key such as
    `disable-model-invocation` or `argument-hint` appears only where a skill needs it, as in `extend-init`, the
    `--full-suite` hint of the two code format skills, or the `--paid-tier` hint of `dbml-code-format`. Never put
    `---` inside the frontmatter, not even in a value: a loader cut the `markdown-format` description at a `:---:` in
    it.
  * **Body.** A Getting Started list, the rules, and a closing Quick Checklist, inside the `markdown-format` wrappers.
  * **Invocation.** The format skills (`python-code-format`, `sql-code-format`, `dbml-code-format`,
    `markdown-format`, `git-commiter`) apply whenever their kind of file or text is touched. `humanize-text` runs only
    when the user invokes it by name or asks to humanize, rewrite, or tighten a text, never over other output. The
    explicit-invoke skills (`code-modification-rule`, `flaunt-product`, `noadmin-auto-mode`, `god-mode`,
    `extend-init`) start only when the user invokes them by name, and their descriptions say so. The first four also
    carry `disable-model-invocation: true` and an `agents/openai.yaml` with `allow_implicit_invocation: false`, as a
    command does, so neither Claude Code nor Codex starts them on its own; `extend-init` works only in Claude Code and
    has only the Claude Code key, and its `compatibility` field says so. `make-adr` starts on any request for a
    decision record.
  * **Portability.** A skill runs in any tool that reads the Agent Skills format. A Claude Code mechanic is labeled
    "in Claude Code", such as `/name` next to `$name` for Codex. A tool feature a skill relies on, such as subagents,
    web search, or a question tool, is written as "when your tool has it; otherwise ...". A skill links its own files
    with Markdown links, never `@path`, which only context files such as `CLAUDE.md` expand.
  * **Templates.** Each skill names its own placeholder markers, so read the skill before filling one of its
    templates.

## Registering A Skill

Adding, renaming, or removing a skill updates, in the same change:

  1. The badges of `extensions/skills/README.md`, in alphabetical order.
  2. The `SKILLS` count badge of the root `README.md`.
  3. The skills table of `AGENTS.md`, when Codex can use the skill.

## Skills That Depend On Each Other

  * `python-code-format` and `sql-code-format` run their agent suites (`extensions/agents/python/`,
    `extensions/agents/sql/`) only when the user passes `--full-suite`, as each skill's `rules/full-suite.md`
    describes; see `extensions/agents.md`.
  * `humanize-text`, `flaunt-product`, `code-modification-rule`, `markdown-format`, and `god-mode` start no other
    skill and name no other skill's rules. Each states one generic rule instead: when a skill that governs part of the
    output is also in use, its rules win for that part. In Claude Code only one command runs per message, so
    `/sql-code-format /code-modification-rule` runs only the first. `god-mode` describes its research, validation,
    and audit checks itself instead of calling a tool's commands, such as `/deep-research` or `/code-review`.
  * `code-modification-rule` runs alongside a language skill. It ships its Better Comments tags in its own
    `resources/settings.json.template`, and the Better Comments hook keeps a second copy as its source of truth.
    Neither links to the other, so a tag added to one is added to the other; see `extensions/hooks.md`.
  * `dbml-code-format` keeps its own copy of the five constraint prefixes of `sql-code-format` and names no other
    skill. Change the two tables together.
  * `make-adr` owns decision records, and `/vendor-agnostic` keeps exact copies of its two templates. Change them in
    `make-adr` first, then copy them over; see `extensions/commands.md`.
  * `make-adr` and `extend-init` find the decisions directory with the same sentence, word for word: the directory the
    user names, then the one recorded in `AGENTS.md` (else `CLAUDE.md`, `GEMINI.md`, or
    `.github/copilot-instructions.md`) or in an `.adr-dir` file, then one that already holds records, else
    `docs/decisions/`. Change the two together.
  * `extend-init` and `/vendor-agnostic` build rival layouts. Do not run `extend-init` on a repository that
    `/vendor-agnostic` set up.

## Pitfalls And Limits

  * Two spellings exist for the guidance folder: `reference/` in `dbml-code-format` and `sql-code-format`, and
    `references/` in the newer skills. Keep the one the skill already uses.
  * `rules/` is not a third spelling of that folder. It holds only the rules of a flag or parameter, such as
    `rules/full-suite.md` for `--full-suite` or `rules/paid-tier.md` for `--paid-tier`, and the skill reads it only
    when the user gives that flag.
  * The registrations have drifted; `gaps.md` lists the skills missing from the badges or from `AGENTS.md`.

</div>
