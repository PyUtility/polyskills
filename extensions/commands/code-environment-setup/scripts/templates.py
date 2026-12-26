# -*- encoding: utf-8 -*-

"""
A small template engine for the files in ``resources/``. It knows
two things: ``<<name>>`` is replaced by a value, and the lines
between ``#? name`` and ``#? end`` stay only when that name is on.
Blocks can stand inside one another. ``#? not name`` turns the test
around.
"""

from __future__ import annotations

import re

from pathlib import Path


def fill(
    path : Path, values : dict[str, str] | None = None,
    parts : set[str] | None = None
) -> str:
    """
    Fill a template.

    :type  path: pathlib.Path
    :param path: The template.

    :type  values: dict[str, str] | None
    :param values: The value of each placeholder.

    :type  parts: set[str] | None
    :param parts: The names of the blocks to keep.

    :raises KeyError: When a placeholder has no value, which is a
        mistake in the command and not in the repository.

    :rtype:   str
    :returns: The text, ending with one newline.
    """

    values, parts = values or {}, parts or set()
    lines, stack  = [], []
    text = path.read_text(encoding = "utf-8")
    for line in text.split("\n"):
        mark = re.match(r"^\s*#\? (not )?([\w-]+)$", line)
        if mark and mark.group(2) == "end":
            stack.pop()
        elif mark:
            stack.append((mark.group(2) in parts) != bool(mark.group(1)))
        elif all(stack):
            lines.append(re.sub(
                r"<<([\w-]+)>>", lambda one : values[one.group(1)], line
            ))

    text = re.sub(r"\n{3,}", "\n\n", "\n".join(lines))
    return text.strip("\n") + "\n"


def plain(names : list[str]) -> list[str]:
    """
    Keep the names that can stand in a generated file as they are. A
    line break, a quote, or an expression of GitHub in the name of a
    file could otherwise add a line of its own to a workflow.

    :type  names: list[str]
    :param names: Paths in the repository.

    :rtype:   list[str]
    :returns: The harmless ones.
    """

    return [
        one for one in names
        if not re.search(r"[\x00-\x1f\x7f\udc80-\udcff\"'`\\$]", one)
    ]


def indent(text : str, width : int) -> str:
    """
    Indent every line that is not empty.

    :type  text: str
    :param text: Any text.

    :type  width: int
    :param width: The number of spaces.

    :rtype:   str
    :returns: The text without a newline at its end.
    """

    return "\n".join(
        " " * width + line if line else line
        for line in text.strip("\n").split("\n")
    )
