# -*- encoding: utf-8 -*-

"""
Tests of the commit hook: the question, the two setups, a file that
exists, and the code of the two hooks of this command, run as the
hook programs run it.
"""

import re
import shlex
import subprocess
import sys
import tempfile
import unittest

from pathlib import Path
from unittest import mock

from tests.base import ROOT, RepositoryTestCase

import hooks
import whitespace

from languages import Catalogue
from repository import Repository, SetupError


def code_blocks() -> list[tuple[bytes, bytes]]:
    """
    Give Markdown whose code blocks are easy to misread.

    :rtype:   list[tuple[bytes, bytes]]
    :returns: The old content, and what a repair makes of it.
    """

    block = b"```\na:\n\tb\n```\n"
    same  = [
        b"````markdown\n```make\na:\n\tb\n```\n\tc\n````\n",
        b"```npm install```\n\n" + block,
        b"````x```` and ```y\n\n" + block,
        b"  * ```make\n    a:\n    \tb\n    ```\n\n" + block,
        b"1. ~~~\n   a\n   ~~~\n\n" + block,
        b"> ```\n> a\n> ```\n\n" + block,
        b"~~~ a`b\n\tx\n```\n\ty\n~~~\n",
        b"```\n\tnever closed\n"
    ]
    return [(one, one) for one in same] + [
        (block + b"\n\tx\n", block + b"\n    x\n"),
        (b"\tx\n\n" + block, b"    x\n\n" + block),
        (b"* * *\n\tx\n", b"* * *\n    x\n")
    ]


class TestChoice(RepositoryTestCase):
    """
    The user decides, and the two files never exist together.
    """

    def setUp(self) -> None:
        super().setUp()
        self.commit({"a.py" : b"a = 1\n"})


    def test_no_answer_writes_nothing(self) -> None:
        self.assertIn("[hooks]", self.look(hooks = ""))
        self.call("write", "--accept", "all", code = 2)
        self.assertFalse((self.root / ".pre-commit-config.yaml").exists())


    def test_prek_needs_a_second_yes(self) -> None:
        report = self.look(hooks = "prek", secrets = "no")
        self.assertIn("[prek-confirmed]", report)
        self.assertNotIn(". prek.toml", report)
        self.look(prek_confirmed = "yes", hooks = "prek", secrets = "no")
        self.call("write", "--accept", "all")
        self.assertTrue((self.root / "prek.toml").exists())
        self.assertFalse((self.root / ".pre-commit-config.yaml").exists())


    def test_never_both_files(self) -> None:
        self.commit({"prek.toml" : b"[[repos]]\n"})
        report = self.look(hooks = "pre-commit", secrets = "no")
        self.assertNotIn(". .pre-commit-config.yaml", report)
        self.assertIn("none is written", " ".join(report.split()))


    def test_prek_settings_elsewhere(self) -> None:
        self.commit({"pyproject.toml" : b"[tool.prek]\n"})
        report = self.look(hooks = "pre-commit", secrets = "no")
        self.assertNotIn(". .pre-commit-config.yaml", report)


    def test_a_present_file_gets_the_missing_hooks(self) -> None:
        old = (
            "exclude: ^docs/\nrepos:\n- repo: https://example.org/x\n"
            "  rev: v1\n  hooks:\n  - id: trailing-whitespace\n"
        )
        self.commit({".pre-commit-config.yaml" : old})
        report = self.look(hooks = "pre-commit", secrets = "yes")
        self.assertIn("`exclude` for every hook", report)
        self.call("write", "--accept", "all")
        text = self.disk(".pre-commit-config.yaml").decode()
        self.assertTrue(text.startswith(old))
        self.assertEqual(text.count("id: trailing-whitespace"), 1)
        self.assertIn("\n- repo: https://github.com/gitleaks/", text)
        self.assertNotIn("Files to create", self.look(
            hooks = "pre-commit", secrets = "yes"
        ))


    def test_an_unsafe_layout_is_left_to_the_user(self) -> None:
        self.commit({".pre-commit-config.yaml" : b"repos: []\nci: {}\n"})
        report = self.look(hooks = "pre-commit", secrets = "no",
                           pre_commit_ci = "no")
        self.assertIn("Paste this", report)
        self.assertNotIn(". .pre-commit-config.yaml", report)


    def test_hooks_path_installs_nothing(self) -> None:
        self.look(hooks = "pre-commit", secrets = "no")
        self.call("write", "--accept", "all")
        self.git("config", "core.hooksPath", ".husky")
        self.assertIn("nothing was installed", self.call("install"))
        self.assertFalse((self.root / ".git/hooks/pre-commit").exists())


    def test_a_missing_program_is_named_with_its_own_command(self) -> None:
        find = Repository.find_program

        def only_git(this, name : str) -> str:
            """Find git, and no program that runs hooks."""
            if name != "git":
                raise SetupError(f"{name} was not found")
            return find(this, name)


        with mock.patch.object(Repository, "find_program", only_git):
            self.put({".pre-commit-config.yaml" : b"repos: []\n"})
            text = " ".join(self.call("install").split())
            for name in ("pipx install pre-commit", "uv tool install prek"):
                program = name.split()[-1]
                self.assertIn(
                    f"`{name}`, then `{program} install"
                    " --allow-missing-config`", text
                )

            # ! pre-commit cannot read this file
            (self.root / ".pre-commit-config.yaml").unlink()
            self.put({"prek.toml" : b"repos = []\n"})
            text = " ".join(self.call("install").split())
            self.assertIn("`prek install --allow-missing-config`", text)
            self.assertNotIn("pre-commit", text)


    def test_files_with_content_are_excluded(self) -> None:
        self.commit({
            "h.sh" : b"cat <<-E\n\tx\n\tE\n",
            "d.sql" : b"COPY t FROM stdin;\n1\tB\n\\.\n",
            "w.sql" : "SELECT 1;\n".encode("utf-16"),
            "s.py" : b's = """\n\tx\n"""\n', "vendor/v.py" : b"a = 1  \n"
        })
        self.full(hooks = "pre-commit", secrets = "yes", exact = "none")
        text  = self.disk(".pre-commit-config.yaml").decode()
        found = set(re.findall(r"exclude: ['\"](.*)['\"]", text))
        self.assertEqual(len(found), 1)
        for name in ("h.sh", "d.sql", "w.sql", "s.py", "vendor/v.py"):
            self.assertRegex(name, found.copy().pop())
        self.assertNotRegex("a.py", found.pop())

        # ! these two have to see every file
        self.assertIsNone(re.search(r"(?m)^exclude", text))
        block = text.split("id: gitleaks")[1].split("- repo")[0]
        self.assertNotIn("exclude", block)


    def test_notebooks_are_a_question(self) -> None:
        book = b'{"cells": [{"outputs": [{"a": 1}], "execution_count": 2}]}'
        self.commit({"n.ipynb" : book})
        self.assertIn("[notebooks]", self.look(
            hooks = "pre-commit", secrets = "no"
        ))
        self.full(hooks = "pre-commit", secrets = "no", notebooks = "yes",
                  keep_outputs = "docs/p.ipynb")
        text = self.disk(".pre-commit-config.yaml").decode()
        self.assertIn(r"exclude: '^(docs/p\.ipynb$)'", text)
        self.assertEqual(self.disk("n.ipynb"), book)


