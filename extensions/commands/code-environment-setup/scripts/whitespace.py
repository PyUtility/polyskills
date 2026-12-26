# -*- encoding: utf-8 -*-

"""
The repair of one file, in memory. Nothing in this module reads or
writes a file. A repair changes line endings, tabs at the start of a
line, trailing whitespace, and the newline at the end of a file, and
:func:`only_whitespace` proves afterwards that nothing else changed.

Whitespace can be content too, for example in a string over several
lines. The reader of the language decides what stays: Python and
JSON are understood exactly, fenced code blocks in Markdown are left
alone, and any other file with such a text is not repaired at all
unless the user names it.
"""

from __future__ import annotations

import ast
import io
import json
import re
import tokenize
import warnings

from dataclasses import dataclass, field

from languages import Language


@dataclass
class Repair:
    """
    The result of a repair of the whitespace of one file.

    :type  content: bytes
    :param content: The new content, or the old one.

    :type  left: list[tuple[int, str]]
    :param left: What was left alone: line numbers and a reason.

    :type  breaks: list[int]
    :param breaks: The lines of Markdown whose line break goes away.
    """

    content : bytes
    left    : list[tuple[int, str]] = field(default_factory = list)
    breaks  : list[int] = field(default_factory = list)


def to_lf(content : bytes) -> bytes:
    """
    Turn CRLF into LF. A single CR stays, so that nothing is lost.

    :type  content: bytes
    :param content: Any text.

    :rtype:   bytes
    :returns: The text with LF.
    """

    return content.replace(b"\r\n", b"\n")


def to_crlf(content : bytes) -> bytes:
    """
    Turn every line ending into CRLF.

    :type  content: bytes
    :param content: Any text.

    :rtype:   bytes
    :returns: The text with CRLF.
    """

    return to_lf(content).replace(b"\n", b"\r\n")


def odd_endings(content : bytes) -> str:
    """
    Find endings that a plain conversion would leave broken.

    :type  content: bytes
    :param content: Any text.

    :rtype:   str
    :returns: ``doubled CR``, ``lone CR``, or an empty string.
    """

    if b"\r\r\n" in content:
        return "doubled CR"

    return "lone CR" if re.search(rb"\r(?!\n)", content) else ""


def is_text(content : bytes) -> bool:
    """
    Tell text from binary content, UTF-16 included.

    :type  content: bytes
    :param content: The content of a file.

    :rtype:   bool
    :returns: ``True`` for text that may be repaired.
    """

    return b"\0" not in content


def strings_of_python(content : bytes) -> tuple[set[int], set[int]]:
    """
    Find the lines of a Python file that begin or end inside a
    string over several lines.

    :type  content: bytes
    :param content: The file, with LF.

    :rtype:   tuple[set[int], set[int]]
    :returns: The lines whose start is text, and those whose end is.
    """

    starts : set[int] = set()
    ends   : set[int] = set()
    open_strings : list[int] = []
    for token in tokenize.tokenize(io.BytesIO(content).readline):
        name = tokenize.tok_name[token.type]
        first, last = token.start[0], token.end[0]
        if name.endswith("STRING_START"):
            open_strings.append(first)
            continue
        if name.endswith("STRING_END"):
            first = open_strings.pop()
        elif token.type != tokenize.STRING:
            continue

        starts.update(range(first + 1, last + 1))
        ends.update(range(first, last))

    return starts, ends


def fences_of_markdown(content : bytes) -> set[int]:
    """
    Find the lines inside fenced code blocks of a Markdown file.

    :type  content: bytes
    :param content: The file, with LF.

    :rtype:   set[int]
    :returns: The line numbers, without the two fences.
    """

    # ? a fence can follow the marker of a list or a quote, and three
    # ? backticks with more of them later in the line are plain code
    start = re.compile(
        rb"[ \t]*(?:(?:[-*+]|\d+[.)])[ \t]+|>[ \t]?)*"
        rb"(`{3,}(?=[^`]*$)|~{3,})"
    )
    inside : set[int] = set()
    fence  = b""
    for number, line in enumerate(content.split(b"\n"), 1):
        mark = start.match(line)
        if not fence:
            fence = mark.group(1) if mark else b""
        elif re.match(
            rb"[ \t>]*" + fence + fence[:1] + rb"*[ \t]*$", line
        ):
            fence = b""
        else:
            inside.add(number)

    return inside


def meaning(content : bytes, reader : str) -> object:
    """
    Read a file the way its program would, to compare two versions.

    :type  content: bytes
    :param content: The content of a Python or JSON file.

    :type  reader: str
    :param reader: ``python`` or ``json``.

    :raises ValueError: When the file cannot be read.

    :rtype:   object
    :returns: Something that is equal for equal meaning.
    """

    if reader == "json":
        return json.loads(
            content.decode("utf-8-sig"), object_pairs_hook = list
        )

    try:
        with warnings.catch_warnings():
            warnings.simplefilter("ignore")
            return ast.dump(ast.parse(content))
    except (SyntaxError, RecursionError, MemoryError) as error:
        raise ValueError(type(error).__name__) from None


def holds_text(content : bytes, language : Language) -> bool:
    """
    Check whether whitespace can be content somewhere in the file:
    a string over several lines, a heredoc, or a similar block.

    :type  content: bytes
    :param content: The file, with LF.

    :type  language: Language
    :param language: The language of the file.

    :rtype:   bool
    :returns: ``True`` when the file must not be repaired blindly.
    """

    text = content.decode("utf-8", "surrogateescape")
    if any(re.search(one, text, re.M) for one in language.content):
        return True
    if not language.tokens:
        return False

    return any(
        "\n" in (found.group("text") or "")
        for found in re.finditer(language.tokens, text)
    )


