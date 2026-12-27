<div align = "center">

# AI Skills Extensions

[![Code Modification Rule](https://img.shields.io/badge/Code-%20Modification%20Rule-blueviolet?style=plastic)](code-modification-rule/SKILL.md)
[![DBML Code Format](https://img.shields.io/badge/DBML-%20Code%20Format-008080?style=plastic)](dbml-code-format/SKILL.md)
[![Extend Init](https://img.shields.io/badge/Extend-%20Init-D97757?style=plastic&logo=anthropic)](extend-init/SKILL.md)
[![Flaunt Product](https://img.shields.io/badge/Flaunt-%20Product-C9A227?style=plastic)](flaunt-product/SKILL.md)
[![Git Commiter](https://img.shields.io/badge/Git-%20Commiter-F05032?style=plastic&logo=git)](git-commiter/SKILL.md)
[![God Mode](https://img.shields.io/badge/God-%20Mode-DD0B78?style=plastic&logo=starship)](god-mode/SKILL.md)
[![Humanize Text](https://img.shields.io/badge/Humanize-%20Text-15C39A?style=plastic&logo=grammarly)](humanize-text/SKILL.md)
[![Make ADR](https://img.shields.io/badge/Make-%20ADR-2E7D32?style=plastic)](make-adr/SKILL.md)
[![Markdown Format](https://img.shields.io/badge/Markdown-%20Format-000000?style=plastic&logo=markdown)](markdown-format/SKILL.md)
[![Noadmin Auto Mode](https://img.shields.io/badge/Noadmin-%20Auto%20Mode-8D6E63?style=plastic)](noadmin-auto-mode/SKILL.md)
[![Python Code Format](https://img.shields.io/badge/Python-%20Code%20Format-3776AB?style=plastic&logo=python)](python-code-format/SKILL.md)
[![Sequential Agent Run](https://img.shields.io/badge/Sequential-%20Agent%20Run-607D8B?style=plastic)](sequential-agent-run/SKILL.md)
[![SQL Code Format](https://img.shields.io/badge/SQL-%20Code%20Format-4169E1?style=plastic&logo=postgresql)](sql-code-format/SKILL.md)

</div>

<div align = "justify">

A skill is a folder with a `SKILL.md` file, plus optional references, templates, and scripts, in the open
[Agent Skills](https://agentskills.io/home) format. The YAML frontmatter of `SKILL.md` holds the `name` and a
`description` that tells the coding assistant when to load the skill, and the body holds the instructions. Claude Code,
OpenAI Codex, GitHub Copilot, Cursor, Gemini CLI, and OpenCode all read this format, so every skill here installs the
same way in each of them.

Each skill works on its own: it starts no other skill or agent, and needs no other skill installed. When you invoke two
skills together, the one that governs a part of the output, such as its file format, wins for that part.

## Installing A Skill

Copy the skill folder, with every file in it, into the skills folder that your tool reads. A folder inside the project
serves that project; a folder in your home directory serves every project.

<div align = "center">

| Tool | Project Folder | Start A Skill By Name |
| :---: | :---: | --- |
| Claude Code | `.claude/skills/<name>/` (or `~/.claude/skills/<name>/`) | `/<name>`, or `/llm-essentials:<name>` from the plugin |
| OpenAI Codex | `.agents/skills/<name>/` | `$<name>`; see [`AGENTS.md`](https://github.com/PyUtility/polyskills/blob/master/AGENTS.md) for the plugin |
| GitHub Copilot | `.github/skills/<name>/` or `.agents/skills/<name>/` | As the tool documents |
| Cursor | `.agents/skills/<name>/` or `.cursor/skills/<name>/` | As the tool documents |
| Gemini CLI | `.agents/skills/<name>/` | As the tool documents |
| OpenCode | `.agents/skills/<name>/` or `.claude/skills/<name>/` | As the tool documents |

</div>

The `polyskills` CLI fetches one skill from this repository, or from any GitHub repository, and records the fetch:

```shell
$ pip install polyskills
$ polyskills manager https://github.com/PyUtility/polyskills \
      --source ./extensions/skills \
      --name python-code-format \
      --destination .agents/skills/python-code-format \
      skills
```

Claude Code also installs every skill, agent, and command at once as the `llm-essentials` plugin, from the marketplace
in [`.claude-plugin/marketplace.json`](https://github.com/PyUtility/polyskills/blob/master/.claude-plugin/marketplace.json).

## Uploading A Skill To claude.ai

claude.ai refuses a `SKILL.md` with keys that only Claude Code reads, such as `argument-hint`. Export the folder first,
and upload the ZIP file:

```shell
$ polyskills export extensions/skills/humanize-text --destination dist
```

The folder itself is not changed. claude.ai shows no hint for the flags of a skill, so type them in your message, such
as "humanize this with --general --level STARTER". A skill that starts only by name in Claude Code loses that switch on
claude.ai, and the command warns you about it.

## Flags Of Humanize Text

By default `humanize-text` rewrites documentation for experienced engineers. It asks before it touches a file that
coding assistants load, such as `CLAUDE.md`.

<div align = "center">

| Flag | Effect |
| :---: | --- |
| `--general` | Any other text, such as an email or an essay. The topic decides the structure, and no template is used. |
| `--level EXPERT` | The default. Cuts basics, tells you which, and gives the room to reasons and limits. |
| `--level MODERATE` | A refresher: a clause for each specialist term. |
| `--level STARTER` | Starts from the very basics and climbs to the expert version. |

</div>

## Skills That Start Only When Invoked

`code-modification-rule`, `flaunt-product`, `god-mode`, `noadmin-auto-mode`, and `sequential-agent-run` start only
when you invoke them by name. Two switches in each folder enforce it:

  * `disable-model-invocation: true` in the frontmatter of `SKILL.md`, read by Claude Code.
  * `agents/openai.yaml` with `allow_implicit_invocation: false`, read by Codex.

A tool that reads neither switch may still start such a skill on its own. Tell it in your instruction file
(`AGENTS.md`, `GEMINI.md`, or `.github/copilot-instructions.md`) to start these skills only when you name them.

`noadmin-auto-mode` leaves the order of agents and workflows to you. To have an unattended session run them one at a
time, invoke `sequential-agent-run` first and `noadmin-auto-mode` after it, in two messages, as Claude Code starts one
skill per message.

`humanize-text` and `make-adr` have no switch: they start when you ask for what they do, such as "humanize this" or
"write an ADR", and never apply to other work on their own.

## Claude Code Only

`extend-init` builds a Claude Code layout (`CLAUDE.md`, `.claude/MEMORY.md`, and `.claude/docs/`), and its
`compatibility` field says so. Install it for Claude Code only.

## Testing A Skill

Ask for something that matches the description, and check that the skill loads. Then start it by name with a short
request, such as `/markdown-format review README.md` in Claude Code or `$markdown-format review README.md` in Codex,
and check the result against the **Quick Checklist** at the end of its `SKILL.md`.

</div>
