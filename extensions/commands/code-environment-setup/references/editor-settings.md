<div align = "center">

# Editor Settings

</div>

<div align = "justify">

VS Code does not read `.editorconfig` by itself. With the EditorConfig extension, the file wins over `editor.tabSize`,
`editor.insertSpaces`, and the blocks per language such as `"[markdown]"`. A few settings still get in the way, so a run
can check them.

## The Check Is Read-Only

  1. Ask first, in every run, and name the files: the user settings, the settings of each profile, and
     `.vscode/settings.json` in the repository. `look` lists those that exist without opening one.
  2. After a yes, pass `--read-editor-settings`. The script reads these files and the list of installed extensions. It
     does not start VS Code, prints only the settings of the table below, and never prints the value of another one.
  3. After a no, the same table is printed as a list to go through by hand, and none of the files is opened.
  4. **Never write to these files, and never offer to.** Show the present value, what it causes, and the exact line to
     change. The user makes the change.

## What Is Checked

<div align = "center">

| Setting | Problem | Recommendation |
| :---: | --- | --- |
| EditorConfig extension | Without it, VS Code ignores `.editorconfig` | Install `EditorConfig.EditorConfig` |
| `files.trimTrailingWhitespace`, `files.insertFinalNewline` | `true` also changes files that `.editorconfig` leaves alone, such as `.csv` and `.patch` | Remove the line |
| `files.trimTrailingWhitespaceInRegexAndStrings` | On by default: saving also trims inside strings over several lines | Set it to `false` |
| `editor.formatOnSave` | A formatter rewrites whole files on save | Decide on purpose, per language |
| `prettier.useEditorConfig` | `false` lets Prettier use its own widths | Remove the line |
| `editor.tabSize`, `editor.insertSpaces`, also per language | No effect here, but they apply in folders without an `.editorconfig` | Optional: the printed block with the same widths |
| `files.eol` | `auto` starts new files as CRLF on Windows | Optional: `"\n"` |
| `diffEditor.ignoreTrimWhitespace` | On by default: the diff view hides changes of whitespace | Optional: `false` |

</div>

## What It Cannot See

  * Whether the extension is installed but switched off, also for one workspace.
  * The settings of the host, from WSL or from a container. The list by hand is printed instead.
  * Editors built on VS Code, apart from VSCodium. Cursor, Windsurf, and Antigravity do not document where their
    settings are, so give their users the list.

The command writes no `.vscode/settings.json`, because it would override what each person chose. It offers
`.vscode/extensions.json`, which recommends the EditorConfig extension and one per language.

</div>