def problems(content : bytes, language : Language) -> list[tuple[int, str]]:
    """
    List what is wrong with the whitespace of a file, by line.

    :type  content: bytes
    :param content: The file, with LF.

    :type  language: Language
    :param language: The language of the file.

    :rtype:   list[tuple[int, str]]
    :returns: Line numbers and the kind of problem.
    """

    found = []
    lines = content.split(b"\n")
    for number, line in enumerate(lines, 1):
        if language.tabs != "keep" and re.match(rb" *\t[ \t]*\S", line):
            found.append((number, "tab at the start"))
        if language.trim and line != line.rstrip(b" \t"):
            found.append((number, "trailing whitespace"))

    if language.trim and content:
        if not content.endswith(b"\n"):
            found.append((len(lines), "no newline at the end"))
        elif re.search(rb"\n\n\Z|\A\n\Z", content):
            found.append((len(lines) - 1, "blank lines at the end"))

    return found


def repair_whitespace(
    content : bytes, language : Language, forced : bool = False
) -> Repair:
    """
    Repair the whitespace of one file as far as it is not content.

    :type  content: bytes
    :param content: The old content, with one kind of line ending.

    :type  language: Language
    :param language: The language of the file.

    :type  forced: bool
    :param forced: The user named this file, so its text over several
        lines is repaired as well. Python and JSON never are.

    :rtype:   Repair
    :returns: The new content and what was left alone.
    """

    crlf = b"\r\n" in content
    old  = to_lf(content)
    wrong = problems(old, language)
    if not wrong or not is_text(old) or b"\r" in old:
        return Repair(content)

    starts : set[int] = set()
    ends   : set[int] = set()
    if language.reader in ("python", "json"):
        try:
            before = meaning(old, language.reader)
            if language.reader == "python":
                starts, ends = strings_of_python(old)
        except (ValueError, tokenize.TokenError):
            return Repair(content, [
                (line, f"{kind}, the file does not parse")
                for line, kind in wrong
            ])
    elif language.reader == "markdown":
        starts = ends = set() if forced else fences_of_markdown(old)
    elif not forced and holds_text(old, language):
        return Repair(content, [
            (line, f"{kind}, can be content") for line, kind in wrong
        ])

    left, breaks, lines = [], [], old.split(b"\n")
    for idx, line in enumerate(lines):
        number, new = idx + 1, line
        if language.tabs == "spaces" or (forced and language.tabs == "stop"):
            lead = re.match(rb" *\t[ \t]*(?=\S)", new)
            if lead and number in starts:
                left.append((number, "tab at the start, inside a text"))
            elif lead:
                rest = new[lead.end():]
                new  = lead.group().expandtabs(language.width) + rest
        elif language.tabs == "stop" and re.match(rb" *\t[ \t]*\S", new):
            left.append((number, "tab at the start, decide by hand"))

        if language.trim and new != new.rstrip(b" \t"):
            if number in ends:
                left.append((number, "trailing whitespace, inside a text"))
            else:
                if language.reader == "markdown" and new.endswith(b"  ") \
                        and new.strip() and lines[number:number + 1] \
                        and lines[number].strip():
                    breaks.append(number)
                new = new.rstrip(b" \t")
        lines[idx] = new

    new = b"\n".join(lines)
    if language.trim:
        body = new.rstrip(b"\n")
        new  = body + b"\n" if body else b""

    if language.reader in ("python", "json"):
        try:
            same = meaning(new, language.reader) == before
        except ValueError:
            same = False
        if not same:
            return Repair(content, [
                (line, f"{kind}, a repair would change the meaning")
                for line, kind in wrong
            ])

    if not only_whitespace(old, new, language.width):
        return Repair(content, [(1, "the proof of the repair failed")])

    return Repair(to_crlf(new) if crlf else new, left, breaks)


def only_whitespace(old : bytes, new : bytes, width : int = 4) -> bool:
    """
    Prove that two versions of a file differ only in what a repair
    may change. It does not trust the repair: it compares the lines
    without their indentation and trailing whitespace, and the depth
    of the indentation in columns.

    :type  old: bytes
    :param old: The content before the repair.

    :type  new: bytes
    :param new: The content after the repair.

    :type  width: int
    :param width: The columns that a tab stands for.

    :rtype:   bool
    :returns: ``True`` when only allowed whitespace differs.
    """

    before = to_lf(old).rstrip(b" \t\n").split(b"\n")
    after  = to_lf(new).rstrip(b" \t\n").split(b"\n")
    if len(before) != len(after):
        return False

    for one, two in zip(before, after):
        if one.strip(b" \t") != two.strip(b" \t"):
            return False
        if not one.strip(b" \t"):
            continue

        depths = [
            len(line[:len(line) - len(line.lstrip(b" \t"))]
                .expandtabs(width)) for line in (one, two)
        ]
        if depths[0] != depths[1]:
            return False

    return True


def repair_endings(content : bytes, wanted : str) -> bytes:
    """
    Give a file the line endings its rule asks for.

    :type  content: bytes
    :param content: The old content.

    :type  wanted: str
    :param wanted: ``lf`` or ``crlf``.

    :rtype:   bytes
    :returns: The same text with one kind of line ending.
    """

    return to_crlf(content) if wanted == "crlf" else to_lf(content)