class TestHookCode(unittest.TestCase):
    """
    The code inside the hook file, started the way a hook program
    starts it: split like a shell line, with the files at the end.
    """

    def run_hook(self, name : str, files : dict[str, bytes]) -> tuple:
        """
        Run one hook on some files in a temporary folder.
        """

        catalogue = Catalogue(ROOT / "resources" / "languages")
        text = hooks.build(
            ROOT / "resources" / "hooks", "pre-commit",
            hooks.HookOptions(catalogue.languages)
        )
        block = text.split(f"- id: {name}\n")[1].split("entry: |\n")[1]
        entry = "\n".join(
            line[10:] for line in block.split("        files:")[0].split("\n")
        )
        command = shlex.split(entry)
        command[0] = sys.executable

        with tempfile.TemporaryDirectory() as folder:
            place = Path(folder)
            for path, content in files.items():
                (place / path).write_bytes(content)
            done = subprocess.run(
                [*command, *files], cwd = folder,
                stdout = subprocess.PIPE, stderr = subprocess.STDOUT
            )
            after = {
                path : (place / path).read_bytes() for path in files
            }
        return done.returncode, done.stdout.decode(), after


    def test_leading_tabs(self) -> None:
        code, output, after = self.run_hook("leading-tabs", {
            "a.py" : b"if 1:\n\ta = 1\n", "b.yaml" : b"a:\n\tb: 1\n",
            "c.md" : b"```\n\tx\n```\n\ty\n", "d.sql" : b"SELECT\t1\n",
            "e.sql" : b"\ta\0"
        })
        self.assertEqual(code, 1)
        self.assertEqual(after["a.py"], b"if 1:\n    a = 1\n")
        self.assertEqual(after["b.yaml"], b"a:\n  b: 1\n")
        self.assertEqual(after["c.md"], b"```\n\tx\n```\n    y\n")
        self.assertEqual(after["d.sql"], b"SELECT\t1\n")
        self.assertEqual(after["e.sql"], b"\ta\0")
        self.assertNotIn("d.sql", output)


    def test_code_blocks_stay_as_in_the_repair(self) -> None:
        catalogue = Catalogue(ROOT / "resources" / "languages")
        for idx, (old, new) in enumerate(code_blocks()):
            with self.subTest(number = idx):
                _, _, after = self.run_hook("leading-tabs", {"a.md" : old})
                self.assertEqual(after["a.md"], new)
                self.assertEqual(whitespace.repair_whitespace(
                    old, catalogue.get("markdown")
                ).content, new)


    def test_python_text(self) -> None:
        old = b's = """\n\tPRIVATE  \n"""\n'
        code, output, after = self.run_hook("python-text", {"a.py" : old})
        self.assertEqual((code, after["a.py"]), (1, old))
        self.assertIn("a.py", output)
        self.assertNotIn("PRIVATE", output)

        for fine in (b'def f():\n    """a  \n\tb"""\n', b"print 'x'  \n",
                     b"a = 1  \n"):
            with self.subTest(content = fine):
                self.assertEqual(
                    self.run_hook("python-text", {"a.py" : fine})[0], 0
                )


    def test_a_module_of_the_project_does_not_run(self) -> None:
        trap = b"raise SystemExit('TAKEN OVER')\n"
        for name in ("leading-tabs", "python-text"):
            _, output, _ = self.run_hook(name, {
                "re.py" : trap, "ast.py" : trap, "pathlib.py" : trap
            })
            self.assertNotIn("TAKEN OVER", output)


if __name__ == "__main__":
    unittest.main()
