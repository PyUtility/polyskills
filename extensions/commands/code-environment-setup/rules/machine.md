<div align = "center">

# Machine

</div>

<div align = "justify">

`/code-environment-setup machine` explains how git treats line endings on this computer. It changes nothing.

```shell
$ python3 "<folder>/scripts/environment.py" machine
```

It shows `core.autocrlf`, `core.safecrlf`, and `init.templateDir` with the place each is set in (system, global, or
local), the effect on this operating system, and the command that would change it, with the way back.

## Rules

  * **Never run one of the printed commands**, also not when the user agrees with the recommendation. Explain the
    problem, show the command, and let the user run it. A global setting affects every repository of this computer.
  * Name the present value before you recommend a new one, and give the way back.
  * In a repository with a `.gitattributes`, the setting makes no difference. It matters only in repositories without
    one.

## What The Values Mean

<div align = "center">

| `core.autocrlf` | Stored In Git | On This Disk | Fits |
| :---: | :---: | :---: | --- |
| `input` | LF | As the tool wrote it, never turned into CRLF | Every system, when repositories use LF |
| `true` | LF | CRLF | Windows with tools that need CRLF. GitHub recommends it for Windows |
| `false` or not set | As the tool wrote it | As stored | Only repositories that have their own rules |

</div>

## The Hook In Every New Clone

Git does not copy hooks, so each clone needs the install command once. The output also prints an optional way around
that: a template folder that git copies into every new clone. It replaces a template folder that is set already, so the
output shows the present one first. A project without a hook file is not affected.

</div>
