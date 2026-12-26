<div align = "center">

# Migrating Content

</div>

<div align = "justify">

How to take an inventory, decide where each fact goes, and move it without losing one. Read it before the audit.

## Inventory

List what git tracks or would track (`git ls-files -co --exclude-standard`), the ignored files
(`git status --short --ignored`), and the submodules (`git submodule status`). From the lists, pick:

<div align = "center">

| Kind | Look For |
| :---: | --- |
| Instructions | `AGENTS.md`, `AGENTS.override.md`, `AGENT.md`, `CLAUDE.md`, `CLAUDE.local.md`, `.claude/CLAUDE.md`, `GEMINI.md`, `QWEN.md`, `CONVENTIONS.md`, `.github/copilot-instructions.md`, `.github/instructions/`, `.cursorrules`, `.cursor/rules/`, `.windsurfrules`, `.windsurf/rules/`, `.clinerules`, `.roo/`, `.junie/`, `.kiro/`, `.continue/rules/`, `.amazonq/rules/`, `.goosehints`, `.rules`, `WARP.md` |
| Skills, agents, commands | `.claude/`, `.gemini/`, `.opencode/`, `.codex/`, `.cursor/`, `.github/skills`, `.github/agents`, `.github/prompts`, `.agents/`, `.agent/`, a root `SKILL.md`, and the same folders inside packages |
| Memory and notes | `.claude/MEMORY.md`, `.claude/docs/`, `.claude/rules/`, plans, notes, to-do files, prompt folders |
| Documentation | Every `README*` and `CONTRIBUTING*`, `docs/`, `doc/`, ADR folders, package READMEs |
| Machinery | Hooks, `settings.json`, `.mcp.json`, workflows, `CODEOWNERS`, ignore files, lint and format configuration, package manifests, scripts that name any of these paths |

</div>

Read every Markdown file of the inventory in full. In a large repository, take one top-level area at a time, or hand
each to a read-only subagent when the user allows subagents. Skip vendored code (`vendor/`, `node_modules/`), build
output, generated files, and submodules.

## The Migration Map

Show one row per section, not per file, whenever the sections of a file go to different places:

<div align = "center">

| Source | Destination | Action | Why |
| :---: | :---: | :---: | --- |
| `CLAUDE.md`, "Commands" | `AGENTS.md`, guardrails | Move | Every task needs them |
| `CLAUDE.md`, "Deploy" | `docs/ARCHITECTURE.md`, "Build And Deploy" | Merge | Also said in `README.md`, which disagrees on the target |
| `docs/architecture.md` | `docs/ARCHITECTURE.md` | Rename (`git mv`) | Name of the layout |
| `.claude/agents/keeper.md` | `.agents/agents/keeper.md` and a pointer | Split | Tool limit stays in the pointer |
| `notes/plan-2025.md` | none | Drop after approval | Superseded, and nothing in it is unique |

</div>

Below the table, list: the names and paths that will break and where they are used, the conflicts between sources with a
recommendation each, the files that stay and why, anything that looks like a secret (file and line only), and the files
that git ignores and that therefore stay untouched. Then wait.

## What Stays Where It Is

<div align = "center">

| File | Why |
| :---: | --- |
| Root `README.md` | GitHub, PyPI, npm, and container registries show it, and package manifests name it. It tells end users what the project is and links into `docs/`; technical detail moves out of it. |
| `LICENSE`, `NOTICE`, disclaimers, `CODE_OF_CONDUCT.md`, `SECURITY.md`, `CITATION.cff` | Legal and community files that other systems look up by name |
| `CHANGELOG.md`, `VERSION` | Release tooling reads them |
| `CONTRIBUTING.md` | GitHub links it from new issues and pull requests. Move its content to `docs/README.md` and leave a short pointer. |
| A README inside a package or an application | It documents that package where its readers are. Give it a routing row instead of moving it, and remove from it only what another page owns. |
| Settings, hooks, permissions, MCP configuration, vendor commands | Only their vendor can read them |
| `CLAUDE.local.md`, `*.local.*`, `.env*`, and everything git ignores | Personal or secret. Never read into a tracked file. |

</div>

## Where Content Goes

<div align = "center">

