# -*- encoding: utf-8 -*-

"""
What the modules share while they work out the proposals of a run:
the facts, the answers of the user, the open questions, and the
files to offer. Nothing here writes a file.
"""

from __future__ import annotations

import json
import re

from dataclasses import dataclass, field
from pathlib import Path

import whitespace

from languages import Language
from repository import SetupError
from survey import Survey


@dataclass(frozen = True)
class Question:
    """
    One question for the user.

    :type  key: str
    :param key: The name of the answer, for ``--set key=value``.

    :type  text: str
    :param text: The question.

    :type  options: tuple[str, ...]
    :param options: The possible answers, or none for free text.

    :type  suggested: str
    :param suggested: The suggested answer, or nothing.
    """

    key       : str
    text      : str
    options   : tuple[str, ...] = ()
    suggested : str = ""


@dataclass
class Offer:
    """
    One file that the command would write.

    :type  path: str
    :param path: The path in the repository.

    :type  content: bytes
    :param content: The whole new content.

    :type  before: bytes | None
    :param before: The present content, or nothing for a new file.

    :type  why: str
    :param why: Why it fits this project.

    :type  notes: list[str]
    :param notes: What the user has to know before a yes.
    """

    path    : str
    content : bytes
    before  : bytes | None
    why     : str
    notes   : list[str] = field(default_factory = list)


    @property
    def added(self) -> list[str]:
        """
        List the lines that the present file does not hold.

        :rtype:   list[str]
        :returns: The new lines only, never the lines around them.
        """

        old = set((self.before or b"").replace(b"\r", b"").split(b"\n"))
        new = self.content.replace(b"\r", b"").rstrip(b"\n").split(b"\n")
        return [
            line.decode("utf-8", "replace") for line in new
            if self.before is None or line not in old
        ]


class Context:
    """
    The state of one look at a repository.

    :type  survey: Survey
    :param survey: The facts.

    :type  resources: pathlib.Path
    :param resources: The folder with the templates.

    :type  answers: dict[str, str]
    :param answers: What the user has answered so far.
    """

    def __init__(
        self, survey : Survey, resources : Path, answers : dict[str, str]
    ) -> None:
        self.survey    = survey
        self.resources = resources
        self.answers   = answers
        self.languages : list[Language] = []
        self.questions : list[Question] = []
        self.offers    : list[Offer] = []
        self.declined  : list[str] = []
        self.notes     : list[str] = []
        self.manual    : list[str] = []
        self.variables : list[str] = []
        self.programs  : list[str] = []


    def answer(self, key : str) -> str:
        """
        Read an answer without asking for it.

        :type  key: str
        :param key: The name of the answer.

        :rtype:   str
        :returns: The answer, or an empty string.
        """

        return self.answers.get(key, "").strip()


    def listed(self, key : str) -> list[str]:
        """
        Read an answer that names several things.

        :type  key: str
        :param key: The name of the answer.

        :rtype:   list[str]
        :returns: The parts between commas; ``none`` gives no part.
        """

        parts = [one.strip() for one in self.answer(key).split(",")]
        return [one for one in parts if one and one.lower() != "none"]


    def ask(
        self, key : str, text : str, options : tuple[str, ...] = (),
        suggested : str = ""
    ) -> str:
        """
        Get an answer, or put the question on the list.

        :type  key: str
        :param key: The name of the answer.

        :type  text: str
        :param text: The question.

        :type  options: tuple[str, ...]
        :param options: The possible answers.

        :type  suggested: str
        :param suggested: The suggested answer.

        :raises SetupError: When the answer is not one of the options.

        :rtype:   str
        :returns: The answer, or an empty string while it is open.
        """

        value = self.answer(key)
        if value and options and value not in options:
            raise SetupError(
                f"{key} has to be one of: {', '.join(options)}"
            )
        if not value and all(one.key != key for one in self.questions):
            self.questions.append(Question(key, text, options, suggested))

        return value


    def wants(self, name : str) -> bool:
        """
        Check that the user did not leave something out.

        :type  name: str
        :param name: A path or the name of an offer.

        :rtype:   bool
        :returns: ``False`` when it is in the answer ``skip``.
        """

        skipped = name in self.listed("skip")
        if skipped and name not in self.declined:
            self.declined.append(name)

        return not skipped


    def uses(self, *keys : str) -> bool:
        """
        Check whether one of the languages is in use.

        :rtype:   bool
        :returns: ``True`` when at least one is.
        """

        return any(one.key in keys for one in self.languages)


    def current(self, path : str) -> str:
        """
        Read the present version of a configuration file.

        :type  path: str
        :param path: The path in the repository.

        :rtype:   str
        :returns: The text with LF, empty when there is no file.
        """

        content = self.survey.repository.read(path)
        text = content.decode("utf-8", "surrogateescape")
        return text.replace("\r\n", "\n")


    def offer(
        self, path : str, content : str | bytes, why : str,
        notes : list[str] | None = None
    ) -> None:
        """
        Put a file on the list, unless nothing would change or the
        user left it out.

        :type  path: str
        :param path: The path in the repository.

        :type  content: str | bytes
        :param content: The whole new content, with LF.

        :type  why: str
        :param why: Why it fits this project.

        :type  notes: list[str] | None
        :param notes: What the user has to know before a yes.
        """

        if not self.wants(path):
            return

        new = content if isinstance(content, bytes) else content.encode(
            "utf-8", "surrogateescape"
        )
        place  = self.survey.repository.path(path)
        before = None
        if place.exists() or place.is_symlink():
            before = self.survey.repository.read(path)

        language = self.survey.catalogue.of(path)
        crlf = b"\r\n" in before if before else (
            language is not None and language.end_of_line == "crlf"
        )
        if crlf:
            new = whitespace.to_crlf(new)
        if new != before:
            self.offers.append(Offer(path, new, before, why, notes or []))


    def template(self, *parts : str) -> Path:
        """
        Find a template.

        :rtype:   pathlib.Path
        :returns: Its path under ``resources/``.
        """

        return self.resources.joinpath(*parts)


def json_text(current : str, old : object, new : object) -> str:
    """
    Write a JSON file with its present layout, so that only the new
    entry differs.

    :type  current: str
    :param current: The present file, empty when there is none.

    :type  old: object
    :param old: The values of the present file.

    :type  new: object
    :param new: The values with the new entry.

    :rtype:   str
    :returns: The new text, or an empty string when the layout of the
        file cannot be kept.
    """

    def write(value : object, width : str, short : bool) -> str:
        """Write the value, short lists on one line if asked to."""
        text = json.dumps(value, indent = width, ensure_ascii = False)
        return re.sub(
            r"(?m)^(.*)\[\n([^\[\]{}]*)\n\s*\](,?)$", _one_line, text
        ) if short else text


    if not current.strip():
        return write(new, "  ", True) + "\n"

    space = re.search(r"(?m)^([ \t]+)\S", current)
    width = space.group(1) if space else "  "
    for short in (False, True):
        if write(old, width, short) == current.strip():
            return write(new, width, short) + "\n"

    return ""


def _one_line(found : re.Match) -> str:
    """
    Put a short list on one line, as Prettier does.

    :type  found: re.Match
    :param found: The start of the line, the items, and a comma.

    :rtype:   str
    :returns: One line, or the same text when it would be too long.
    """

    start, items, comma = found.groups()
    joined = " ".join(one.strip() for one in items.split("\n"))
    line   = f"{start}[{joined}]{comma}"
    return line if len(line) <= 80 else found.group(0)
