# -*- encoding: utf-8 -*-

"""
Builds the files for GitHub: the check of line endings, hooks, and
secrets, the weekly audit of the libraries, and Dependabot. Nothing
in this module changes anything on GitHub.
"""

from __future__ import annotations

import re

from pathlib import PurePosixPath

from context import Context
from templates import fill, plain


def workflows(context : Context) -> dict[str, str]:
    """
    Read the workflows of the project.

    :type  context: Context
    :param context: The state of the look.

    :rtype:   dict[str, str]
    :returns: The text of each workflow by its path.
    """

    return {
        path : context.current(path) for path in context.survey.visible
        if re.fullmatch(r"\.github/workflows/[^/]+\.ya?ml", path)
    }


def offer_check(
    context : Context, setup : str, secrets : bool, declined : bool
) -> None:
    """
    Offer the workflow that checks what a missing hook lets through.

    :type  context: Context
    :param context: The state of the look.

    :type  setup: str
    :param setup: ``pre-commit`` or ``prek``.

    :type  secrets: bool
    :param secrets: Scan the pushed commits for secrets.

    :type  declined: bool
    :param declined: The user does not want old files repaired.
    """

    path = ".github/workflows/code-environment.yml"
    host = context.survey.repository.remote()[0]
    if host != "github.com":
        text = (
            "The line ending check for another CI: git add"
            " --renormalize . && git diff --cached --name-only"
            " --exit-code"
        )
        program = "prek" if setup == "prek" else "pre-commit"
        context.manual.append(f"{text}. The hooks: {program} run"
                              " --all-files")
        return

    hosted = context.answer("pre-commit-ci") == "yes"
    if re.search(r"(?m)^ci:", context.current(".pre-commit-config.yaml")):
        hosted = context.ask(
            "pre-commit-ci", "Does the service pre-commit.ci run the"
            " hooks of this repository already?", ("yes", "no")
        ) == "yes"

    parts = {setup}
    if not hosted:
        parts.add("hooks")
    if secrets:
        parts.add("secrets")
    if declined:
        parts.add("declined")

    # ? mypy and prettier need the installed project, which this
    # ? workflow does not have
    versions = {"prek" : "prek==0.6.2", "pre-commit" : "pre-commit==4.7.0"}
    text = fill(
        context.template("github", "code-environment.yml.template"),
        {
            "program" : versions[setup], "command" : setup,
            "skip" : ",".join(["gitleaks", *context.programs])
        }, parts
    )
    caught = ["wrong endings"]
    if "hooks" in parts:
        caught.append("whitespace")
    if "secrets" in parts:
        caught.append("secrets")
    listed = " and ".join(caught) if len(caught) < 3 \
        else f"{', '.join(caught[:-1])}, and {caught[-1]}"

    context.offer(
        path, text, f"catches {listed} from a clone without the hook and"
        " from edits on the website",
        ["when pre-commit.ci runs the hooks already, answer"
         " --set pre-commit-ci=yes", "the version of the hook program in"
         " this file has to be raised by hand"]
    )


def _folders(paths : list[str]) -> list[str]:
    """
    Turn files into the folders that Dependabot has to look at. Three
    or more folders side by side become one pattern.

    :type  paths: list[str]
    :param paths: The files.

    :rtype:   list[str]
    :returns: The folders, with a leading slash.
    """

    found = {
        "/" + ("" if str(PurePosixPath(path).parent) == "."
               else str(PurePosixPath(path).parent)) for path in paths
    }
    groups : dict[str, list[str]] = {}
    for one in found:
        groups.setdefault(one.rpartition("/")[0], []).append(one)

    result = []
    for parent, members in groups.items():
        if parent and len(members) >= 3:
            result.append(f"{parent}/*")
        else:
            result += members

    return sorted(result)


def _directory(paths : list[str]) -> str:
    """
    Write the folder lines of one entry.

    :type  paths: list[str]
    :param paths: The files of this kind.

    :rtype:   str
    :returns: One ``directory`` line, or a list of ``directories``.
    """

    folders = _folders(paths) or ["/"]
    if len(folders) == 1 and "*" not in folders[0]:
        return f'    directory: "{folders[0]}"'

    lines = "\n".join(f'      - "{one}"' for one in folders)
    return f"    directories:\n{lines}"


