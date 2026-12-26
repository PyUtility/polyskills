<div align = "center">

# Editors And Tools

</div>

<div align = "justify">

Most tools need nothing after a run: git stores the right line ending whichever tool wrote the file, and the commit hook
repairs pasted tabs. The settings below save that round trip. Each user makes them once per computer, by hand. Name only
the tools the user works with.

<div align = "center">

| Tool | What To Set |
| :---: | --- |
| VS Code | Install the EditorConfig extension, then follow [editor settings](editor-settings.md) |
| JetBrains IDEs, Visual Studio | Nothing: they read `.editorconfig` by themselves |
| Notepad++ | Preferences > New Document > Unix (LF), and Preferences > Indentation > spaces, size 4. Its EditorConfig plugin does the same per file type |
| SQL Server Management Studio | Tools > Options > Text Editor > All Languages > Tabs > Insert spaces, size 4 |
| pgAdmin | Preferences > "Use spaces?" on. On Windows a new query starts as CRLF, and the status bar changes that |
| Jupyter in the browser | Nothing: it has no such setting, and git stores the right ending |

</div>

## SQL Server Management Studio

  * The three lines that `.editorconfig` holds for `*.sql` (`indentation_mode`, `indentation_size`, and
    `format_on_save`) are read only by its formatter, which exists since version 22.7, and its choice between tabs and
    spaces since 22.9. They do nothing while someone types or pastes. That is why the option above has to be set as
    well.
  * Adaptive formatting can bring tabs back and should be off. Visual Studio has it under Text Editor > Advanced. Its
    place in Management Studio is not confirmed, so say so when you name it.
  * `sp_helptext` prints a procedure in pieces of 255 characters when its lines end with LF only. `OBJECT_DEFINITION()`
    returns it whole.

## Coding Assistants

They need no rule in their instruction files. They write files like any other tool, and git, the hook, and the CI check
apply to them as well. An assistant that commits sees the hook stop, adds the repaired files, and commits again.

</div>
