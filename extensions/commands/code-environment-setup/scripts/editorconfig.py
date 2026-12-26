# -*- encoding: utf-8 -*-

"""
Builds ``.editorconfig`` from the languages in use, and reads an
existing one to see which properties a file type has already.
"""

from __future__ import annotations

import re

from languages import Language
from templates import plain


def globs(language : Language) -> str:
    """
    Write the section name of a language.

    :type  language: Language
    :param language: The language.

    :rtype:   str
    :returns: A pattern such as ``*.{yaml,yml}``.
    """

    kinds = list(language.extensions)
    if language.any_case:
        kinds += [kind.upper() for kind in kinds]
    if language.names:
        return "{" + ",".join(
            [*language.names, *(f"*.{kind}" for kind in kinds)]
        ) + "}"

    joined = ",".join(kinds)
    return f"*.{{{joined}}}" if len(kinds) > 1 else f"*.{joined}"


def properties(language : Language) -> dict[str, str]:
    """
    List the settings of a language.

    :type  language: Language
    :param language: The language.

    :rtype:   dict[str, str]
    :returns: The properties in the order they are written.
    """

    found = {}
    if language.indent == "tab":
        found["indent_style"] = "tab"
    elif language.indent:
        found["indent_style"] = "space"
        found["indent_size"]  = str(language.indent)
    if language.end_of_line != "lf":
        found["end_of_line"] = language.end_of_line
    if language.trim:
        found["trim_trailing_whitespace"] = "true"
        found["insert_final_newline"] = "true"

    for name, value in language.properties.items():
        found[name] = value.replace("{indent}", str(language.indent))

    return found


def literal(path : str) -> str:
    """
    Write a path as a section name that matches only this path.

    :type  path: str
    :param path: The path from the root.

    :rtype:   str
    :returns: The path with a backslash before each special character.
    """

    return re.sub(r"([*?\[\]{},!#;])", r"\\\1", path)


def section(title : str, name : str, values : dict[str, str]) -> str:
    """
    Write one section.

    :type  title: str
    :param title: The comment above it.

    :type  name: str
    :param name: The pattern between the brackets.

    :type  values: dict[str, str]
    :param values: The properties.

    :rtype:   str
    :returns: The section, ending with a newline.
    """

    lines = [f"# {title}", f"[{name}]"]
    lines += [f"{key} = {value}" for key, value in values.items()]
    return "\n".join(lines) + "\n"


def matches(pattern : str, path : str) -> bool:
    """
    Check a path against a section name, as the EditorConfig
    standard describes it.

    :type  pattern: str
    :param pattern: The pattern between the brackets.

    :type  path: str
    :param path: The path from the folder of the file.

    :rtype:   bool
    :returns: ``True`` when the section applies.
    """

    result, depth, idx = "", 0, 0
    while idx < len(pattern):
        char, rest = pattern[idx], pattern[idx:]
        numbers = re.match(r"\{(-?\d+)\.\.(-?\d+)\}", rest)
        group   = re.match(r"\[(!?)([^\]/]+)\]", rest)
        if rest.startswith("**"):
            result, idx = result + ".*", idx + 1
        elif char == "*":
            result += "[^/]*"
        elif char == "?":
            result += "[^/]"
        elif group:
            sign = "^" if group.group(1) else ""
            body = group.group(2).replace("\\", "\\\\")
            result, idx = f"{result}[{sign}{body}]", idx + group.end() - 1
        elif numbers:
            result, idx = result + r"-?\d+", idx + numbers.end() - 1
        elif char == "{" and re.match(r"\{[^{}]*,.*\}", rest):
            result, depth = result + "(?:", depth + 1
        elif char == "}" and depth:
            result, depth = result + ")", depth - 1
        elif char == "," and depth:
            result += "|"
        elif char == "\\" and len(rest) > 1:
            result, idx = result + re.escape(rest[1]), idx + 1
        else:
            result += re.escape(char)
        idx += 1

    result = result.lstrip("/") if "/" in pattern else f"(?:.*/)?{result}"
    try:
        return re.fullmatch(result, path) is not None
    except re.error:
        return False


