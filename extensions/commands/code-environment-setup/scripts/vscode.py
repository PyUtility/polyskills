# -*- encoding: utf-8 -*-

"""
Checks the settings of VS Code, strictly for reading and only after a
yes, and offers ``.vscode/extensions.json``. The module never starts
VS Code, never writes a setting, and reports only the settings it
checks, never another one.
"""

from __future__ import annotations

import json
import os
import re
import sys

from pathlib import Path

from context import Context, json_text
from languages import Language


def parse(text : str) -> object:
    """
    Read JSON with comments and trailing commas.

    :type  text: str
    :param text: The content of a settings file.

    :rtype:   object
    :returns: The value, or nothing when the file cannot be read.
    """

    strings = r"\"(?:\\.|[^\"\\])*\""
    text = re.sub(
        rf"({strings})|//[^\n]*|/\*[\s\S]*?\*/",
        lambda one : one.group(1) or "", text.lstrip("\ufeff")
    )
    text = re.sub(
        rf"({strings})|,(?=\s*[}}\]])", lambda one : one.group(1) or "",
        text
    )
    try:
        return json.loads(text)
    except ValueError:
        return None


def folders() -> list[tuple[str, Path, Path]]:
    """
    Name the folders of the editors whose place is documented.

    :rtype:   list[tuple[str, pathlib.Path, pathlib.Path]]
    :returns: The editor, its user folder, and its extensions folder.
    """

    home = Path.home()
    if sys.platform == "darwin":
        base = home / "Library" / "Application Support"
    elif os.name == "nt":
        base = Path(os.environ.get("APPDATA", home))
    else:
        base = Path(os.environ.get("XDG_CONFIG_HOME", home / ".config"))

    return [
        ("VS Code", base / "Code" / "User", home / ".vscode"),
        ("VS Code Insiders", base / "Code - Insiders" / "User",
         home / ".vscode-insiders"),
        ("VSCodium", base / "VSCodium" / "User", home / ".vscode-oss")
    ]


def files(context : Context) -> list[tuple[str, Path]]:
    """
    List the settings files that exist, without opening one.

    :type  context: Context
    :param context: The state of the look.

    :rtype:   list[tuple[str, pathlib.Path]]
    :returns: What each file is, and its path.
    """

    found = []
    for name, user, _ in folders():
        for path in [user / "settings.json",
                     *sorted(user.glob("profiles/*/settings.json"))]:
            if path.is_file():
                kind = "profile" if "profiles" in path.parts else "user"
                found.append((f"{name}, {kind} settings", path))

    own = context.survey.repository.path(".vscode/settings.json")
    if context.survey.repository.safe(".vscode/settings.json") \
            and own.is_file():
        found.append(("this repository", own))

    return found


def table() -> list[tuple[str, str, str]]:
    """
    List what is checked: the setting, the problem, and the advice.

    :rtype:   list[tuple[str, str, str]]
    :returns: One row per setting.
    """

    return [
        ("EditorConfig extension", "without it, VS Code ignores"
         " .editorconfig", "install EditorConfig.EditorConfig"),
        ("files.trimTrailingWhitespace", "true also changes files that"
         " .editorconfig leaves alone, such as .csv and .patch",
         "remove the line"),
        ("files.insertFinalNewline", "true also changes files that"
         " .editorconfig leaves alone", "remove the line"),
        ("files.trimTrailingWhitespaceInRegexAndStrings", "is on by"
         " default and trims inside text over several lines",
         'add "files.trimTrailingWhitespaceInRegexAndStrings": false'),
        ("editor.formatOnSave", "a formatter rewrites whole files on"
         " save, beyond whitespace", "decide on purpose, per language"),
        ("prettier.useEditorConfig", "false lets Prettier use its own"
         " widths", "remove the line"),
        ("files.eol", "auto starts new files as CRLF on Windows",
         'optional: "files.eol": "\\n"'),
        ("editor.tabSize", "has no effect here, but applies in folders"
         " without an .editorconfig", "optional: the same widths"),
        ("diffEditor.ignoreTrimWhitespace", "is on by default and hides"
         " changes of whitespace only", 'optional:'
         ' "diffEditor.ignoreTrimWhitespace": false')
    ]


def _value(value : object) -> str:
    """
    Show the value of a checked setting. Text other than a line
    ending is not shown, so nothing private can appear.

    :type  value: object
    :param value: The value in the file.

    :rtype:   str
    :returns: A short form that is safe to print.
    """

    if isinstance(value, (bool, int)):
        return json.dumps(value)

    return json.dumps(value) if value in ("\n", "\r\n", "auto") else "set"


def widths(
    values : dict[str, object], languages : list[Language]
) -> dict[str, dict[str, object]]:
    """
    Find the languages in use whose indentation in the settings of a
    person differs from the one of the project.

    :type  values: dict[str, object]
    :param values: The settings.

    :type  languages: list[Language]
    :param languages: The languages in use.

    :rtype:   dict[str, dict[str, object]]
    :returns: The blocks that would give the same widths.
    """

    size, space = "editor.tabSize", "editor.insertSpaces"
    found = {}
    for one in languages:
        if not isinstance(one.indent, int):
            continue
        for name in one.editor:
            # ? VS Code brings a width of its own for YAML only
            have = {
                size : 2 if name == "yaml" else values.get(size, 4),
                space : name == "yaml" or values.get(space, True)
            }
            for key, inner in values.items():
                if f"[{name}]" in key and isinstance(inner, dict):
                    have.update({
                        part : inner[part] for part in have
                        if part in inner
                    })
            wanted = {size : one.indent, space : True}
            if have != wanted:
                found[f"[{name}]"] = wanted

    return found


