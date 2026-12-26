# -*- encoding: utf-8 -*-

"""
Tests with the real programs. They download hooks and need a
connection, so they are opt-in:

.. code-block:: shell

    $ CODE_ENVIRONMENT_RUN_LIVE=1 python -m unittest tests.test_live

They need ``pre-commit``, ``prek``, ``pip-audit``, ``uv``, ``mypy``,
and ``npm``. A test whose program is missing is skipped. Set
``PRE_COMMIT_HOME`` and ``PREK_HOME`` to keep the downloaded hooks
between two runs.
"""

import os
import re
import shutil
import subprocess
import sys
import tempfile
import unittest

from pathlib import Path

from tests.base import RepositoryTestCase

import gitignore


@unittest.skipUnless(
    os.environ.get("CODE_ENVIRONMENT_RUN_LIVE") == "1", "opt-in"
)
class LiveTestCase(RepositoryTestCase):
    """
    A repository on GitHub, by its remote only, and the programs.
    """

    def setUp(self) -> None:
        super().setUp()
        for name in ("PRE_COMMIT_HOME", "PREK_HOME"):
            if name not in os.environ:
                folder = Path(tempfile.gettempdir()) / f"live-{name}"
                os.environ[name] = str(folder)
        os.environ["GOFLAGS"] = "-modcacherw"
        self.git("remote", "add", "origin", "https://github.com/a/b.git")


    def need(self, *programs : str) -> None:
        """Skip the test when a program is missing."""
        for one in programs:
            if shutil.which(one) is None:
                self.skipTest(f"{one} is not installed")


    def start(self, *command : str, **settings : str) -> tuple:
        """Run a program in the repository, with one output."""
        done = subprocess.run(
            command, cwd = self.root, stdout = subprocess.PIPE,
            stderr = subprocess.STDOUT, env = {**os.environ, **settings}
        )
        return done.returncode, done.stdout.decode("utf-8", "replace")


    def step(self, workflow : str, name : str) -> str:
        """Read the script of one step of a generated workflow."""
        text  = self.disk(f".github/workflows/{workflow}").decode()
        block = text.split(f"- name: {name}\n")[1].split("run: |\n")[1]
        lines = []
        for line in block.split("\n"):
            if line.strip() and not line.startswith(" " * 10):
                break
            lines.append(line[10:])
        return "\n".join(lines)


    def setup_hooks(self, setup : str = "pre-commit", **more : str) -> None:
        """Do the whole run and install the hook."""
        self.need(setup)
        self.full(**{
            "hooks" : setup, "prek_confirmed" : "yes", "secrets" : "no",
            "exact" : "none", **more
        })
        self.assertIn("installed", self.call("install"))


    def try_commit(self, *files : str) -> tuple:
        """Stage files and commit them with the hook."""
        self.git("add", "-f", "--", *files)
        return self.start("git", "commit", "-qm", "try")


