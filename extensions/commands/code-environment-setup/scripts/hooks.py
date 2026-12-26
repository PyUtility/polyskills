# -*- encoding: utf-8 -*-

"""
Builds the commit hook for both setups, ``.pre-commit-config.yaml``
and ``prek.toml``, and adds missing hooks to a file that exists. The
repository gets one of the two and never both.
"""

from __future__ import annotations

import re

from dataclasses import dataclass, field
from pathlib import Path

from languages import Language
from templates import fill, indent


@dataclass
class HookOptions:
    """
    What the hook file has to hold.

    :type  languages: list[Language]
    :param languages: The languages in use.

    :type  parts: set[str]
    :param parts: The optional hooks: ``secrets``, ``notebooks``, and
        the names of linters.

    :type  folders: list[str]
    :param folders: The folders that no repair may touch.

    :type  files: list[str]
    :param files: The single files that no repair may touch.

    :type  notebooks: list[str]
    :param notebooks: The notebooks that keep their outputs.
    """

    languages : list[Language]
    parts     : set[str] = field(default_factory = set)
    folders   : list[str] = field(default_factory = list)
    files     : list[str] = field(default_factory = list)
    notebooks : list[str] = field(default_factory = list)


def files_pattern(languages : list[Language]) -> str:
    """
    Write the pattern that matches the files of some languages.

    :type  languages: list[Language]
    :param languages: The languages.

    :rtype:   str
    :returns: A regular expression for ``files``.
    """

    exact = [k for one in languages if not one.any_case
             for k in one.extensions]
    loose = [k for one in languages if one.any_case
             for k in one.extensions]
    names = [re.escape(n) for one in languages for n in one.names]

    kinds = exact + ([f"(?i:{'|'.join(loose)})"] if loose else [])
    found = []
    if len(kinds) == 1:
        found.append(rf"\.{kinds[0]}$")
    elif kinds:
        found.append(rf"\.({'|'.join(kinds)})$")
    if names:
        found.append(rf"(^|/)({'|'.join(names)})$")

    return "|".join(found)


def _literal(path : str) -> str:
    """
    Write a path as a pattern that matches only this path, and that
    is safe between single quotes in YAML and in TOML.

    :type  path: str
    :param path: The path from the root.

    :rtype:   str
    :returns: The pattern.
    """

    found = []
    for char in path:
        code = ord(char)
        if char.isalnum() or char in "-_/ ":
            found.append(char)
        elif char == "'" or code < 32 or code == 127:
            found.append(f"\\x{code:02x}")
        else:
            # ? a byte that is not UTF-8 can only be matched as any
            byte = 0xDC80 <= code <= 0xDCFF
            found.append("." if byte else re.escape(char))

    return "".join(found)


def exclude_pattern(folders : list[str], files : list[str]) -> str:
    """
    Write the pattern of the files that no repair may touch.

    :type  folders: list[str]
    :param folders: Folder paths from the root.

    :type  files: list[str]
    :param files: File paths from the root.

    :rtype:   str
    :returns: A regular expression for ``exclude``, or nothing.
    """

    parts = [f"{_literal(one)}/" for one in sorted(folders)]
    parts += [f"{_literal(one)}$" for one in sorted(files)]
    return f"^({'|'.join(parts)})" if parts else ""


def _quote(pattern : str) -> str:
    """
    Quote a pattern for YAML the way Prettier does.

    :type  pattern: str
    :param pattern: The pattern.

    :rtype:   str
    :returns: The pattern in quotes.
    """

    if "\\" in pattern or '"' in pattern:
        doubled = pattern.replace("'", "''")
        return f"'{doubled}'"

    return f'"{pattern}"'


def _widths(languages : list[Language]) -> str:
    """
    Write the expression that picks the width of a file.

    :type  languages: list[Language]
    :param languages: The languages whose tabs become spaces.

    :rtype:   str
    :returns: A Python expression.
    """

    groups : dict[int, list[str]] = {}
    for one in languages:
        if one.width != 4:
            groups.setdefault(one.width, []).extend(
                f"'.{kind}'" for kind in one.extensions
            )

    text = "4"
    for width, kinds in sorted(groups.items()):
        test = f"in ({', '.join(kinds)})" if kinds[1:] else f"== {kinds[0]}"
        text = f"{width} if f.suffix {test} else {text}"

    return text