def python_files(context : Context) -> list[str]:
    """
    List the dependency files of Python.

    :type  context: Context
    :param context: The state of the look.

    :rtype:   list[str]
    :returns: The paths.
    """

    return plain([
        path for path in context.survey.visible
        if PurePosixPath(path).name in ("pyproject.toml", "uv.lock")
        or re.fullmatch(
            r"requirements[\w.-]*\.txt", PurePosixPath(path).name
        )
    ])


def offer_dependabot(context : Context, setup : str) -> None:
    """
    Offer ``.github/dependabot.yml`` with the entries in use.

    :type  context: Context
    :param context: The state of the look.

    :type  setup: str
    :param setup: The hook setup, or an empty string.
    """

    survey = context.survey
    host, _, project = survey.repository.remote()
    renovate = survey.has(
        "renovate.json", "renovate.json5", ".renovaterc",
        ".renovaterc.json", ".github/renovate.json"
    )
    if renovate or survey.has(".github/dependabot.yaml"):
        return
    if host != "github.com":
        context.manual.append(
            "Dependabot works on GitHub only. Renovate does the same"
            " for GitLab, Bitbucket, and Azure DevOps"
        )
        return

    docker = plain([
        path for path in survey.visible
        if re.match(r"(?i)(dockerfile|.+\.dockerfile$)",
                    PurePosixPath(path).name)
    ])
    compose = plain(survey.named(
        "compose.yaml", "compose.yml", "docker-compose.yml",
        "docker-compose.yaml"
    ))
    database = context.answer("database")
    if "database" in context.listed("with") and not compose:
        compose = ["compose.yaml"]
    python = python_files(context)
    locked = any(path.endswith("uv.lock") for path in python)
    node   = plain(survey.named("package.json"))
    images = {
        "postgres" : "postgres", "mysql" : "mysql",
        "sqlserver" : "mcr.microsoft.com/mssql/server"
    }

    entries = {
        "docker" : (docker, "docker: the base images"),
        "compose" : (compose, "docker-compose: the images of the services"),
        "actions" : (
            workflows(context) or (setup and context.wants(
                ".github/workflows/code-environment.yml"
            )), "github-actions: the actions in the workflows"
        ),
        "pip" : (python, f"{'uv' if locked else 'pip'}: the Python"
                 " libraries, in one request"),
        "npm" : (node, "npm: the JavaScript libraries, in one request"),
        "pre-commit" : (
            setup == "pre-commit" and
            context.answer("pre-commit-ci") != "yes",
            "pre-commit: the versions of the commit hooks"
        )
    }
    parts = {name for name, (found, _) in entries.items() if found}
    if not parts:
        return

    bases = [
        re.search(rb"(?mi)^FROM\s+(\S*/)?python:", survey.text(path))
        for path in docker
    ]
    if any(bases):
        parts.add("python-image")
    if database in images:
        parts.add("database")

    lines = [
        f"#   * {text}" for name, (_, text) in entries.items()
        if name in parts
    ]
    current = context.current(".github/dependabot.yml")
    text = fill(
        context.template("github", "dependabot.yml.template"), {
            "project" : project or "this project",
            "explained" : "\n".join(lines),
            "docker-directory" : _directory(docker),
            "compose-directory" : _directory(compose),
            "pip-ecosystem" : "uv" if locked else "pip",
            "pip-directory" : _directory(python),
            "npm-directory" : _directory(node),
            "database-image" : images.get(database, "")
        }, parts
    ).replace("updates:\n\n", "updates:\n")

    notes = []
    if current:
        blocks = re.split(r"(?m)^(?=  - package-ecosystem:)", text)[1:]
        have = set(re.findall(
            r"package-ecosystem:\s*[\"']?([\w-]+)", current
        ))
        if have & {"pip", "uv"}:
            have |= {"pip", "uv"}
        more = [
            one for one in blocks if re.search(
                r"package-ecosystem: \"([\w-]+)\"", one
            ).group(1) not in have
        ]
        if not more:
            return
        if not re.search(r"(?m)^updates:\s*$", current) or re.findall(
            r"(?m)^([a-z-]+):", current
        )[-1] != "updates" or not re.search(
            r"(?m)^  - package-ecosystem", current
        ):
            context.manual.append(
                "Entries missing in .github/dependabot.yml, to paste"
                " under `updates`:\n" + "".join(more).rstrip()
            )
            return
        text = current.rstrip("\n") + "\n\n" + "".join(more)

    labels = sorted(set(re.findall(r"- \"((?:bot|dependencies)/\w[\w-]*)\"",
                                   text)))
    context.offer(
        ".github/dependabot.yml", text, "keeps "
        + ", ".join(sorted(parts & set(entries))) + " up to date", notes
    )
    context.manual.append(
        "GitHub adds a label only when it exists. To create the labels:\n"
        + "\n".join(f"  gh label create {one}" for one in labels)
    )


