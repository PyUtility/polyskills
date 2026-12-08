<div align = "center">

# AI Hooks Extensions

[![Better Comments](https://img.shields.io/badge/Better-%20Comments-007ACC?style=plastic&logo=visualstudiocode)](Better%20Comments%20%28VS%20Code%20Extension%29/README.md)
[![Tasks Checker](https://img.shields.io/badge/Tasks-%20Checker-D97757?style=plastic&logo=anthropic)](Tasks%20Checker%20%28Claude%20Code%20Hook%29/README.md)

</div>

<div align = "justify">

Hooks are scripts that run around the code - before or after an event (a commit, a tool call, a save) or on demand - to
check, set up, or sync the tools that a project uses. Each hook lives in its own folder, named after the tool it serves,
with a `README.md` that documents when the hook runs, how to register or call it, its requirements, and its options.

## Available Hooks

<div align = "center">

| Hook | Tool | Runs | Purpose |
| :---: | :---: | :---: | --- |
| [Better Comments](Better%20Comments%20%28VS%20Code%20Extension%29/README.md) | VS Code extension | On demand | Syncs a shared set of Better Comments tags, such as `..versionadded::`, with the VS Code settings |
| [Tasks Checker](Tasks%20Checker%20%28Claude%20Code%20Hook%29/README.md) | Claude Code | On `Stop` | Asks Claude to tick the tasks a turn completed in a Markdown checklist |

</div>

## Calling a Hook

A hook runs the way the `README.md` of its folder describes:

  * **Event hooks** run before or after an event (a `pre-*` or `post-*` hook) once they are registered with the tool
    that fires the event - for example a git hook in `.git/hooks/`, or a Claude Code hook in `settings.json`. Each one
    works only in the tool it is registered with; another coding assistant defines its events its own way.
  * **On-demand hooks** are plain scripts that run only when they are called, with the command that their `README.md`
    gives. You or any coding assistant can run one.

## Adding a Hook

  1. Create a folder named after the tool it serves, such as `<Tool> (<Kind of Tool>)/`.
  2. Add a `README.md` that states when the hook runs (the event it is registered for, or on demand), its requirements,
     how to register or call it, and its options.
  3. Add a badge and a table row for the hook to this file, and update the `HOOKS` count badge of the root `README.md`.

</div>