def check(context : Context) -> list[str]:
    """
    Read the settings and report what gets in the way.

    :type  context: Context
    :param context: The state of the look.

    :rtype:   list[str]
    :returns: The lines of the report.
    """

    found = files(context)
    if not found:
        return [
            "No VS Code settings were found on this machine. Under WSL or"
            " in a container, the host has them", *manual_list()
        ]

    advice = {name : (why, action) for name, why, action in table()}
    lines  = []
    for name, _, home in folders():
        listed = home / "extensions" / "extensions.json"
        if not any(title.startswith(f"{name},") for title, _ in found):
            continue

        names = parse(listed.read_text("utf-8")) if listed.is_file() else []
        present = any(
            isinstance(one, dict) and str(
                (one.get("identifier") or {}).get("id", "")
            ).lower() == "editorconfig.editorconfig"
            for one in (names if isinstance(names, list) else [])
        )
        if present:
            lines.append(f"{name}: the EditorConfig extension is installed."
                         " Whether it is switched on cannot be seen")
        else:
            why, action = advice["EditorConfig extension"]
            lines.append(f"{name}: the EditorConfig extension is missing;"
                         f" {why}. Action: {action}")

    wrong = {
        "files.trimTrailingWhitespace" : True,
        "files.insertFinalNewline" : True, "editor.formatOnSave" : True,
        "prettier.useEditorConfig" : False
    }
    for title, path in found:
        values = parse(path.read_text("utf-8", "replace"))
        if not isinstance(values, dict):
            lines.append(f"{title}: the file could not be read as JSON")
            continue

        blocks = [("", values)] + [
            (f" in {key}", inner) for key, inner in values.items()
            if re.fullmatch(r"(\[[\w -]+\])+", key)
            and isinstance(inner, dict)
        ]
        before = len(lines)
        for place, block in blocks:
            for key, bad in wrong.items():
                if block.get(key) is bad:
                    why, action = advice[key]
                    lines.append(f"{title}{place}: {key} ="
                                 f" {_value(bad)}; {why}. Action: {action}")

        user = "user" in title or "profile" in title
        inside = "files.trimTrailingWhitespaceInRegexAndStrings"
        optional = {
            inside : values.get(inside) is not False,
            "files.eol" : values.get("files.eol", "auto") == "auto",
            "diffEditor.ignoreTrimWhitespace" : values.get(
                "diffEditor.ignoreTrimWhitespace"
            ) is not False
        }
        for key, off in optional.items():
            if user and off:
                why, action = advice[key]
                now = _value(values[key]) if key in values else "not set"
                lines.append(
                    f"{title}: {key} is {now}; {why}. Action: {action}"
                )
        blocks = widths(values, context.languages) if user else {}
        if blocks:
            body = json.dumps(blocks, indent = 4)[2:-2]
            lines.append(
                f"{title}: {len(blocks)} language(s) have another width"
                " than this project. It has no effect here, but applies"
                " in folders without an .editorconfig. Optional, to"
                f" paste:\n{body}"
            )
        if len(lines) == before:
            lines.append(f"{title}: nothing gets in the way")

    return lines


def manual_list() -> list[str]:
    """
    Write the checks as a list to go through by hand.

    :rtype:   list[str]
    :returns: One line per setting.
    """

    return [
        f"{name}: {why}. Action: {action}" for name, why, action in table()
    ]


def offer(context : Context) -> None:
    """
    Offer ``.vscode/extensions.json`` when VS Code is used here.

    :type  context: Context
    :param context: The state of the look.
    """

    path = ".vscode/extensions.json"
    if not context.wants(path):
        return
    if not context.survey.path_exists(".vscode") and context.ask(
        "vscode", "Does someone work on this project with VS Code or an"
        " editor built on it? Then .vscode/extensions.json can recommend"
        " the extensions.", ("yes", "no")
    ) != "yes":
        return

    wanted = ["EditorConfig.EditorConfig"]
    for one in context.languages:
        wanted += one.vscode
    if any(name.endswith(".ipynb") for name in context.survey.visible):
        wanted.append("ms-toolsai.jupyter")

    current = context.current(path)
    values  = parse(current) if current else {"recommendations" : []}
    if not isinstance(values, dict) or not isinstance(
        values.get("recommendations", []), list
    ):
        context.notes.append(f"{path} could not be read and stays as it is")
        return

    have = {str(one).lower() for one in values.get("recommendations", [])}
    more = [one for one in wanted if one.lower() not in have]
    if not more:
        return
    new  = {**values, "recommendations" : [
        *values.get("recommendations", []), *more
    ]}
    text = json_text(current, values, new)
    if not text:
        context.manual.append(
            f"{path} has a layout or comments of its own, so add these by"
            f" hand: {', '.join(more)}"
        )
        return

    notes = []
    if context.survey.repository.ignored_by("", [path]):
        rules = context.current(".gitignore")
        whole = re.search(r"(?m)^/?\.vscode/?$", rules)
        notes.append(
            ".gitignore hides this file; it is added to git anyway"
            + (". To keep the rule for the rest, write `.vscode/*` and"
               " `!.vscode/extensions.json` in place of"
               f" `{whole.group(0)}`" if whole else "")
        )
    context.offer(
        path, text, "recommends the EditorConfig extension and one per"
        " language", notes
    )