class TestBothPrograms(LiveTestCase):
    """
    The two setups with the programs that run them.
    """

    def test_the_default_file_with_each_program(self) -> None:
        self.need("prek")
        self.commit({"a.sql" : b"SELECT 1;\n", "run.bat" : b"dir\r\n",
                     "a.md" : b"# A\n"})
        self.setup_hooks()
        code_block = b"````md\n```make\na:\n\tb\n```\n\tc\n````\n"
        bad = {
            "b.sql" : b"SELECT\n\t1  \n;", "c.md" : code_block + b"\tx\n",
            "d.bat" : b"\tdir\r\n"
        }
        results = []
        for program in ("pre-commit", "prek"):
            self.put(bad)
            self.git("add", "-f", *bad)
            code, _ = self.start(program, "run")
            self.assertEqual(code, 1)
            results.append({name : self.disk(name) for name in bad})
        self.assertEqual(results[0], results[1])
        self.assertEqual(results[0], {
            "b.sql" : b"SELECT\n    1\n;\n",
            "c.md" : code_block + b"    x\n", "d.bat" : b"    dir\r\n"
        })

        self.assertEqual(self.try_commit(*bad)[0], 0)
        self.assertEqual(self.stored("b.sql"), b"SELECT\n    1\n;\n")


    def test_prek_repairs_in_the_same_commit(self) -> None:
        self.commit({"a.sql" : b"SELECT 1;\n", "Makefile" : b"a:\n\tb\n"})
        self.setup_hooks("prek")
        self.put({"b.sql" : b"SELECT\n\t1  \n;",
                  "Makefile" : b"a:\n\tb  \n"})
        code, output = self.try_commit("b.sql", "Makefile")
        self.assertEqual(code, 0, output)
        self.assertEqual(self.stored("b.sql"), b"SELECT\n    1\n;\n")
        self.assertEqual(self.stored("Makefile"), b"a:\n\tb\n")


    def test_a_partly_staged_file(self) -> None:
        old = b"".join(b"a%d = 1\n" % one for one in range(30))
        for setup in ("prek", "pre-commit"):
            with self.subTest(setup = setup):
                self.commit({"a.py" : old})
                for name in ("prek.toml", ".pre-commit-config.yaml"):
                    if (self.root / name).exists():
                        self.git("rm", "-qf", name)
                        self.git("commit", "--no-verify", "-qm", "x")
                self.setup_hooks(setup)
                self.put({"a.py" : b"first = 1  \n" + old})
                self.git("add", "a.py")
                self.put({"a.py" : b"first = 1  \n" + old + b"last = 1\n"})
                self.start("git", "commit", "-qm", "try")
                self.assertNotIn(b"last", self.stored("a.py"))
                self.assertIn(b"last", self.disk("a.py"))


    def test_text_that_a_program_uses(self) -> None:
        self.commit({"a.py" : b"a = 1\n"})
        self.setup_hooks()
        text = b's = """\n\tx\n"""\n'
        self.put({"b.py" : text})
        code, output = self.try_commit("b.py")
        self.assertEqual((code, self.disk("b.py")), (1, text))
        self.assertIn("python-text", output)


    def test_utf_16_and_copy_data_stay_as_they_are(self) -> None:
        self.commit({"a.sql" : b"SELECT 1;\n"})
        self.setup_hooks()
        for name, content in {
            "w.sql" : "SELECT 1;  \r\n".encode("utf-16"),
            "c.sql" : b"COPY t FROM stdin;\n\tB  \n\\.\n"
        }.items():
            self.put({name : content})
            code, _ = self.try_commit(name)
            self.assertEqual((code, self.disk(name)), (1, content))
            self.git("rm", "-qf", "--cached", name)


    def test_notebooks(self) -> None:
        book = (
            b'{"cells": [{"cell_type": "code", "execution_count": 1,'
            b' "metadata": {}, "outputs": [{"name": "stdout", "output_type":'
            b' "stream", "text": ["OUT"]}], "source": ["1"]}],'
            b' "metadata": {}, "nbformat": 4, "nbformat_minor": 4}\n'
        )
        self.commit({"docs/p.ipynb" : book, "n.ipynb" : book,
                     "a.py" : b"a = 1\n"})
        self.setup_hooks(notebooks = "yes", keep_outputs = "docs/p.ipynb")
        self.start("pre-commit", "run", "--all-files")
        self.assertNotIn(b"OUT", self.disk("n.ipynb"))
        self.assertEqual(self.disk("docs/p.ipynb"), book)


class TestSecrets(LiveTestCase):
    """
    gitleaks sees every file, whatever the other hooks leave alone.
    """

    def test_a_secret_is_found_anywhere(self) -> None:
        self.commit({"a.js" : b"a();\n", "vendor/a.js" : b"a();\n",
                     ".gitattributes" : b"*.map linguist-generated\n"})
        self.setup_hooks(secrets = "yes")

        # ? put together here, so that no scanner stops at this file
        key = "ghp" + "_" + "x7Kq2Lm9Zt4Vb8Nc1Rf6Wd3Hs5Jg0PyAeUo7"
        for name in ("a.map", "n.ipynb", "vendor/b.js", "s.snap"):
            self.put({name : f'{{"k": "{key}"}}\n'})
            code, output = self.try_commit(name)
            with self.subTest(file = name):
                self.assertEqual(code, 1, output)
                self.assertIn("gitleaks", output)
                self.assertNotIn(key, output)
            self.git("rm", "-qf", name)