| Content | Destination |
| --- | :---: |
| A command or rule that every task needs, ten at most | `AGENTS.md`, guardrails |
| When to read a page | `AGENTS.md`, routing row |
| Purpose, domain terms, user flows, product rules | `docs/PRODUCT.md` |
| Design, tech stack, data flow, boundaries, build, deploy, CI, versioning | `docs/ARCHITECTURE.md` |
| Prerequisites, setup, environment variables, local commands, platform notes, the agent files | `docs/README.md` |
| Detail about one component | `docs/components/<component>.md` (see **Component Pages**), or else `docs/ARCHITECTURE.md`, Components |
| A group of routes, a middleware, a module of the back end or the front end | `docs/backend/routes/<name>.md`, `docs/middleware/<name>.md`, `docs/backend/<name>.md`, `docs/frontend/<name>.md` (see **Pages That Mirror The Code**) |
| The engine, build order, schema changes, seeds, and naming of a database | `docs/database/README.md` |
| One schema, the extensions, the roles and rights of a database | `docs/database/schemas/<name>.md`, `docs/database/extensions.md`, `docs/database/security.md` |
| An application, a service, a package | `docs/applications.md`, `docs/services.md`, `docs/packages.md`, or with several, the folder of its kind (see **Pages That Mirror The Code**) |
| A decision with its reason | `XXXXX-imperative-title.md` in the decisions directory, `docs/decisions/` by default (see **Decisions**) |
| A known gap, an open question, or a wrong code comment | `docs/tasks/gaps.md` (see **Tasks, Gaps, And Risks**) |
| A risk, such as a security weakness | `docs/tasks/risks.md` |
| A task with its done criteria | `docs/tasks/pending.md` |
| Work marked as deferred, postponed, or on hold | Its own page, and an entry in `docs/tasks/deferred.md` |
| A repeatable workflow | `.agents/skills/<name>/SKILL.md` |
| A role with a mandate | `.agents/agents/<role>.md` |
| Anything only one vendor can use | That vendor's folder or entry point |
| Generic advice, restated code, a preamble, an outdated or repeated statement | Nowhere, with the reason in the map |

</div>

A topic page that would hold fewer than about 20 content lines (blank lines, headings, wrappers, and the separator rows
of tables do not count) is folded into the page above it. A page past 200 lines is split along its parts. A section, a
subsystem, or a layer moves to a topic page, `docs/<topic>.md` in lowercase kebab-case, with its own routing row and a
one-line summary left behind. A part that has a folder of its own (see **Pages That Mirror The Code**) goes there
instead of to a topic page, and its page is never folded, so a split and a fold never undo each other. A component page
becomes a folder of member pages under `docs/components/`. Without `docs/components/`, a split never makes a page for a
single component: the topic page takes a whole subsystem with its components. The pages of `docs/tasks/` exist only
when there is something to put in them, and are never folded into another page. In a public repository, and where
`docs/` is published, a security weakness goes into the report and never into a page.

Fill a template only with what the sources or the code state. A table cell they do not state reads `Not recorded`, and a
column that no row can fill is dropped. A fact that the template has no slot for gets a section of its own on the page,
so nothing is lost. A path, a route parameter, a command, and any other code on a page stand in a code span, so that
`/users/{name}` never reads as template text.

## Pages That Mirror The Code

Some parts of the code get pages of their own under `docs/`, and only in a repository whose code has that part. A
template named `name.md.template` gives one page per part, named after it in lowercase kebab-case, and a
`README.md.template` gives the index of its folder. The templates are in [`resources/docs/`](../resources/docs/), in the
folder of each kind. Decide each kind from the evidence below, and state the verdicts and their evidence with the mode.
A kind that the code does not have gets no folder, no routing row, and no link.

<div align = "center">

