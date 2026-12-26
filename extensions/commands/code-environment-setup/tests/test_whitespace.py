# -*- encoding: utf-8 -*-

"""
Tests of the guardrail: a repair changes the allowed whitespace and
nothing else, and text that only looks like whitespace stays.
"""

import ast
import unittest

from tests.base import ROOT

import whitespace

from languages import Catalogue


class TestGuardrail(unittest.TestCase):
    """
    :func:`whitespace.repair_whitespace`, in memory.
    """

    def setUp(self) -> None:
        self.catalogue = Catalogue(ROOT / "resources" / "languages")


    def fix(self, key : str, old : bytes, **options) -> whitespace.Repair:
        """
        Repair a text of one language.
        """

        return whitespace.repair_whitespace(
            old, self.catalogue.get(key), **options
        )


    def test_plain_repairs(self) -> None:
        cases = {
            "python" : (b"if 1:\n\tx = 1  \n\n\n", b"if 1:\n    x = 1\n"),
            "yaml" : (b"a:\n\n\n", b"a:\n"),
            "sql" : (b"\tSELECT 1\t-- n \n", b"    SELECT 1\t-- n\n"),
            "js" : (b"if (a) {\n\tb();\n}", b"if (a) {\n  b();\n}\n"),
            "text" : (b"\ta  \n", b"\ta\n"),
            "go" : (b"func f() {\n\treturn \n}\n",
                    b"func f() {\n\treturn\n}\n"),
            "data" : (b"a\tb\t\n", b"a\tb\t\n")
        }
        for key, (old, new) in cases.items():
            with self.subTest(language = key):
                self.assertEqual(self.fix(key, old).content, new)


    def test_an_empty_file_stays_empty(self) -> None:
        self.assertEqual(self.fix("python", b"").content, b"")


    def test_crlf_files_keep_crlf(self) -> None:
        result = self.fix("cmd", b"if 1 (\r\n\tdir\t\r\n)\r\n")
        self.assertEqual(result.content, b"if 1 (\r\n    dir\r\n)\r\n")


    def test_python_strings_stay(self) -> None:
        old = b'if 1:\n\ts = """a  \n\tb\t\n"""  \n'
        result = self.fix("python", old)
        self.assertEqual(
            result.content, b'if 1:\n    s = """a  \n\tb\t\n"""\n'
        )
        self.assertEqual({line for line, _ in result.left}, {2, 3})
        self.assertEqual(
            ast.dump(ast.parse(old)), ast.dump(ast.parse(result.content))
        )


    def test_text_over_several_lines_is_only_listed(self) -> None:
        cases = {
            "js" : b"const a = `x  \n\ty`;\n",
            "sql" : b"CREATE FUNCTION f() AS $$\n\tSELECT 1;  \n$$;\n",
            "shell" : b"cat <<E\nkeep  \nE\n",
            "yaml" : b"run: |\n  a  \n  b\n",
            "powershell" : b"$a = @'\nkeep  \n'@\n",
            "html" : b"<pre>\n\ta  \n</pre>\n",
            "cmd" : b"set A=keep  \n",
            "makefile" : b"A = keep  \n",
            "dbml" : b"Note: '''\n  a  \n'''\n"
        }
        for key, old in cases.items():
            with self.subTest(language = key):
                result = self.fix(key, old)
                self.assertEqual(result.content, old)
                self.assertTrue(result.left)


    def test_a_named_file_is_repaired(self) -> None:
        old = b"cat <<E\nx  \nE\n"
        self.assertEqual(
            self.fix("shell", old, forced = True).content, b"cat <<E\nx\nE\n"
        )


    def test_sql_string_over_two_lines(self) -> None:
        old = b"SELECT 'a  \nb';  \n"
        self.assertEqual(self.fix("sql", old).content, old)


    def test_markdown_code_blocks_stay(self) -> None:
        old = b"a  \nb\n\n```make\nall:\n\techo 1  \n```\n\n\tcode\n"
        result = self.fix("markdown", old)
        self.assertEqual(
            result.content,
            b"a\nb\n\n```make\nall:\n\techo 1  \n```\n\n    code\n"
        )
        self.assertEqual(result.breaks, [1])


    def test_files_that_do_not_parse_stay(self) -> None:
        for key, old in (("python", b"print 'x'  \n"),
                         ("json", b"{ // c  \n}\n")):
            with self.subTest(language = key):
                result = self.fix(key, old)
                self.assertEqual(result.content, old)
                self.assertTrue(result.left)


    def test_a_tab_that_changes_the_depth_is_refused(self) -> None:
        old = b"if 1:\n        a = 1\n\tb = 2\n"
        self.assertEqual(self.fix("python", old).content, old)


    def test_the_proof_refuses_other_changes(self) -> None:
        old = b"def f():\n    return x\n"
        for new in (
            b"def f():\n    returnx\n", b"def f():\n  return x\n",
            b"def f():\n    return  x\n", b"def f():\n\n    return x\n",
            b"return x\n"
        ):
            with self.subTest(new = new):
                self.assertFalse(whitespace.only_whitespace(old, new))
        self.assertTrue(whitespace.only_whitespace(
            b"\ta  \n\n\n", b"    a\n"
        ))


    def test_binary_content_is_never_touched(self) -> None:
        for old in (b"\tx\0  \n", "\ta  \n".encode("utf-16")):
            self.assertEqual(self.fix("sql", old).content, old)


if __name__ == "__main__":
    unittest.main()
