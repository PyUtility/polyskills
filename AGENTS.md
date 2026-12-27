<div align = "center">

# LLM Essentials - Codex Instructions

</div>

<div align = "justify">

This repository ([`PyUtility/polyskills`](https://github.com/PyUtility/polyskills)) curates reusable
[Agent Skills](https://agentskills.io/home) and agents under [`extensions/`](./extensions/). This
`AGENTS.md` is the natively-discovered entry point for [OpenAI Codex](https://developers.openai.com/codex);
it is loaded automatically whenever Codex runs inside this repository. For Claude Code, the same content
is published as a plugin via [`.claude-plugin/marketplace.json`](./.claude-plugin/marketplace.json).

## 🧰 Available Skills

The canonical skills live under [`extensions/skills/`](./extensions/skills/). Each is a standard
`SKILL.md` (with YAML frontmatter) and applies only when its description matches the task at hand. Each skill works
alone and starts no other skill; a format skill starts its agents only with `--full-suite`. A skill marked "only when
invoked" carries an `agents/openai.yaml` that turns off implicit invocation, so Codex starts it only when you type
`$<name>`.

<div align = "center">

| 🔖 Skill | 🎯 Applies When |
| :---: | --- |
| `code-modification-rule` | Only when invoked - dated change annotations in the header of any language. |
| `dbml-code-format` | Creating, editing, or reviewing any `*.dbml` schema diagram (dbdiagram.io free tier by default). |
| `extend-init` | Not for Codex - it builds a Claude Code layout (`CLAUDE.md` and `.claude/docs/`). |
| `flaunt-product` | Only when invoked - executive-ready rewrite of business prose, with every fact kept. |
| `git-commiter` | Creating, amending, or writing any git commit message. |
| `god-mode` | Only when invoked - a maximum-rigor protocol for a hard, high-stakes task. |
| `humanize-text` | Only when you ask to humanize text, or invoke `$humanize-text` - rewrites documentation for experienced engineers; `--general` covers any other text, and `--level EXPERT`, `MODERATE`, or `STARTER` sets how much is explained. |
| `make-adr` | Only when the user asks for an ADR - researches the decision with them, then records it in the repository's ADR directory (`docs/decisions/` by default). |
| `markdown-format` | Creating, editing, or reviewing any `*.md` file (README, SKILL, AGENT, docs). |
| `noadmin-auto-mode` | Only when invoked - unattended work until the user writes "I'm back". |
| `python-code-format` | Creating, editing, or reviewing any `*.py` file or Python code; `$python-code-format --full-suite` also runs the Python agents, and `--single-file-mode` edits one file and writes nothing else. |
| `sequential-agent-run` | Only when invoked - queues subagents and workflows and runs them one at a time, with a tracker in the temp folder to resume from. |
| `sql-code-format` | Creating, editing, or reviewing any `*.sql` file for PostgreSQL, MS-SQL, or MySQL; `--full-suite` also runs the SQL agents. |

</div>

> [!NOTE]
> The Python and SQL *agent suites* under [`extensions/agents/python/`](./extensions/agents/python/) and
> [`extensions/agents/sql/`](./extensions/agents/sql/) are Markdown files with Claude Code frontmatter and a body that
> any tool can read. Codex runs them as custom agents: wrap each one in a `.codex/agents/<name>.toml` file, as
> [`extensions/agents/README.md`](./extensions/agents/README.md) shows. Without the wrappers, `--full-suite` reads each
> agent file and applies it in turn.

## 📥 Loading the Skills into Codex

Pick whichever path matches your Codex build:

  1. **Plugin marketplace (plugin-aware Codex).** Register this repository as a marketplace and install
     the bundled plugin:

     ```shell
     $ codex plugin marketplace add PyUtility/polyskills
     $ codex plugin add llm-essentials@polyskills
     ```

  2. **`polyskills` CLI (any Codex build).** Fetch individual skills into your Codex skills directory.
     The CLI is the project's single source of truth and supports private remotes and version pinning:

     ```shell
     $ pip install polyskills
     $ polyskills manager https://github.com/PyUtility/polyskills \
           --source ./extensions/skills \
           --name python-code-format \
           --destination ~/.codex/skills/python-code-format \
           skills
     ```

  3. **Manual copy (native discovery).** Copy any skill folder from
     [`extensions/skills/`](./extensions/skills/) into `~/.codex/skills/` (user-level) or
     `.agents/skills/` (project-level); Codex discovers `SKILL.md` files there at startup.

The plugin ships the skills only. The three commands, `/code-environment-setup`, `/park-and-replay`, and
`/vendor-agnostic`, live in [`extensions/commands/`](./extensions/commands/), and each is a skill folder too: install
one with the CLI (`--source ./extensions/commands --name <command>`) or copy it as above, then start it by its name with
a `$`, such as `$code-environment-setup`. Each `agents/openai.yaml` keeps Codex from starting its command on its own.

## 🔗 References

  * Project documentation - [`README.md`](./README.md)
  * Skills directory - [`extensions/skills/`](./extensions/skills/)
  * Codex plugin manifest - [`extensions/.codex-plugin/plugin.json`](./extensions/.codex-plugin/plugin.json)
  * Codex marketplace - [`.agents/plugins/marketplace.json`](./.agents/plugins/marketplace.json)

</div>
