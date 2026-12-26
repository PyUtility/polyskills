# -*- encoding: utf-8 -*-

"""
Tests of the files that the command offers beside its own rules. The
request to the generator of ``.gitignore`` is replaced by a fixed
answer, so nothing here needs a connection.
"""

import json
import subprocess
import unittest

from unittest import mock

from tests.base import RepositoryTestCase

import dotenv
import gitignore


class TestGitignore(RepositoryTestCase):
    """
    Templates of the generator, a block for secrets, and the rules
    of the user.
    """

    def setUp(self) -> None:
        super().setUp()
        home = "https://www.toptal.com/developers/gitignore/api/python,macos"
        self.answer = (
            f"# Created by {home}\n# Edit at https://x\n\n### macOS ###\n"
            "# Icon must end with two \\r\nIcon\r\r\n.DS_Store\n\n"
            "### Python ###\n__pycache__/\nlib/\n!keep.me\n\n"
            f"# End of {home}\n"
        )
        patch = mock.patch.object(
            gitignore, "fetch", side_effect = lambda _ : self.answer
        )
        self.fetch = patch.start()
        self.addCleanup(patch.stop)


    def test_a_new_file(self) -> None:
        self.commit({"a.py" : b"a = 1\n"})
        self.assertIn("[gitignore]", self.look(gitignore = ""))
        self.fetch.assert_not_called()
        self.assertIn("un-ignores again: !keep.me",
                      self.look(gitignore = "yes"))
        self.assertEqual(
            self.fetch.call_args.args[0],
            ["windows", "macos", "linux", "dotenv", "python"]
        )
        self.call("write", "--accept", "all")
        text = self.disk(".gitignore").decode()
        self.assertIn("\nIcon[[:cntrl:]]\n", text)
        self.assertNotIn("\r", text)
        self.assertIn("\n.env.*\n", text)
        for name, hidden in {
            ".env.production" : True, "server.pem" : True,
            ".env.example" : False, "Icon" : False, "Icon\r" : True
        }.items():
            done = subprocess.run(
                ["git", "check-ignore", "-q", "--", name], cwd = self.root
            )
            with self.subTest(file = name):
                self.assertEqual(done.returncode, 0 if hidden else 1)


    def test_a_present_file_keeps_its_rules(self) -> None:
        self.commit({
            "a.py" : b"a = 1\n",
            ".gitignore" : b"### Python ###\nmine/\n\n# own\nIcon\nout/\n"
        })
        report = self.look(gitignore = "yes")
        self.assertIn("changes the line `Icon`", report)
        self.call("write", "--accept", "all")
        text = self.disk(".gitignore").decode()
        self.assertEqual(text.count("### Python ###"), 1)
        self.assertNotIn("__pycache__", text)
        self.assertTrue(text.endswith(
            "### Python ###\nmine/\n\n# own\nIcon[[:cntrl:]]\nout/\n"
        ))
        self.assertNotIn(". .gitignore", self.look(gitignore = "yes"))


    def test_a_secret_is_covered_once(self) -> None:
        self.answer = self.answer.replace(
            "### Python ###\n", "### dotenv ###\n.env\n.env.*\n*.pem\n\n"
            "### Python ###\n"
        )
        self.commit({"a.py" : b"a = 1\n", ".gitignore" : b"*.key\nid_*\n"})
        self.look(gitignore = "yes")
        self.call("write", "--accept", "all")
        text  = self.disk(".gitignore").decode()
        lines = text.split("\n")
        for rule in (".env", ".env.*", "*.pem", "*.key"):
            self.assertEqual(lines.count(rule), 1, rule)
        for rule in ("id_rsa*", "id_ed25519*"):
            self.assertNotIn(rule, lines)
        for rule in ("*.p12", "*.pfx", "!.env.example"):
            self.assertIn(rule, lines)
        self.assertLess(lines.index(".env.*"), lines.index("!.env.example"))
        self.assertTrue(text.endswith("\n*.key\nid_*\n"))
        self.assertNotIn(". .gitignore", self.look(gitignore = "yes"))


    def test_secrets_without_the_generator(self) -> None:
        self.commit({"a.py" : b"a = 1\n"})
        self.look(gitignore = "no")
        self.call("write", "--accept", "all")
        text = self.disk(".gitignore").decode()
        self.assertTrue(text.startswith("### Secrets ###\n"))
        self.assertIn("\n.env\n.env.*\n!.env.example\n", text)
        self.assertNotIn("never reaches a project", text)


    def test_a_rule_that_hides_a_source_folder(self) -> None:
        self.commit({"lib/a.py" : b"a = 1\n"})
        self.assertIn("[ignore.lib/]", self.look(gitignore = "yes"))
        self.assertNotIn("Open questions", self.call(
            "look", "--set", "ignore.lib/=drop"
        ))
        self.call("write", "--accept", "all")
        self.assertNotIn("\nlib/\n", self.disk(".gitignore").decode())


    def test_an_answer_that_is_not_a_template(self) -> None:
        good = self.answer
        self.assertTrue(gitignore.valid(good))
        for bad in (good[:-40], "<html>" + good, "", "#!! ERROR: x\n"):
            self.assertFalse(gitignore.valid(bad))
        self.assertFalse(gitignore.valid(good, "text/html"))

        self.commit({"a.py" : b"a = 1\n"})
        self.answer = ""
        self.assertIn("could not be fetched", self.look(gitignore = "yes"))