class TestLinters(LiveTestCase):
    """
    Each linter accepts a clean sample in the style of this library
    and finds one mistake.
    """

    def test_every_linter_in_the_hook(self) -> None:
        self.need("npm", "mypy")
        self.commit({
            "tool/__init__.py" : b'"""\nTool.\n"""\n',
            "tool/a.py" : b"def one(value : int = 1) -> int:\n"
            b"    return value\n",
            "a.sql" : b"SELECT\n    id\n    , name AS label\nFROM dbo.item;\n",
            "a.js" : b"export const one = 1;\n",
            "a.css" : b"a {\n  color: red;\n}\n",
            "a.sh" : b'#!/bin/sh\necho "$1"\n',
            "a.md" : b"<div align = \"center\">\n\n# A\n\n</div>\n\n"
            b"  * One\n",
            "pyproject.toml" : b'[project]\nrequires-python = ">=3.12"\n',
            "package.json" : b'{\n  "private": true\n}\n',
            ".gitignore" : b"node_modules/\npackage-lock.json\n"
        })
        self.start("npm", "install", "--no-save", "--silent", "prettier@3.10.3")
        self.setup_hooks(
            skip = "x", hook__all = "yes", sql = "tsql",
            python_version = "3.12", node = "24"
        )
        code, output = self.start("pre-commit", "run", "--all-files")
        self.assertEqual(code, 0, output)

        self.put({
            "tool/b.py" : b"import os\nx : int = 'a'\n",
            "b.sql" : b"select id from dbo.item;\n",
            "b.js" : b"if (one == NaN) { two( ) }\n",
            "b.sh" : b"#!/bin/sh\necho $1\n", "b.md" : b"# A\n\n### B\n",
            "b.yaml" : b"a: 1\na: 2\n", ".github/workflows/b.yml" :
            b"on: issues\njobs:\n  a:\n    runs-on: ubuntu-latest\n"
            b"    steps:\n"
            b"      - run: echo ${{ github.event.issue.title }}\n"
        })
        self.git("add", ".")
        _, output = self.start("pre-commit", "run", "--all-files")
        failed = set(re.findall(r"- hook id: (\S+)", output))
        for one in ("flake8", "mypy", "sqlfluff-lint", "prettier",
                    "oxlint", "shellcheck", "markdownlint-cli2",
                    "yamllint", "zizmor"):
            with self.subTest(linter = one):
                self.assertIn(one, failed)


    def test_each_database(self) -> None:
        samples = {
            "tsql" : b"SELECT TOP 5\n    id\n    , name AS label\n"
            b"FROM dbo.item\nWHERE label IS NOT NULL;\nGO\n",
            "postgres" : b"CREATE TABLE IF NOT EXISTS public.item (\n"
            b"    id BIGINT GENERATED ALWAYS AS IDENTITY\n"
            b"    , name TEXT NOT NULL\n);\n",
            "mysql" : b"SELECT\n    id\n    , `name` AS label\nFROM item\n"
            b"LIMIT 5;\n"
        }
        for database, good in samples.items():
            with self.subTest(database = database):
                self.commit({"a.sql" : good})
                if (self.root / ".sqlfluff").exists():
                    self.git("rm", "-q", ".sqlfluff")
                    self.git("commit", "--no-verify", "-qm", "x")
                self.setup_hooks(sql = database, hook__sqlfluff = "yes")
                run = ("pre-commit", "run", "sqlfluff-lint", "--files")
                code, output = self.start(*run, "a.sql")
                self.assertEqual(code, 0, output)
                self.put({"b.sql" : b"select id from item;\n"})
                self.assertEqual(self.start(*run, "b.sql")[0], 1)


