# -*- encoding: utf-8 -*-

"""
Writes the reports. What it prints reaches a coding assistant, a
terminal, or a public log, so it prints paths, line numbers, and the
kind of a problem, and never a line of an existing file.
"""

from __future__ import annotations

import collections
import textwrap

from pathlib import PurePosixPath

from context import Offer
from planner import Plan


def clean(text : str) -> str:
    """
    Make a text safe for a terminal: a file name can hold control
    characters or marks that turn the direction of writing around.

    :type  text: str
    :param text: Any text.

    :rtype:   str
    :returns: The text with such characters written as codes.
    """

    return "".join(
        char if char.isprintable() or char == "\n"
        else char.encode("unicode_escape", "backslashreplace")
        .decode("ascii") for char in text
    )


def say(text : str = "", indent : int = 0) -> None:
    """
    Print a text, wrapped at 100 columns. Lines that start with a
    space keep their form, so that a command can be copied.

    :type  text: str
    :param text: The text.

    :type  indent: int
    :param indent: The number of spaces before each line.
    """

    for line in clean(text).split("\n"):
        if line.startswith(" ") or len(line) < 100 - indent:
            print(" " * indent + line)
            continue
        print(textwrap.fill(
            line, 100, initial_indent = " " * indent,
            subsequent_indent = " " * indent, break_long_words = False,
            break_on_hyphens = False
        ))


def by_folder(paths : list[str], limit : int = 12) -> list[str]:
    """
    Count files per folder at the first two levels.

    :type  paths: list[str]
    :param paths: The files.

    :type  limit: int
    :param limit: The most folders to name.

    :rtype:   list[str]
    :returns: One line per folder, the largest first.
    """

    counts = collections.Counter(
        "/".join(PurePosixPath(path).parts[:-1][:2]) or "(root)"
        for path in paths
    )
    lines = [f"{count:>5}  {name}" for name, count
             in counts.most_common(limit)]
    if len(counts) > limit:
        lines.append(f"       and {len(counts) - limit} more folder(s)")

    return lines


def show_plan(plan : Plan) -> None:
    """
    Print the result of a look.

    :type  plan: Plan
    :param plan: The plan.
    """

    context = plan.context
    titles  = ", ".join(one.title for one in context.languages)
    say(f"Languages: {titles or 'none found'}")

    say("\nWhat matters most")
    most = important(plan)
    for line in most or ["Nothing is wrong."]:
        say(f"* {line}", 2)

    if context.questions:
        say(f"\nOpen questions ({len(context.questions)}), answered with"
            " --set KEY=VALUE")
        for one in context.questions:
            say(f"[{one.key}] {one.text}", 2)
            tail = f"answers: {' | '.join(one.options)}" \
                if one.options else "answer: free text"
            if one.suggested:
                tail += f"; suggested: {one.suggested}"
            say(tail, 6)

    if context.offers:
        say("\nFiles to create or extend")
        for number, one in enumerate(context.offers, 1):
            kind = "new" if one.before is None else "add to"
            count = len(one.added)
            say(f"{number:>2}. {one.path} ({kind}, {count}"
                f" line{'' if count == 1 else 's'}): {one.why}", 2)
            for note in one.notes:
                say(f"- {note}", 6)

    groups = [
        ("Stored with the wrong line endings", plan.endings.stored),
        ("Wrong line endings on this disk only", plan.endings.disk),
        ("Tabs, trailing whitespace, or final newline", plan.repairable)
    ]
    for title, paths in groups:
        if paths:
            say(f"\n{title}: {len(paths)} file(s)")
            for line in by_folder(paths):
                say(" " + line)

    left = [name for name, one in plan.untidy.items() if one.left]
    if left:
        say(f"\nLeft alone, because the whitespace can be content:"
            f" {len(left)} file(s). See `show whitespace`")

    if context.declined:
        say(f"\nLeft out by you: {', '.join(context.declined)}")
    if context.notes:
        say("\nNotes")
        for line in dict.fromkeys(context.notes):
            say(f"- {line}", 2)
    if context.manual:
        say("\nOnly you can do")
        for line in dict.fromkeys(context.manual):
            say(f"- {line}", 2)


def important(plan : Plan) -> list[str]:
    """
    Pick the few points that matter most.

    :type  plan: Plan
    :param plan: The plan.

    :rtype:   list[str]
    :returns: At most five lines, the most important first.
    """

    found = []
    stored, tidy = plan.endings.stored, plan.repairable
    if stored:
        found.append(
            f"{len(stored)} of {len(plan.context.survey.entries)} tracked"
            " file(s) are stored with the wrong line endings"
        )
    names = [one.path for one in plan.context.offers if one.before is None]
    if ".gitattributes" in names:
        found.append("no .gitattributes, so git stores whatever a tool"
                     " writes")
    if ".editorconfig" in names:
        found.append("no .editorconfig, so each editor uses its own"
                     " indentation")
    if tidy:
        found.append(f"{len(tidy)} file(s) have tabs or trailing"
                     " whitespace to repair")
    if plan.endings.odd:
        found.append(f"{len(plan.endings.odd)} file(s) hold broken line"
                     " endings")

    return found[:5]


def show_offer(offer : Offer) -> None:
    """
    Print what a file gets: all of a new file, or only the added
    lines of an existing one.

    :type  offer: Offer
    :param offer: The file.
    """

    say(f"{offer.path}: {offer.why}")
    for note in offer.notes:
        say(f"- {note}", 2)
    say("the whole file" if offer.before is None else "added lines only", 2)
    for line in offer.added:
        print("  + " + clean(line))


def show_repairs(plan : Plan, kind : str) -> None:
    """
    Print the full list of one repair.

    :type  plan: Plan
    :param plan: The plan.

    :type  kind: str
    :param kind: ``endings`` or ``whitespace``.
    """

    if kind == "endings":
        for title, paths in (
            ("stored", plan.endings.stored), ("disk", plan.endings.disk)
        ):
            for path in paths:
                mark = " (stores a text over several lines, and its line" \
                    " endings change too)" if title == "stored" and \
                    plan.context.survey.ending_is_content(path) else ""
                say(f"{title:<7} {path}{mark}")
        for path, reason in sorted(plan.endings.odd.items()):
            say(f"left    {path}: {reason}")
        return

    for path in plan.repairable:
        say(f"repair  {path}")
        for number in plan.untidy[path].breaks:
            say(f"        line {number}: a line break in Markdown goes"
                " away")
    for path, one in sorted(plan.untidy.items()):
        for number, reason in one.left[:20]:
            say(f"left    {path}:{number}: {reason}")
        if len(one.left) > 20:
            say(f"left    {path}: {len(one.left) - 20} more line(s)")