| Pages | The Code Has | One Page Per |
| :---: | --- | :---: |
| `docs/components/` | Mostly JavaScript or TypeScript (see **Component Pages**) | Component |
| `docs/backend/routes/` | Endpoints it serves: a `routes/` folder, a router, controllers or views mapped to paths, or API route files such as Next.js `app/api/`. The page routes of a front end are screens, never routes. | Group of routes under one prefix, or one route file |
| `docs/middleware/` | Code that wraps requests: a `middleware/` folder, Express `app.use`, a Next.js `middleware.ts`, Django `MIDDLEWARE`, ASGI middleware, or a guard that every route of a group depends on, such as a FastAPI dependency | Middleware |
| `docs/backend/`, `docs/frontend/` | A back end or a front end in a folder of its own, in any language: beside the other side, such as `backend/` and `frontend/` or `server/` and `client/`, or beside other parts, such as an API package next to the database it serves | Module or feature of that side |
| `docs/database/` | A database it defines: DDL scripts, migrations, ORM models, or a schema file such as `schema.prisma` | Schema, in `schemas/` |
| `docs/applications.md` | Applications that users run or open, kept as parts of the repository, such as in `apps/` or `applications/` | Application, when there are several |
| `docs/services.md` | Services that run on their own and that other parts call: a microservice, a worker, a scheduled job, or a separate database. The sides of one product are not services. | Service without a `README.md` beside its code |
| `docs/packages.md` | Packages that other code imports, such as in `packages/` or `libs/`, or the workspace of a package manager | Package without a `README.md` beside its code |

</div>

  * **Which kind claims a part.** Routes, middleware, the database, and components claim their code first.
    `docs/backend/` and `docs/frontend/` take the modules of each side that no other kind claims. A service layer
    inside a back end, such as `app/services/`, is a back-end module and never a service. The page routes of a
    front-end framework, such as the folders of Next.js `app/` outside `app/api/`, are screens on a front-end page or
    on the page of the application, never route pages. A repository that is only a back end, with its code at the
    root, keeps its module detail in `docs/ARCHITECTURE.md`, as it keeps its components.
  * **Routes.** The pages of routes always sit in `docs/backend/routes/`, also when nothing else of the back end gets a
    page, as in a repository that is only a back end or a Next.js application with an `app/api/`. `docs/backend/` then
    holds only `routes/`, and `AGENTS.md` has the row of the routes without the row of the back-end modules.
  * **One or several.** One application, service, or package gets one page, `docs/<kind>.md`, from the
    `README.md.template` of its kind. Several get a folder, whose `README.md`, from the same template, routes to each.
    When the count changes, the page and the index move into each other with `git mv`. When a second application
    appears, the pages of the first move from the root of `docs/` into its folder, `docs/applications/<app>/`. Each
    move is a row of the map, in Refresh mode too, and every link and routing row that named a page is updated.
  * **Applications.** A repository that is itself one application, with its code at the root, gets no applications
    page: `docs/ARCHITECTURE.md` describes it. Parts that ship together as one product, such as a back end and a front
    end with the compose file that runs them, are one application: a repository that holds only such a product gets
    no applications page and no services page, and `docs/ARCHITECTURE.md` describes its containers. A repository with
    one application among other parts gets `docs/applications.md`, and the pages of that application sit at the root
    of `docs/`. With several applications, as in a monorepo, a multi-project, or a multi-tenant repository,
    `docs/applications/README.md` routes to one folder per application, `docs/applications/<app>/`. Its `README.md`,
    from the same template, links every other page of the folder, and the folder holds the pages of the parts inside
    that application: its `middleware/`, `backend/` with the `routes/` in it, `frontend/`, `components/`, or
    `database/`. What several applications share stays at the root of `docs/`. A `README.md` beside the code of an
    application stays, and the page of the application links it instead of repeating it.
  * **Services and packages.** A service or a package keeps the `README.md` beside its code (see **What Stays Where It
    Is**), and its row in the index links that file. One without such a README gets a page of its own, from the
    `name.md.template` of its kind: `docs/<kind>/<name>.md` when there are several, or the sections of that template
    on `docs/<kind>.md` when it is the only one. The index holds only what crosses them: how they connect or depend on
    each other, their versions, and how to add one. The detail of one never goes to a topic page.
  * **Database.** `docs/database/README.md` holds the engine, the build order, the rules for changing the schema, the
    seeds, and the naming, and routes to one page per schema in `schemas/`. A schema is a namespace of the engine, such
    as a schema of PostgreSQL or SQL Server or a database of MySQL; for an engine without one, a page takes a group of
    tables or models that a task changes together. With several databases, such as a service with a database of its
    own, the schema pages of each sit in `schemas/<database>/`. A schema page links the rules for changing the schema
    in the README of the database: `../README.md`, or `../../README.md` from `schemas/<database>/`. `extensions.md`
    exists only when the database uses extensions. `security.md` exists only when the repository defines roles, users,
    rights, or row policies, and records them as they are: a weakness goes to `docs/tasks/risks.md`, or only into the
    report in a public repository.
  * **Small parts.** A page that mirrors the code stays however short, and the page of an application is never
    folded: the fold rule applies only to topic pages. A kind with one short part still gets its folder.
  * **Pages from an earlier run.** A topic page that an earlier run split out, such as `docs/schemas.md`,
    `docs/extensions.md`, or `docs/rest-api.md`, moves into the folder of its kind when the code has that kind: with
    `git mv` when it becomes one page, split along its parts when it becomes several. The pages of routes that an
    earlier run wrote to `docs/routes/`, or to `docs/applications/<app>/routes/`, move into `backend/routes/` beside
    it with `git mv`, one folder deeper, so the relative links on them change too. Each move is a row of the map, in
    Refresh mode too, and every link and routing row that named the page is updated.

