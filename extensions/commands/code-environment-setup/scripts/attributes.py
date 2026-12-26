# -*- encoding: utf-8 -*-

"""
Builds ``.gitattributes`` from the languages in use, and merges it
into a file that exists. The generated block stands between two
markers, and every rule the user wrote stays below it and wins.
"""

from __future__ import annotations

import re

from dataclasses import dataclass, field

from languages import Catalogue, Language
from repository import Repository, SetupError


@dataclass
class Attributes:
    """
    A proposed ``.gitattributes``.

    :type  content: bytes
    :param content: The whole new file.

    :type  notes: list[str]
    :param notes: What the user has to know before a yes, such as an
        existing line that changes.
    """

    content : bytes
    notes   : list[str] = field(default_factory = list)


def escape(path : str) -> str:
    """
    Turn a file name into a pattern that matches exactly this file.

    :type  path: str
    :param path: The path from the root, with forward slashes.

    :raises SetupError: When the name holds a control character.

    :rtype:   str
    :returns: The pattern, in quotes when it has to be.
    """

    if re.search(r"[\x00-\x1f\x7f]", path):
        raise SetupError("a file name holds a control character")

    pattern = "/" + re.sub(r"([\\*?\[\]])", r"\\\1", path)
    if re.search(r"[\s\"]", pattern):
        inside = pattern.replace("\\", "\\\\").replace('"', '\\"')
        return f'"{inside}"'

    return pattern


def patterns(language : Language) -> list[str]:
    """
    List the lines of one language.

    :type  language: Language
    :param language: The language.

    :rtype:   list[str]
    :returns: The lines of its block.
    """

    kinds = [
        "".join(
            f"[{char}{char.upper()}]" if char.isalpha() else char
            for char in kind
        ) if language.any_case else kind
        for kind in language.extensions
    ]
    names = [f"*.{kind}" for kind in kinds] + list(language.names)
    lines = [f"{name} {language.attributes}" for name in names]
    return lines + list(language.also)


def split(text : str) -> tuple[str, str, str]:
    """
    Split a file into the part before, inside, and after the block.

    :type  text: str
    :param text: The file, with LF.

    :raises SetupError: When the markers do not form one pair.

    :rtype:   tuple[str, str, str]
    :returns: The three parts. Without a block, everything is in the
        last one.
    """

    first = "# Created by code-environment-setup"
    last  = "# End of code-environment-setup"
    lines = text.split("\n")
    begin = [i for i, one in enumerate(lines) if one.startswith(first)]
    end   = [i for i, one in enumerate(lines) if one.startswith(last)]
    if not begin and not end:
        return "", "", text
    if len(begin) != 1 or len(end) != 1 or begin[0] > end[0]:
        raise SetupError(
            ".gitattributes holds broken markers of this command;"
            " leave one pair, or none"
        )

    return (
        "\n".join(lines[:begin[0]]),
        "\n".join(lines[begin[0]:end[0] + 1]),
        "\n".join(lines[end[0] + 1:])
    )


def modernize(line : str) -> str:
    """
    Write an old rule in its present form. ``-crlf`` would silently
    stop working beside the new rules.

    :type  line: str
    :param line: One line of the user.

    :rtype:   str
    :returns: The line, changed where it uses ``crlf``.
    """

    present = {
        "-crlf" : "-text", "crlf" : "text=auto",
        "crlf=input" : "eol=lf", "crlf=true" : "text=auto",
        "crlf=false" : "-text"
    }
    if line.lstrip().startswith("#"):
        return line

    head, *rest = re.split(r"(\s+)", line)
    return head + "".join(present.get(part, part) for part in rest)


