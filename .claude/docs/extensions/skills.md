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
    `--full-suite` hint of the two code format skills (with `--single-file-mode` and its `--code-linting` in
    `python-code-format`), the `--paid-tier` hint of `dbml-code-format`, or the `--general` and `--level` hint of
    `humanize-text`. Never put `---` inside the frontmatter, not even in a value: a loader cut the `markdown-format`
    description at a `:---:` in it. Keep `<` and `>` out of a description, because claude.ai refuses them.
  * **Body.** A Getting Started list, the rules, and a closing Quick Checklist, inside the `markdown-format` wrappers.
  * **Invocation.** The format skills (`python-code-format`, `sql-code-format`, `dbml-code-format`,
    `markdown-format`, `git-commiter`) apply whenever their kind of file or text is touched. `humanize-text` runs only
    when the user invokes it by name or asks to humanize, rewrite, or tighten a text, never over other output. The
    explicit-invoke skills (`code-modification-rule`, `flaunt-product`, `noadmin-auto-mode`, `sequential-agent-run`,
    `god-mode`, `extend-init`) start only when the user invokes them by name, and their descriptions say so. The first
    five also carry `disable-model-invocation: true` and an `agents/openai.yaml` with
    `allow_implicit_invocation: false`, as a command does, so neither Claude Code nor Codex starts them on its own;
    `extend-init` works only in Claude Code and has only the Claude Code key, and its `compatibility` field says so.
    `make-adr` starts on any request for a decision record.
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
  3. The skills table of `AGENTS.md`, with a row that says so when Codex cannot use the skill.

## Independent Skills, Shared Rules

Each skill works alone: it starts no other skill, links nothing outside its folder, and needs no other skill installed;
a format skill starts its agent suite only with `--full-suite`. Where two skills touch the same output, each says "that
skill's rules win for that part" instead of naming it. In Claude Code only one command runs per message, so
`/sql-code-format /code-modification-rule` runs only the first. The skills stay in sync by copying, never by reading
each other's files:

  * The paths and sentences that several extensions share live in `extensions/layout.md`, and each extension copies
    the rows it uses word for word.
  * `make-adr` owns decision records, and `/vendor-agnostic` keeps exact copies of its two templates. Change them in
    `make-adr` first, then copy them over; see `extensions/commands.md`.
  * `python-code-format` owns `.flake8.template` and `mypy.ini.template`, and `/code-environment-setup` keeps exact
    copies of both. Change them in the skill first, then copy them over.
  * The three code format skills follow the indentation of `.editorconfig` with the same sentence, word for word, from
    `extensions/layout.md`, and keep their own default for a repository without that file.
  * `make-adr` and `extend-init` find the decisions directory with the same sentence, word for word, from
    `extensions/layout.md`.
  * `python-code-format` and `sql-code-format` run their agent suites (`extensions/agents/python/`,
    `extensions/agents/sql/`) only with `--full-suite`, as each skill's `rules/full-suite.md` describes; see
    `extensions/agents.md`. Each keeps its own `full-suite.md`, so some paragraphs repeat.
  * `code-modification-rule` keeps its own copy of the Better Comments setting in `resources/settings.json.template`,
    and the Better Comments hook template holds the same nine tags. Neither links to the other, so a tag added to one
    is added to the other; see `extensions/hooks.md`.
  * `dbml-code-format` keeps its own copy of the five constraint prefixes of `sql-code-format`. Change the two tables
    together.
  * `flaunt-product`, `humanize-text`, and `markdown-format` carry the same dash rule, word for word.
  * `humanize-text` and `/vendor-agnostic` each keep an `ARCHITECTURE.md` and a `PRODUCT.md` template with the headings
    that `extensions/layout.md` lists. Change that list first, then both copies. Neither extension names the other.
  * `god-mode` describes its research, validation, and audit checks itself instead of calling a tool's commands, such
    as `/deep-research` or `/code-review`.
  * `extend-init` and `/vendor-agnostic` build rival layouts. Do not run `extend-init` on a repository that
    `/vendor-agnostic` set up.

## The Humanize-Text Skill

The skill decides by the kind of text first (**Which Rules Apply** in its `SKILL.md`): an assistant file gets a question
and no edit, a changelog or a dated record gets wording changes only, software documentation gets the developer mode,
and everything else gets `rules/general.md`.

  * **`SKILL.md` stays small.** It loads on every run, so it holds only what most runs need, and has to stay under
    20,000 characters: Claude Code keeps the first 5,000 tokens of a skill after it compacts a conversation. Levels,
    templates, word lists, and the paths of assistant files load on demand.
  * **The search for reasons is limited on purpose**: all open questions in as few steps as possible, and a stop at the
    first proof. On 2026-12-27, trial runs without the limit cost about twice as many tokens and added more errors.
  * **One closing check, no score.** The old self-given score was removed, because it could reward a bland text.
  * **Test a change on a page that was not used to tune it**, and compare statement by statement: what was lost, what
    was weakened, and whether each added sentence is true of the code. `extensions/hooks.md` was used for tuning.

## Pitfalls And Limits

  * Two spellings exist for the guidance folder: `reference/` in `dbml-code-format` and `sql-code-format`, and
    `references/` in the newer skills. Keep the one the skill already uses.
  * `rules/` is not a third spelling of that folder. It holds only the rules of a flag or parameter, such as
    `rules/full-suite.md` for `--full-suite` or `rules/paid-tier.md` for `--paid-tier`, and the skill reads it only
    when the user gives that flag. `humanize-text` is the exception: it also reads `rules/general.md` when the text is
    clearly no documentation, and says so.
  * `polyskills/tests/test_extensions.py` checks the frontmatter, the invoke switches, links that leave a folder,
    unused support files, the mirrored templates, sentences, and headings, the export of every skill and command, and
    every em or en dash outside code. Run it after any change here.
  * `check.sh` of `/vendor-agnostic` warns about `disable-model-invocation` and `argument-hint` in a shared skill, as
    they belong in a Claude pointer there. The plugin ships these folders as they are, so the warning is expected.
  * `noadmin-auto-mode` does not order runs. Since 2026-12-10, `sequential-agent-run` alone runs agents and workflows
    one at a time, and neither skill names the other, so do not copy the ordering rules back. An unattended session
    runs in order when the user invokes both.

</div>