## Component Pages

`docs/components/` exists only in a repository whose code is mostly JavaScript or TypeScript, such as a Node.js
service, a React application, or a set of scripts, and only when that code splits into components a task changes on
their own. Each component then gets one page there, from
[`name.md.template`](../resources/docs/components/name.md.template). State the verdict and its evidence with the mode.
In a repository with several applications, the verdict is made for each application from its own code, and the
components of one application sit in `docs/applications/<app>/components/`.

  * **Evidence.** A `package.json` at the root or in each workspace package, and most of the source files git tracks
    end in `.js`, `.jsx`, `.mjs`, `.cjs`, `.ts`, or `.tsx`. Vendored code, build output, and generated files do not
    count.
  * **Mixed repositories.** When JavaScript is one part among others, such as a Python service with a React front end,
    the answer is no unless the user says yes in the map. The user-interface components of a front end then go to its
    front-end pages. A yes leaves the check with a `WARN`, and the report gives the user's answer as its reason.
  * **Which application owns a component.** The folder of its code decides. A component in the folder of an
    application belongs to that application, and one in a shared package or at the root stays in `docs/components/`,
    however many applications use it.
  * **Components.** A component is a part of the code that a task changes on its own: a React component or a set of
    them, a Node.js module or service, a script. The folders under `docs/components/` mirror the folders of the code
    below the root of its components, such as `src/components/`, and each page takes the name of its component in
    lowercase kebab-case.
  * **Which components get a page.** In Migrate and Refresh mode, a component gets a page when the old documents
    describe it; each other component is a gap in `docs/tasks/gaps.md`, and one that the owner said needs no page gets
    none. In Create mode, every component that a task changes on its own gets a page.
  * **Every other repository** has no `docs/components/`. Component detail goes to the Components section of
    `docs/ARCHITECTURE.md`, and no routing row, table, or link names a component page.
  * **Pages from an earlier run.** Earlier versions of this command wrote component pages straight into `docs/`, as
    `docs/<component>.md` or `docs/<group>/`. In a JavaScript or TypeScript repository they move into `docs/components/`
    with `git mv`. In any other, their content folds into `docs/ARCHITECTURE.md`, or into a topic page once that passes
    200 lines, and the pages are removed. Each move is a row of the map, in Refresh mode too, and every link and routing
    row that named a page is updated.

## Tasks, Gaps, And Risks

Open work never shares a page. Each kind has its own checklist under `docs/tasks/`, from the templates in
[`resources/docs/tasks/`](../resources/docs/tasks/), and `docs/tasks/README.md` points at the pages that exist.

<div align = "center">

| Page | Holds |
| :---: | --- |
| `pending.md` | Work to do, each task with the conditions that prove it done |
| `gaps.md` | What is missing or out of date, open questions such as a conflict between sources, and wrong comments and docstrings |
| `risks.md` | What could break, leak, or go wrong, what limits it today, and what would close it |
| `deferred.md` | The items the user deferred, each with who deferred it, why, and what waits for it, while the item stays on its page |