def effective(text : str, path : str) -> dict[str, str]:
    """
    Work out which properties a file gets from an ``.editorconfig``.

    :type  text: str
    :param text: The content of the file.

    :type  path: str
    :param path: The path from its folder.

    :rtype:   dict[str, str]
    :returns: The properties, later sections first.
    """

    found, active = {}, False
    for line in text.lstrip("\ufeff").splitlines():
        line = line.strip()
        if not line or line[0] in "#;":
            continue

        head = re.fullmatch(r"\[(.+)\]\s*(?:[#;].*)?", line)
        if head:
            active = matches(head.group(1), path)
        elif active and "=" in line:
            name, value = line.split("=", 1)
            found[name.strip().lower()] = value.strip().lower()

    return found


def sample(language : Language) -> str:
    """
    Name a typical file of a language.

    :type  language: Language
    :param language: The language.

    :rtype:   str
    :returns: A file name.
    """

    if language.names:
        return language.names[0]

    return f"sample.{language.extensions[0]}"


def propose(
    current : bytes, languages : list[Language],
    folders : list[str], singles : dict[str, dict[str, str]]
) -> tuple[bytes, list[str]]:
    """
    Build the new ``.editorconfig``. A file that exists only gets
    the properties it does not set yet, in new sections at its end.

    :type  current: bytes
    :param current: The present file, empty when there is none.

    :type  languages: list[Language]
    :param languages: The languages in use.

    :type  folders: list[str]
    :param folders: The folders that every tool leaves alone.

    :type  singles: dict[str, dict[str, str]]
    :param singles: Properties for single files.

    :rtype:   tuple[bytes, list[str]]
    :returns: The new file and the notes for the user.
    """

    text = current.decode("utf-8", "surrogateescape")
    text, notes = text.replace("\r\n", "\n"), []

    parts = []
    if not text.strip():
        parts.append("# Created by code-environment-setup\nroot = true\n")
        parts.append("[*]\nend_of_line = lf\n")
    else:
        parts.append(text.rstrip("\n") + "\n")
        if not re.search(r"(?mi)^\s*root\s*=\s*true", text):
            parts[0] = "root = true\n\n" + parts[0]
            notes.append(
                "adds `root = true`, so no file above this folder applies"
            )
        if "end_of_line" not in effective(text, "sample.unknown"):
            parts.append(section(
                "Every file", "*", {"end_of_line" : "lf"}
            ))

    for one in languages:
        wanted = properties(one)
        have   = effective("\n".join(parts), sample(one))
        missing = {
            name : value for name, value in wanted.items()
            if name not in have
            or (name == "end_of_line" and have[name] != value)
        }
        if have.get("indent_style") == "tab":
            missing.pop("indent_size", None)
        for name, value in wanted.items():
            if name in have and name not in missing \
                    and have[name] != value.lower():
                notes.append(
                    f"keeps `{name} = {have[name]}` for {one.title}"
                )
        if missing:
            title = one.title
            if one.properties:
                title += ". The last lines are read by the SSMS formatter"
            parts.append(section(title, globs(one), missing))

    off = {
        "indent_style" : "unset", "indent_size" : "unset",
        "end_of_line" : "unset", "trim_trailing_whitespace" : "unset",
        "insert_final_newline" : "unset"
    }
    for folder in plain(folders):
        have = effective("\n".join(parts), f"{folder}/sample.md")
        if any(have.get(name) != "unset" for name in off if name in have):
            parts.append(section(
                "Left alone by every tool", f"{literal(folder)}/**", off
            ))
    for path in plain(list(singles)):
        values = singles[path]
        have   = effective("\n".join(parts), path)
        if any(have.get(name) != value for name, value in values.items()):
            parts.append(section("One file", literal(path), values))

    new = "\n".join(parts)
    return new.encode("utf-8", "surrogateescape"), notes
