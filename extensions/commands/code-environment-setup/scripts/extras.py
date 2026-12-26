# -*- encoding: utf-8 -*-

"""
The extras that are only offered when the user names them with
``with=``: a dev container, a local database, team files for GitHub,
and rules that keep Claude Code away from ``.env`` files.
"""

from __future__ import annotations

import copy
import json
import re

from context import Context, json_text
from templates import fill


def offer(context : Context) -> None:
    """
    Offer the extras the user named.

    :type  context: Context
    :param context: The state of the look.
    """

    known = {
        "devcontainer" : _devcontainer, "database" : _database,
        "claude-secrets" : _claude
    }
    for name in context.listed("with"):
        if name in known:
            known[name](context)
        else:
            context.notes.append(
                f"unknown extra: {name}. Known: {', '.join(known)}"
            )


def _database(context : Context) -> None:
    """
    Offer ``compose.yaml`` with one database for local work.

    :type  context: Context
    :param context: The state of the look.
    """

    if context.survey.has(
        "compose.yaml", "compose.yml", "docker-compose.yml",
        "docker-compose.yaml"
    ):
        context.notes.append("a Compose file exists and stays as it is")
        return

    engine = context.ask(
        "database", "Which database should compose.yaml start?",
        ("postgres", "sqlserver", "mysql")
    )
    version = context.ask(
        "database-version", "Which version of the database, for example"
        " 18 for PostgreSQL, 2025-latest for SQL Server, or 8.4 for"
        " MySQL?"
    )
    if not engine or not re.fullmatch(r"[\w.-]+", version):
        return

    names = {
        "postgres" : ["POSTGRES_PASSWORD"],
        "mysql" : ["MYSQL_ROOT_PASSWORD"],
        "sqlserver" : ["ACCEPT_EULA", "MSSQL_SA_PASSWORD"]
    }
    context.variables += names[engine]

    # ? from version 18 on, the image keeps its data one folder higher
    major = int((re.match(r"\d+", version) or ["18"])[0])
    place = "/var/lib/postgresql" + ("" if major >= 18 else "/data")
    notes = ["the password comes from .env, which this run never writes"]
    if engine == "sqlserver":
        notes.append(
            "you accept the licence of SQL Server yourself, in .env, and"
            " the image needs an x86-64 machine"
        )
    context.offer("compose.yaml", fill(
        context.template("extras", "compose.yaml.template"),
        {"version" : version, "postgres-data" : place}, {engine}
    ), "starts a database that only this machine can reach", notes)


def _devcontainer(context : Context) -> None:
    """
    Offer ``.devcontainer/devcontainer.json``.

    :type  context: Context
    :param context: The state of the look.
    """

    if context.survey.has(
        ".devcontainer/devcontainer.json", ".devcontainer.json"
    ):
        context.notes.append("a dev container exists and stays as it is")
        return

    base = context.ask(
        "devcontainer", "What should the dev container start from: the"
        " name of an image, the path of a Dockerfile, or `service:` with"
        " the name of a service in compose.yaml?"
    )
    if not base or re.search(r"[\"\\\s]", base):
        return

    kind = "image"
    if base.startswith("service:"):
        kind = "service"
    elif context.survey.has(base):
        kind = "dockerfile"
    project = context.survey.repository.remote()[2] \
        or context.survey.repository.root.name
    context.offer(".devcontainer/devcontainer.json", fill(
        context.template("extras", "devcontainer.json.template"), {
            "project" : json.dumps(project)[1:-1], "image" : base,
            "dockerfile" : f"../{base}",
            "service" : base.partition(":")[2]
        }, {kind}
    ), "describes the same workspace for everyone")


def _claude(context : Context) -> None:
    """
    Offer rules in ``.claude/settings.json`` against reading secrets.

    :type  context: Context
    :param context: The state of the look.
    """

    path = ".claude/settings.json"
    text = context.current(path)
    try:
        values = json.loads(text) if text else {}
        before = copy.deepcopy(values)
        rules  = values.setdefault("permissions", {})
        deny   = rules.setdefault("deny", [])
        known  = {str(one) for one in deny}
    except (ValueError, AttributeError, TypeError):
        context.notes.append(f"{path} could not be read and stays as it is")
        return

    names = (
        ".env", ".env.local", ".env.*.local", ".env.development",
        ".env.production", ".env.staging", ".env.test"
    )
    more = [
        rule for rule in (f"Read(**/{name})" for name in names)
        if rule not in known
    ]
    if not more:
        return

    deny.extend(more)
    new = json_text(text, before, values)
    if not new:
        context.manual.append(
            f"{path} has a layout of its own, so add these to `deny` under"
            f" `permissions` by hand: {', '.join(more)}"
        )
        return

    context.offer(
        path, new,
        "keeps Claude Code from opening .env files by accident", [
            "it covers Claude Code only and prevents accidents: a script"
            " can still read the file, and this command does so after a"
            " yes"
        ]
    )