def build(
    languages : list[Language], exceptions : list[str],
    everywhere : str = ""
) -> str:
    """
    Write the generated block.

    :type  languages: list[Language]
    :param languages: The languages in use.

    :type  exceptions: list[str]
    :param exceptions: Lines for single files and exact folders.

    :type  everywhere: str
    :param everywhere: More attributes for the rule of every file.

    :rtype:   str
    :returns: The block with its markers.
    """

    binary = (
        "ico icns cur png jpg jpeg gif webp pdf docx xlsx pptx zip gz"
        " 7z woff woff2 ttf otf exe dll msi lnk"
    ).split()
    keys  = ["common", *(one.key for one in languages)]
    lines = [
        "# Created by code-environment-setup: " + ",".join(keys),
        "### Common ###", f"* text=auto eol=lf {everywhere}".rstrip(),
        *(f"*.{kind} binary" for kind in binary)
    ]
    for one in languages:
        lines += [f"### {one.title} ###", *patterns(one)]
    if exceptions:
        lines += ["### Exceptions ###", *exceptions]

    return "\n".join([*lines, "# End of code-environment-setup"])


def propose(
    current : bytes, languages : list[Language],
    exceptions : list[str], catalogue : Catalogue
) -> Attributes:
    """
    Build the new ``.gitattributes``, with the rules of the user kept.

    :type  current: bytes
    :param current: The present file, empty when there is none.

    :type  languages: list[Language]
    :param languages: The languages in use.

    :type  exceptions: list[str]
    :param exceptions: Lines for single files and exact folders.

    :type  catalogue: Catalogue
    :param catalogue: Every known language, to keep the blocks that
        an earlier run wrote.

    :rtype:   Attributes
    :returns: The new file with its notes.
    """

    text = current.decode("utf-8", "surrogateescape")
    text = text.replace("\r\n", "\n")
    above, block, below = split(text)

    kept = re.search(r"code-environment-setup: (.*)", block)
    keys = kept.group(1).split(",") if kept else []
    used = {one.key for one in languages}
    more = [
        one for one in catalogue.languages
        if one.key in keys and one.key not in used
    ]
    languages = sorted([*languages, *more], key = lambda one : one.order)

    notes, own = [], []
    common = re.search(r"(?m)^\* text=auto eol=lf (.*)$", block)
    everywhere = common.group(1) if common else ""
    singles = re.search(r"### Exceptions ###\n([\s\S]*)\n#", block)
    if singles:
        exceptions = list(dict.fromkeys(
            [*singles.group(1).split("\n"), *exceptions]
        ))

    for line in (above + "\n" + below).split("\n"):
        new = modernize(line)
        if new != line:
            notes.append(f"changes `{line.strip()}` to `{new.strip()}`")

        rule = re.match(r"^\*\s+(.*)$", new)
        if rule:
            extra = [
                part for part in rule.group(1).split()
                if not re.match(r"^-?(text|eol|crlf)(=.*)?$", part)
            ]
            everywhere = " ".join(extra)
            notes.append(
                f"moves `{line.strip()}` into the common block, where"
                " the rule for every file is `text=auto eol=lf`"
            )
            continue
        own.append(new)

    mine  = "\n".join(own).strip("\n")
    lines = build(languages, exceptions, everywhere)
    new   = lines + "\n" + (f"\n{mine}\n" if mine else "")
    return Attributes(new.encode("utf-8", "surrogateescape"), notes)


def compare(
    repository : Repository, content : bytes, paths : list[str]
) -> list[str]:
    """
    List the files whose own rule would change. A file without any
    rule today gets one, which is the purpose of the run and is not
    listed.

    :type  repository: Repository
    :param repository: The repository.

    :type  content: bytes
    :param content: The proposed file.

    :type  paths: list[str]
    :param paths: The tracked files.

    :rtype:   list[str]
    :returns: One line per change.
    """

    names  = ["text", "eol", "diff", "merge", "filter"]
    before = repository.attributes(paths, names)
    after  = repository.attributes_with(content, paths, names)

    found = []
    for path in paths:
        for name in names:
            old = before[path].get(name, "unspecified")
            new = after[path].get(name, "unspecified")
            if old not in ("unspecified", new) and not (
                name == "text" and {old, new} <= {"set", "auto"}
            ):
                found.append(f"{path}: {name} {old} becomes {new}")

    return found
