# -*- encoding: utf-8 -*-

"""
Builds ``.gitignore`` from the templates of the Toptal generator,
fetched live after a yes, and adds a rule for a secret only when the
templates and the present file do not cover it.
"""

from __future__ import annotations

import re
import urllib.error
import urllib.request

from pathlib import PurePosixPath

from context import Context
from repository import Repository
from templates import fill


def names(context : Context) -> list[str]:
    """
    Pick the templates for this project.

    :type  context: Context
    :param context: The state of the look.

    :rtype:   list[str]
    :returns: The names that the generator knows.
    """

    survey = context.survey
    found  = ["windows", "macos", "linux", "dotenv"]
    for one in context.languages:
        found += one.gitignore
    if any(path.endswith(".ipynb") for path in survey.visible):
        found.append("jupyternotebooks")
    if survey.path_exists(".vscode") or context.answer("vscode") == "yes":
        found.append("visualstudiocode")
    if any(path.endswith(".sln") for path in survey.visible):
        found.append("visualstudio")
    if survey.path_exists(".idea"):
        found.append("jetbrains")

    return list(dict.fromkeys(found))


def address(templates : list[str]) -> str:
    """
    Write the address of the generator. It holds template names and
    nothing about the project.

    :type  templates: list[str]
    :param templates: The names of the templates.

    :rtype:   str
    :returns: The address.
    """

    base = "https://www.toptal.com/developers/gitignore/api/"
    return base + ",".join(templates)


def fetch(templates : list[str]) -> str:
    """
    Fetch the templates and check that the answer is what the
    generator sends: plain text with its first and last line.

    :type  templates: list[str]
    :param templates: The names of the templates.

    :rtype:   str
    :returns: The text, or an empty string when anything is off.
    """

    request = urllib.request.Request(
        address(templates), headers = {"User-Agent" : "gitignore-setup"}
    )
    try:
        with urllib.request.urlopen(request, timeout = 20) as answer:
            kind = answer.headers.get_content_type()
            text = answer.read(1_000_000).decode("utf-8")
    except (urllib.error.URLError, OSError, UnicodeDecodeError):
        return ""

    return text if valid(text, kind) else ""


def valid(text : str, kind : str = "text/plain") -> bool:
    """
    Check the form of the answer.

    :type  text: str
    :param text: The answer.

    :type  kind: str
    :param kind: The content type.

    :rtype:   bool
    :returns: ``True`` for a complete answer in plain text.
    """

    home = "https://www.toptal.com/developers/gitignore/api/"
    lines = text.strip().splitlines()
    return (
        kind == "text/plain" and len(lines) > 3
        and lines[0].startswith(f"# Created by {home}")
        and lines[-1].startswith(f"# End of {home}")
        and "ERROR" not in text and "<html" not in text.lower()
    )


def repair_icon(text : str) -> str:
    """
    Replace the macOS rule for the ``Icon`` file. It ends with two CR
    characters, and any trimming turns it into a rule that hides
    every folder named ``Icon``.

    :type  text: str
    :param text: The template.

    :rtype:   str
    :returns: The text with a rule that survives trimming.
    """

    text = re.sub(r"(?m)^Icon\r+$", "Icon[[:cntrl:]]", text)
    return re.sub(
        r"(?m)^# Icon must end with two \\r$",
        "# The file Icon ends with a CR character", text
    ).replace("\r\n", "\n")


def sections(text : str) -> dict[str, str]:
    """
    Split a file of the generator into its sections.

    :type  text: str
    :param text: The file, with LF.

    :rtype:   dict[str, str]
    :returns: The text of each section by its title, in lower case.
    """

    found = {}
    parts = re.split(r"(?m)^### (.+?) ###$", text)
    for idx in range(1, len(parts) - 1, 2):
        body = re.sub(r"(?m)^# End of https.*$", "", parts[idx + 1])
        found.setdefault(parts[idx].strip(), "")
        found[parts[idx].strip()] += body.strip("\n") + "\n"

    return found


def merge(current : str, fetched : str) -> str:
    """
    Add the missing sections to a file. They go to the end of the
    present block of the generator, or into a new block at the top of
    the file, so the rules of the user come later and win.

    :type  current: str
    :param current: The present file, with LF.

    :type  fetched: str
    :param fetched: The answer of the generator, with LF.

    :rtype:   str
    :returns: The new file, without the rules for secrets.
    """

    have = {title.lower() for title in sections(current)}
    more = [
        f"### {title} ###\n{body}"
        for title, body in sections(fetched).items()
        if title.lower() not in have
    ]
    if not more:
        return current

    block = "\n".join(more)
    ends  = list(re.finditer(end_line(), current))
    if ends:
        place = ends[-1].start()
        return f"{current[:place]}{block}\n{current[place:]}"

    head = fetched.partition("\n###")[0].strip("\n")
    last = fetched.strip().splitlines()[-1]
    new  = f"{head}\n\n{block}\n{last}\n"
    return f"{new}\n{current}" if current.strip() else new


def end_line() -> str:
    """
    Write the pattern of the last line of a generator block.

    :rtype:   str
    :returns: A regular expression.
    """

    return r"(?m)^# End of https://www\.toptal\.com.*$"


