# -*- encoding: utf-8 -*-

"""
Tests of what leaves the command: nothing private is printed, a
private file is opened only after a yes, and a repository that is not
trusted neither runs a program nor leads out of its folder.
"""

import json
import os
import sys
import unittest

from pathlib import Path

from tests.base import RepositoryTestCase

import vscode


class Opened:
    """
    Records every file that Python opens while it is active. An audit
    hook cannot be removed, so the class adds one and switches it.
    """

    paths : "list[str] | None" = None
    ready : bool = False


    @classmethod
    def _note(cls, event : str, details : tuple) -> None:
        if event == "open" and cls.paths is not None:
            cls.paths.append(str(details[0]))


    def __enter__(self) -> "list[str]":
        if not Opened.ready:
            sys.addaudithook(self._note)
            Opened.ready = True
        Opened.paths = []
        return Opened.paths


    def __exit__(self, *_ : object) -> None:
        Opened.paths = None


class TestNothingPrivate(RepositoryTestCase):
    """
    Made-up secrets stand everywhere, and none is ever printed.
    """

    def settings(self) -> Path:
        """
        Find the folder where VS Code keeps the user settings.
        """

        folder = vscode.folders()[0][1]
        folder.mkdir(parents = True, exist_ok = True)
        return folder / "settings.json"


    def test_no_output_holds_a_secret(self) -> None:
        self.git("remote", "add", "origin",
                 "https://user:TOKEN-A@github.com/some/project.git")
        self.commit({
            "a.py" : b'import os\nkey = "TOKEN-B"  \r\n'
            b'text = """\n\tTOKEN-C  \n"""\nx = os.getenv("DB_URL", "TOKEN-D")'
            b"\n", "q.sql" : b"SELECT 'TOKEN-E\n\tx  ';\n",
            ".gitignore" : b".env\n# TOKEN-F\nIcon\n",
            ".vscode/settings.json" : b'{"api.key": "TOKEN-G"}\n',
            "bad.py" : b"def TOKEN_H(:\n\tpass  \n",
            "n.ipynb" : b'{"cells": [{"outputs": ["TOKEN-I"]}]}'
        })
        self.put({
            ".env" : b'API_KEY=TOKEN-J\nLONG="TOKEN-K\nTOKEN_L=x\n"\n'
        })
        self.settings().write_text(json.dumps({
            "github.token" : "TOKEN-M", "editor.formatOnSave" : True,
            "files.eol" : "TOKEN-N", "[python]" : {
                "editor.tabSize" : 2, "editor.defaultFormatter" : "TOKEN-O"
            }
        }))

        reading = ("--read-env", "--read-editor-settings")
        text = self.look(hooks = "pre-commit", secrets = "yes",
                         notebooks = "no")
        text += self.call("look", *reading)
        count = sum(
            line.strip()[:2].strip(".").isdigit()
            for line in text.splitlines()
        )
        for what in ("endings", "whitespace", *map(str, range(1, count))):
            text += self.call("show", what, *reading, code = None)
        text += self.call("check", *reading, code = 1)
        text += self.call("machine")
        text += self.call("write", "--accept", "all", *reading)
        text += self.call("repair", "endings")
        text += self.call("repair", "whitespace")
        text += self.call("blame")

        self.assertIn("API_KEY", text)
        self.assertIn("DB_URL", text)
        self.assertIn("editor.formatOnSave", text)
        self.assertNotIn("TOKEN", text)
        for name in (".env.example", ".github/dependabot.yml"):
            self.assertNotIn("TOKEN", self.disk(name).decode())


    def test_private_files_stay_closed(self) -> None:
        self.commit({
            "a.py" : b"a = 1\n", ".vscode/settings.json" : b"{\n\t}\n",
            "sub/.env.local" : b"A=1\n"
        })
        self.put({".env" : b"API_KEY=x\n"})
        self.settings().write_text("{}")
        private = (".env", ".env.local", "settings.json")

        with Opened() as paths:
            text = self.look() + self.call("check", code = None)
            self.call("write", "--accept", "all")
            self.call("repair", "whitespace")
        self.assertTrue(any(one.endswith("a.py") for one in paths))
        self.assertEqual(
            [one for one in paths if one.endswith(private)], []
        )
        self.assertIn("--read-env", text)

        with Opened() as paths:
            self.call("look", "--read-env")
        self.assertTrue(any(one.endswith(".env") for one in paths))
        self.assertFalse(any(
            one.endswith("settings.json") for one in paths
        ))
        self.call("look", "--read-editor-settings")
        self.call("repair", "whitespace")
        self.assertEqual(self.disk(".vscode/settings.json"), b"{\n  }\n")


    def test_settings_are_never_changed(self) -> None:
        self.commit({"a.md" : b"# A\n", "b.py" : b"b = 1\n"})
        place = self.settings()
        old = (
            '{\n  // mine\n  "files.trimTrailingWhitespace": true,\n'
            '  "[markdown][html]": {"editor.tabSize": 2},\n'
            '  "prettier.useEditorConfig": false,\n}\n'
        )
        place.write_text(old)
        text = self.look()
        self.assertIn("To check by hand", text)
        text = self.call("look", "--read-editor-settings")
        for part in ("files.trimTrailingWhitespace = true",
                     "prettier.useEditorConfig = false",
                     "EditorConfig extension is missing"):
            self.assertIn(part, text)
        self.assertNotIn('"[markdown]"', text)
        self.assertNotIn('"[python]"', text)
        self.assertEqual(place.read_text(), old)

        place.write_text('{"editor.tabSize": 8}')
        text = self.call("look", "--read-editor-settings")
        self.assertIn('"[markdown]": {\n', text)
        self.assertIn('"[python]": {\n', text)