class TestEnvironmentVariables(RepositoryTestCase):
    """
    ``.env.example`` holds names and nothing else.
    """

    def test_the_strict_reader(self) -> None:
        cases = [
            ("A=1\nexport B = 2\n# C=3\n\nD=\n", ["A", "B", "D"]),
            ("K='-----BEGIN\nX=1\n-----END'\nL=2\n", ["K", "L"]),
            ('K="a\\"\nX=1\n"\nL=2\n', ["K", "L"]),
            ("K='open\nX=1\n", []), ("A=1\nMIIEvQ/x+==\n", []),
            ("\ufeffA=1\r\nB=2\r\n", ["A", "B"])
        ]
        for text, names in cases:
            with self.subTest(text = text):
                self.assertEqual(dotenv.read_names(text), names)


    def test_names_from_the_code(self) -> None:
        self.commit({
            "a.py" : b"import os\nos.getenv('A_KEY', 'x')\n"
            b"os.environ['B_KEY']\nos.environ.get('PATH')\n",
            "b.js" : b"const a = process.env.C_KEY;\n",
            "tests/test_a.py" : b"import os\nos.getenv('T_KEY')\n"
        })
        self.full()
        text = self.disk(".env.example").decode()
        self.assertTrue(text.endswith("A_KEY=\nB_KEY=\nC_KEY=\n"))

        self.commit({".env.example" : b"# own\nA_KEY=here\n"})
        self.full()
        self.assertEqual(self.disk(".env.example"),
                         b"# own\nA_KEY=here\nB_KEY=\nC_KEY=\n")