def build(resources : Path, setup : str, options : HookOptions) -> str:
    """
    Write the hook file of one setup.

    :type  resources: pathlib.Path
    :param resources: The folder ``resources/hooks``.

    :type  setup: str
    :param setup: ``pre-commit`` or ``prek``.

    :type  options: HookOptions
    :param options: What the file has to hold.

    :rtype:   str
    :returns: The content of the file.
    """

    every   = options.languages
    keys    = {one.key for one in every}
    trimmed = [one for one in every if one.trim]
    tabs    = [one for one in trimmed if one.tabs == "spaces"]
    stops   = [one for one in trimmed if one.tabs == "stop"]
    crlf    = [one for one in every if one.end_of_line == "crlf"]

    parts = set(options.parts)
    parts |= {
        name for name, on in {
            "repairs" : trimmed, "tabs" : tabs, "stop-tabs" : stops,
            "crlf" : crlf, "sql" : "sql" in keys,
            "python" : "python" in keys, "yaml" : "yaml" in keys,
            "toml" : "config" in keys,
            "local" : tabs or keys & {"sql", "python"},
            "own-programs" : parts & {"prettier", "mypy"}
        }.items() if on
    }

    def of(*names : str) -> str:
        """Match the files of the named languages."""
        return files_pattern([one for one in every if one.key in names])


    pattern = exclude_pattern(options.folders, options.files)
    outputs = exclude_pattern([], options.notebooks)
    python  = next((o.width for o in every if o.key == "python"), 4)
    code = {
        name : fill(resources / f"{name}.py.template", {
            "widths" : _widths(tabs), "python-width" : str(python)
        }) for name in ("leading-tabs", "python-text")
    }
    values = {
        "repaired" : files_pattern(trimmed),
        "tabs-files" : files_pattern(tabs),
        "stop-tabs-files" : files_pattern(stops),
        "crlf-files" : files_pattern(crlf),
        "sql-files" : of("sql"), "python-files" : r"\.pyw?$",
        "prettier-files" : of("js", "html", "css", "json", "yaml")
    }

    if setup == "prek":
        name = "prek.toml.template"
        values.update({key : text.strip() for key, text in code.items()})
        values["exclude"] = f"exclude = '{pattern}', " if pattern else ""
        values["exclude-last"] = (
            f", exclude = '{pattern}'" if pattern else ""
        )
        values["notebook-exclude"] = (
            f", exclude = '{outputs}'" if outputs else ""
        )
        return fill(resources / name, values, parts)

    values.update({key : indent(text, 10) for key, text in code.items()})
    for key, one in (("exclude", pattern), ("notebook-exclude", outputs)):
        values[key] = f"        exclude: {_quote(one)}" if one else "<drop>"

    name = ".pre-commit-config.yaml.template"
    text = fill(resources / name, values, parts)
    return text.replace("<drop>\n", "")


def hook_ids(text : str) -> set[str]:
    """
    Find the hooks that a file of either setup holds.

    :type  text: str
    :param text: The content of the file.

    :rtype:   set[str]
    :returns: The names after ``id``.
    """

    return set(re.findall(
        r"""(?m)^[^#\n]*?\bid\s*[:=]\s*["']?([\w.-]+)""", text
    )) | set(re.findall(r"""\bid\s*=\s*["']([\w.-]+)""", text))


def _split_yaml(text : str) -> list[tuple[str, list[str]]]:
    """
    Split a hook file that :func:`build` wrote into its repositories
    and their hooks.

    :type  text: str
    :param text: The generated file.

    :rtype:   list[tuple[str, list[str]]]
    :returns: The head of each repository with its hooks.
    """

    found = []
    for block in re.split(r"(?m)^(?=  - repo:)", text)[1:]:
        head, *hooks = re.split(r"(?m)^(?=      - id:)", block)
        hooks = [re.sub(r"\n\s*\Z", "\n", one) for one in hooks]
        found.append((head, hooks))

    return found


def merge(current : str, new : str, setup : str) -> tuple[str, list[str]]:
    """
    Add the missing hooks at the end of a file that exists. The
    present hooks stay as they are.

    :type  current: str
    :param current: The present file, with LF.

    :type  new: str
    :param new: The file that :func:`build` wrote.

    :type  setup: str
    :param setup: ``pre-commit`` or ``prek``.

    :rtype:   tuple[str, list[str]]
    :returns: The new file and the names of the added hooks. The file
        is empty when its layout allows no safe addition; the lines
        to paste are then the second string of :func:`missing`.
    """

    lines, added = missing(current, new, setup)
    if not added:
        return current, []

    body = current.rstrip("\n") + "\n"
    if setup == "prek":
        if re.search(r"(?m)^\s*repos\s*=", current):
            return "", added
        return f"{body}\n{lines}", added

    keys = re.findall(r"(?m)^([A-Za-z_][\w-]*):", current)
    item = re.findall(r"(?m)^( *)- repo:", current)
    if not keys or keys[-1] != "repos" or len(set(item)) != 1 \
            or re.search(r"(?m)^repos:[ \t]*[^\s#]", current):
        return "", added

    shift = len(item[0]) - 2
    if shift < 0:
        lines = re.sub(rf"(?m)^ {{{-shift}}}", "", lines)
    elif shift:
        lines = indent(lines, shift) + "\n"

    return f"{body}\n{lines}", added


def missing(current : str, new : str, setup : str) -> tuple[str, list[str]]:
    """
    Pick the hooks that a file does not hold yet.

    :type  current: str
    :param current: The present file, with LF.

    :type  new: str
    :param new: The file that :func:`build` wrote.

    :type  setup: str
    :param setup: ``pre-commit`` or ``prek``.

    :rtype:   tuple[str, list[str]]
    :returns: The lines to add and the names of their hooks.
    """

    have  = hook_ids(current)
    if setup == "prek" and "normalize-indentation" in have:
        have.add("leading-tabs")

    added, blocks = [], []
    if setup == "prek":
        for block in re.split(r"(?m)^(?=\[\[repos\]\]$)", new)[1:]:
            ids = hook_ids(block)
            if ids <= have:
                continue

            kept = block
            for one in sorted(ids & have):
                kept = re.sub(
                    rf"(?ms)^  \{{ id = \"{re.escape(one)}\".*?\}},\n",
                    "", kept
                )
            added += [one for one in hook_ids(kept)]
            blocks.append(kept.rstrip("\n") + "\n")
        return "\n".join(blocks), sorted(added)

    for head, hooks in _split_yaml(new):
        wanted = [
            one for one in hooks if not hook_ids(one) <= have
        ]
        if wanted:
            added += [name for one in wanted for name in hook_ids(one)]
            blocks.append(head + "".join(wanted))

    return "\n".join(blocks), added