class TestUntrusted(RepositoryTestCase):
    """
    A repository can hold anything.
    """

    def test_looking_runs_no_program_of_the_repository(self) -> None:
        self.commit({"a.py" : b"a = 1\r\n"})
        proof = self.root.parent / "it-ran"
        trap  = self.root / "trap.sh"
        trap.write_text(f"#!/bin/sh\ntouch '{proof}'\n")
        trap.chmod(0o755)
        self.git("config", "core.fsmonitor", str(trap))
        self.look()
        self.call("check", code = 1)
        self.assertFalse(proof.exists())


    def test_a_program_named_git_in_the_repository(self) -> None:
        proof = self.root.parent / "it-ran"
        for name in ("git", "git.bat", "git.cmd"):
            self.put({name : f"#!/bin/sh\ntouch '{proof}'\n"})
            (self.root / name).chmod(0o755)
        self.commit({"a.py" : b"a = 1\n"})
        before = os.getcwd()
        self.addCleanup(os.chdir, before)
        os.chdir(self.root)
        self.look()
        self.assertFalse(proof.exists())


    def test_a_link_never_leads_out(self) -> None:
        outside = self.root.parent / "outside"
        outside.mkdir()
        (outside / "secret.py").write_bytes(b"OUTSIDE = 1  \r\n")
        (outside / "config").write_bytes(b"[OUTSIDE]\n")
        self.commit({"a.py" : b"a = 1\n"})
        try:
            (self.root / "link.py").symlink_to(outside / "secret.py")
            (self.root / ".editorconfig").symlink_to(outside / "config")
            (self.root / "folder").symlink_to(outside)
        except OSError:
            self.skipTest("this system allows no links")
        self.git("add", ".")
        self.git("commit", "-qm", "links")

        text = self.call("look", code = None)
        text += self.look() if "Stopped" not in text else ""
        self.call("write", "--accept", "all", code = None)
        self.call("repair", "whitespace", code = None)
        self.assertNotIn("OUTSIDE", text)
        self.assertEqual((outside / "secret.py").read_bytes(),
                         b"OUTSIDE = 1  \r\n")
        self.assertEqual((outside / "config").read_bytes(),
                         b"[OUTSIDE]\n")


    def test_names_that_look_like_something_else(self) -> None:
        if sys.platform == "win32":
            self.skipTest("Windows allows no such name")
        self.git("remote", "add", "origin", "https://github.com/a/b")
        self.commit({
            "a.py" : b"a = 1\n",
            "x\n    run: evil/requirements.txt" : b"x==1\n",
            "${{ evil }}/requirements.txt" : b"x==1\n",
            "q'; evil; '/vendor/a.py" : b"a = 1\n",
            "l\nevil/vendor/a.py" : b"a = 1\n",
            "ok/requirements.txt" : b"x==1\n",
            "* text eol=crlf.ps1" : b"#!/usr/bin/env pwsh\n",
            "$(touch evil).py" : b"a = 1\n"
        })
        for setup in ("pre-commit", "prek"):
            report = self.look(
                hooks = setup, prek_confirmed = "yes", secrets = "yes",
                exact = "none", hook__all = "yes"
            )
            self.assertNotIn("Open questions", report)
            self.assertIn("The workflows, .editorconfig", " ".join(
                report.split()
            ))
        self.look(hooks = "pre-commit")
        self.call("write", "--accept", "all")
        audit = self.disk(".github/workflows/dependency-audit.yml").decode()
        self.assertIn("pip-audit -r ok/requirements.txt", audit)
        for name in self.git("diff", "--name-only", "HEAD~1").split():
            text = self.disk(name.decode()).decode()
            with self.subTest(file = name):
                self.assertNotRegex(text, r"(?m)^\s*(run: )?evil")
                self.assertNotIn("${{ evil", text)
        hook = self.disk(".pre-commit-config.yaml").decode()
        self.assertIn(r"q\x27; evil; \x27/vendor/", hook.replace(r"\;", ";"))
        rules = self.git("check-attr", "eol", "--", "a.py",
                         "* text eol=crlf.ps1").decode()
        self.assertEqual(rules.count("eol: lf"), 2)


    def test_control_characters_in_the_output(self) -> None:
        if sys.platform == "win32":
            self.skipTest("Windows allows no such name")
        self.commit({"a\x1b[2J.py" : b"a = 1  \n"})
        self.look()
        self.assertNotIn("\x1b", self.call("show", "whitespace"))


if __name__ == "__main__":
    unittest.main()