class TestGithub(RepositoryTestCase):
    """
    Dependabot, the check, and the audit, only on GitHub.
    """

    def github(self) -> None:
        """Give the repository a remote on GitHub."""
        self.git("remote", "add", "origin", "git@github.com:some/tool.git")


    def test_another_host_gets_no_workflow(self) -> None:
        self.git("remote", "add", "origin", "https://gitlab.com/a/b.git")
        self.commit({"requirements.txt" : b"x==1\n", "a.py" : b"a = 1\n"})
        report = self.look(hooks = "pre-commit", secrets = "no")
        self.assertNotIn(". .github", report)
        self.assertIn("--renormalize", report)
        self.assertIn("Renovate", report)


    def test_dependabot_entries(self) -> None:
        self.github()
        self.commit({
            "Dockerfile" : b"FROM python:3.13-slim\n", "uv.lock" : b"",
            "pyproject.toml" : b"[project]\n", "compose.yaml" : b"a: 1\n",
            "web/package.json" : b"{}\n",
            **{f"packages/{one}/requirements.txt" : b"x==1\n"
               for one in "abc"}
        })
        self.look(hooks = "pre-commit", secrets = "no")
        self.call("write", "--accept", "all")
        text = self.disk(".github/dependabot.yml").decode()
        for part in ('"docker"', '"docker-compose"', '"github-actions"',
                     '"uv"', '"npm"', '"pre-commit"', '- "/packages/*"',
                     'directory: "/web"', '"dependencies/ghactions"',
                     'dependency-name: "python"', "for tool"):
            with self.subTest(part = part):
                self.assertIn(part, text)
        self.assertNotIn('ecosystem: "pip"', text)
        self.assertEqual(text.count("default-days: 7"), 6)
        self.assertEqual(text.count('- "bot/dependabot"'), 6)


    def test_dependabot_gets_only_missing_entries(self) -> None:
        self.github()
        old = (
            "version: 2\nupdates:\n  - package-ecosystem: pip\n"
            "    directory: /\n    schedule: {interval: daily}\n"
        )
        self.commit({".github/dependabot.yml" : old,
                     "requirements.txt" : b"x==1\n"})
        self.look(hooks = "pre-commit", secrets = "no")
        self.call("write", "--accept", "all")
        text = self.disk(".github/dependabot.yml").decode()
        self.assertTrue(text.startswith(old))
        self.assertNotIn('ecosystem: "pip"', text)
        self.assertIn('ecosystem: "github-actions"', text)
        self.assertNotIn("dependabot.yml (", self.look(
            hooks = "pre-commit", secrets = "no"
        ))


    def test_prek_and_renovate(self) -> None:
        self.github()
        self.commit({"requirements.txt" : b"x==1\n"})
        self.look(hooks = "prek", prek_confirmed = "yes", secrets = "no")
        self.call("write", "--accept", "all")
        self.assertNotIn('"pre-commit"',
                         self.disk(".github/dependabot.yml").decode())
        self.git("rm", "-q", ".github/dependabot.yml")
        self.git("commit", "-qm", "x")
        self.commit({"renovate.json" : b"{}\n"})
        self.assertNotIn("dependabot.yml (", self.look())


    def test_the_check_names_only_what_it_does(self) -> None:
        self.github()
        self.commit({"a.py" : b"a = 1\n"})
        cases = (
            ("yes", "no", "wrong endings, whitespace, and secrets from"),
            ("no", "no", "wrong endings and whitespace from"),
            ("yes", "yes", "wrong endings and secrets from"),
            ("no", "yes", "catches wrong endings from")
        )
        for secrets, hosted, expected in cases:
            with self.subTest(secrets = secrets, hosted = hosted):
                report = self.look(hooks = "pre-commit", secrets = secrets,
                                   pre_commit_ci = hosted)
                self.assertIn(expected, " ".join(report.split()))


    def test_the_check(self) -> None:
        self.github()
        self.commit({"a.py" : b"a = 1\r\n"})
        path = ".github/workflows/code-environment.yml"
        self.look(hooks = "pre-commit", secrets = "yes", repair = "no")
        self.call("write", "--accept", "all")
        text = self.disk(path).decode()
        self.assertIn("--diff-filter=A", text)
        self.assertIn("gitleaks", text)
        self.assertIn("SKIP: gitleaks", text)
        self.look(repair = "yes", hooks = "pre-commit", secrets = "no",
                  pre_commit_ci = "yes")
        self.call("write", "--accept", "all")
        text = self.disk(path).decode()
        self.assertIn("--renormalize", text)
        self.assertNotIn("gitleaks", text)
        self.assertNotIn("pre-commit run", text)


    def test_the_audit(self) -> None:
        self.github()
        self.commit({
            "a/uv.lock" : b"", "a/pyproject.toml" : b"[project]\n",
            "b c/requirements.txt" : b"x==1\n", "package.json" : b"{}\n",
            "package-lock.json" : b"{}\n"
        })
        self.look()
        self.call("write", "--accept", "all")
        path = ".github/workflows/dependency-audit.yml"
        text = self.disk(path).decode()
        for part in ("uv export --project a --frozen",
                     "pip-audit -r './b c/requirements.txt'",
                     "npm audit --package-lock-only --prefix ."):
            self.assertIn(part, text)

        self.git("rm", "-q", path)
        self.git("commit", "-qm", "x")
        self.commit({".github/workflows/x.yml" : b"# pip-audit\n"})
        self.assertNotIn("dependency-audit.yml (", self.look())


