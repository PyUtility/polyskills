# -*- encoding: utf-8 -*-

"""
The languages the command knows. Each one is a record in
``resources/languages/``, and every generated file is built from the
same records, so the attributes, the editor settings, and the commit
hook cannot disagree. A new language needs a new record and no code.
"""

from __future__ import annotations

import collections
import json
import re

from dataclasses import dataclass, field, replace
from pathlib import Path, PurePosixPath


@dataclass(frozen = True)
class Language:
    """
    One record of ``resources/languages/``.

    :type  key: str
    :param key: The name of the record, such as ``python``.

    :type  title: str
    :param title: The name in headings and questions.

    :type  order: int
    :param order: The position of its block in generated files.

    :type  extensions: tuple[str, ...]
    :param extensions: The file types, without the dot.

    :type  names: tuple[str, ...]
    :param names: File names without a known type, as ``Makefile``.

    :type  any_case: bool
    :param any_case: Match the file types in upper case as well.

    :type  attributes: str
    :param attributes: The git attributes of its files.

    :type  also: tuple[str, ...]
    :param also: More attribute lines, such as for binary data.

    :type  end_of_line: str
    :param end_of_line: ``lf``, ``crlf``, or ``unset``.

    :type  indent: int | str | None
    :param indent: The width, ``tab``, or nothing.

    :type  tabs: str
    :param tabs: What the hook does with a tab at the start of a
        line: ``spaces``, ``stop``, or ``keep``.

    :type  trim: bool
    :param trim: Trim trailing whitespace and end with a newline.

    :type  properties: dict[str, str]
    :param properties: More lines for ``.editorconfig``.

    :type  reader: str
    :param reader: How the repair tells text from code.

    :type  content: tuple[str, ...]
    :param content: Patterns of whitespace that is content.

    :type  tokens: str
    :param tokens: A pattern of comments and strings, with the
        strings in the group ``text``.

    :type  gitignore: tuple[str, ...]
    :param gitignore: The templates of the generator.

    :type  vscode: tuple[str, ...]
    :param vscode: The recommended editor extensions.

    :type  editor: tuple[str, ...]
    :param editor: What VS Code calls the language in its settings.
    """

    key         : str
    title       : str
    order       : int
    extensions  : tuple[str, ...]
    names       : tuple[str, ...] = ()
    any_case    : bool = False
    attributes  : str = "text=auto"
    also        : tuple[str, ...] = ()
    end_of_line : str = "lf"
    indent      : int | str | None = 4
    tabs        : str = "spaces"
    trim        : bool = True
    properties  : dict[str, str] = field(default_factory = dict)
    reader      : str = "lines"
    content     : tuple[str, ...] = ()
    tokens      : str = ""
    gitignore   : tuple[str, ...] = ()
    vscode      : tuple[str, ...] = ()
    editor      : tuple[str, ...] = ()


    @property
    def width(self) -> int:
        """
        Give the width that replaces a tab. A tab in Markdown counts
        as four columns, whatever the indentation of new text is.

        :rtype:   int
        :returns: The number of spaces.
        """

        if self.reader == "markdown" or not isinstance(self.indent, int):
            return 4

        return self.indent


    def matches(self, path : str) -> bool:
        """
        Check whether a file belongs to this language.

        :type  path: str
        :param path: The path or the name of the file.

        :rtype:   bool
        :returns: ``True`` when the name or the type fits.
        """

        name = PurePosixPath(path).name
        if name in self.names:
            return True

        kind = name.rpartition(".")[2] if "." in name else ""
        if self.any_case:
            kind = kind.lower()

        return kind in self.extensions


