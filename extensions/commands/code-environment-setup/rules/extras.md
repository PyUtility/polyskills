<div align = "center">

# Extras

</div>

<div align = "justify">

`with=` adds files that the command never offers on its own. Several names go with commas between them, as in
`with=devcontainer,database`. Pass the argument on as `--set with=devcontainer,database`. Mention an extra only when the
user asks what else the command can do.

<div align = "center">

| Name | Creates | Asks For |
| :---: | --- | --- |
| `devcontainer` | `.devcontainer/devcontainer.json` | The name of an image, the path of a Dockerfile, or `service:` with the name of a Compose service |
| `database` | `compose.yaml` with one database, reachable only from this computer | `postgres`, `sqlserver`, or `mysql`, and its version |
| `claude-secrets` | Rules in `.claude/settings.json` that keep Claude Code from reading `.env` files | Nothing |

</div>

## Rules

  * **`database`**: the password comes from `.env`, which the command never writes. Its name goes into `.env.example`.
    The user accepts the licence of SQL Server personally, by setting `ACCEPT_EULA` in `.env`. Never set it for them,
    and say that its image needs an x86-64 machine. A Compose file that exists stays as it is.
  * **`devcontainer`**: never guess the image. An existing dev container stays as it is.
  * **`claude-secrets`**: say that it covers Claude Code only and prevents accidents. A script can still read the file,
    and this command does so after a yes. The rules join those that are there.
  * An unknown name is reported and skipped.

</div>