class TestLinters(RepositoryTestCase):
    """
    One configuration per language in use, never a second one.
    """

    def test_python(self) -> None:
        self.commit({
            "tool/__init__.py" : b"", "tool/a.py" : b"import pydantic\n",
            "vendor/b.py" : b"b = 1\n", "pyproject.toml" :
            b'[project]\nrequires-python = ">=3.12"\n'
        })
        self.look(skip = ".python-version", exact = "none")
        self.call("write", "--accept", "all")
        flake, mypy = (
            self.disk(name).decode() for name in (".flake8", "mypy.ini")
        )
        self.assertIn("tool/__init__.py", flake)
        self.assertIn("vendor/", flake)
        self.assertIn("python_version = 3.12", mypy)
        self.assertIn("pydantic.mypy", mypy)
        self.assertNotIn("asyncpg", mypy)
        self.assertNotRegex(flake + mypy, r"<[a-z.-]+>")


    def test_python_is_configured_elsewhere(self) -> None:
        self.commit({
            "tool/__init__.py" : b"", "setup.cfg" : b"[flake8]\n",
            "pyproject.toml" : b"[tool.mypy]\n"
        })
        report = self.look(skip = ".python-version", python = "3.12")
        self.assertNotIn(". .flake8 (", report)
        self.assertNotIn(". mypy.ini (", report)
        self.assertIn("setup.cfg configures flake8", report)

        self.commit({"pyproject.toml" : b"[tool.ruff]\n"})
        self.assertIn("[python-linters]", self.look(skip = "x"))


    def test_the_width_reaches_flake8(self) -> None:
        code = b"if a:\n  if b:\n    c()\n" * 3
        self.commit({"tool/__init__.py" : b"", "tool/a.py" : code,
                     "tool/b.py" : code})
        self.look(skip = ".python-version", python = "3.12",
                  width__python = "2")
        self.call("write", "--accept", "all")
        self.assertIn("indent-size = 2", self.disk(".flake8").decode())


    def test_sql_asks_for_the_database(self) -> None:
        self.commit({"a.sql" : b"SELECT 1;\n"})
        self.assertIn("[sql]", self.look(sql = ""))
        self.look(sql = "tsql")
        self.call("write", "--accept", "all")
        self.assertIn("dialect = tsql", self.disk(".sqlfluff").decode())


    def test_a_present_linter_stays_alone(self) -> None:
        self.commit({
            "a.js" : b"a();\n", "biome.json" : b"{}\n",
            "package.json" : b'{"devDependencies": {"biome": "2"}}\n',
            ".markdownlint.json" : b"{}\n", "b.md" : b"# B\n"
        })
        report = self.look()
        for name in (".prettierrc.json", ".oxlintrc.json",
                     ".markdownlint-cli2.yaml"):
            self.assertNotIn(name, report)


    def test_a_linter_in_the_hook_is_a_question_each(self) -> None:
        self.commit({"a.sh" : b"echo 1\n", "b.md" : b"# B\n"})
        report = self.look(hooks = "pre-commit", secrets = "no",
                           hook__all = "")
        for name in ("shellcheck", "markdownlint", "yamllint"):
            self.assertIn(f"[hook.{name}]", report)
        self.call("look", "--set", "hook.shellcheck=yes", "--set",
                  "hook.markdownlint=no", "--set", "hook.yamllint=no")
        self.call("write", "--accept", "all")
        text = self.disk(".pre-commit-config.yaml").decode()
        self.assertIn("id: shellcheck", text)
        self.assertNotIn("markdownlint", text)


class TestVersionsAndEditors(RepositoryTestCase):
    """
    Version files, the package manager, and editor extensions.
    """

    def test_version_files(self) -> None:
        self.commit({
            "a.py" : b"a = 1\n", "requirements.txt" : b"x==1\n",
            "package.json" : b'{\n  "engines": {"node": ">=22"}\n}\n',
            "yarn.lock" : b"", "Dockerfile" : b"FROM x\nRUN git describe\n"
        })
        report = self.look(skip = ".flake8,mypy.ini")
        for key in ("python-version", "node", "package-manager",
                    "docker-git"):
            self.assertIn(f"[{key}]", report)
        self.assertIn("suggested: 22", report)
        self.look(
            skip = ".flake8,mypy.ini", python_version = "3.13",
            node = "24", package_manager = "4.9.1", docker_git = "no"
        )
        self.call("write", "--accept", "all")
        self.assertEqual(self.disk(".python-version"), b"3.13\n")
        self.assertEqual(self.disk(".nvmrc"), b"24\n")
        package = json.loads(self.disk("package.json"))
        self.assertEqual(package["packageManager"], "yarn@4.9.1")
        self.assertEqual(package["engines"], {"node" : ">=22"})
        ignored = self.disk(".dockerignore").decode().splitlines()
        self.assertNotIn(".git", ignored)
        self.assertIn(".env", ignored)


    def test_versions_set_elsewhere(self) -> None:
        self.commit({
            "a.py" : b"a = 1\n", "requirements.txt" : b"x==1\n",
            "package.json" : b"{}\n",
            "mise.toml" : b'[tools]\npython = "3.13"\nnode = "24"\n'
        })
        report = self.look(skip = ".flake8,mypy.ini")
        self.assertNotIn("[python-version]", report)
        self.assertNotIn("[node]", report)


    def test_extensions(self) -> None:
        old = '{\n  "recommendations": [\n    "a.b"\n  ]\n}\n'
        self.commit({"a.py" : b"a = 1\n", ".vscode/extensions.json" : old,
                     ".gitignore" : b".vscode/\n"})
        self.assertIn("`!.vscode/extensions.json`", " ".join(
            self.look().split()
        ))
        self.call("write", "--accept", "all")
        found = json.loads(self.disk(".vscode/extensions.json"))
        self.assertEqual(found["recommendations"][0], "a.b")
        self.assertIn("EditorConfig.EditorConfig", found["recommendations"])
        self.assertIn("ms-python.python", found["recommendations"])


