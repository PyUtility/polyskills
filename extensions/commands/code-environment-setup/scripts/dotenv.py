# -*- encoding: utf-8 -*-

"""
Builds ``.env.example``: the names of the environment variables that
the code reads, without any value. A ``.env`` file is opened only
after a yes, and only its names leave this module.
"""

from __future__ import annotations

import re

from pathlib import PurePosixPath

from context import Context


def read_names(text : str) -> list[str]:
    """
    Read the names of a ``.env`` file. The reader is strict, so that
    no part of a value can pass as a name: it follows quotes over
    several lines, and gives up when a quote stays open.

    :type  text: str
    :param text: The content of the file.

    :rtype:   list[str]
    :returns: The names, or none at all when a quote stays open.
    """

    found, lines = [], text.lstrip("\ufeff").replace("\r", "").split("\n")
    idx = 0
    while idx < len(lines):
        line = lines[idx]
        idx += 1
        match = re.match(
            r"^\s*(?:export\s+)?([A-Za-z_][A-Za-z0-9_]*)\s*=\s*(.*)$", line
        )
        if not match:
            if line.strip() and not line.lstrip().startswith("#"):
                return []
            continue

        name, value = match.groups()
        quote = value[:1]
        if quote and quote in "\"'`":
            rest = value[1:]
            while not re.search(rf"(?<!\\){quote}", rest):
                if idx >= len(lines):
                    return []
                rest = lines[idx]
                idx += 1
        found.append(name)

    return list(dict.fromkeys(found))


def names_in_code(context : Context) -> list[str]:
    """
    Find the variables that the code reads by their literal name.

    :type  context: Context
    :param context: The state of the look.

    :rtype:   list[str]
    :returns: The names, sorted, without those of the system.
    """

    name  = r"[\"']([A-Za-z_][A-Za-z0-9_]*)[\"']"
    forms = {
        "python" : [
            rf"\bgetenv\(\s*{name}", rf"\benviron\[\s*{name}\s*\]",
            rf"\benviron\.get\(\s*{name}"
        ],
        "js" : [
            r"\bprocess\.env\.([A-Za-z_][A-Za-z0-9_]*)",
            rf"\bprocess\.env\[\s*{name}\s*\]",
            r"\bimport\.meta\.env\.([A-Za-z_][A-Za-z0-9_]*)"
        ],
        "go" : [rf"\bos\.(?:Getenv|LookupEnv)\(\s*{name}"]
    }
    system = (
        "PATH HOME USER USERNAME SHELL TEMP TMP TMPDIR PWD LANG LC_ALL"
        " CI TERM EDITOR USERPROFILE APPDATA LOCALAPPDATA PROGRAMFILES"
        " SYSTEMROOT COMSPEC PYTHONPATH NODE_ENV MODE DEV PROD SSR"
        " BASE_URL"
    ).split()

    found = set()
    for path in context.survey.of(*forms):
        parts = PurePosixPath(path).parts
        if {"test", "tests", "__tests__"} & set(parts) \
                or re.search(r"(^test_|\.test\.|\.spec\.)", parts[-1]):
            continue

        key  = context.survey.catalogue.of(path).key
        text = context.survey.text(path).decode("utf-8", "replace")
        for form in forms[key]:
            found.update(re.findall(form, text))

    return sorted(
        one for one in found
        if one not in system
        and not one.startswith(("GITHUB_", "XDG_"))
    )


def example(context : Context) -> str:
    """
    Find the example file of the project.

    :type  context: Context
    :param context: The state of the look.

    :rtype:   str
    :returns: Its name, or ``.env.example`` when there is none.
    """

    known = (".env.example", ".env.sample", ".env.template")
    return next(
        (name for name in known if context.survey.has(name)), known[0]
    )


def offer(context : Context, may_read : bool) -> None:
    """
    Offer the example file, or its missing names.

    :type  context: Context
    :param context: The state of the look.

    :type  may_read: bool
    :param may_read: The user allowed it to open the ``.env`` file.
    """

    path = example(context)
    if not context.wants(path):
        return

    found  = names_in_code(context)
    found += [one for one in context.variables if one not in found]
    if context.survey.has(".env"):
        if may_read:
            more = read_names(context.current(".env"))
            if not more:
                context.notes.append(
                    ".env was skipped: it holds a line that is no"
                    " assignment, or a quote that stays open"
                )
            found += [one for one in more if one not in found]
        else:
            context.notes.append(
                ".env exists and was not opened. With --read-env, its"
                " names (never its values) are used as well"
            )
    if not found:
        return

    current = context.current(path)
    have = set(re.findall(
        r"(?m)^\s*#?\s*(?:export\s+)?([A-Za-z_][A-Za-z0-9_]*)\s*=", current
    ))
    more  = [one for one in found if one not in have]
    other = sorted(have - set(found))
    if other:
        context.notes.append(
            f"{path} names {len(other)} variable(s) that no code reads by"
            f" name: {', '.join(other[:5])}"
        )
    if not more:
        return

    if current:
        text = current.rstrip("\n") + "\n" + "=\n".join(more) + "=\n"
    else:
        text = (
            "# Copy this file to .env and fill in the values. Never commit"
            " .env\n" + "=\n".join(more) + "=\n"
        )
    context.offer(
        path, text, "shows a new clone which environment variables to"
        " fill in, names only",
        ["a name that the code builds at run time is not found"]
    )