</div>

  * **Format.** Each item is one checklist line under a `## YYYY-MM-DD` heading, the date it was opened (in
    `deferred.md`, the date it was deferred), with the newest date first. It opens with its criticality, `[RED]`,
    `[YELLOW]`, or `[GREEN]`, as its page defines them.
  * **Order.** Within a date the items run `[RED]` → `[YELLOW]` → `[GREEN]`, so a developer reads the most critical
    first. An item whose criticality changes moves within its date. Ticking an item does not move it, and only
    `--clean-tasks` removes a closed one (see [clean tasks](../rules/clean-tasks.md)).
  * **Criticality.** The old text rarely states one. Propose it for each item in the map, and write the one the user
    approved.
  * **Dates.** An item takes the date its source gives, or else the date of the commit that first added its text
    (`git log -S "<phrase>"`). An item found during the run takes the date of the run.
  * **Deferred work.** Only the user defers. A source that marks an item as deferred, postponed, or on hold gives two
    rows of the map: the item on its page, with its line ending in a pointer to `deferred.md`, and its entry there,
    with the criticality of the item. The entry names the author of the commit that added the note
    (`git log -S "<phrase>"`) and the reason the note gives; when it gives none, ask in the map. An item that only
    looks stale is a gap, never a deferral.
  * **Pages from an earlier run.** Earlier versions of this command wrote `docs/tasks.md`, `docs/tasks/tasks.md`, and
    `docs/gaps-and-risks.md`. `docs/tasks.md` or `docs/tasks/tasks.md`, whichever the run left, moves to
    `docs/tasks/pending.md` with `git mv`. `docs/gaps-and-risks.md` splits: Missing Or Stale, Open Questions, and Wrong
    Comments And Docstrings go to `gaps.md`, Security goes to `risks.md`, and the old page is removed. Their items take
    the format above. Each move is a row of the map, in Refresh mode too, and every link and routing row that named an
    old page is updated.

## Splitting An Always-Loaded File

Every line of the old `CLAUDE.md`, `GEMINI.md`, rules file, or prompt goes through this list, in order:

  1. Is it still true? Check the code. An outdated line is dropped, and the map says so.
  2. Does it apply to every task? It becomes a guardrail, unless ten already exist. Then the weakest one moves to a
     page.
  3. Does it apply when a certain path or topic is touched? It moves to the page of that topic, with a routing row.
  4. Can only one vendor use it? It stays with that vendor.

A rule with a `paths`, `globs`, or `applyTo` filter keeps its meaning as a routing row for the same paths.
`alwaysApply: true` makes a rule a candidate for a guardrail and nothing more.

## Skills, Commands, And Agents

  * **Skill**: move the whole folder with `git mv`. Keep the six standard frontmatter fields, and move every other key
    to the pointer. Rewrite tool names as actions, and vendor placeholders (`$ARGUMENTS`, shell-injection blocks) as
    prose: "the arguments the user gave".
  * **Skill inside a package**: it stays with its package, as `<package>/.agents/skills/<name>/`, with its pointer in
    `<package>/.claude/skills/<name>/` and a registry row that names the full path.
  * **Command**: one that any assistant could follow becomes a skill, and the command file is removed, because a skill
    shadows a command of the same name. One that needs a vendor feature stays where it is.
  * **Agent**: the body moves to `.agents/agents/<role>.md`. The tool list, model, and color move to the pointer, and
    the limits behind them are written out in **Boundaries**. Paths in the body that the migration renames are updated.
  * **Root `SKILL.md` used as an index**: its rows move to the registry, and the file goes, because skill installers
    read a root `SKILL.md` as a skill.

## Memory

A committed memory file of one vendor, such as `.claude/MEMORY.md`, stays where it is and is imported from that
vendor's entry point under the path the repository already uses. Facts in it that other tools need move out:
preferences that hold for every task to the guardrails, decisions to decision records, environment facts to
`docs/README.md`. What remains is short, dated, and points at the pages. Never copy the memory that a tool keeps
outside the repository.

## Decisions