class TestExtras(RepositoryTestCase):
    """
    What appears only when the user names it with ``with=``.
    """

    def test_never_on_their_own(self) -> None:
        self.git("remote", "add", "origin", "https://github.com/a/b")
        self.commit({"a.py" : b"a = 1\n"})
        report = self.look()
        for word in ("devcontainer", "compose", ".claude"):
            self.assertNotIn(word, report)


    def test_every_extra(self) -> None:
        old = {"model" : "x", "permissions" : {"deny" : ["Read(a)"]}}
        self.commit({
            "a.py" : b"a = 1\n",
            ".claude/settings.json" : json.dumps(old, indent = 2) + "\n"
        })
        report = self.look(
            **{"with" : "devcontainer,database,claude-secrets"}
        )
        for key in ("devcontainer", "database", "database-version"):
            self.assertIn(f"[{key}]", report)
        self.look(
            devcontainer = "python:3.13", database = "postgres",
            database_version = "18"
        )
        self.call("write", "--accept", "all")
        box = json.loads(self.disk(".devcontainer/devcontainer.json"))
        self.assertEqual(box["image"], "python:3.13")
        compose = self.disk("compose.yaml").decode()
        self.assertIn("127.0.0.1:", compose)
        self.assertNotIn("sqlserver", compose)
        self.assertIn("POSTGRES_PASSWORD=\n",
                      self.disk(".env.example").decode())
        rules = json.loads(self.disk(".claude/settings.json"))
        self.assertEqual(rules["model"], "x")
        self.assertIn("Read(a)", rules["permissions"]["deny"])
        self.assertIn("Read(**/.env)", rules["permissions"]["deny"])


class TestTerminal(RepositoryTestCase):
    """
    ``run`` asks the same questions without an assistant.
    """

    def run_with(self, replies : "dict[str, str]") -> "tuple[str, list]":
        """
        Answer each prompt by a word in it, and Enter for the rest.
        """

        asked = []

        def reply(prompt : str = "") -> str:
            asked.append(prompt)
            return next(
                (value for word, value in replies.items()
                 if word in prompt), ""
            )


        with mock.patch("builtins.input", reply), \
                mock.patch("sys.stdin.isatty", return_value = True):
            text = self.call(
                "run", "--set", "gitignore=no", "--set", "hooks=none",
                "--set", "vscode=no", "--set", "windows=no",
                "--set", "skip=.yamllint", code = None
            )
        return text, asked


    def test_a_full_run(self) -> None:
        self.commit({"q.dbml" : b"Table a {\r\n\tid int  \r\n}\r\n"})
        text, asked = self.run_with({
            "Write which" : "all", "Repair" : "y"
        })
        self.assertIn("repaired and committed", text)
        self.assertEqual(self.stored("q.dbml"), b"Table a {\n  id int\n}\n")
        self.assertIn("No problem found", self.call("check"))
        self.assertEqual(len([a for a in asked if "Repair" in a]), 2)


    def test_enter_writes_nothing(self) -> None:
        head = self.commit({"q.dbml" : b"Table a {\r\n}\r\n"})
        self.run_with({})
        self.assertEqual(
            self.git("rev-parse", "HEAD").decode().strip(), head
        )
        self.assertEqual(self.git("status", "--short"), b"")


    def test_no_terminal(self) -> None:
        self.commit({"a.py" : b"a = 1\n"})
        with mock.patch("sys.stdin.isatty", return_value = False):
            self.assertIn("terminal", self.call("run", code = 2))


if __name__ == "__main__":
    unittest.main()
