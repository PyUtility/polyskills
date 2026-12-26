# -*- encoding: utf-8 -*-

"""
Looks at a repository without changing it: which languages it uses,
which files have wrong endings or whitespace, and which files have
to be left alone.
"""

from __future__ import annotations

import re

from dataclasses import dataclass, field
from pathlib import PurePosixPath

import whitespace

from languages import Catalogue, Language
from repository import Entry, Repository


@dataclass
class Endings:
    """
    The files whose line endings are not what their rule asks for.

    :type  stored: list[str]
    :param stored: Files that git itself holds with CRLF.

    :type  disk: list[str]
    :param disk: Files that are wrong only on this disk.

    :type  odd: dict[str, str]
    :param odd: Files with a lone or a doubled CR, and which.
    """

    stored : list[str] = field(default_factory = list)
    disk   : list[str] = field(default_factory = list)
    odd    : dict[str, str] = field(default_factory = dict)


class Survey:
    """
    The facts about one repository.

    :type  repository: Repository
    :param repository: The repository.

    :type  catalogue: Catalogue
    :param catalogue: Every known language.
    """

    def __init__(
        self, repository : Repository, catalogue : Catalogue
    ) -> None:
        self.repository = repository
        self.catalogue  = catalogue
        self.entries    = repository.entries()
        self.untracked  = repository.untracked()
        self.tracked    = [one.path for one in self.entries]
        self.vendored   = self._folders({
            "vendor", "third_party", "third-party", "node_modules",
            "bower_components"
        })
        self.settings_allowed = False
        self.limit = 5_000_000
        self._texts : dict[str, bytes] = {}


    def _folders(self, names : set[str]) -> list[str]:
        """
        Find the folders with one of the given names.

        :type  names: set[str]
        :param names: Folder names, in lower case.

        :rtype:   list[str]
        :returns: The paths, without folders inside a found one.
        """

        found = set()
        for path in [*self.tracked, *self.untracked]:
            parts = PurePosixPath(path).parts[:-1]
            for idx, part in enumerate(parts):
                if part.lower() in names:
                    found.add("/".join(parts[:idx + 1]))
                    break

        return sorted(found)


    @property
    def exact(self) -> list[str]:
        """
        List folders whose files are often compared byte by byte.

        :rtype:   list[str]
        :returns: The paths, vendored folders left out.
        """

        found = self._folders({
            "fixtures", "testdata", "golden", "__snapshots__"
        })
        return [one for one in found if not self.inside(one, self.vendored)]


    @staticmethod
    def inside(path : str, folders : list[str]) -> bool:
        """
        Check whether a path is one of the folders or lies in one.

        :type  path: str
        :param path: The path of a file or a folder.

        :type  folders: list[str]
        :param folders: The folders.

        :rtype:   bool
        :returns: ``True`` when it does.
        """

        return any(
            path == one or path.startswith(f"{one}/") for one in folders
        )


    @property
    def visible(self) -> list[str]:
        """
        List the files that say something about the project: tracked
        or new, not ignored, and not in a vendored folder.

        :rtype:   list[str]
        :returns: The paths.
        """

        return [
            path for path in [*self.tracked, *self.untracked]
            if not self.inside(path, self.vendored)
        ]


    def has(self, *names : str) -> bool:
        """
        Check whether a file with one of the names exists, tracked or
        not, at the root or as a full path.

        :rtype:   bool
        :returns: ``True`` for the first one that exists.
        """

        return any(self.repository.path(name).is_file() for name in names)


    def path_exists(self, name : str) -> bool:
        """
        Check whether a file or a folder exists at the root.

        :type  name: str
        :param name: The path from the root.

        :rtype:   bool
        :returns: ``True`` when it does.
        """

        return self.repository.path(name).exists()


    def named(self, *names : str) -> list[str]:
        """
        Find the visible files with one of the names, in any folder.

        :rtype:   list[str]
        :returns: The paths.
        """

        return [
            path for path in self.visible
            if PurePosixPath(path).name in names
        ]


    def private(self, path : str) -> bool:
        """
        Check whether a file may only be opened after a yes: a file
        with environment variables, or the settings of VS Code.

        :type  path: str
        :param path: The path.

        :rtype:   bool
        :returns: ``True`` while the user has not allowed it.
        """

        name = PurePosixPath(path).name
        if name == ".env" or name.startswith(".env."):
            return name not in (
                ".env.example", ".env.sample", ".env.template"
            )

        return not self.settings_allowed and f"/{path}".endswith(
            "/.vscode/settings.json"
        )


    def text(self, path : str) -> bytes:
        """
        Read a file once. Links, missing files, private files, and
        files over the limit of five megabytes read as empty.

        :type  path: str
        :param path: The path.

        :rtype:   bytes
        :returns: The content on disk.
        """

        if path not in self._texts:
            content = b""
            if not self.private(path) and self.repository.safe(path):
                place = self.repository.path(path)
                if place.is_file() and place.stat().st_size < self.limit:
                    content = place.read_bytes()
            self._texts[path] = content

        return self._texts[path]


    def of(self, *keys : str) -> list[str]:
        """
        List the visible files of some languages.

        :rtype:   list[str]
        :returns: The paths.
        """

        found = []
        for path in self.visible:
            one = self.catalogue.of(path)
            if one and one.key in keys:
                found.append(path)

        return found


    @property
    def regular(self) -> list[Entry]:
        """
        List the tracked regular files outside vendored folders.

        :rtype:   list[Entry]
        :returns: The files, without links and submodules.
        """

        return [
            one for one in self.entries
            if one.regular and not self.inside(one.path, self.vendored)
        ]


    @property
    def large(self) -> list[str]:
        """
        List the tracked text files that are too large to be read for
        their whitespace. Git still knows their line endings.

        :rtype:   list[str]
        :returns: The paths.
        """

        found = []
        for one in self.regular:
            place = self.repository.path(one.path)
            if self.catalogue.of(one.path) and place.is_file() \
                    and place.stat().st_size >= self.limit:
                found.append(one.path)

        return found


    def endings(self, rules : dict[str, dict[str, str]]) -> Endings:
        """
        Compare the endings of every tracked file with its rule.

        :type  rules: dict[str, dict[str, str]]
        :param rules: ``text``, ``eol``, and ``filter`` per file.

        :rtype:   Endings
        :returns: The files with other endings.
        """

        found = Endings()
        for one in self.entries:
            rule = rules.get(one.path, {})
            if not one.regular or rule.get("text") == "unset" \
                    or rule.get("filter") == "lfs":
                continue

            wanted = rule.get("eol", "unspecified")
            if one.index == "-text":
                content = self.text(one.path)
                kind = whitespace.odd_endings(content)
                if kind and whitespace.is_text(content) \
                        and self.catalogue.of(one.path):
                    found.odd[one.path] = kind
            elif one.index in ("crlf", "mixed"):
                kind = whitespace.odd_endings(self.text(one.path))
                if kind:
                    found.odd[one.path] = kind
                else:
                    found.stored.append(one.path)
            elif wanted in ("lf", "crlf") and one.worktree in (
                "lf", "crlf", "mixed"
            ) and one.worktree != wanted:
                found.disk.append(one.path)

        return found


    def untidy(
        self, languages : list[Language],
        rules : dict[str, dict[str, str]], forced : list[str]
    ) -> dict[str, whitespace.Repair]:
        """
        Try the whitespace repair on every tracked file, in memory.

        :type  languages: list[Language]
        :param languages: The languages with the project's widths.

        :type  rules: dict[str, dict[str, str]]
        :param rules: The attributes per file.

        :type  forced: list[str]
        :param forced: Files the user named although they hold text.

        :rtype:   dict[str, whitespace.Repair]
        :returns: The result for each file with something wrong.
        """

        known = {one.key : one for one in languages}
        found = {}
        for one in self.regular:
            base = self.catalogue.of(one.path)
            language = known.get(base.key) if base else None
            rule = rules.get(one.path, {})
            if language is None or rule.get("text") == "unset" \
                    or rule.get("filter") == "lfs":
                continue

            content = self.text(one.path)
            if not whitespace.is_text(content):
                continue

            result = whitespace.repair_whitespace(
                content, language, one.path in forced
            )
            if result.content != content or result.left:
                found[one.path] = result

        return found


    def ending_is_content(self, path : str) -> bool:
        """
        Check whether the line ending itself can be data: an SQL
        script that stores a text over several lines. Python and
        JavaScript read every line ending in a text as LF.

        :type  path: str
        :param path: The path.

        :rtype:   bool
        :returns: ``True`` when the user should look at the file.
        """

        one = self.catalogue.of(path)
        return one is not None and one.key == "sql" \
            and whitespace.holds_text(self.text(path), one)


    def scripts(self) -> list[str]:
        """
        List the tracked files that start with ``#!``.

        :rtype:   list[str]
        :returns: The paths.
        """

        return [
            one.path for one in self.entries
            if one.regular and self.text(one.path).startswith(b"#!")
        ]


    def signed(self) -> list[str]:
        """
        List the PowerShell scripts with a signature, which a repair
        would break.

        :rtype:   list[str]
        :returns: The paths.
        """

        return [
            path for path in self.of("powershell")
            if b"# SIG # Begin signature block" in self.text(path)
        ]


    def not_utf8(self) -> dict[str, str]:
        """
        List the text files in another encoding than UTF-8.

        :rtype:   dict[str, str]
        :returns: ``UTF-16`` or ``another encoding`` per path.
        """

        found = {}
        for path in self.visible:
            content = self.text(path)
            if content[:2] in (b"\xff\xfe", b"\xfe\xff"):
                found[path] = "UTF-16"
            elif b"\0" not in content and self.catalogue.of(path):
                try:
                    content.decode("utf-8")
                except UnicodeDecodeError:
                    found[path] = "another encoding"

        return found


    def fragile(self) -> list[str]:
        """
        List the files that the hook must not repair, because tabs
        or spaces in them are data.

        :rtype:   list[str]
        :returns: The paths.
        """

        found = {
            path for path, kind in self.not_utf8().items()
            if kind == "UTF-16" and self.catalogue.of(path)
        }
        found.update(self.signed())
        found.update(
            path for path in self.of("shell")
            if b"<<-" in self.text(path)
        )
        found.update(
            path for path in self.of("sql")
            if re.search(
                rb"(?im)^\s*COPY\b.*\bFROM\s+stdin", self.text(path)
            )
        )
        return sorted(found)
