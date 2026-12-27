<div align = "center">

# Templates

</div>

<div align = "justify">

Read this file for a root `README.md`, `ARCHITECTURE.md`, or `PRODUCT.md`. The templates in `resources/` belong to the
developer mode; `--general` never uses them. Copy a template with a command when you have a shell, and change the copy.

## A New File

  1. Copy the template. `README.md` goes to the root. `ARCHITECTURE.md` and `PRODUCT.md` go where the project keeps such
     pages, and to the root when it has none.
  2. Replace every `{value}` from the repository, and write what the code does: when another file says something else,
     the report names both. A required value that nothing records is a question for the report. Leave its line out, and
     its heading when nothing is left below it. Never guess, and never write a filler such as "TBD".
  3. A block that starts with `{{ OPTIONAL: when ...` and ends with `}}` stays only when its condition holds. Remove the
     two marker lines either way.
  4. Headings, their names, and their order come from the template. A project adds a section of its own after the ones
     that exist, and before License.
  5. Search the file for `{{`, `}}`, and `{` before you hand it over.

## A File That Exists

  1. Its headings, order, emoji, wrappers, badges, pictures, sponsors, notices, anchors, HTML comments, and generator
     markers stay. The wording follows the **Core Rules**.
  2. Match its sections with the table below. A section counts when its content is there under another name, or when a
     link leads to it.
  3. Add a missing section only from facts in the repository, under the template's name, and only when its condition
     holds. It goes where the template has it, next to the sections that are there.
  4. The report lists, in the template's order, every section that applies and is still missing, with the question that
     would fill it. This is what keeps documents of several repositories alike.
  5. "Use the template" from the user reshapes the file fully. List what has no place in it before you remove anything.

<div align = "center">

| Template Section | Also Counts As |
| :---: | --- |
| Getting Started | Installation, Install, Quick Start, or a link to the install page |
| Getting Help | Support, Community, Contact, Discussion |
| Documentation | Links, Resources, Wiki |
| Local Development | Development, Building, or a link to `CONTRIBUTING.md` |
| Components | Code Map, Structure, Layout, Packages, Crates |
| Data Flow | Lifecycle, Pipeline, Request Flow |
| Boundaries | Invariants, Principles, What It Is Not |
| Users And Flows | Users, Audience, Jobs To Be Done |
| Out Of Scope | Non-goals, What It Is Not For |

</div>

## Files That Take No Template

  * A README of a package gets an opening, installation, usage, and links. An index of a folder gets one paragraph and
    its list.
  * A `PRODUCT.md` with the headings Product Purpose, Register, or Platform belongs to a design tool that reads it. Keep
    its headings and any schema comment, and change only the wording.
  * `VISION.md`, a threat model, and a profile README keep their own shape.
  * Edit only the language the user named, and report that the translations now differ.

</div>