class TestWorkflows(LiveTestCase):
    """
    The scripts inside the generated workflows.
    """

    def test_endings_after_a_declined_repair(self) -> None:
        self.commit({"old.py" : b"a = 1\r\n"})
        self.look(hooks = "pre-commit", secrets = "no", repair = "no")
        self.call("write", "--accept", "all")
        head = self.git("rev-parse", "HEAD").decode().strip()
        self.git("update-ref", "refs/remotes/origin/main", head)
        script = self.step("code-environment.yml",
                           "Line endings of new files")

        def check(before : str) -> int:
            """Run the step as GitHub would, and undo its changes."""
            code, _ = self.start(
                "bash", "-e", "-c", script, BEFORE = before,
                DEFAULT = "main", RUNNER_TEMP = str(self.home),
                GITHUB_ENV = str(self.home / "env")
            )
            self.git("reset", "-q", "--hard")
            return code


        self.git("config", "core.autocrlf", "false")
        self.commit({"old.py" : b"a = 2\r\n"})
        self.assertEqual(check(head), 0)

        blob = self.git("hash-object", "-w", "--stdin", "--no-filters",
                        data = b"b = 1\r\n").decode().strip()
        self.git("update-index", "--add", "--cacheinfo",
                 f"100644,{blob},new.py")
        self.git("commit", "-qm", "web upload", "--no-verify")
        self.git("reset", "-q", "--hard")
        self.assertEqual(check(head), 1)
        self.assertEqual(check("0" * 40), 1)


    def test_the_first_push_finds_a_secret(self) -> None:
        self.need("gitleaks")
        self.commit({"a.py" : b"a = 1\n"})
        self.setup_hooks(secrets = "yes")
        key = "ghp" + "_" + "x7Kq2Lm9Zt4Vb8Nc1Rf6Wd3Hs5Jg0PyAeUo7"
        self.put({"b.py" : f'k = "{key}"\n'})
        self.git("add", ".")
        self.git("commit", "-qm", "x", "--no-verify")
        script = self.step("code-environment.yml", "Secrets")
        script = script[script.index("range=HEAD"):].replace(
            '"$RUNNER_TEMP/gitleaks"', "gitleaks"
        )
        code, output = self.start(
            "bash", "-e", "-c", script, BEFORE = "0" * 40
        )
        self.assertEqual(code, 1, output)
        self.assertNotIn(key, output)


    def test_the_audit_finds_a_known_hole(self) -> None:
        self.need("pip-audit", "uv", "npm")
        self.commit({
            "a/pyproject.toml" : b'[project]\nname = "a"\nversion = "1"\n'
            b'requires-python = ">=3.12"\ndependencies = ["jinja2==3.1.2"]\n',
            "b/requirements.txt" : b"jinja2==3.1.2\n",
            "c/package.json" : b'{"dependencies": {"minimist": "0.0.8"}}\n'
        })
        self.start("uv", "lock", "--project", "a")
        self.start("npm", "install", "--package-lock-only", "--prefix", "c")
        self.git("add", ".")
        self.git("commit", "-qm", "locks")
        self.look()
        self.call("write", "--accept", "all")
        for name in ("Python libraries", "npm libraries"):
            script = self.step("dependency-audit.yml", name)
            script = re.sub(r"(?m)^python -m pip install.*\n", "", script)
            for push, wanted in (("false", 1), ("true", 0)):
                code, output = self.start(
                    "bash", "-e", "-c", script, REPORT_ONLY = push,
                    RUNNER_TEMP = str(self.home)
                )
                with self.subTest(step = name, push = push):
                    self.assertEqual(code, wanted, output)
                    self.assertRegex(output, "(?i)jinja2|minimist")
            if "Python" in name:
                found = re.findall(r"Found \d+ known", output)
                self.assertEqual(len(found), 2, output)


class TestGenerator(LiveTestCase):
    """
    The generator of ``.gitignore`` still answers in the known form.
    """

    def test_the_answer(self) -> None:
        text = gitignore.fetch(["macos", "python", "node", "dotenv"])
        self.assertTrue(text)
        fixed = gitignore.repair_icon(text)
        self.assertIn("\nIcon[[:cntrl:]]\n", fixed)
        self.assertNotIn("\r", fixed)
        self.assertGreaterEqual(len(gitignore.sections(fixed)), 4)


    def test_only_uncovered_secrets_are_added(self) -> None:
        self.commit({"a.py" : b"a = 1\n", "b.js" : b"b();\n"})
        self.look(gitignore = "yes")
        self.call("write", "--accept", "all")
        lines = self.disk(".gitignore").decode().split("\n")
        block = lines[lines.index("### Secrets ###"):]
        self.assertNotIn(".env", block)
        self.assertIn("*.pem", block)
        for name, hidden in {
            ".env" : 0, ".env.production" : 0, "a.key" : 0,
            ".env.example" : 1
        }.items():
            with self.subTest(file = name):
                self.assertEqual(self.start(
                    "git", "check-ignore", "-q", name
                )[0], hidden)


if __name__ == "__main__":
    sys.exit(unittest.main())