def uncovered(repository : Repository, text : str, secrets : str) -> str:
    """
    Pick the rules for secrets that the templates of the generator
    and the present file do not cover. Git decides that with one
    sample name per rule, such as ``x.pem`` for ``*.pem``.

    :type  repository: Repository
    :param repository: The repository.

    :type  text: str
    :param text: The file without the rules for secrets.

    :type  secrets: str
    :param secrets: The block with every rule.

    :rtype:   str
    :returns: The block with the needed rules, or an empty string.
    """

    lines = secrets.strip("\n").split("\n")
    rules = {
        line : line.lstrip("!").replace("*", "x") for line in lines
        if not line.startswith("#") and line not in text.split("\n")
    }
    names  = list(rules.values())
    hidden = repository.ignored_by(text, names)
    needed = [
        rule for rule, name in rules.items()
        if not rule.startswith("!") and name not in hidden
    ]

    # ? an example file has to stay visible beside the wider rules
    hidden = repository.ignored_by("\n".join([text, *needed]), names)
    needed += [
        rule for rule, name in rules.items()
        if rule.startswith("!") and name in hidden
    ]
    if not needed:
        return ""

    kept = [one for one in lines if one.startswith("#") or one in needed]
    return "\n".join(kept) + "\n"


def add_secrets(text : str, block : str) -> str:
    """
    Put the rules for secrets behind the block of the generator, or
    at the top of a file without one.

    :type  text: str
    :param text: The file without the rules.

    :type  block: str
    :param block: The needed rules, or an empty string.

    :rtype:   str
    :returns: The new file.
    """

    if not block or not text.strip():
        return block or text

    ends = list(re.finditer(end_line(), text))
    if not ends:
        return f"{block}\n{text}"

    place = ends[-1].end()
    rest  = text[place:].strip("\n")
    new   = f"{text[:place]}\n\n{block}"
    return f"{new}\n{rest}\n" if rest else new


def hidden(
    repository : Repository, current : str, new : str
) -> tuple[dict[str, list[str]], dict[str, list[str]]]:
    """
    Find the files that the new rules would hide.

    :type  repository: Repository
    :param repository: The repository.

    :type  current: str
    :param current: The present file.

    :type  new: str
    :param new: The proposed file.

    :rtype:   tuple[dict[str, list[str]], dict[str, list[str]]]
    :returns: The tracked files and the new files, by the rule that
        hides them. Files that are hidden today are left out.
    """

    result = []
    tracked = repository.paths("ls-files", "-z")
    for paths in (tracked, repository.untracked()):
        before = repository.ignored_by(current, paths)
        groups : dict[str, list[str]] = {}
        for path, rule in repository.ignored_by(
            new, paths
        ).items():
            if path not in before:
                groups.setdefault(rule, []).append(path)
        result.append(groups)

    return result[0], result[1]


def still_tracked(repository : Repository) -> list[str]:
    """
    List files that a present rule ignores but git still tracks.

    :type  repository: Repository
    :param repository: The repository.

    :rtype:   list[str]
    :returns: The paths.
    """

    return repository.paths(
        "ls-files", "-c", "-i", "--exclude-standard", "-z"
    )


def offer(context : Context) -> None:
    """
    Offer the file, after the user allowed the request.

    :type  context: Context
    :param context: The state of the look.
    """

    path = ".gitignore"
    if not context.wants(path):
        return

    current   = context.current(path)
    templates = names(context)
    have = {
        re.sub(r"[^a-z]", "", title.lower()) for title in sections(current)
    }
    needed  = [one for one in templates if one not in have]
    secrets = fill(context.template(".gitignore.template"))

    fetched, notes = "", []
    if needed:
        reply = context.ask(
            "gitignore", "May it fetch the .gitignore templates from"
            f" toptal.com ({', '.join(needed)})? The request holds only"
            " these names.", ("yes", "no"), "yes"
        )
        if not reply:
            return
        if reply == "yes":
            fetched = repair_icon(fetch(needed))
            if not fetched:
                context.manual.append(
                    "The .gitignore templates could not be fetched. Open"
                    f" {address(needed)} and save the text yourself."
                )

    text  = merge(current, fetched)
    block = uncovered(context.survey.repository, text, secrets)
    text  = add_secrets(text, block)
    if re.search(r"(?m)^Icon\r*$", current):
        text = re.sub(r"(?m)^Icon\r*$", "Icon[[:cntrl:]]", text)
        notes.append(
            "changes the line `Icon`, which hides every folder of that"
            " name, to `Icon[[:cntrl:]]`"
        )

    for key, value in context.answers.items():
        if key.startswith("ignore.") and value == "drop":
            rule = re.escape(key[len("ignore."):])
            text = re.sub(rf"(?m)^{rule}\n", "", text)

    old, new = hidden(context.survey.repository, current, text)
    rules = [
        line for line in fetched.splitlines() if line.startswith("!")
    ]
    if rules:
        notes.append(f"un-ignores again: {', '.join(rules)}")

    for rule in sorted({**old, **new}):
        files = [*old.get(rule, []), *new.get(rule, [])]
        folder = str(PurePosixPath(files[0]).parent)
        place  = "at the root" if folder == "." else f"in {folder}/"
        count  = len(old.get(rule, []))
        context.ask(
            f"ignore.{rule}", f"The rule `{rule}` would hide"
            f" {len(files)} file(s) of this project, for example {place}."
            f" Git tracks {count} of them. Keep the rule, or drop it?",
            ("keep", "drop"), "drop" if count else "keep"
        )

    context.offer(
        path, text, "keeps private files, caches, and files of the"
        " operating system out of git", notes
    )