class Catalogue:
    """
    Every known language.

    :type  folder: pathlib.Path
    :param folder: The folder with the records.
    """

    def __init__(self, folder : Path) -> None:
        found = []
        for path in sorted(folder.glob("*.json")):
            record = json.loads(path.read_text(encoding = "utf-8"))
            for name, value in record.items():
                if isinstance(value, list):
                    record[name] = tuple(value)
            found.append(Language(key = path.stem, **record))

        self.languages = sorted(found, key = lambda one : one.order)


    def get(self, key : str) -> Language | None:
        """
        Look a language up by its key, title, or file type.

        :type  key: str
        :param key: What the user typed, such as ``python`` or ``ts``.

        :rtype:   Language | None
        :returns: The language, if it is known.
        """

        wanted = key.strip().lower().lstrip(".")
        other  = {
            "javascript" : "js", "typescript" : "js", "bash" : "shell",
            "toml" : "config", "ini" : "config", "csv" : "data",
            "make" : "makefile", "golang" : "go", "batch" : "cmd"
        }
        wanted = other.get(wanted, wanted)
        for one in self.languages:
            if wanted in (one.key, one.title.lower()):
                return one

        return next(
            (one for one in self.languages if wanted in one.extensions),
            None
        )


    def of(self, path : str) -> Language | None:
        """
        Find the language of a file.

        :type  path: str
        :param path: The path of the file.

        :rtype:   Language | None
        :returns: The language, if it is known.
        """

        return next(
            (one for one in self.languages if one.matches(path)), None
        )


    def in_use(self, paths : list[str]) -> list[Language]:
        """
        List the languages that at least one file uses.

        :type  paths: list[str]
        :param paths: The files to look at.

        :rtype:   list[Language]
        :returns: The languages, in the order of their blocks.
        """

        keys = {one.key for one in map(self.of, paths) if one}
        return [one for one in self.languages if one.key in keys]


    def unknown(self, paths : list[str]) -> dict[str, int]:
        """
        Count the file types that no record covers and that are not
        listed as binary or as a file of a tool.

        :type  paths: list[str]
        :param paths: The files to look at.

        :rtype:   dict[str, int]
        :returns: The number of files per type, most first.
        """

        known = {
            "ico", "icns", "cur", "png", "jpg", "jpeg", "gif", "webp",
            "pdf", "docx", "xlsx", "pptx", "zip", "gz", "7z", "woff",
            "woff2", "ttf", "otf", "exe", "dll", "msi", "lnk", "svg",
            "map", "pkl", "pickle", "ipynb", "lock", "template", "log",
            "example", "sample"
        }
        counts : collections.Counter = collections.Counter()
        for path in paths:
            name = PurePosixPath(path).name
            stem, dot, kind = name.rpartition(".")
            if stem and dot and not self.of(path):
                if kind.lower() not in known:
                    counts[kind] += 1

        return dict(counts.most_common())


def set_widths(
    languages : list[Language], widths : dict[str, int | str]
) -> list[Language]:
    """
    Use the widths of the project instead of the defaults.

    :type  languages: list[Language]
    :param languages: The languages in use.

    :type  widths: dict[str, int | str]
    :param widths: The width per key, or ``tab``.

    :rtype:   list[Language]
    :returns: The languages, changed where a width is given.
    """

    return [
        one if one.key not in widths or not isinstance(one.indent, int)
        else replace(one, indent = "tab", tabs = "keep")
        if widths[one.key] == "tab"
        else replace(one, indent = widths[one.key])
        for one in languages
    ]


def measure_width(texts : list[bytes]) -> tuple[int, int]:
    """
    Measure the indentation that most files of a language use. Each
    file counts once, with the step it uses most: how far a line is
    indented more than the line before it.

    :type  texts: list[bytes]
    :param texts: The content of the files.

    :rtype:   tuple[int, int]
    :returns: The width and the share of the files in percent, or two
        zeros when no file is indented with spaces.
    """

    votes : collections.Counter = collections.Counter()
    for text in texts:
        steps : collections.Counter = collections.Counter()
        before = 0
        for line in re.findall(rb"(?m)^( *)(?=[^\s])", text):
            if len(line) - before in (2, 3, 4, 8):
                steps[len(line) - before] += 1
            before = len(line)

        if sum(steps.values()) >= 3:
            votes[steps.most_common(1)[0][0]] += 1

    if not votes:
        return 0, 0

    width, count = votes.most_common(1)[0]
    return width, count * 100 // sum(votes.values())
