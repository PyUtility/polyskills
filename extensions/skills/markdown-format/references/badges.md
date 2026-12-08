<div align = "center">

# Badge Style

</div>

<div align = "justify">

This reference backs the `markdown-format` skill. Read it before adding or changing a badge.

## Format

All badges use the Shields.io static badge format with these fixed parameters:

```text
https://img.shields.io/badge/<Label>-%20<Text>-<COLOR>?style=plastic&logo=<LOGO>
```

  * Add badges only when creating or editing a `README.md` - never add them to any other file. If another file already
    has badges, keep them and apply the rules below to them.
  * `style=plastic` is mandatory - never use `flat`, `flat-square`, or `for-the-badge`.
  * Color each badge with the **official brand color** of the tool, service, or technology it represents - set both the
    `<COLOR>` segment and the matching `&logo=<LOGO>` slug to that brand.
  * When a badge has no associated brand (for example the `HOOKS`, `SKILLS`, `AGENTS`, and `COMMANDS` count badges in
    the root `README.md`), pick any distinct color - a Shields.io named color such as `purple`, `orange`, `red`, or
    `blue`, or a hex value - that no other badge in the same group already uses.
  * Use `%20` to encode spaces within label or text segments.
  * Place all badges inside the `center` div, each on its own line, with a blank line between the heading and the first
    badge block.
  * Wrap every badge in a link to the relevant file or URL: `[![Label](badge-url)](target-link)`.

## Brand Colors

Common brand colors used in this repo (hex without the leading `#`, paired with the Shields.io logo slug):

<div align = "center">

| Brand / Service | Color | Logo Slug |
| :---: | :---: | :---: |
| Python | `3776AB` | `python` |
| PyPI | `3775A9` | `pypi` |
| Git | `F05032` | `git` |
| GitHub | `181717` | `github` |
| GitHub Actions | `2088FF` | `githubactions` |
| PostgreSQL | `4169E1` | `postgresql` |
| SQLite | `003B57` | `sqlite` |
| Markdown | `000000` | `markdown` |
| Grammarly | `15C39A` | `grammarly` |
| Starship | `DD0B78` | `starship` |
| Anthropic / Claude | `D97757` | `anthropic` |

</div>

For any brand not listed here, use the color from that project's brand guidelines or its
[Simple Icons](https://simpleicons.org) entry.

</div>
