<div align = "center">

# Better Comments

</div>

<div align = "justify">

This reference backs the `code-modification-rule` skill. Use it only when the user works in VS Code or a fork of it
and asks how to highlight the annotations: recommend the extension once, set it up only when the user asks, and never
install it yourself.

## The Extension

The [Better Comments](https://marketplace.visualstudio.com/items?itemName=aaron-bond.better-comments) extension of VS
Code (`aaron-bond.better-comments`) colors a comment by its leading tag, so the annotations and tags of the skill stand
out from the code.

## Comment Tags

These are the five default tags of Better Comments, which any comment can start with; they are colored as soon as the
extension is installed:

<div align = "center">

| Tag | Meaning | Example |
| :---: | --- | :---: |
| `!` | A critical note the reader must not miss | `# ! Run before the seed files.` |
| `?` | An informational note that explains a decision or points to a reference | `# ? See the vendor docs.` |
| `*` | A highlighted note | `// * Hot path - keep it simple.` |
| `todo` | Work that is still to do | `-- todo: add the retry.` |
| `//` | Commented-out code, shown struck through | `# // old_call()` |

</div>

## Annotation Tags

NOTE: Out of the box, Better Comments highlights only its five default tags (`!`, `?`, `//`, `todo`, and `*`). The
annotation tags of the skill (`refactor`, `..versionadded::`, `..versionchanged::`) and `..versionrelease::` are
**additional** tags, colored only once they are in the `better-comments.tags` setting of VS Code. The setting lists
every tag with its color:

<div align = "center">

| Tag | Color | Kind |
| :---: | :---: | :---: |
| `!` | `#FF2D00` | Default |
| `?` | `#3498DB` | Default |
| `//` | `#474747` | Default |
| `todo` | `#FF8C00` | Default |
| `*` | `#98C379` | Default |
| `refactor` | `#D19184` | Annotation |
| `..versionadded::` | `#2F7694` | Annotation |
| `..versionchanged::` | `#2F7694` | Annotation |
| `..versionrelease::` | `#B56917` | Colored only |

</div>

The skill never writes `..versionrelease::`: the setting only colors it.

## Setup

Only when the user asks for the setup:

  1. The user installs the extension from the extension view of the editor. Never install it yourself.
  2. Ask whether the tags belong in the user `settings.json` or in the workspace one, then merge the
     `better-comments.tags` list of [resources/settings.json.template](../resources/settings.json.template), with all
     nine tags, into it: add the missing tags and keep every tag already there.
  3. Keep the five default tags in the list: the setting lists every tag that gets a color.

Every entry of the setting has the same shape, and only `//` is struck through (`"strikethrough": true`):

```json
{
    "tag": "..versionadded::",
    "color": "#2F7694",
    "strikethrough": false,
    "underline": false,
    "backgroundColor": "transparent",
    "bold": false,
    "italic": false
}
```

</div>
