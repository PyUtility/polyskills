# -*- encoding: utf-8 -*-

"""
Tests of the language records: every generated file is built from
the same ones, holds only the languages in use, and agrees with the
others on width, endings, and tabs.
"""

import re
import unittest

from tests.base import ROOT, RepositoryTestCase

import editorconfig

from hooks import HookOptions, build
from languages import Catalogue, measure_width


class TestRecords(unittest.TestCase):
    """
    The records in ``resources/languages/``.
    """

    def setUp(self) -> None:
        self.catalogue = Catalogue(ROOT / "resources" / "languages")


    def test_every_record_is_sound(self) -> None:
        orders = [one.order for one in self.catalogue.languages]
        self.assertEqual(len(orders), len(set(orders)))
        for one in self.catalogue.languages:
            with self.subTest(language = one.key):
                self.assertIn(one.end_of_line, ("lf", "crlf", "unset"))
                self.assertIn(one.tabs, ("spaces", "stop", "keep"))
                self.assertIn(one.reader,
                              ("lines", "python", "json", "markdown"))
                self.assertTrue(one.indent in (None, "tab", 2, 4))
                for pattern in (*one.content, one.tokens):
                    re.compile(pattern)
                if one.tokens:
                    self.assertIn("(?P<text>", one.tokens)
                self.assertEqual(
                    "eol=crlf" in one.attributes, one.end_of_line == "crlf"
                )


    def test_no_file_type_belongs_to_two_languages(self) -> None:
        kinds = [
            kind for one in self.catalogue.languages
            for kind in (*one.extensions, *one.names)
        ]
        self.assertEqual(len(kinds), len(set(kinds)))


    def test_hook_and_editor_agree(self) -> None:
        every = self.catalogue.languages
        hook  = build(ROOT / "resources" / "hooks", "pre-commit",
                      HookOptions(every))
        files = dict(re.findall(
            r"- id: ([\w-]+)\n(?:(?!      - id:).*\n)*?"
            r"        files: '(.*)'\n", hook
        ))
        text = editorconfig.propose(b"", every, [], {})[0].decode()

        for one in every:
            path  = editorconfig.sample(one)
            have  = editorconfig.effective(text, path)
            yes   = have.get("trim_trailing_whitespace") == "true"
            finds = {
                name : re.search(pattern, path) is not None
                for name, pattern in files.items()
            }
            with self.subTest(language = one.key):
                self.assertEqual(finds["trailing-whitespace"], yes)
                self.assertEqual(finds["end-of-file-fixer"], yes)
                self.assertEqual(finds["mixed-line-ending"],
                                 have.get("end_of_line") == "crlf")
                self.assertEqual(finds["leading-tabs"],
                                 yes and one.tabs == "spaces")
                if have.get("indent_style") == "tab":
                    self.assertFalse(finds["leading-tabs"])


    def test_hook_and_editor_use_the_same_width(self) -> None:
        for one in self.catalogue.languages:
            if one.tabs != "spaces" or one.reader == "markdown":
                continue
            text = editorconfig.propose(b"", [one], [], {})[0].decode()
            have = editorconfig.effective(text, editorconfig.sample(one))
            hook = build(ROOT / "resources" / "hooks", "pre-commit",
                         HookOptions([one]))
            rule = re.search(r"n = (\d)", hook).group(1)
            with self.subTest(language = one.key):
                self.assertEqual(have["indent_size"], rule)


    def test_the_width_of_most_files(self) -> None:
        two = b"a:\n  b:\n    c:\n      d: 1\n"
        self.assertEqual(measure_width([two, two, b"x = 1\n"]), (2, 100))
        self.assertEqual(measure_width([b"x\n"]), (0, 0))