def offer_audit(context : Context) -> None:
    """
    Offer the weekly audit of the libraries.

    :type  context: Context
    :param context: The state of the look.
    """

    survey = context.survey
    path   = ".github/workflows/dependency-audit.yml"
    if survey.repository.remote()[0] != "github.com":
        return

    present = "\n".join(
        text for name, text in workflows(context).items() if name != path
    )
    audits = r"pip-audit|npm audit|osv-scanner|safety (check|scan)|trivy"
    if re.search(audits, present):
        return

    python = python_files(context)
    locks  = plain(survey.named("package-lock.json"))
    others = survey.named("pnpm-lock.yaml", "yarn.lock")
    if others:
        context.manual.append(
            "To check the libraries of pnpm or Yarn: `pnpm audit` or"
            " `yarn npm audit`"
        )
    if not python and not locks:
        return

    commands, tools = [], ""
    uv    = [one for one in python if one.endswith("uv.lock")]
    texts = [one for one in python if one.endswith(".txt")]
    built = [one for one in python if one.endswith("pyproject.toml")]
    for one in uv:
        folder = str(PurePosixPath(one).parent)
        tools  = " uv==0.13.17"
        commands.append(
            f"uv export --project {_shell(folder)} --frozen --all-groups"
            " --all-extras --no-emit-project --quiet --output-file"
            " \"$RUNNER_TEMP/locked.txt\""
        )
        commands.append(
            "pip-audit --require-hashes --disable-pip -r"
            " \"$RUNNER_TEMP/locked.txt\" || code=1"
        )
    for one in texts:
        commands.append(f"pip-audit -r {_shell(one)} || code=1")
    if not uv and not texts:
        for one in built:
            folder = str(PurePosixPath(one).parent)
            commands.append(f"pip-audit {_shell(folder)} || code=1")

    notes = [
        "GitHub tells only the person who last changed the schedule when"
        " a weekly run fails, and stops the schedule of a public"
        " repository after 60 days without activity. Dependabot alerts"
        " reach everyone who watches the repository"
    ]
    if python and not uv:
        notes.append(
            "without a lock file it checks a fresh install, and optional"
            " groups are not covered"
        )

    folders = [str(PurePosixPath(one).parent) for one in locks]
    npm = [
        f"npm audit --package-lock-only --prefix {_shell(one)} || code=1"
        for one in folders
    ]
    watched = sorted({*python, *locks})
    parts = {name for name, on in (("python", python), ("npm", npm)) if on}
    text = fill(
        context.template("github", "dependency-audit.yml.template"), {
            "paths" : "\n".join(f'      - "{one}"' for one in watched),
            "python-version" : context.answer("python") or "3.13",
            "python-tools" : tools,
            "python-commands" : _indented(commands),
            "node-version" : context.answer("node") or "24",
            "npm-commands" : _indented(npm)
        }, parts
    )
    context.offer(
        path, text, "reports known security holes in the libraries once"
        " a week and after a change of a dependency file", notes
    )


def _shell(path : str) -> str:
    """
    Quote a path for the shell of a workflow.

    :type  path: str
    :param path: The path.

    :rtype:   str
    :returns: The path, in single quotes when it needs them.
    """

    if re.fullmatch(r"[\w./-]+", path) and not path.startswith("-"):
        return path

    return f"'./{path}'"


def _indented(lines : list[str]) -> str:
    """
    Indent commands to their place in a workflow.

    :type  lines: list[str]
    :param lines: The commands.

    :rtype:   str
    :returns: The lines, joined.
    """

    return "\n".join(f"          {line}" for line in lines)
