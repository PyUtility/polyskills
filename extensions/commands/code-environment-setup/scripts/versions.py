# -*- encoding: utf-8 -*-

"""
Offers the files that name a version, and ``.dockerignore``. Each
version is asked and never guessed; a suggestion is only what the
project says elsewhere.
"""

from __future__ import annotations

import json
import re

from context import Context, Offer
from linters import lowest_python
from templates import fill


def offer(context : Context) -> None:
    """
    Offer every version file whose signal is there.

    :type  context: Context
    :param context: The state of the look.
    """

    survey = context.survey
    tools  = context.current("mise.toml") + context.current(".mise.toml")
    asdf   = context.current(".tool-versions")

    project = survey.has(
        "pyproject.toml", "setup.py", "requirements.txt", "Pipfile"
    )
    stated = re.search(r"(?m)^\s*python\b", tools + "\n" + asdf)
    if project and context.uses("python") and not stated \
            and not survey.has(".python-version") \
            and context.wants(".python-version"):
        lowest = lowest_python(context)
        value  = context.ask(
            "python-version", "Which Python version should tools such as"
            " uv and pyenv use here, as MAJOR.MINOR? The project supports"
            f" {lowest or 'an unknown version'} and later.",
            suggested = lowest
        )
        if re.fullmatch(r"3\.\d+", value):
            notes = []
            if lowest and _number(value) < _number(lowest):
                notes.append(f"requires-python asks for {lowest} or later")
            context.offer(
                ".python-version", f"{value}\n", "the Python version for"
                " tools that read it", notes
            )

    package = context.current("package.json")
    stated  = re.search(r"(?m)^\s*(node|nodejs)\b", tools + "\n" + asdf)
    if package and not stated and '"volta"' not in package \
            and not survey.has(".nvmrc", ".node-version") \
            and context.wants(".nvmrc"):
        engine = re.search(r'"node"\s*:\s*"[^"\d]*(\d+)', package)
        value  = context.ask(
            "node", "Which major version of Node should the project use?",
            suggested = engine.group(1) if engine else ""
        )
        if re.fullmatch(r"\d+", value):
            context.offer(
                ".nvmrc", f"{value}\n", "the Node version for nvm and"
                " other tools that read it"
            )

    locks = {"pnpm-lock.yaml" : "pnpm", "yarn.lock" : "yarn"}
    found = [name for lock, name in locks.items() if survey.has(lock)]
    if package and len(found) == 1 and '"packageManager"' not in package \
            and context.wants("packageManager"):
        _offer_manager(context, package, found[0])

    if survey.has("Dockerfile") and not survey.has(".dockerignore") \
            and context.wants(".dockerignore"):
        versioned = re.search(
            r"setuptools[_-]scm|hatch-vcs|versioneer|git describe",
            context.current("pyproject.toml")
            + context.current("setup.py") + context.current("Dockerfile")
        )
        reply = "yes"
        if versioned:
            reply = context.ask(
                "docker-git", "The build seems to read its version from"
                " git. Leave .git out of the Docker image anyway?",
                ("yes", "no"), "no"
            )
        if reply:
            parts = {
                name for name, on in {
                    "git" : reply == "yes", "js" : context.uses("js"),
                    "python" : context.uses("python")
                }.items() if on
            }
            context.offer(".dockerignore", fill(
                context.template(".dockerignore.template"), parts = parts
            ), "keeps secrets and caches out of the Docker image")


def _number(version : str) -> tuple[int, ...]:
    """
    Turn a version into something to compare.

    :type  version: str
    :param version: Numbers with dots.

    :rtype:   tuple[int, ...]
    :returns: The numbers.
    """

    return tuple(int(part) for part in version.split("."))


def _offer_manager(context : Context, package : str, name : str) -> None:
    """
    Offer the field ``packageManager`` in ``package.json``.

    :type  context: Context
    :param context: The state of the look.

    :type  package: str
    :param package: The text of the file.

    :type  name: str
    :param name: ``pnpm`` or ``yarn``.
    """

    value = context.ask(
        "package-manager", f"Which exact version of {name} does the"
        " project use, as 1.2.3? It goes into package.json."
    )
    if not re.fullmatch(r"\d+\.\d+\.\d+", value):
        return

    match = re.match(r"\s*\{(\s*)", package)
    space = match.group(1) if match and "\n" in match.group(1) else "\n  "
    text  = package.rstrip()
    if not match or not text.endswith("}"):
        return

    body = text[:-1].rstrip()
    new  = f'{body},{space}"packageManager": "{name}@{value}"\n}}\n'
    try:
        fields = json.loads(new)
        fields.pop("packageManager")
        if fields != json.loads(package):
            return
    except ValueError:
        return

    before = context.survey.repository.read("package.json")
    if b"\r\n" in before:
        new = new.replace("\n", "\r\n")
    context.offers.append(Offer(
        "package.json", new.encode("utf-8"), before,
        "names the package manager, so everyone uses the same version",
        ["adds only the field `packageManager` to package.json"]
    ))