class TestSectionNames(unittest.TestCase):
    """
    :func:`editorconfig.matches` follows the EditorConfig standard.
    """

    def test_patterns(self) -> None:
        cases = [
            ("*", "a/b.py", True), ("*.py", "a/b.py", True),
            ("*.py", "a.pyc", False), ("*.{js,ts}", "a/b.ts", True),
            ("/*.js", "a/b.js", False), ("lib/**.js", "lib/a/b.js", True),
            ("{Makefile,*.mk}", "a/Makefile", True),
            ("vendor/**", "vendor/a/b.py", True), ("[abc].md", "b.md", True),
            ("[!abc].md", "b.md", False), ("f{1..3}.txt", "f2.txt", True),
            ("a?.c", "ab.c", True), ("{x}.c", "{x}.c", True)
        ]
        for pattern, path, result in cases:
            with self.subTest(pattern = pattern, path = path):
                self.assertEqual(editorconfig.matches(pattern, path), result)


class TestOnlyLanguagesInUse(RepositoryTestCase):
    """
    A project gets no rule for a language it does not use.
    """

    def test_unused_languages_appear_nowhere(self) -> None:
        self.commit({"a.py" : b"a = 1\n"})
        self.full(hooks = "pre-commit", secrets = "no")
        for name in (".gitattributes", ".editorconfig",
                     ".pre-commit-config.yaml"):
            text = self.disk(name).decode()
            with self.subTest(file = name):
                self.assertIn("py", text)
                self.assertIn("yaml", text)
                for word in ("Makefile", "sql", "ps1", "bat", "dbml",
                             "flake8"):
                    self.assertNotIn(word, text)


    def test_the_first_file_of_a_language_from_this_run(self) -> None:
        self.commit({"a.md" : b"# A\n"})
        self.full(skip = "x")
        for name in (".markdownlint-cli2.yaml", ".yamllint"):
            self.assertTrue((self.root / name).exists())
        self.assertNotIn("Files to create", self.look(skip = "x"))


    def test_an_empty_project_asks_first(self) -> None:
        report = self.look()
        self.assertIn("[languages]", report)
        self.assertNotIn("Files to create", report)
        self.assertIn("Makefile", self.look(languages = "python,makefile"))
        self.call("write", "--accept", "all")
        self.assertIn("Makefile", self.disk(".editorconfig").decode())


    def test_an_unknown_language_is_named(self) -> None:
        self.assertIn("unknown language", self.call(
            "look", "--set", "languages=klingon", code = 2
        ))


    def test_expected_windows_scripts(self) -> None:
        self.commit({"a.py" : b"a = 1\n"})
        self.look(windows = "yes")
        self.call("write", "--accept", "all")
        self.commit({"run.bat" : b"dir\n"})
        self.assertIn(b"eol=crlf", self.git("ls-files", "--eol", "run.bat"))


    def test_a_planned_language_from_gitignore(self) -> None:
        self.commit({
            "a.md" : b"# A\n", ".gitignore" : b"### Python ###\n*.pyc\n"
        })
        self.assertIn("[planned.python]", self.look())
        self.assertIn("Python", self.look(planned__python = "yes")
                      .splitlines()[0])


    def test_a_later_language_adds_only_its_block(self) -> None:
        self.commit({"a.py" : b"a = 1\n"})
        self.full()
        before = self.disk(".gitattributes").decode()
        old = b"all:\n\techo 1\n"
        self.commit({"Makefile" : old})
        self.full()
        after = self.disk(".gitattributes").decode()
        self.assertEqual(self.stored("Makefile"), old)
        gone = set(before.splitlines()) - set(after.splitlines())
        self.assertEqual(len(gone), 1, gone)
        self.assertIn("### Makefile ###", after)


    def test_the_width_of_the_project(self) -> None:
        code = b"function f() {\n    if (a) {\n        b();\n    }\n}\n"
        self.commit({
            f"{name}.js" : code * 3 for name in ("a", "b", "c")
        })
        self.assertIn("[width.js]", self.look())
        self.full(width__js = "4")
        text = self.disk(".editorconfig").decode()
        self.assertIn("indent_size = 4", text.split("# JS")[1])


if __name__ == "__main__":
    unittest.main()