Decision records follow the `make-adr` skill, which owns them. The two templates in `resources/docs/decisions/` are
exact copies of its templates: change them there first, then copy them here. When `make-adr` is installed, its rules
govern every record this command writes or moves. What follows is the part a migration needs.

  * **Directory.** The decisions directory is, in this order: the one the user names; the one recorded in the
    repository, as a line or routing row in `AGENTS.md`, else in `CLAUDE.md`, `GEMINI.md`, or
    `.github/copilot-instructions.md`, or as a path in an `.adr-dir` file at the root; one that already holds decision
    records; else `docs/decisions/`. Moving it into `docs/decisions/` is a row in the map like any other. When it
    moves, update the line, routing row, or `.adr-dir` file that recorded it. When the user declines, the records stay
    where they are, and the routing row in `AGENTS.md` names that directory. The check reads the directory the same
    way, apart from the one the user names, which it cannot know.
  * **Naming.** One file per decision, named `XXXXX-imperative-title.md`: a five-digit sequence number, then the
    title in lowercase kebab-case, starting with its verb. "Use PostgreSQL for Sessions" becomes
    `00003-use-postgresql-for-sessions.md`, and `File Title` and the `#` heading read `Use PostgreSQL for Sessions`.
  * **Numbers.** A record that already carries a number keeps it. Decisions without one take the next free numbers in
    the order they were accepted, oldest first. A record is never deleted. A missing one is a question for the user,
    and the default is to renumber the records after the gap and update every link to them, as `make-adr` does.
  * **Content.** Write only what the old text states. A required section it says nothing about reads `Not assessed`,
    and an optional section it says nothing about is left out. A decision in force is `ACCEPTED`.
  * **Dates.** `Created On` holds the date the decision was accepted and its author. When the text has neither, take
    both from the commit that first stated it, `git log --follow --diff-filter=A --format="%as (%an)" -- <file>`.
    `git log -S "<phrase>"` finds a sentence that moved between files.
  * **Origin.** The last line of the summary names the file the record came from, its old name when it was renamed
    (commits, code comments, and issues still use it), and the file whose history gave the date. Update every
    reference inside the repository.
  * **Additions.** A decision that only adds to an existing record, and leaves everything it decided true, goes into
    that record: a dated entry under **ADR Additional Changes**, and `(added YYYY-MM-DD)` after each line it adds to
    another section. A record that is still `PROPOSED` is edited in place instead, with no entry and no new date.
  * **Replacements.** A decision that reverses or replaces part of a record gets a record of its own. The old record
    is superseded as a whole: it keeps its text, and only its status, its links, and its remark change.
  * **Renames.** A record named another way, such as `YYYY-MM-DD-<slug>.md` or a four-digit `XXXX-<slug>.md`, two
    records that share a number, and a record in another layout are renamed or rewritten only when the user approves
    it in the map.
  * **Index.** The `README.md` of the directory, from its template: one row per record with its number, its slug
    linked to the file, its status flag, and its tags, and a row in the replacement table for each superseded record.

## Conflicts

When two sources disagree about what exists, the code decides. When they disagree about a rule, the decision with the
later date wins (its `Created On`, or the date of the addition that states it), whatever its number, and an undated
conflict is a question for the user. Never merge two versions into a third, and never settle a conflict silently.
While the question is open, it stands in `docs/tasks/gaps.md`.

## Names And Case

  * Rename with `git mv`, also when only the case changes (`architecture.md` to `ARCHITECTURE.md`). On Windows and macOS
    a plain rename is invisible to git, so Linux and CI keep the old name and every new link breaks there.
  * Quote every path. Repository paths hold spaces, brackets, and parentheses.
  * Line endings, indentation, encoding, and trailing whitespace follow `.gitattributes` and `.editorconfig`. Add no
    byte order mark, and never convert a file by hand.

## Re-Pointing

Search the whole repository for every old path, its file name, its folder, and strings that build it in code. Update
each hit in the same change: hooks, scripts, settings, workflows, `CODEOWNERS`, ignore files, lint and format
configuration, manifests, READMEs, and the bodies of skills and agents. Four are missed most often:

  1. **A hook that ignores `.claude/`** now sees every change under `.agents/`. Add the new folder to its list.
  2. **Path filters in workflows** (`paths`, `paths-ignore`) and `CODEOWNERS` patterns still name the old folders.
  3. **A documentation hook that maps code to pages** maps to pages that moved. Run it once after the change.
  4. **Package contents**. Check that `AGENTS.md`, `.agents/`, and `docs/` do not enter a published package by accident
     (`npm pack --dry-run`, the file list of a source distribution, `.dockerignore`).

## Deleting

  * Delete only tracked files, with `git rm`, after the last fact is placed and the user approved the row. Git history
    is the archive.
  * A unique but obsolete document the user wants to keep readable goes to `docs/archive/`, which no routing row names.
  * Never delete an untracked or ignored file. List it in the report.

</div>
